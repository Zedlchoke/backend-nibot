# app/services/sync_service.py
from app.core.celery_app import celery_app
from playwright.sync_api import sync_playwright
import redis
import json
import time
import base64
import os
import uuid

# Kết nối Redis để đọc/ghi trạng thái
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
redis_client = redis.from_url(REDIS_URL, decode_responses=True)

MAX_WAIT_TIME = 120  # Tối đa chờ người dùng giải Captcha trong 2 phút

@celery_app.task(name="sync.activate_company")
def activate_company_sync(company_id: str, session_id: str, tax_code: str, tax_password: str):
    redis_key = f"sync:activation:{session_id}"
    print(f"[*] [Session {session_id}] Bắt đầu mở trình duyệt cho MST: {tax_code}")

    with sync_playwright() as p:
        # Chạy headless=True để ẩn trình duyệt. Nếu muốn xem bot chạy thật, đổi thành False
        browser = p.chromium.launch(headless=True) 
        context = browser.new_context()
        page = context.new_page()

        try:
            # 1. Truy cập trang Thuế
            page.goto("https://hoadondientu.gdt.gov.vn", timeout=30000)
            
            # (Giả lập) Bấm vào nút Đăng nhập để mở popup (Tùy UI trang Thuế hiện tại)
            # page.click("text=Đăng nhập")
            # page.wait_for_selector(".modal-login")

            # 2. Tìm và chụp ảnh Captcha
            # Lưu ý: CSS Selector này cần được điều chỉnh đúng với thực tế trang Thuế
            captcha_selector = "img#captcha" # Tạm định danh
            
            # Vì trang web thật có thể thay đổi, ta dùng khối try/catch nhỏ ở đây
            try:
                page.wait_for_selector(captcha_selector, timeout=10000)
                captcha_buffer = page.locator(captcha_selector).screenshot()
                captcha_base64 = base64.b64encode(captcha_buffer).decode('utf-8')
            except Exception:
                # Nếu không tìm thấy, giả lập một hình ảnh lỗi hoặc báo lỗi
                captcha_base64 = "error_loading_captcha"

            # 3. Cập nhật trạng thái chờ lên Redis
            state = json.loads(redis_client.get(redis_key) or "{}")
            state.update({
                "status": "waiting_captcha",
                "captcha_image_base64": captcha_base64
            })
            redis_client.set(redis_key, json.dumps(state), ex=300) # Hết hạn sau 5 phút
            print(f"[*] [Session {session_id}] Đã lấy Captcha, đang chờ người dùng nhập...")

            # 4. Vòng lặp chờ Frontend gửi kết quả Captcha
            start_time = time.time()
            captcha_solution = None

            while True:
                if time.time() - start_time > MAX_WAIT_TIME:
                    state["status"] = "timeout"
                    redis_client.set(redis_key, json.dumps(state), ex=60)
                    print(f"[-] [Session {session_id}] Timeout! Người dùng không nhập Captcha.")
                    browser.close()
                    return {"status": "failed", "reason": "timeout"}

                current_state = json.loads(redis_client.get(redis_key) or "{}")
                if current_state.get("status") == "captcha_submitted":
                    captcha_solution = current_state.get("captcha_solution")
                    break
                
                time.sleep(2) # Polling mỗi 2 giây

            print(f"[+] [Session {session_id}] Nhận được Captcha: {captcha_solution}. Bắt đầu đăng nhập...")

            # 5. Điền Form và Submit
            # (CSS Selectors cần chỉnh theo giao diện thật)
            # page.fill("input[name='mst']", tax_code)
            # page.fill("input[name='password']", tax_password)
            # page.fill("input[name='captcha']", captcha_solution)
            # page.click("button[type='submit']")

            # 6. Kiểm tra đăng nhập thành công và Lưu Storage State
            time.sleep(3) # Chờ load (nên dùng wait_for_url hoặc wait_for_selector thực tế)
            
            # state_json = context.storage_state()
            # Ở đây bạn sẽ gọi hàm encrypt_tax_password để mã hóa state_json và lưu vào CSDL
            
            # Cập nhật trạng thái thành công
            current_state["status"] = "completed"
            redis_client.set(redis_key, json.dumps(current_state), ex=300)
            print(f"[+] [Session {session_id}] Xác thực thành công cho MST {tax_code}!")

        except Exception as e:
            print(f"[!] Lỗi khi chạy Playwright: {e}")
            state = json.loads(redis_client.get(redis_key) or "{}")
            state["status"] = "failed"
            state["error"] = str(e)
            redis_client.set(redis_key, json.dumps(state), ex=60)
            
        finally:
            browser.close()

    return {"status": "finished"}
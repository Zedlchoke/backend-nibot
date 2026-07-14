# app/api/sync.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
import redis
import json
import uuid
import os

from app.db.session import get_db
from app.models.core import Company
from app.core.security import decrypt_tax_password
from app.services.sync_service import activate_company_sync

router = APIRouter(prefix="/api/sync", tags=["Sync Engine"])

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
redis_client = redis.from_url(REDIS_URL, decode_responses=True)

class ActivateRequest(BaseModel):
    company_id: str

class CaptchaSubmitRequest(BaseModel):
    session_id: str
    captcha_solution: str

@router.post("/activate")
def start_activation(req: ActivateRequest, db: Session = Depends(get_db)):
    company = db.query(Company).filter(Company.id == req.company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Không tìm thấy Công ty")

    # Tạo Session ID duy nhất cho phiên kích hoạt này
    session_id = str(uuid.uuid4())
    redis_key = f"sync:activation:{session_id}"

    # Khởi tạo State trong Redis
    initial_state = {
        "status": "starting",
        "company_id": str(company.id),
        "captcha_image_base64": None,
        "captcha_solution": None
    }
    redis_client.set(redis_key, json.dumps(initial_state), ex=300)

    # Lấy mật khẩu đã mã hóa từ DB và giải mã (để đưa cho worker điền)
    encrypted_pass = company.settings.get("tax_portal_password_encrypted")
    if not encrypted_pass:
        raise HTTPException(status_code=400, detail="Chưa khai báo mật khẩu Thuế")
    
    plain_password = decrypt_tax_password(encrypted_pass)

    # Đẩy Job vào hàng đợi Celery (chạy ngầm)
    activate_company_sync.delay(
        company_id=str(company.id), 
        session_id=session_id, 
        tax_code=company.tax_code, 
        tax_password=plain_password
    )

    return {"session_id": session_id, "message": "Đã khởi động tiến trình xác thực"}

@router.get("/status")
def check_status(session_id: str):
    redis_key = f"sync:activation:{session_id}"
    state_str = redis_client.get(redis_key)
    
    if not state_str:
        raise HTTPException(status_code=404, detail="Session không tồn tại hoặc đã hết hạn")
        
    return json.loads(state_str)

@router.post("/submit-captcha")
def submit_captcha(req: CaptchaSubmitRequest):
    redis_key = f"sync:activation:{req.session_id}"
    state_str = redis_client.get(redis_key)
    
    if not state_str:
        raise HTTPException(status_code=404, detail="Session không tồn tại")
        
    state = json.loads(state_str)
    if state["status"] != "waiting_captcha":
        raise HTTPException(status_code=400, detail="Không ở trạng thái chờ Captcha")

    # Cập nhật trạng thái để Celery Worker "thức dậy"
    state["captcha_solution"] = req.captcha_solution
    state["status"] = "captcha_submitted"
    redis_client.set(redis_key, json.dumps(state), ex=300)

    return {"message": "Đã gửi Captcha thành công"}
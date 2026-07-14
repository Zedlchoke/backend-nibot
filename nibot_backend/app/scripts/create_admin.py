# app/scripts/create_admin.py
import os
import sys
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Thêm đường dẫn gốc để import module app
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from app.models.core import User, Workspace
# Giả định bạn đã có bảng UserWorkspace để mapping
# from app.models.core import UserWorkspace 
from app.core.security import get_password_hash

# Thay bằng chuỗi kết nối thực tế hoặc đọc từ biến môi trường
SQLALCHEMY_DATABASE_URL = "postgresql://nibot_user:nibot_password@localhost:5432/nibot_db"

engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def seed_data():
    db = SessionLocal()
    try:
        # 1. Khởi tạo Admin User
        admin_email = "admin@nangdong.online"
        admin_pass = "Admin@123!"
        
        user = db.query(User).filter(User.email == admin_email).first()
        if not user:
            print(f"[*] Đang tạo tài khoản Admin: {admin_email}")
            user = User(
                email=admin_email,
                password_hash=get_password_hash(admin_pass),
                is_active=True
            )
            db.add(user)
            db.commit()
            db.refresh(user)
            print("[+] Tạo Admin User thành công!")
        else:
            print(f"[-] Admin User '{admin_email}' đã tồn tại.")

        # 2. Khởi tạo Workspace mặc định
        workspace_name = "NIBOT Agency Default"
        workspace = db.query(Workspace).filter(Workspace.name == workspace_name).first()
        if not workspace:
            print(f"[*] Đang tạo Workspace: {workspace_name}")
            workspace = Workspace(name=workspace_name)
            db.add(workspace)
            db.commit()
            db.refresh(workspace)
            print("[+] Tạo Workspace thành công!")
        else:
            print(f"[-] Workspace '{workspace_name}' đã tồn tại.")

        # 3. Gán quyền Owner (Nếu bạn đã migrate bảng user_workspaces)
        # mapping = db.query(UserWorkspace).filter_by(user_id=user.id, workspace_id=workspace.id).first()
        # if not mapping:
        #     new_mapping = UserWorkspace(user_id=user.id, workspace_id=workspace.id, role="owner")
        #     db.add(new_mapping)
        #     db.commit()
        #     print("[+] Đã gán quyền Owner cho Admin vào Workspace.")
            
    except Exception as e:
        print(f"[!] Lỗi khi chạy seed script: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    print("=== BẮT ĐẦU CHẠY SEED SCRIPT ===")
    seed_data()
    print("=== HOÀN TẤT ===")
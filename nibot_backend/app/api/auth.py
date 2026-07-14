# app/api/auth.py
from fastapi import APIRouter, Depends, HTTPException, status, Response
from sqlalchemy.orm import Session
from pydantic import BaseModel
# Giả định bạn đã có dependency get_db để kết nối CSDL
# from app.db.session import get_db
from app.models.core import User
from app.core.security import verify_password, create_access_token

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

# Schema cho request body
class LoginRequest(BaseModel):
    email: str
    password: str

@router.post("/login")
def login(
    response: Response, 
    login_data: LoginRequest, 
    # db: Session = Depends(get_db) # Bỏ comment khi tích hợp DB
):
    # --- MÔ PHỎNG LOGIC TÌM USER (Thay bằng query DB thực tế) ---
    # user = db.query(User).filter(User.email == login_data.email).first()
    # if not user or not verify_password(login_data.password, user.password_hash):
    #     raise HTTPException(status_code=400, detail="Email hoặc mật khẩu không đúng")
    
    # 1. Tạo JWT Payload
    token_data = {
        "sub": "user_id_here", # user.id thực tế
        "role": "master_user"
    }
    access_token = create_access_token(data=token_data)
    
    # 2. Đính kèm Token vào HTTP-only Cookie
    response.set_cookie(
        key="access_token",
        value=f"Bearer {access_token}",
        httponly=True,   # Ngăn JavaScript đọc Cookie (chống XSS)
        secure=False,    # Đặt thành True nếu dùng HTTPS (Production)
        samesite="lax",
        max_age=60 * 60 * 24 # 1 ngày
    )
    
    return {"message": "Đăng nhập thành công", "user_info": {"email": login_data.email}}
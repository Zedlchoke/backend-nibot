# app/core/security.py
from datetime import datetime, timedelta
import bcrypt
import jwt
import os
from cryptography.fernet import Fernet

# Trong thực tế MVP, bạn nên lấy SECRET_KEY từ file .env
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "super-secret-key-for-mvp-only")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 # Token sống 1 ngày

def verify_password(plain_password: str, hashed_password: str) -> bool:
    # bcrypt yêu cầu dữ liệu đầu vào phải là kiểu bytes
    return bcrypt.checkpw(
        plain_password.encode('utf-8'), 
        hashed_password.encode('utf-8')
    )

def get_password_hash(password: str) -> str:
    # Tạo chuỗi hash và chuyển ngược lại thành string để lưu vào Database
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
    return hashed.decode('utf-8')

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt
# Khóa này phải được bảo mật tuyệt đối bằng Docker Secrets hoặc .env khi lên Production!
# Để tiện test MVP, tôi tạo sẵn một khóa hợp lệ ở đây.
FERNET_KEY = os.getenv("FERNET_KEY", b"v_mQ9X_8Zz9V2_h3q-k3wXy_8sPq_2mZ9X_8Zz9V2_g=".decode())
cipher_suite = Fernet(FERNET_KEY.encode() if isinstance(FERNET_KEY, str) else FERNET_KEY)

# --- THÊM 2 HÀM NÀY VÀO CUỐI FILE ---
def encrypt_tax_password(password: str) -> str:
    return cipher_suite.encrypt(password.encode('utf-8')).decode('utf-8')

def decrypt_tax_password(encrypted_password: str) -> str:
    return cipher_suite.decrypt(encrypted_password.encode('utf-8')).decode('utf-8')
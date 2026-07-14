# app/api/companies.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional

from app.db.session import get_db
from app.models.core import Company, Workspace
from app.core.security import encrypt_tax_password

router = APIRouter(prefix="/api/companies", tags=["Companies (MST)"])

# Schema cho Request
class CompanyCreate(BaseModel):
    workspace_id: str
    tax_code: str
    name: str
    tax_portal_username: str
    tax_portal_password: str

# Schema cho Response (Lưu ý: Không bao giờ trả về mật khẩu thuế)
class CompanyResponse(BaseModel):
    id: str
    tax_code: str
    name: str
    status: str

    class Config:
        orm_mode = True

@router.post("/", response_model=CompanyResponse)
def create_company(company_in: CompanyCreate, db: Session = Depends(get_db)):
    # 1. Kiểm tra MST đã tồn tại chưa
    existing_company = db.query(Company).filter(Company.tax_code == company_in.tax_code).first()
    if existing_company:
        raise HTTPException(status_code=400, detail=f"Mã số thuế {company_in.tax_code} đã tồn tại trong hệ thống!")
        
    # 2. Kiểm tra Workspace có tồn tại không
    workspace = db.query(Workspace).filter(Workspace.id == company_in.workspace_id).first()
    if not workspace:
        raise HTTPException(status_code=404, detail="Không tìm thấy Workspace!")

    # 3. Tạo Company mới và lưu credentials
    new_company = Company(
        workspace_id=company_in.workspace_id,
        tax_code=company_in.tax_code,
        name=company_in.name,
        # Lưu credentials vào trường settings dạng JSONB cho MVP (hoặc tách bảng riêng như thiết kế RDBMS)
        settings={
            "tax_portal_username": company_in.tax_portal_username,
            "tax_portal_password_encrypted": encrypt_tax_password(company_in.tax_portal_password)
        }
    )
    db.add(new_company)
    db.commit()
    db.refresh(new_company)
    
    return new_company

@router.get("/workspace/{workspace_id}", response_model=List[CompanyResponse])
def get_companies_by_workspace(workspace_id: str, db: Session = Depends(get_db)):
    companies = db.query(Company).filter(Company.workspace_id == workspace_id).all()
    return companies
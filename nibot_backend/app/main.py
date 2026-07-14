# app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.auth import router as auth_router
from app.api.companies import router as companies_router
from app.api.sync import router as sync_router

app = FastAPI(title="NIBOT API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"], 
    allow_credentials=True, 
    allow_methods=["*"],
    allow_headers=["*"],
)

# Đăng ký Router
app.include_router(auth_router)
app.include_router(companies_router)
app.include_router(sync_router)

@app.get("/health")
async def health_check():
    return {"status": "ok"}
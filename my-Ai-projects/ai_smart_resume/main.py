# main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from datetime import datetime
from models import Base
from database import engine
from routes import users, resumes, payments
import os

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="AiSmartResume API",
    description="AI-powered Resume & Cover Letter Builder",
    version="1.0.0",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files
os.makedirs("uploaded_images", exist_ok=True)
os.makedirs("generated_pdfs", exist_ok=True)
app.mount("/uploaded_images", StaticFiles(directory="uploaded_images"), name="uploaded_images")
app.mount("/generated_pdfs", StaticFiles(directory="generated_pdfs"), name="generated_pdfs")

# Routers
app.include_router(users.router, tags=["Users"])
app.include_router(resumes.router, tags=["Resumes"])
app.include_router(payments.router, tags=["Payments"])

@app.get("/", tags=["Root"])
def root():
    return {
        "message": "Welcome to AiSmartResume API 🚀",
        "status": "running",
        "note": "Generates clean, professional resumes and cover letters ONLY with your input (no extras).",
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

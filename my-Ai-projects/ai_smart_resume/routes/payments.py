# routes/payments.py
from fastapi import APIRouter, HTTPException, Depends, Request, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from models import Resume
from database import get_db
import requests
import os

router = APIRouter(prefix="/payments", tags=["Payments"])

# -------------------------------
# Paystack configuration
# -------------------------------
PAYSTACK_SECRET_KEY = os.getenv("PAYSTACK_SECRET_KEY")
if not PAYSTACK_SECRET_KEY:
    raise ValueError("❌ PAYSTACK_SECRET_KEY not set in .env")

HEADERS = {
    "Authorization": f"Bearer {PAYSTACK_SECRET_KEY}",
    "Content-Type": "application/json"
}

# Default resume price
RESUME_PRICE = int(os.getenv("RESUME_PRICE", 1000))  # ₦5,000

# Environment variable for frontend base URL
CALLBACK_URL_BASE = os.getenv("CALLBACK_URL_BASE", "http://localhost:3000")
BACKEND_URL_BASE = os.getenv("BACKEND_URL_BASE", "http://127.0.0.1:8000")


# -------------------------------
# Initialize payment
# -------------------------------
@router.post("/create-payment/{resume_id}")
def create_payment(resume_id: int, db: Session = Depends(get_db)):
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    if resume.paid:
        return {"message": "✅ This resume has already been paid for."}

    amount_kobo = RESUME_PRICE * 100  # Convert Naira → kobo

    data = {
        "email": resume.email,
        "amount": amount_kobo,
        "currency": "NGN",
        # Paystack redirects here after successful payment
        "callback_url": f"{BACKEND_URL_BASE}/payments/success/{resume.id}"
    }

    response = requests.post("https://api.paystack.co/transaction/initialize", json=data, headers=HEADERS)
    res_json = response.json()

    if not res_json.get("status"):
        raise HTTPException(status_code=500, detail=f"Paystack Error: {res_json.get('message')}")

    return {
        "message": "✅ Payment initialized successfully.",
        "checkout_url": res_json["data"]["authorization_url"],
        "reference": res_json["data"]["reference"]
    }


# -------------------------------
# Verify payment (callback)
# -------------------------------
@router.get("/success/{resume_id}")
def verify_payment(resume_id: int, reference: str, db: Session = Depends(get_db)):
    """
    This is called automatically by Paystack after a successful payment.
    It verifies the transaction and redirects the user to the resume PDF download.
    """
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    # Verify with Paystack API
    url = f"https://api.paystack.co/transaction/verify/{reference}"
    response = requests.get(url, headers=HEADERS)
    res_json = response.json()

    if not res_json.get("status"):
        raise HTTPException(status_code=500, detail=f"Paystack verification failed: {res_json.get('message')}")

    if res_json["data"]["status"] == "success":
        resume.paid = True
        db.commit()
        db.refresh(resume)

        # Redirect directly to resume download
        download_url = f"{BACKEND_URL_BASE}/resumes/download/{resume.id}"
        return RedirectResponse(url=download_url, status_code=status.HTTP_302_FOUND)

    raise HTTPException(status_code=400, detail="❌ Payment verification failed.")


# -------------------------------
# Cancel payment
# -------------------------------
@router.get("/cancel/{resume_id}")
def cancel_payment(resume_id: int):
    """
    Redirects back to frontend cancel page.
    """
    cancel_page = f"{CALLBACK_URL_BASE}/cancel-payment/{resume_id}"
    return RedirectResponse(url=cancel_page, status_code=status.HTTP_302_FOUND)

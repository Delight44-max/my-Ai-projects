from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from models import Resume
from schemas import ResumeResponse
from database import get_db
from typing import List, Optional
from ai_client import generate_ai_text
from utils.pdf_generator import generate_resume_pdf
from datetime import datetime
import uuid, asyncio, os, re, shutil

# ======================================================
# 📁 ROUTER SETUP
# ======================================================
router = APIRouter(prefix="/resumes", tags=["Resumes"])

# ======================================================
# 🧹 HELPER: CLEAN AI OUTPUT
# ======================================================
def clean_ai_output(text: str) -> str:
    """Remove markdown, JSON, and unwanted symbols from AI text."""
    if not text:
        return ""
    text = re.sub(r"```(?:json|[\w]*)", "", text)
    text = text.replace("```", "")
    text = re.sub(r"\*\*|__", "", text)
    text = re.sub(r"#|\*", "", text)
    text = re.sub(r"[\[\]\{\}\"]", "", text)
    return text.strip()

# ======================================================
# 🧠 EMAIL VALIDATION HELPER
# ======================================================
EMAIL_REGEX = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"

def validate_email(email: str):
    """Ensure email looks valid before saving to DB."""
    email = email.strip()
    if not re.match(EMAIL_REGEX, email):
        raise HTTPException(
            status_code=400,
            detail="Invalid email format. Must look like name@example.com"
        )
    return email

# ======================================================
# 📝 CREATE RESUME
# ======================================================
@router.post("/", response_model=ResumeResponse)
async def create_resume(
    name: str = Form(...),
    email: str = Form(...),
    job_title: str = Form(...),
    skills: str = Form(...),
    company_name: str = Form(...),
    experience: str = Form(""),
    image: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db)
):
    email = validate_email(email)
    skills_list = [s.strip() for s in skills.split(",")] if skills else []

    # Handle image upload
    image_bytes = None
    image_path = None
    if image:
        upload_dir = "uploaded_images"
        os.makedirs(upload_dir, exist_ok=True)
        image_filename = f"{uuid.uuid4().hex}_{image.filename}"
        image_path = os.path.join(upload_dir, image_filename)
        with open(image_path, "wb") as f:
            shutil.copyfileobj(image.file, f)
        with open(image_path, "rb") as img:
            image_bytes = img.read()

    # AI prompt
    prompt = f"""
Generate a professional resume and cover letter using ONLY the user inputs below.
Do NOT invent any information. Do NOT include any placeholders like 'Date', 'Employer's Name', or 'Address'.

Inputs:
Name: {name}
Email: {email}
Job Title: {job_title}
Company Name: {company_name}
Skills: {', '.join(skills_list)}
Experience: {experience or 'None'}

Instructions:
- Resume: Professional Summary, Skills, Experience sections only.
- Cover Letter: Include only Name, Email, Job Title, Company Name, Skills, and Experience.
- Plain text only, no markdown, no placeholders.
"""

    try:
        ai_result = await asyncio.to_thread(generate_ai_text, prompt)
        resume_text = clean_ai_output(ai_result.get("resume_text", ""))
        cover_letter_text = clean_ai_output(ai_result.get("cover_letter_text", ""))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI generation failed: {e}")

    # Generate PDF
    pdf_dir = "generated_pdfs"
    os.makedirs(pdf_dir, exist_ok=True)
    pdf_path = f"{pdf_dir}/{uuid.uuid4().hex}.pdf"
    try:
        generate_resume_pdf(
            name=name,
            email=email,
            job_title=job_title,
            skills=skills_list,
            experience=experience,
            resume_text=resume_text,
            cover_letter_text=cover_letter_text,
            company_name=company_name,
            image_bytes=image_bytes,
            output_path=pdf_path
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF generation failed: {e}")

    # Save to DB
    new_resume = Resume(
        name=name,
        email=email,
        job_title=job_title,
        skills=",".join(skills_list),
        company_name=company_name,
        experience=experience,
        ai_resume_text=resume_text,
        cover_letter_text=cover_letter_text,
        pdf_path=pdf_path,
        image_path=image_path,
        paid=False
    )
    db.add(new_resume)
    db.commit()
    db.refresh(new_resume)
    new_resume.skills = skills_list
    return new_resume

# ======================================================
# ✏️ EDIT RESUME
# ======================================================
@router.put("/{resume_id}", response_model=ResumeResponse)
async def edit_resume(
    resume_id: int,
    name: Optional[str] = Form(None),
    email: Optional[str] = Form(None),
    job_title: Optional[str] = Form(None),
    skills: Optional[str] = Form(None),
    company_name: Optional[str] = Form(None),
    experience: Optional[str] = Form(None),
    image: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db)
):
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    if name:
        resume.name = name
    if email:
        resume.email = validate_email(email)
    if job_title:
        resume.job_title = job_title
    if skills:
        resume.skills = skills
    if company_name:
        resume.company_name = company_name
    if experience:
        resume.experience = experience

    # Handle new image upload
    if image:
        upload_dir = "uploaded_images"
        os.makedirs(upload_dir, exist_ok=True)
        image_filename = f"{uuid.uuid4().hex}_{image.filename}"
        image_path = os.path.join(upload_dir, image_filename)
        with open(image_path, "wb") as f:
            shutil.copyfileobj(image.file, f)
        resume.image_path = image_path

    # Regenerate AI text
    prompt = f"""
Generate a professional resume and cover letter using ONLY these inputs.
Do NOT add any placeholders.

Name: {resume.name}
Email: {resume.email}
Job Title: {resume.job_title}
Company Name: {resume.company_name}
Skills: {resume.skills}
Experience: {resume.experience or 'None'}
"""
    try:
        ai_result = await asyncio.to_thread(generate_ai_text, prompt)
        resume.ai_resume_text = clean_ai_output(ai_result.get("resume_text", ""))
        resume.cover_letter_text = clean_ai_output(ai_result.get("cover_letter_text", ""))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI regeneration failed: {e}")

    # Regenerate PDF
    pdf_path = f"generated_pdfs/{uuid.uuid4().hex}.pdf"
    skills_list = [s.strip() for s in resume.skills.split(",")] if resume.skills else []
    image_bytes = None
    if resume.image_path and os.path.exists(resume.image_path):
        with open(resume.image_path, "rb") as img:
            image_bytes = img.read()

    try:
        generate_resume_pdf(
            name=resume.name,
            email=resume.email,
            job_title=resume.job_title,
            skills=skills_list,
            experience=resume.experience,
            resume_text=resume.ai_resume_text,
            cover_letter_text=resume.cover_letter_text,
            company_name=resume.company_name,
            image_bytes=image_bytes,
            output_path=pdf_path
        )
        resume.pdf_path = pdf_path
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF regeneration failed: {e}")

    db.commit()
    db.refresh(resume)
    resume.skills = skills_list
    return resume

# ======================================================
# 📄 GET SINGLE RESUME
# ======================================================
@router.get("/{resume_id}", response_model=ResumeResponse)
def get_resume(resume_id: int, db: Session = Depends(get_db)):
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    resume.skills = resume.skills.split(",") if resume.skills else []
    return resume

# ======================================================
# 📋 LIST ALL RESUMES
# ======================================================
@router.get("/", response_model=List[ResumeResponse])
def list_resumes(db: Session = Depends(get_db)):
    resumes = db.query(Resume).all()
    for r in resumes:
        r.skills = r.skills.split(",") if r.skills else []
    return resumes

# ======================================================
# ❌ DELETE RESUME
# ======================================================
@router.delete("/{resume_id}")
def delete_resume(resume_id: int, db: Session = Depends(get_db)):
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    # Safe file deletion
    if resume.pdf_path and os.path.exists(resume.pdf_path):
        try:
            os.remove(resume.pdf_path)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to delete PDF: {e}")

    if resume.image_path and os.path.exists(resume.image_path):
        try:
            os.remove(resume.image_path)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to delete image: {e}")

    db.delete(resume)
    db.commit()

    return {
        "message": "Resume and associated files deleted successfully",
        "deleted_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

# ======================================================
# 📄 DOWNLOAD RESUME PDF (AFTER PAYMENT)
# ======================================================
@router.get("/download/{resume_id}")
def download_resume(resume_id: int, db: Session = Depends(get_db)):
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="❌ Resume not found")

    # Check payment status before allowing download
    if not resume.paid:
        raise HTTPException(status_code=403, detail="❌ Payment required before download")

    # Validate PDF path
    if not resume.pdf_path or not os.path.exists(resume.pdf_path):
        raise HTTPException(status_code=404, detail="❌ PDF file not found on server")

    filename = f"{resume.name.replace(' ', '_')}_resume.pdf"

    return FileResponse(
        path=resume.pdf_path,
        media_type="application/pdf",
        filename=filename
    )

# models.py
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text
from datetime import datetime
from database import Base

class Resume(Base):
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(150), nullable=False, index=True)
    job_title = Column(String(150), nullable=False)
    skills = Column(Text, nullable=True)
    experience = Column(Text, nullable=True)
    ai_resume_text = Column(Text, nullable=True)
    cover_letter_text = Column(Text, nullable=True)
    pdf_path = Column(String(255), nullable=True)
    paid = Column(Boolean, default=False, nullable=False)
    image_path = Column(String, nullable=True)
    company_name = Column(String, nullable=True)
    company_address = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def skills_list(self) -> list:
        return [skill.strip() for skill in self.skills.split(",")] if self.skills else []

# schemas.py
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime

class ResumeCreate(BaseModel):
    name: str = Field(..., example="Jane Doe")
    email: EmailStr = Field(..., example="jane.doe@example.com")
    job_title: str = Field(..., example="Software Engineer")
    skills: Optional[List[str]] = Field(default_factory=list)
    experience: Optional[str] = Field(default="")

class ResumeResponse(BaseModel):
    id: int
    name: str
    email: EmailStr
    job_title: str
    skills: Optional[List[str]] = Field(default_factory=list)
    experience: Optional[str] = Field(default="")
    ai_resume_text: Optional[str] = None
    cover_letter_text: Optional[str] = None
    pdf_path: Optional[str] = None
    paid: bool
    created_at: datetime
    image_path: Optional[str] = None

    class Config:
        from_attributes = True

    @classmethod
    def from_orm(cls, obj):
        obj.skills = obj.skills.split(",") if obj.skills else []
        return super().from_orm(obj)

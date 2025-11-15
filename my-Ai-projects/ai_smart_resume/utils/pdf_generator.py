from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib import colors
import io

def generate_resume_pdf(
    name,
    email,
    job_title,
    skills,
    experience,
    resume_text,
    cover_letter_text,
    company_name,
    image_bytes=None,
    output_path="resume.pdf"
):
    """Generate a clean, professional resume + cover letter PDF."""

    doc = SimpleDocTemplate(output_path, pagesize=A4,
                            rightMargin=50, leftMargin=50, topMargin=50, bottomMargin=40)
    elements = []

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TitleStyle",
        parent=styles["Heading1"],
        fontSize=18,
        leading=22,
        alignment=TA_CENTER,
        textColor=colors.darkblue,
        spaceAfter=20
    )
    header_style = ParagraphStyle(
        "HeaderStyle",
        parent=styles["Heading2"],
        fontSize=14,
        textColor=colors.HexColor("#003366"),
        spaceBefore=12,
        spaceAfter=6
    )
    normal_style = ParagraphStyle(
        "NormalStyle",
        parent=styles["Normal"],
        fontSize=11,
        leading=16,
        alignment=TA_LEFT
    )

    # ======= HEADER =======
    if image_bytes:
        img_stream = io.BytesIO(image_bytes)
        profile_img = Image(img_stream, 1.3*inch, 1.3*inch)
        profile_img.hAlign = 'CENTER'
        elements.append(profile_img)
        elements.append(Spacer(1, 12))

    elements.append(Paragraph(f"<b>{name}</b>", title_style))
    elements.append(Paragraph(f"{job_title}", normal_style))
    elements.append(Paragraph(f"<font color='blue'>{email}</font>", normal_style))
    elements.append(Spacer(1, 18))

    # ======= RESUME =======
    elements.append(Paragraph("<u>PROFESSIONAL SUMMARY</u>", header_style))
    elements.append(Paragraph(resume_text.strip().split("Skills")[0].strip(), normal_style))
    elements.append(Spacer(1, 10))

    # Skills
    if skills:
        elements.append(Paragraph("<u>SKILLS</u>", header_style))
        skill_text = ", ".join(skills)
        elements.append(Paragraph(skill_text, normal_style))
        elements.append(Spacer(1, 10))

    # Experience
    if experience:
        elements.append(Paragraph("<u>EXPERIENCE</u>", header_style))
        elements.append(Paragraph(experience, normal_style))
        elements.append(Spacer(1, 10))

    # ======= COVER LETTER =======
    elements.append(PageBreak())
    elements.append(Paragraph("COVER LETTER", title_style))
    elements.append(Spacer(1, 10))

    cleaned_cover = clean_cover_letter(cover_letter_text)
    elements.append(Paragraph(cleaned_cover, normal_style))

    doc.build(elements)


def clean_cover_letter(text: str) -> str:
    """Clean and format the cover letter properly."""
    if not text:
        return ""
    # Remove duplicates if AI repeats name or email
    lines = text.strip().splitlines()
    seen = set()
    unique_lines = []
    for line in lines:
        if line.strip() not in seen:
            seen.add(line.strip())
            unique_lines.append(line.strip())
    cleaned_text = " ".join(unique_lines)
    # Add basic punctuation spacing
    cleaned_text = cleaned_text.replace("  ", " ")
    return cleaned_text.strip()

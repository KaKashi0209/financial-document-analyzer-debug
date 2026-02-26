# tasks.py

import os
from celery_app import celery
from crew_runner import run_crew
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Preformatted
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from database import SessionLocal
from models import Analysis

def save_output_as_pdf(content: str, file_id: str) -> str:
    os.makedirs("output", exist_ok=True)
    pdf_path = f"output/analysis_{file_id}.pdf"

    doc = SimpleDocTemplate(pdf_path)
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph("AI Financial Document Analysis Report", styles["Heading1"]))
    elements.append(Spacer(1, 0.3 * inch))
    elements.append(Preformatted(content, styles["Code"]))

    doc.build(elements)

    return pdf_path


@celery.task
def analyze_financial_document(query, file_path, file_id, file_name):

    result = run_crew(query, file_path)

    pdf_path = save_output_as_pdf(str(result), file_id)

    # Save to database
    db = SessionLocal()

    analysis = Analysis(
        user_id=1,  # temporary static user
        file_name=file_name,
        query=query,
        result=str(result),
        pdf_path=pdf_path
    )

    db.add(analysis)
    db.commit()
    db.close()
    if os.path.exists(file_path):
        os.remove(file_path)
    return {
        "analysis_result": str(result),
        "pdf_saved_at": pdf_path
    }
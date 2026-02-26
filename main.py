# main.py
from tasks import analyze_financial_document
import os
os.environ["OTEL_SDK_DISABLED"] = "true"

import uuid
import asyncio
from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from crewai import Crew, Process
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import Preformatted
from celery.result import AsyncResult
from celery_app import celery

from agents import (
    document_extractor,
    ratio_analyst,
    risk_assessor,
    investment_advisor
)

from task import (
    extraction_task,
    analysis_task,
    risk_task,
    recommendation_task
)

app = FastAPI(title="AI Financial Document Analyzer — 4 Agent")


# =========================================================
# Crew Execution (Correct Sequential Architecture)
# =========================================================

def run_crew(query: str, file_path: str):
    """
    Runs all 4 agents in a single sequential Crew.
    This ensures proper data flow between tasks.
    """

    crew = Crew(
        agents=[
            document_extractor,
            ratio_analyst,
            risk_assessor,
            investment_advisor
        ],
        tasks=[
            extraction_task,
            analysis_task,
            risk_task,
            recommendation_task
        ],
        process=Process.sequential,
        verbose=True
    )

    result = crew.kickoff(
        inputs={
            "query": query,
            "file_path": file_path
        }
    )

    return result


# =========================================================
# Health Check
# =========================================================

@app.get("/")
async def root():
    return {"message": "Financial Document Analyzer (4 Agents) is running ✅"}



# redis
@app.get("/status/{task_id}")
async def get_status(task_id: str):
    task_result = AsyncResult(task_id, app=celery)

    return {
        "task_id": task_id,
        "state": task_result.state,
        "result": task_result.result if task_result.state == "SUCCESS" else None
    }

def save_output_as_pdf(content: str, file_id: str) -> str:
    os.makedirs("output", exist_ok=True)
    pdf_path = f"output/analysis_{file_id}.pdf"

    doc = SimpleDocTemplate(pdf_path)
    styles = getSampleStyleSheet()
    elements = []

    # Title
    title_style = styles["Heading1"]
    elements.append(Paragraph("AI Financial Document Analysis Report", title_style))
    elements.append(Spacer(1, 0.3 * inch))

    # Body (Preserve formatting)
    body_style = styles["Code"]  # keeps spacing aligned
    elements.append(Preformatted(content, body_style))

    doc.build(elements)

    return pdf_path
# =========================================================
# Analyze Endpoint
# =========================================================

@app.post("/analyze")
async def analyze_document(
    file: UploadFile = File(...),
    query: str = Form(default="Analyze this financial document for investment insights")
):
    filename = file.filename or ""

    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    file_id = str(uuid.uuid4())
    file_path = f"data/financial_document_{file_id}.pdf"

    try:
        os.makedirs("data", exist_ok=True)

        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)

        if not query or not query.strip():
            query = "Analyze this financial document for investment insights"

        # loop = asyncio.get_event_loop()
        # response = await loop.run_in_executor(
        #     None, run_crew, query.strip(), file_path
        # )
        task = analyze_financial_document.delay(
        query.strip(),
        file_path,
        file_id,
         filename
        )
        return{
            "status": "processing",
            "task_id": task.id
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing document: {str(e)}"
        )

    

# =========================================================
# Run
# =========================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)

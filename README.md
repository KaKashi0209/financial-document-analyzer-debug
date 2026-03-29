# 🏦 AI Financial Document Analyzer

A multi-agent AI system built with **CrewAI + FastAPI** that analyzes financial PDF documents, extracts key metrics, computes financial ratios, assesses risk, and generates structured investment insights.

---

## 📋 Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Setup & Installation](#setup--installation)
- [Usage](#usage)
- [API Documentation](#api-documentation)

---

## Overview

This project accepts a financial PDF (e.g., an earnings report or 10-K filing) and runs it through a 4-agent CrewAI pipeline to produce a comprehensive analysis report — covering extracted financial metrics, ratio calculations, risk assessment, and investment outlook.

Key capabilities:
- Extracts financial metrics from raw PDFs using `PyPDFLoader`
- Computes financial ratios (margins, leverage, health scores) via a dedicated calculation tool
- Classifies investment risk across Low / Medium / High tiers
- Generates balanced, evidence-based investment insights with explicit disclaimers
- Handles concurrent requests via a Celery + Redis async task queue
- Persists every analysis result to PostgreSQL
- Exports a downloadable PDF report via ReportLab

---

## Architecture
```
POST /analyze
     │
     ▼
FastAPI (main.py)
     │  enqueue
     ▼
Celery Task (tasks.py)
     │
     ▼
crew_runner.py
     │
     ▼
CrewAI Sequential Pipeline
  ┌──────────────────────────────────────────────────┐
  │  Agent 1: document_extractor                     │
  │    Tool: FinancialDocumentTool (PyPDFLoader)      │
  │    Output: Strict JSON with financial metrics     │
  ├──────────────────────────────────────────────────┤
  │  Agent 2: ratio_analyst                          │
  │    Tool: FinancialComputationTool                 │
  │    Output: Margins, leverage ratios, health score │
  ├──────────────────────────────────────────────────┤
  │  Agent 3: risk_assessor                          │
  │    Output: Risk levels (Low / Medium / High)      │
  ├──────────────────────────────────────────────────┤
  │  Agent 4: investment_advisor                     │
  │    Output: Bull/Bear/Neutral + investor profile   │
  └──────────────────────────────────────────────────┘
     │
     ▼
Save PDF → output/analysis_{uuid}.pdf
Save to PostgreSQL → analysis table
Return result via GET /status/{task_id}
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| API Framework | FastAPI |
| AI Agents | CrewAI |
| LLM | Gemini 2.5 Flash |
| PDF Parsing | LangChain PyPDFLoader |
| Task Queue | Celery + Redis |
| Database | PostgreSQL + SQLAlchemy |
| PDF Report Output | ReportLab |

---

## Project Structure
```
financial-document-analyzer/
│
├── main.py              # FastAPI app and endpoints
├── agents.py            # 4 CrewAI agents
├── task.py              # 4 CrewAI tasks (extraction, ratio, risk, advice)
├── tasks.py             # Celery task definition
├── crew_runner.py       # Crew execution logic
├── celery_app.py        # Celery + Redis configuration
├── tools.py             # BaseTool subclasses (PDF reader, ratio calculator)
├── database.py          # SQLAlchemy engine and session
├── models.py            # ORM models: User, Analysis
├── create_tables.py     # One-time DB schema initialization
├── requirements.txt     # Dependencies
├── .env                 # API keys (not committed)
├── .gitignore
├── data/                # Temporary storage for uploaded PDFs
└── output/              # Generated analysis PDF reports
```

---

## Setup & Installation

### Prerequisites

- Python 3.10+
- Redis (running locally on port 6379)
- PostgreSQL (running locally)
- A Gemini API key

### 1. Clone the Repository
```bash
git clone https://github.com/your-username/financial-document-analyzer.git
cd financial-document-analyzer
```

### 2. Create and Activate a Virtual Environment
```bash
python -m venv venv
source venv/bin/activate        # Linux/macOS
venv\Scripts\activate           # Windows
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root:
```env
GEMINI_API_KEY=your_gemini_api_key_here
SERPER_API_KEY=your_serper_api_key_here   # optional, for web search
```

### 5. Set Up PostgreSQL
```sql
CREATE USER financial_user WITH PASSWORD 'yourpassword';
CREATE DATABASE financial_ai OWNER financial_user;
```

Update `DATABASE_URL` in `database.py` to match your credentials.

### 6. Initialize the Database Schema
```bash
python create_tables.py
```

### 7. Start Redis
```bash
redis-server
```

### 8. Start the Celery Worker

Open a new terminal:
```bash
celery -A celery_app worker --loglevel=info
```

### 9. Start the FastAPI Server
```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

The API will be available at `http://localhost:8000`.

---

## Usage

### Analyze a Financial Document

**Step 1 — Submit the document:**
```bash
curl -X POST http://localhost:8000/analyze \
  -F "file=@your_report.pdf" \
  -F "query=What are the key investment risks?"
```

**Response:**
```json
{
  "status": "processing",
  "task_id": "abc123-..."
}
```

**Step 2 — Poll for results:**
```bash
curl http://localhost:8000/status/abc123-...
```

**Response when complete:**
```json
{
  "task_id": "abc123-...",
  "state": "SUCCESS",
  "result": {
    "analysis_result": "...",
    "pdf_saved_at": "output/analysis_abc123.pdf"
  }
}
```

### Interactive API Docs

Visit `http://localhost:8000/docs` for the full Swagger UI.

---

## API Documentation

### `GET /`

Health check.

**Response:** `200 OK`
```json
{ "message": "Financial Document Analyzer (4 Agents) is running ✅" }
```

---

### `POST /analyze`

Submit a financial PDF for analysis.

**Request:** `multipart/form-data`

| Field | Type | Required | Description |
|---|---|---|---|
| `file` | File | Yes | PDF file to analyze |
| `query` | String | No | Analysis question (default: general analysis) |

**Response:** `202 Accepted`
```json
{
  "status": "processing",
  "task_id": "string (UUID)"
}
```

**Errors:**
- `400` — File is not a PDF
- `500` — Server-side processing error

---

### `GET /status/{task_id}`

Check the status of an analysis job.

**Path Parameter:** `task_id` — the UUID returned by `/analyze`

**Response:**
```json
{
  "task_id": "string",
  "state": "PENDING | SUCCESS | FAILURE",
  "result": { ... }
}
```

---

## ⚠️ Disclaimer

All investment analysis produced by this system is **for educational purposes only**. It does not constitute personalized financial advice. Always consult a qualified financial professional before making investment decisions.

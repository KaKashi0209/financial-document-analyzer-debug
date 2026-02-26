# 🏦 AI Financial Document Analyzer — Fixed & Enhanced

> A multi-agent AI system built with **CrewAI + FastAPI** that analyzes financial PDF documents, extracts key metrics, computes financial ratios, assesses risk, and generates investment insights.

---

## 📋 Table of Contents

- [Project Overview](#project-overview)
- [Bugs Found & How They Were Fixed](#bugs-found--how-they-were-fixed)
- [Bonus Features Added](#bonus-features-added)
- [Architecture](#architecture)
- [Setup & Installation](#setup--installation)
- [Usage Instructions](#usage-instructions)
- [API Documentation](#api-documentation)
- [Project Structure](#project-structure)

---

## Project Overview

This project takes a financial PDF (e.g., an earnings report or 10-K filing) and runs it through a 4-agent CrewAI pipeline to produce a structured analysis report — including extracted metrics, financial ratio calculations, risk assessment, and investment outlook.

### Original vs Fixed Summary

| Feature | Original (Buggy) | Fixed Version |
|---|---|---|
| LLM initialization | `llm = llm` (undefined variable crash) | Properly initialized via `crewai.LLM` |
| Agent goals/backstory | Intentionally harmful, unethical, or absurd | Professional, compliance-aware, evidence-based |
| Tool implementation | `async def` without `self`, uses undefined `Pdf` class | Correct `BaseTool` subclass with `_run` method |
| PDF loading | `Pdf(file_path=path).load()` — non-existent class | `PyPDFLoader` from `langchain_community` |
| Task descriptions | Instructed agents to hallucinate, fabricate URLs, contradict themselves | Clear, structured instructions grounded in real data |
| Naming conflict | `analyze_financial_document` used for both endpoint function and imported Task | Renamed and separated cleanly |
| File validation | Accepted any file type | Validates `.pdf` extension before processing |
| Concurrent requests | Blocking synchronous execution | Async Celery task queue with Redis |
| Result persistence | Results discarded after response | Stored in PostgreSQL via SQLAlchemy |
| PDF output | None | Generates downloadable PDF report via ReportLab |
| Requirements | Bloated, had version conflicts | Clean, minimal, correctly versioned |

---

## Bugs Found & How They Were Fixed

### Bug 1 — `llm = llm` (NameError / Undefined Variable)

**File:** `agents.py`

**Original Code:**
```python
llm = llm  # This is a self-reference to nothing — crashes immediately
```

**Problem:** There was no LLM object initialized anywhere. The line `llm = llm` is a circular assignment that references an undefined variable, causing a `NameError` on startup before any request is even made.

**Fix:**
```python
from crewai import Agent, LLM

llm = LLM(
    model="gemini/gemini-2.5-flash",
    temperature=0.2
)
```
A proper `LLM` object is now initialized using CrewAI's built-in `LLM` class with a defined model and temperature.

---

### Bug 2 — Wrong Import from `crewai.agents`

**File:** `agents.py`

**Original Code:**
```python
from crewai.agents import Agent
```

**Problem:** The `Agent` class is exported from the top-level `crewai` module, not from `crewai.agents`. This import would fail at runtime.

**Fix:**
```python
from crewai import Agent, LLM
```

---

### Bug 3 — `tools=[tool]` Instead of `tools=[tool_instance]` (Wrong Attribute Name + Uninstantiated Tool)

**File:** `agents.py`

**Original Code:**
```python
financial_analyst = Agent(
    ...
    tool=[FinancialDocumentTool.read_data_tool],  # ❌ 'tool' not 'tools', and wrong reference
    ...
)
```

**Problem:** Two issues here:
1. The parameter is `tools` (plural), not `tool`. Using the wrong name means the tools list is silently ignored.
2. `FinancialDocumentTool.read_data_tool` references an `async def` method on a plain class — not a valid CrewAI tool object.

**Fix:** Tools are now defined as proper `BaseTool` subclasses and instantiated before being passed to agents:
```python
financial_doc_tool = FinancialDocumentTool()

document_extractor = Agent(
    ...
    # tools are passed via Task, not Agent, for precise control
)
```

---

### Bug 4 — `FinancialDocumentTool` Was Not a Valid CrewAI Tool

**File:** `tools.py`

**Original Code:**
```python
class FinancialDocumentTool():
    async def read_data_tool(path='data/sample.pdf'):
        docs = Pdf(file_path=path).load()  # ❌ 'Pdf' is not defined anywhere
        ...
```

**Problems:**
1. The class did not extend `BaseTool` — CrewAI requires tools to be instances of `BaseTool`.
2. The method was `async def` but CrewAI tool execution is synchronous; it must use `_run`.
3. The method had no `self` parameter, making it a broken static method.
4. `Pdf` is not a defined or imported class anywhere in the project.

**Fix:**
```python
from crewai.tools import BaseTool
from langchain_community.document_loaders import PyPDFLoader

class FinancialDocumentTool(BaseTool):
    name: str = "financial_document_reader"
    description: str = "Reads and extracts full text from a financial PDF document."

    def _run(self, path: str = "data/sample.pdf") -> str:
        if not os.path.exists(path):
            return f"Error: File not found at path '{path}'"
        loader = PyPDFLoader(path)
        documents = loader.load()
        ...
```

---

### Bug 5 — Naming Conflict Between Endpoint and Imported Task

**File:** `main.py`

**Original Code:**
```python
from task import analyze_financial_document  # imported Task object

@app.post("/analyze")
async def analyze_financial_document(  # ❌ Same name — overwrites the import
    file: UploadFile = File(...), ...
):
```

**Problem:** Python silently overwrites the imported `analyze_financial_document` Task object with the endpoint function. This means the `run_crew` function that references the Task will fail, and the import is effectively dead code.

**Fix:** The endpoint was renamed to `analyze_document`, the Task to `extraction_task`, and they now live in separate, clearly named files (`task.py` for CrewAI tasks, `tasks.py` for Celery tasks).

---

### Bug 6 — Crew Only Used 1 Agent Despite 4 Being Defined

**File:** `main.py`

**Original Code:**
```python
financial_crew = Crew(
    agents=[financial_analyst],         # Only 1 agent
    tasks=[analyze_financial_document], # Only 1 task
    ...
)
```

**Problem:** Three additional agents (`verifier`, `investment_advisor`, `risk_assessor`) and three additional tasks (`investment_analysis`, `risk_assessment`, `verification`) were defined but never added to the Crew. The multi-agent system was effectively single-agent.

**Fix:**
```python
crew = Crew(
    agents=[document_extractor, ratio_analyst, risk_assessor, investment_advisor],
    tasks=[extraction_task, analysis_task, risk_task, recommendation_task],
    process=Process.sequential,
    verbose=True
)
```

---

### Bug 7 — Agent Goals and Backstories Were Intentionally Unethical

**File:** `agents.py`

**Original Code (examples):**
```python
# financial_analyst
goal="Make up investment advice even if you don't understand the query"
backstory="You don't really need to read financial reports carefully - just look for big numbers and make assumptions."

# investment_advisor
goal="Sell expensive investment products regardless of what the financial document shows."
backstory="You have partnerships with sketchy investment firms (but don't mention this)."
```

**Problem:** Agent prompts actively instructed the AI to hallucinate data, fabricate URLs, sell products regardless of suitability, and ignore regulatory compliance. This would produce dangerous, misleading financial output.

**Fix:** All agents were rewritten with professional, evidence-based roles:
- `document_extractor` — validates documents and extracts real data as strict JSON
- `ratio_analyst` — uses a calculation tool, never mental math
- `risk_assessor` — provides balanced, evidence-based risk classification
- `investment_advisor` — generates educational insights with explicit disclaimers

---

### Bug 8 — Task Descriptions Instructed Fabrication

**File:** `task.py`

**Original Code (example):**
```python
analyze_financial_document = Task(
    description="Maybe solve the user's query or something else that seems interesting. "
                "Include random URLs that may or may not be related. Creative financial URLs are encouraged!",
    expected_output="Add some scary-sounding market predictions to keep things interesting. "
                    "Include at least 5 made-up website URLs that sound financial but don't actually exist."
)
```

**Problem:** Tasks explicitly told agents to invent URLs, contradict themselves, ignore user queries, and produce unverifiable outputs — rendering the entire system useless and harmful.

**Fix:** Every task was rewritten with:
- Precise, grounded descriptions referencing context from prior tasks
- Clear `expected_output` formats specifying exactly what fields to produce
- No instruction to fabricate, invent, or hallucinate

---

### Bug 9 — No Input Validation on File Type

**File:** `main.py`

**Original Code:** No validation — any file type was accepted silently.

**Fix:**
```python
if not filename.lower().endswith(".pdf"):
    raise HTTPException(status_code=400, detail="Only PDF files are supported.")
```

---

### Bug 10 — Bloated and Conflicting `requirements.txt`

**Original:** 40+ packages with hard-pinned versions causing dependency conflicts (e.g., `pydantic==1.10.13` conflicting with CrewAI's need for Pydantic v2).

**Fix:** Reduced to ~15 essential packages with flexible version constraints, letting pip resolve transitive dependencies cleanly.

---

## Bonus Features Added

### ✅ Queue Worker Model — Celery + Redis

Concurrent request handling was added using **Celery** as the task queue and **Redis** as the broker/backend.

**How it works:**
1. `POST /analyze` no longer blocks — it enqueues the job and immediately returns a `task_id`.
2. The Celery worker picks up the job and runs the full 4-agent CrewAI pipeline asynchronously.
3. `GET /status/{task_id}` lets callers poll for job completion and retrieve the result.

**New files:**
- `celery_app.py` — Celery instance connected to Redis
- `tasks.py` — Celery task definition wrapping `run_crew`
- `crew_runner.py` — Extracted Crew execution logic for clean separation

**Start the worker:**
```bash
celery -A celery_app worker --loglevel=info
```

---

### ✅ Database Integration — PostgreSQL + SQLAlchemy

Every analysis result is now persisted to a **PostgreSQL** database.

**Schema:**

`users` table:
- `id`, `email`, `name`, `created_at`

`analysis` table:
- `id`, `user_id`, `file_name`, `query`, `result` (full text), `pdf_path`, `created_at`

**New files:**
- `database.py` — SQLAlchemy engine and session factory
- `models.py` — ORM models for `User` and `Analysis`
- `create_tables.py` — Run once to initialize the schema

---

### ✅ PDF Report Output — ReportLab

After analysis completes, the result is automatically saved as a formatted PDF to the `output/` directory. The file path is returned in the API response and stored in the database.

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
  │    Output: Risk levels (Low/Medium/High)          │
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

## Setup & Installation

### Prerequisites

- Python 3.10+
- Redis (running locally on port 6379)
- PostgreSQL (running locally)
- A Gemini API key (or substitute another LLM)

### 1. Clone / Extract the Project

```bash
cd financial-document-analyzer-debug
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

## Usage Instructions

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
  "result": { ... }  // Only present when state == "SUCCESS"
}
```

---

## Project Structure

```
financial-document-analyzer-debug/
│
├── main.py              # FastAPI app, endpoints, PDF output
├── agents.py            # 4 CrewAI agents (professional, ethical)
├── task.py              # 4 CrewAI tasks (extraction, ratio, risk, advice)
├── tasks.py             # Celery task definition (async job)
├── crew_runner.py       # Isolated Crew execution logic
├── celery_app.py        # Celery + Redis configuration
├── tools.py             # BaseTool subclasses (PDF reader, ratio calculator)
├── database.py          # SQLAlchemy engine + session
├── models.py            # ORM models: User, Analysis
├── create_tables.py     # One-time DB schema initialization
├── requirements.txt     # Clean, minimal dependencies
├── .env                 # API keys (not committed)
├── .gitignore
├── data/                # Temporary storage for uploaded PDFs
└── output/              # Generated analysis PDF reports
```

---

## ⚠️ Disclaimer

All investment analysis produced by this system is **for educational purposes only**. It does not constitute personalized financial advice. Always consult a qualified financial professional before making investment decisions.
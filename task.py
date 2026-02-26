# task.py

from crewai import Task
from agents import (
    document_extractor,
    ratio_analyst,
    risk_assessor,
    investment_advisor
)
from tools import FinancialDocumentTool, FinancialComputationTool

# =========================================================
# Tools
# =========================================================

financial_doc_tool = FinancialDocumentTool()
financial_ratio_tool = FinancialComputationTool()

# =========================================================
# Task 1 — Validate + Extract (STRICT JSON)
# =========================================================

extraction_task = Task(
    description=(
        "Use the financial_document_reader tool to read the PDF at {file_path}. "
        "Determine if it is a legitimate financial document. "
        "Extract key financial metrics and RETURN ONLY STRICT VALID JSON.\n\n"
        "Required JSON format:\n"
        "{\n"
        '  "validation": "Yes or No",\n'
        '  "company_name": "string",\n'
        '  "revenue": number or null,\n'
        '  "net_income": number or null,\n'
        '  "operating_income": number or null,\n'
        '  "ebitda": number or null,\n'
        '  "cash": number or null,\n'
        '  "debt": number or null,\n'
        '  "capex": number or null\n'
        "}\n\n"
        "Do NOT include explanations or markdown."
    ),
    expected_output="Strictly valid JSON only.",
    agent=document_extractor,
    tools=[financial_doc_tool],
    async_execution=False
)

# =========================================================
# Task 2 — Ratio Analysis (TOOL-BASED)
# =========================================================

analysis_task = Task(
    description=(
        "Take the JSON output from the previous task. "
        "Pass it directly into the financial_ratio_calculator tool. "
        "Then interpret the computed ratios clearly.\n\n"
        "Do NOT recompute manually. Use the tool."
    ),
    expected_output=(
        "Provide:\n"
        "- Net Margin (%)\n"
        "- Operating Margin (%)\n"
        "- EBITDA Margin (%)\n"
        "- Debt to Revenue Ratio\n"
        "- Cash to Debt Ratio\n"
        "- Overall Financial Health Score (1-10 with justification)"
    ),
    agent=ratio_analyst,
    tools=[financial_ratio_tool],
    async_execution=False
)

# =========================================================
# Task 3 — Risk Assessment
# =========================================================

risk_task = Task(
    description=(
        "Using the extracted JSON data and computed financial ratios "
        "from previous tasks, evaluate financial and operational risks. "
        "Classify each as Low, Medium, or High with justification."
    ),
    expected_output=(
        "Provide:\n"
        "- Short-term Risk Level + Key Factors\n"
        "- Long-term Risk Level + Key Factors\n"
        "- Liquidity Risk\n"
        "- Profitability Risk\n"
        "- Overall Risk Rating (Low / Medium / High)"
    ),
    agent=risk_assessor,
    async_execution=False
)

# =========================================================
# Task 4 — Investment Recommendation
# =========================================================

recommendation_task = Task(
    description=(
        "Using extraction data, financial ratios, and risk assessment "
        "from previous tasks, generate a structured investment outlook "
        "for the identified company. Use the real company name from JSON. "
        "Do NOT invent companies. Do NOT give personalized advice."
    ),
    expected_output=(
        "Provide:\n"
        "- Executive Summary\n"
        "- Industry & Market Context\n"
        "- Bull Case\n"
        "- Bear Case\n"
        "- Neutral Outlook\n"
        "- Suitable Investor Profile\n"
        "- Disclaimer: For educational purposes only"
    ),
    agent=investment_advisor,
    async_execution=False
)


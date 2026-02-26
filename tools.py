# tools.py

import os
import json
from dotenv import load_dotenv
from crewai.tools import BaseTool
from langchain_community.document_loaders import PyPDFLoader

load_dotenv()


# ==================================================
# Financial Document PDF Reader Tool
# ==================================================

class FinancialDocumentTool(BaseTool):
    name: str = "financial_document_reader"
    description: str = (
        "Reads and extracts full text from a financial PDF document. "
        "Input must be the file path string to the PDF."
    )

    def _run(self, path: str = "data/sample.pdf") -> str:
        if not os.path.exists(path):
            return f"Error: File not found at path '{path}'"
        try:
            loader = PyPDFLoader(path)
            documents = loader.load()
            full_report = ""
            for page in documents:
                content = page.page_content.replace("\n\n", "\n").strip()
                full_report += content + "\n"
            return full_report if full_report.strip() else "Warning: PDF was empty or unreadable."
        except Exception as e:
            return f"Error reading PDF: {str(e)}"


# ==================================================
# Financial Ratio Calculator Tool (FIXED)
# ==================================================

class FinancialComputationTool(BaseTool):
    name: str = "financial_ratio_calculator"
    description: str = (
        "Compute financial ratios from a JSON string with keys: "
        "revenue, net_income, operating_income, ebitda, cash, debt."
    )

    def _run(self, financial_data_json: str) -> str:
        try:
            data = (
                financial_data_json
                if isinstance(financial_data_json, dict)
                else json.loads(financial_data_json)
            )

            results = {}

            revenue = data.get("revenue")
            net_income = data.get("net_income")
            operating_income = data.get("operating_income")
            ebitda = data.get("ebitda")
            cash = data.get("cash")
            debt = data.get("debt")

            # ---- Profitability ----
            if revenue is not None and net_income is not None and revenue != 0:
                results["net_margin_percent"] = round((net_income / revenue) * 100, 2)

            if revenue is not None and operating_income is not None and revenue != 0:
                results["operating_margin_percent"] = round((operating_income / revenue) * 100, 2)

            if revenue is not None and ebitda is not None and revenue != 0:
                results["ebitda_margin_percent"] = round((ebitda / revenue) * 100, 2)

            # ---- Leverage ----
            if debt is not None and revenue is not None and revenue != 0:
                results["debt_to_revenue_ratio"] = round((debt / revenue), 2)

            if cash is not None and debt is not None and debt != 0:
                results["cash_to_debt_ratio"] = round((cash / debt), 2)

            return json.dumps(results)

        except Exception as e:
            return json.dumps({"error": str(e)})



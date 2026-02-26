from crewai import Crew, Process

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


def run_crew(query: str, file_path: str):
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
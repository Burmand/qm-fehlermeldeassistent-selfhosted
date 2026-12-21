# The REST API: explain defect codes, check and save defect reports
from typing import Annotated

import httpx
from fastapi import Depends, FastAPI, HTTPException, Query, status
from sqlalchemy import select, text
from sqlalchemy.orm import Session

import config
from database import get_session
from explain import explain
from models import Report
from rules import LINE_TEXT, station_id, station_on_line
from schemas import (
    ExplainRequest,
    ExplainResponse,
    ReportCheck,
    ReportCreate,
    ReportResponse,
)

app = FastAPI(title="QM-Fehlermeldeassistent")

# Tell FastAPI to provide a database session when an endpoint needs one
SessionDependency = Annotated[Session, Depends(get_session)]


# Check whether the API and the database are running
@app.get("/health")
def health(session: SessionDependency) -> dict[str, str]:
    session.execute(text("SELECT 1"))
    return {
        "status": "ok",
        "llm_provider": config.LLM_PROVIDER,
        "chat_model": config.chat_model_name(),
        "embed_model": config.EMBED_MODEL,
    }


# Explain a defect code from the catalogue
@app.post("/explain")
def explain_code(request: ExplainRequest, session: SessionDependency) -> ExplainResponse:
    try:
        return explain(request.question, session)
    except httpx.HTTPError as error:
        # Ollama is still loading, or the hosted model cannot be reached
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Das Sprachmodell ist gerade nicht erreichbar. Bitte versuch es gleich noch einmal.",
        ) from error


# Reject a station that does not belong to the line, with the same rule as in v1
def check_station(report: ReportCreate) -> None:
    if not station_on_line(report.line, report.station):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=(
                f"Station {report.station} gibt es auf Linie {report.line} nicht. "
                f"Gültig sind {LINE_TEXT[report.line]}."
            ),
        )


# Check a report and return a summary for the worker to confirm
@app.post("/reports/check")
def check_report(report: ReportCreate) -> ReportCheck:
    check_station(report)
    sid = station_id(report.line, report.station)
    return ReportCheck(
        station_id=sid,
        summary=(
            f"{report.defect_type} an Linie {report.line}, Station {report.station} ({sid}), "
            f"{report.quantity} Teile. {report.description}"
        ),
    )


# Save a confirmed report in PostgreSQL
@app.post("/reports", status_code=status.HTTP_201_CREATED)
def create_report(report: ReportCreate, session: SessionDependency) -> ReportResponse:
    # Check again, because the API can also be called without the check step
    check_station(report)

    saved = Report(**report.model_dump(), station_id=station_id(report.line, report.station))
    session.add(saved)
    session.commit()
    session.refresh(saved)
    return ReportResponse.model_validate(saved)


# List saved reports, newest first
@app.get("/reports")
def list_reports(
    session: SessionDependency, limit: Annotated[int, Query(ge=1, le=500)] = 50
) -> list[ReportResponse]:
    reports = session.scalars(select(Report).order_by(Report.created_at.desc()).limit(limit))
    return [ReportResponse.model_validate(report) for report in reports]

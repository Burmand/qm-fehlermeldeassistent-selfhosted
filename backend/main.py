# The REST API: explain defect codes, check and save defect reports, voice input
import time
import uuid
from typing import Annotated

import httpx
from fastapi import Depends, FastAPI, File, HTTPException, Query, Request, Response, UploadFile, status
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from sqlalchemy import select, text
from sqlalchemy.orm import Session

import config
import speech
from database import get_session
from explain import explain
from models import Report
from observability import (
    EXPLAIN,
    REPORTS_SAVED,
    REQUEST_SECONDS,
    REQUESTS,
    log_event,
    request_id,
    setup_logging,
)
from parse_report import parse_report
from rules import KNOWN_CODES, LINE_STATIONS, LINE_TEXT, station_id, station_on_line
from schemas import (
    ExplainRequest,
    ExplainResponse,
    PlantLine,
    PlantResponse,
    ReportCheck,
    ReportCreate,
    ReportDraft,
    ReportResponse,
    ReportText,
    Transcript,
)

# A recording from the page is a few seconds long, 10 MB is far more than enough
MAX_AUDIO_BYTES = 10 * 1024 * 1024

setup_logging()
app = FastAPI(title="QM-Fehlermeldeassistent")

# Health checks every few seconds would fill the log, so they are only counted in the metrics
QUIET_PATHS = ("/health", "/metrics")


# Every request gets an ID, one log line and its time in the metrics
@app.middleware("http")
async def log_requests(request: Request, call_next):
    # A proxy in front can pass its own ID, so the same request can be found in both logs
    request_id.set(request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12])
    start = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        log_event("request_failed", method=request.method, path=request.url.path, status=500)
        REQUESTS.labels(request.method, request.url.path, "500").inc()
        raise
    seconds = time.perf_counter() - start

    # The route ("/reports/check"), not the URL, so the number of metric series stays small
    route = request.scope.get("route")
    path = route.path if route else "unknown"
    REQUESTS.labels(request.method, path, str(response.status_code)).inc()
    REQUEST_SECONDS.labels(request.method, path).observe(seconds)
    if path not in QUIET_PATHS:
        log_event("request", method=request.method, path=path, status=response.status_code, seconds=round(seconds, 3))

    response.headers["X-Request-ID"] = request_id.get()
    return response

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
        "speech_model": config.SPEECH_MODEL,
    }


# Metrics for Prometheus
# Lines, stations and known codes, so the page can show them without its own copy of the rules
@app.get("/plant")
def plant() -> PlantResponse:
    lines = [PlantLine(line=line, stations=stations) for line, stations in LINE_STATIONS.items()]
    return PlantResponse(lines=lines, codes=list(KNOWN_CODES))


@app.get("/metrics", include_in_schema=False)
def metrics() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


# Explain a defect code from the catalogue
@app.post("/explain")
def explain_code(request: ExplainRequest, session: SessionDependency) -> ExplainResponse:
    try:
        result = explain(request.question, session)
    except httpx.HTTPError as error:
        # Ollama is still loading, or the hosted model cannot be reached
        EXPLAIN.labels("model_error").inc()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Das Sprachmodell ist gerade nicht erreichbar. Bitte versuch es gleich noch einmal.",
        ) from error

    # The question itself is not logged, only what happened to it
    EXPLAIN.labels(result.status).inc()
    log_event(
        "explain",
        status=result.status,
        code=result.code,
        hints=len(result.hints),
        top_similarity=result.sources[0].similarity if result.sources else None,
        model=result.model,
    )
    return result


# Turn a recording into text with the speech service
@app.post("/transcribe")
def transcribe(file: Annotated[UploadFile, File()]) -> Transcript:
    audio = file.file.read()
    if len(audio) > MAX_AUDIO_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE, detail="Die Aufnahme ist zu lang."
        )
    try:
        text = speech.transcribe(audio, file.filename or "aufnahme", file.content_type or "audio/webm")
    except httpx.HTTPStatusError as error:
        # The speech service answers 400 when the file is not audio
        if error.response.status_code == status.HTTP_400_BAD_REQUEST:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Die Aufnahme konnte nicht gelesen werden."
            ) from error
        raise speech_unavailable() from error
    except httpx.HTTPError as error:
        raise speech_unavailable() from error

    # Only sizes, never what was said
    log_event("transcribe", audio_bytes=len(audio), text_chars=len(text))
    return Transcript(text=text)


# Without the speech service everything else still works, only voice input is missing
def speech_unavailable() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Die Spracheingabe ist gerade nicht erreichbar. Bitte tipp den Text ein.",
    )


# Read line, station, defect type and number of parts from a spoken or typed report
@app.post("/reports/parse")
def parse_report_text(report_text: ReportText) -> ReportDraft:
    draft = parse_report(report_text.text)
    log_event("report_parsed", missing=draft.missing, hints=len(draft.hints))
    return draft


# Reject a station that does not belong to the line, with the same rule as in v1
def check_station(report: ReportCreate) -> None:
    if not station_on_line(report.line, report.station):
        log_event("station_rejected", line=report.line, station=report.station)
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
    parts = "1 Teil" if report.quantity == 1 else f"{report.quantity} Teile"
    return ReportCheck(
        station_id=station_id(report.line, report.station),
        summary=f"{report.defect_type} an Linie {report.line}, Station {report.station}, {parts}.",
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

    REPORTS_SAVED.labels(saved.defect_type).inc()
    log_event(
        "report_saved",
        report_id=str(saved.id),
        station_id=saved.station_id,
        defect_type=saved.defect_type,
        quantity=saved.quantity,
    )
    return ReportResponse.model_validate(saved)


# List saved reports, newest first
@app.get("/reports")
def list_reports(
    session: SessionDependency, limit: Annotated[int, Query(ge=1, le=500)] = 50
) -> list[ReportResponse]:
    reports = session.scalars(select(Report).order_by(Report.created_at.desc()).limit(limit))
    return [ReportResponse.model_validate(report) for report in reports]

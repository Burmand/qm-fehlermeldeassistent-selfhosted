# Tests for the JSON logs and the Prometheus metrics
import io
import json
import logging

import pytest
from fastapi.testclient import TestClient
from prometheus_client import REGISTRY

import main
from observability import JsonFormatter, logger, model_call

client = TestClient(main.app)


# Collect the log lines of one test as dicts
@pytest.fixture
def log_lines():
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)
    yield lambda: [json.loads(line) for line in stream.getvalue().splitlines()]
    logger.removeHandler(handler)


def metric(name: str, labels: dict[str, str]) -> float:
    return REGISTRY.get_sample_value(name, labels) or 0.0


def test_metrics_endpoint() -> None:
    client.get("/health")
    response = client.get("/metrics")

    assert response.status_code == 200
    assert "http_requests_total" in response.text
    assert "qm_model_duration_seconds" in response.text


# Every response has a request ID, and an ID from a proxy in front is kept
def test_request_id() -> None:
    assert len(client.get("/health").headers["X-Request-ID"]) == 12
    assert client.get("/health", headers={"X-Request-ID": "abc123"}).headers["X-Request-ID"] == "abc123"


# One JSON line per event, with the request ID, but never the words of the worker
def test_log_lines_without_free_text(log_lines) -> None:
    text = "Auf Linie 3 an Station 32 sind 2 Teile undicht."
    client.post("/reports/parse", json={"text": text}, headers={"X-Request-ID": "test-parse"})

    lines = log_lines()
    events = {line["event"]: line for line in lines}
    assert events["report_parsed"]["missing"] == []
    assert events["request"]["path"] == "/reports/parse"
    assert events["request"]["status"] == 200
    assert all(line["request_id"] == "test-parse" for line in lines)
    assert all(line["time"].endswith("Z") for line in lines)
    assert "undicht" not in json.dumps(lines, ensure_ascii=False)


# A station that is not on the line is logged and counted with its status code
def test_rejected_station(log_lines) -> None:
    labels = {"method": "POST", "path": "/reports/check", "status": "422"}
    before = metric("http_requests_total", labels)

    report = {"line": 3, "station": 5, "defect_type": "Kratzer", "quantity": 1, "description": "Kratzer oben"}
    client.post("/reports/check", json=report)

    assert metric("http_requests_total", labels) == before + 1
    rejected = [line for line in log_lines() if line["event"] == "station_rejected"]
    assert [(line["line"], line["station"]) for line in rejected] == [(3, 5)]


# A code that is not in the catalogue is counted, the model is not called
def test_explain_counter() -> None:
    before = metric("qm_explain_total", {"status": "unknown_code"})
    client.post("/explain", json={"question": "Was bedeutet U-303?"})
    assert metric("qm_explain_total", {"status": "unknown_code"}) == before + 1


# A failing model call is counted as an error and the error is passed on
def test_model_call_counts_errors() -> None:
    before = metric("qm_model_errors_total", {"kind": "test"})

    with pytest.raises(TimeoutError), model_call("test"):
        raise TimeoutError

    assert metric("qm_model_errors_total", {"kind": "test"}) == before + 1

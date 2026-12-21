# Logs and metrics.
# Logs: one JSON line per event on stdout, so `docker compose logs api` can be filtered with jq.
# Metrics: counters and timings in the Prometheus format on GET /metrics.
import json
import logging
import os
import sys
import time
from contextlib import contextmanager
from contextvars import ContextVar

from prometheus_client import Counter, Histogram

# The ID of the request that is being handled, added to every log line of that request
request_id: ContextVar[str] = ContextVar("request_id", default="")

# Model calls on a CPU take from under a second to several minutes
SECONDS_BUCKETS = (0.1, 0.5, 1, 2, 5, 10, 20, 30, 60, 120, 300)

REQUESTS = Counter("http_requests_total", "HTTP requests", ["method", "path", "status"])
REQUEST_SECONDS = Histogram(
    "http_request_duration_seconds", "Time to answer a request", ["method", "path"], buckets=SECONDS_BUCKETS
)
EXPLAIN = Counter("qm_explain_total", "Code questions by result", ["status"])
MODEL_SECONDS = Histogram(
    "qm_model_duration_seconds", "Time of a model call (chat, embed, speech)", ["kind"], buckets=SECONDS_BUCKETS
)
MODEL_ERRORS = Counter("qm_model_errors_total", "Failed model calls", ["kind"])
REPORTS_SAVED = Counter("qm_reports_saved_total", "Saved defect reports", ["defect_type"])


class JsonFormatter(logging.Formatter):
    # Always UTC, marked with Z, so the logs of a server and a laptop can be compared
    converter = time.gmtime

    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "time": self.formatTime(record, "%Y-%m-%dT%H:%M:%SZ"),
            "level": record.levelname,
            "event": record.getMessage(),
        }
        if request_id.get():
            entry["request_id"] = request_id.get()
        entry.update(getattr(record, "fields", {}))
        if record.exc_info:
            entry["error"] = self.formatException(record.exc_info)
        return json.dumps(entry, ensure_ascii=False)


logger = logging.getLogger("qm")


def setup_logging() -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    logger.handlers = [handler]
    logger.setLevel(os.environ.get("LOG_LEVEL", "INFO"))
    logger.propagate = False


# Log one event with its fields. Free text of the workers is never passed in here, only numbers and codes.
def log_event(event: str, level: int = logging.INFO, **fields) -> None:
    logger.log(level, event, extra={"fields": fields})


# Time a model call and count it as an error if it fails
@contextmanager
def model_call(kind: str):
    start = time.perf_counter()
    try:
        yield
    except Exception as error:
        MODEL_ERRORS.labels(kind).inc()
        log_event("model_error", logging.WARNING, kind=kind, error=type(error).__name__)
        raise
    MODEL_SECONDS.labels(kind).observe(time.perf_counter() - start)

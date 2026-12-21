# Tests for voice input: the speech service is replaced by a fake, the parse rules run for real
import httpx
import pytest
from fastapi.testclient import TestClient

import main
import speech

client = TestClient(main.app)

WAV = ("aufnahme.wav", b"RIFF....WAVE", "audio/wav")


def test_transcribe_returns_the_text(monkeypatch: pytest.MonkeyPatch) -> None:
    received = {}

    def fake_transcribe(audio: bytes, filename: str, content_type: str) -> str:
        received.update(audio=audio, filename=filename, content_type=content_type)
        return "Auf Linie 3 an Station 32 sind 2 Teile undicht."

    monkeypatch.setattr(speech, "transcribe", fake_transcribe)

    response = client.post("/transcribe", files={"file": WAV})

    assert response.status_code == 200
    assert response.json() == {"text": "Auf Linie 3 an Station 32 sind 2 Teile undicht."}
    assert received == {"audio": b"RIFF....WAVE", "filename": "aufnahme.wav", "content_type": "audio/wav"}


# Speech service down: 503, and the page tells the worker to type instead
def test_speech_service_unreachable(monkeypatch: pytest.MonkeyPatch) -> None:
    def broken(audio: bytes, filename: str, content_type: str) -> str:
        raise httpx.ConnectError("connection refused")

    monkeypatch.setattr(speech, "transcribe", broken)

    response = client.post("/transcribe", files={"file": WAV})

    assert response.status_code == 503
    assert "Bitte tipp den Text ein" in response.json()["detail"]


# The speech service could not read the file: 400, not 503
def test_recording_that_is_not_audio(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(audio: bytes, filename: str, content_type: str) -> str:
        request = httpx.Request("POST", "http://speech/v1/audio/transcriptions")
        raise httpx.HTTPStatusError("bad", request=request, response=httpx.Response(400, request=request))

    monkeypatch.setattr(speech, "transcribe", refuse)

    response = client.post("/transcribe", files={"file": WAV})

    assert response.status_code == 400
    assert response.json()["detail"] == "Die Aufnahme konnte nicht gelesen werden."


def test_too_long_recording(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(speech, "transcribe", lambda *args: pytest.fail("must not be called"))
    too_large = b"0" * (main.MAX_AUDIO_BYTES + 1)

    response = client.post("/transcribe", files={"file": ("a.webm", too_large, "audio/webm")})

    assert response.status_code == 413


# The example sentence of v1 fills every field
def test_parse_full_report() -> None:
    text = "Auf Linie 3 an Station 32 sind 2 Teile undicht."

    response = client.post("/reports/parse", json={"text": text})

    assert response.json() == {
        "line": 3,
        "station": 32,
        "defect_type": "Undichtigkeit",
        "quantity": 2,
        "description": text,
        "missing": [],
        "hints": [],
    }


# Without a line, the line follows from the station
def test_parse_line_from_station() -> None:
    response = client.post("/reports/parse", json={"text": "Kratzer an Station 5, zwei Teile"})

    draft = response.json()
    assert (draft["line"], draft["station"], draft["quantity"]) == (0, 5, 2)
    assert draft["missing"] == []


# Missing fields are listed, so the page can ask for them
def test_parse_lists_missing_fields() -> None:
    response = client.post("/reports/parse", json={"text": "Die Teile sind undicht"})

    assert response.json()["missing"] == ["line", "station", "quantity"]


def test_parse_unknown_line() -> None:
    response = client.post("/reports/parse", json={"text": "Linie 5, Kratzer, 3 Teile"})

    draft = response.json()
    assert draft["line"] is None
    assert draft["hints"] == ["Linie 5 kenne ich nicht. Im Werk gibt es die Linien 0, 1, 2 und 3."]


# A station that does not exist is kept, so the check step can reject it with the v1 message
def test_parse_keeps_wrong_station_for_the_check() -> None:
    response = client.post("/reports/parse", json={"text": "Linie 3, Station 42, 2 Teile undicht"})

    draft = response.json()
    assert (draft["line"], draft["station"]) == (3, 42)
    assert client.post("/reports/check", json={**draft, "defect_type": "Undichtigkeit"}).status_code == 422

# Tests for the speech service with a fake model, so no Whisper download is needed
import io
import wave
from collections.abc import Iterator
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from faster_whisper import decode_audio

import app as speech_app


class FakeModel:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    def transcribe(self, audio, language=None, initial_prompt=None, vad_filter=False):
        self.calls.append({"language": language, "prompt": initial_prompt, "vad": vad_filter})
        if audio.read(4) != b"RIFF":
            raise ValueError("not audio")
        segments = [SimpleNamespace(text=" Auf Linie 3 an Station 32"), SimpleNamespace(text=" sind 2 Teile undicht. ")]
        return iter(segments), SimpleNamespace(language="de", duration=3.456)


@pytest.fixture
def fake_model(monkeypatch: pytest.MonkeyPatch) -> FakeModel:
    model = FakeModel()
    monkeypatch.setattr(speech_app, "load_model", lambda: model)
    return model


@pytest.fixture
def client(fake_model: FakeModel) -> Iterator[TestClient]:
    # "with" runs the start of the app, which loads the (fake) model
    with TestClient(speech_app.app) as test_client:
        yield test_client


def test_health(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_segments_are_joined_into_one_text(client: TestClient, fake_model: FakeModel) -> None:
    response = client.post(
        "/v1/audio/transcriptions",
        files={"file": ("aufnahme.wav", b"RIFF....WAVE", "audio/wav")},
        data={"model": "whisper-1", "language": "de", "prompt": "Linie, Station"},
    )

    assert response.status_code == 200
    assert response.json()["text"] == "Auf Linie 3 an Station 32 sind 2 Teile undicht."
    assert response.json()["language"] == "de"
    assert fake_model.calls == [{"language": "de", "prompt": "Linie, Station", "vad": True}]


def test_language_is_optional(client: TestClient, fake_model: FakeModel) -> None:
    client.post("/v1/audio/transcriptions", files={"file": ("a.wav", b"RIFF....", "audio/wav")})

    assert fake_model.calls[0]["language"] is None


def test_empty_file_is_refused(client: TestClient) -> None:
    response = client.post("/v1/audio/transcriptions", files={"file": ("a.wav", b"", "audio/wav")})

    assert response.status_code == 400


def test_file_that_is_not_audio(client: TestClient) -> None:
    response = client.post("/v1/audio/transcriptions", files={"file": ("a.txt", b"hello", "text/plain")})

    assert response.status_code == 400
    assert response.json()["detail"] == "The file could not be read as audio."


def test_too_large_file_is_refused(client: TestClient) -> None:
    too_large = b"RIFF" + b"0" * speech_app.MAX_AUDIO_BYTES

    response = client.post("/v1/audio/transcriptions", files={"file": ("a.wav", too_large, "audio/wav")})

    assert response.status_code == 413


# The real audio decoding of faster-whisper (PyAV), without a model. Catches version conflicts.
def test_real_decoding_of_a_wav_file() -> None:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(16000)
        wav.writeframes(b"\x00\x00" * 16000)
    buffer.seek(0)

    audio = decode_audio(buffer, sampling_rate=16000)

    assert len(audio) == 16000

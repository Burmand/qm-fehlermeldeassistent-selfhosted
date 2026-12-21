# Speech to text with Whisper on the CPU.
# The endpoint has the same form as the OpenAI audio API, so the backend can also use a hosted Whisper.
import os
import time
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, File, Form, HTTPException, UploadFile, status
from faster_whisper import WhisperModel

# "small" is the smallest Whisper model that understands German well enough
WHISPER_MODEL = os.environ.get("WHISPER_MODEL", "small")
# int8 makes the model about four times smaller in memory, with almost the same accuracy
WHISPER_COMPUTE_TYPE = os.environ.get("WHISPER_COMPUTE_TYPE", "int8")
# The models are downloaded once into this folder (a Docker volume)
MODEL_DIR = os.environ.get("MODEL_DIR", "/models")
# Recordings from the page are short. Longer files are refused.
MAX_AUDIO_BYTES = 10 * 1024 * 1024

model = None


# Load the model once at start. Tests replace this function with a fake model.
def load_model():
    return WhisperModel(WHISPER_MODEL, device="cpu", compute_type=WHISPER_COMPUTE_TYPE, download_root=MODEL_DIR)


@asynccontextmanager
async def lifespan(app: FastAPI):
    global model
    model = load_model()
    yield


app = FastAPI(title="Speech to text", lifespan=lifespan)


# The service only answers after the model is loaded, so this also tells that it is ready
@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "model": WHISPER_MODEL}


# Turn a recording into text. Fields as in the OpenAI API: file, model, language, prompt.
@app.post("/v1/audio/transcriptions")
def transcribe(
    file: Annotated[UploadFile, File()],
    model_name: Annotated[str | None, Form(alias="model")] = None,
    language: Annotated[str | None, Form()] = None,
    prompt: Annotated[str | None, Form()] = None,
) -> dict:
    # model_name is accepted so OpenAI clients work, but this service always uses WHISPER_MODEL
    audio = file.file.read()
    if not audio:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="The file is empty.")
    if len(audio) > MAX_AUDIO_BYTES:
        raise HTTPException(status_code=status.HTTP_413_CONTENT_TOO_LARGE, detail="The file is too large.")

    start = time.perf_counter()
    file.file.seek(0)
    try:
        # vad_filter cuts silence, prompt gives Whisper the words of the domain (Linie, Station, codes)
        segments, info = model.transcribe(
            file.file, language=language or None, initial_prompt=prompt or None, vad_filter=True
        )
        text = " ".join(segment.text.strip() for segment in segments).strip()
    except Exception as error:
        # PyAV raises its own errors for files that are not audio
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="The file could not be read as audio."
        ) from error

    return {
        "text": text,
        "language": info.language,
        "duration": round(info.duration, 2),
        "seconds": round(time.perf_counter() - start, 2),
    }

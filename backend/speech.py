# Send a recording to the speech service and get the text back
import httpx

import config
from observability import model_call

# Words from the plant. Whisper uses them as context, so it writes "Station 32" and "M-204"
# instead of guessing the spelling.
VOCABULARY = (
    "Fehlermeldung an Linie 3, Station 32, 2 Teile. Kratzer, Maßabweichung, Undichtigkeit. "
    "Fehlercode K-101, M-204, U-301."
)


# Turn audio into text, always in German
def transcribe(audio: bytes, filename: str, content_type: str) -> str:
    headers = {"Authorization": f"Bearer {config.SPEECH_API_KEY}"} if config.SPEECH_API_KEY else {}
    with model_call("speech"):
        response = httpx.post(
            f"{config.SPEECH_BASE_URL}/audio/transcriptions",
            headers=headers,
            files={"file": (filename, audio, content_type)},
            data={"model": config.SPEECH_MODEL, "language": "de", "prompt": VOCABULARY},
            timeout=config.SPEECH_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
    return response.json()["text"].strip()

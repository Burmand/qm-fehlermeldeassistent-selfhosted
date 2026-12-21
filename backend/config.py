# Read the settings from environment variables (see .env.example)
import os

from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.environ["DATABASE_URL"]

# "ollama" runs everything on this machine, "openrouter" sends the chat part to a hosted model
LLM_PROVIDER = os.environ.get("LLM_PROVIDER", "ollama")

OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:3b")

# The embedding model always runs in Ollama, also when the chat model is hosted
EMBED_MODEL = os.environ.get("EMBED_MODEL", "embeddinggemma")

OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "")
OPENROUTER_MODEL = os.environ.get("OPENROUTER_MODEL", "openai/gpt-4o-mini")
OPENROUTER_BASE_URL = os.environ.get("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")

# Speech to text. By default the local Whisper service in compose.yaml. Any service with the
# OpenAI audio API works too, for example SPEECH_BASE_URL=https://api.openai.com/v1 with SPEECH_MODEL=whisper-1.
SPEECH_BASE_URL = os.environ.get("SPEECH_BASE_URL", "http://localhost:8001/v1")
SPEECH_MODEL = os.environ.get("SPEECH_MODEL", "small")
SPEECH_API_KEY = os.environ.get("SPEECH_API_KEY", "")
SPEECH_TIMEOUT_SECONDS = float(os.environ.get("SPEECH_TIMEOUT_SECONDS", "120"))

# Catalogue chunks below this cosine similarity count as "nothing relevant found"
MIN_SIMILARITY = float(os.environ.get("MIN_SIMILARITY", "0.3"))

# Small models on a CPU are slow, so allow a long wait and keep answers short
LLM_TIMEOUT_SECONDS = float(os.environ.get("LLM_TIMEOUT_SECONDS", "300"))
MAX_ANSWER_TOKENS = int(os.environ.get("MAX_ANSWER_TOKENS", "350"))


# Name of the model that writes the answers, shown in the API response
def chat_model_name() -> str:
    if LLM_PROVIDER == "openrouter":
        return OPENROUTER_MODEL
    return OLLAMA_MODEL

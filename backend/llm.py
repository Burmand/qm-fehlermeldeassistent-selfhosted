# Talk to the models: embeddings from Ollama, answers from Ollama or OpenRouter
import httpx

import config
from observability import model_call


# Turn texts into vectors with the local embedding model
def embed(texts: list[str]) -> list[list[float]]:
    with model_call("embed"):
        response = httpx.post(
            f"{config.OLLAMA_BASE_URL}/api/embed",
            json={"model": config.EMBED_MODEL, "input": texts},
            timeout=config.LLM_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
    return response.json()["embeddings"]


# Ask the chat model. Ollama and OpenRouter both understand the OpenAI chat format.
def chat(system_prompt: str, user_prompt: str) -> str:
    if config.LLM_PROVIDER == "openrouter":
        base_url = config.OPENROUTER_BASE_URL
        headers = {"Authorization": f"Bearer {config.OPENROUTER_API_KEY}"}
    else:
        base_url = f"{config.OLLAMA_BASE_URL}/v1"
        headers = {}

    with model_call("chat"):
        response = httpx.post(
            f"{base_url}/chat/completions",
            headers=headers,
            json={
                "model": config.chat_model_name(),
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                # Same question, same answer: no creativity wanted here
                "temperature": 0,
                "max_tokens": config.MAX_ANSWER_TOKENS,
            },
            timeout=config.LLM_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"].strip()

# Tests for "Fehlercode erklären" with fake models, so Ollama is not needed (needs the database)
from collections.abc import Iterator

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete
from sqlalchemy.orm import Session

import config
import llm
from catalogue import read_chunks
from database import engine
from main import app
from models import CatalogueChunk

client = TestClient(app)

TEST_EMBED_MODEL = "test-embedding"


# Replace both models with fakes that count their calls
@pytest.fixture
def fake_models(monkeypatch: pytest.MonkeyPatch) -> dict:
    calls = {"embed": 0, "chat": 0, "prompt": ""}

    def fake_embed(texts: list[str]) -> list[list[float]]:
        calls["embed"] += 1
        return [[1.0, 0.0, 0.0] for _ in texts]

    def fake_chat(system_prompt: str, user_prompt: str) -> str:
        calls["chat"] += 1
        calls["prompt"] = user_prompt
        return "Antwort aus dem Katalog"

    monkeypatch.setattr(llm, "embed", fake_embed)
    monkeypatch.setattr(llm, "chat", fake_chat)
    monkeypatch.setattr(config, "EMBED_MODEL", TEST_EMBED_MODEL)
    return calls


# A small catalogue in the database: two real entries close to the question, one general chunk far away
@pytest.fixture
def test_chunks(fake_models: dict) -> Iterator[None]:
    chunks = {chunk.code or chunk.title: chunk for chunk in read_chunks()}
    vectors = {"K-101": [1.0, 0.0, 0.0], "M-204": [0.9, 0.1, 0.0], "Allgemeine Regel": [0.0, 1.0, 0.0]}

    with Session(engine) as session:
        for key, vector in vectors.items():
            chunk = chunks[key]
            session.add(
                CatalogueChunk(
                    code=chunk.code,
                    title=chunk.title,
                    text=chunk.text,
                    page=chunk.page,
                    embed_model=TEST_EMBED_MODEL,
                    embedding=vector,
                )
            )
        session.commit()

        yield

        session.execute(delete(CatalogueChunk).where(CatalogueChunk.embed_model == TEST_EMBED_MODEL))
        session.commit()


def ask(question: str) -> dict:
    response = client.post("/explain", json={"question": question})
    assert response.status_code == 200
    return response.json()


# Test 3b of the v1 protocol: an unknown code is rejected before any search or model call
def test_unknown_code_is_rejected_before_any_model_call(fake_models: dict) -> None:
    result = ask("Was bedeutet Fehlercode U-303?")

    assert result["status"] == "unknown_code"
    assert result["answer"].startswith("Den Code U-303 gibt es im Fehlerkatalog nicht.")
    assert fake_models["embed"] == 0
    assert fake_models["chat"] == 0


def test_question_without_code(fake_models: dict) -> None:
    result = ask("Was bedeutet der Code auf dem Prüfprotokoll?")

    assert result["status"] == "no_code"
    assert fake_models["embed"] == 0
    assert fake_models["chat"] == 0


# Test 1: a known code is answered from the found passages, and the passages are returned as sources
def test_known_code_is_answered_from_catalogue(test_chunks: None, fake_models: dict) -> None:
    result = ask("Was bedeutet Fehlercode M-204?")

    assert result["status"] == "answered"
    assert result["code"] == "M-204"
    assert result["answer"] == "Antwort aus dem Katalog"
    # Only the M-204 entry. K-101 belongs to another code, the general chunk is too far away.
    assert [source["title"] for source in result["sources"]] == ["M-204 Durchmesser außerhalb der Toleranz"]
    assert "Messmittel mit Einstellmeister prüfen" in fake_models["prompt"]
    assert "K-101" not in fake_models["prompt"]
    assert fake_models["chat"] == 1


# A known code without an entry in the database: say so instead of asking the model
def test_nothing_found_means_no_model_call(test_chunks: None, fake_models: dict) -> None:
    result = ask("Was muss ich bei k102 tun?")

    assert result["status"] == "not_found"
    assert result["code"] == "K-102"
    assert fake_models["chat"] == 0


# Test 4: a station that does not exist gets a hint, the code is still explained
def test_station_that_does_not_exist(test_chunks: None, fake_models: dict) -> None:
    result = ask("Was bedeutet Fehlercode M-204 an Station 42 und was ist zu tun?")

    assert result["status"] == "answered"
    assert result["hints"][0].startswith("Kurzer Hinweis, Station 42 gibt es im Werk nicht.")
    # The model only gets the code, so it cannot repeat the wrong station
    assert "42" not in fake_models["prompt"]


# Test 5: a real station that is not listed for the code gets a hint, the model only explains the code
def test_station_not_listed_for_code(test_chunks: None, fake_models: dict) -> None:
    result = ask("Was muss ich bei K-101 an Station 30 tun?")

    hint = "K-101 steht im Katalog nur für S0, S1, nicht für Station S30. Bitte prüf den Code."
    assert result["hints"] == [hint]
    assert "Station 30" not in fake_models["prompt"]
    assert "Frage: Was bedeutet Fehlercode K-101 und was ist zu tun?" in fake_models["prompt"]


# When the model server is down, the API answers 503 instead of crashing
def test_model_unreachable(test_chunks: None, fake_models: dict, monkeypatch: pytest.MonkeyPatch) -> None:
    def broken_chat(system_prompt: str, user_prompt: str) -> str:
        raise httpx.ConnectError("Ollama is not running")

    monkeypatch.setattr(llm, "chat", broken_chat)
    response = client.post("/explain", json={"question": "Was bedeutet Fehlercode M-204?"})

    assert response.status_code == 503

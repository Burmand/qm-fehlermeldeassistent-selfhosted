# QM-Fehlermeldeassistent (self-hosted)

A self-hosted version of my [QM-Fehlermeldeassistent](https://github.com/Burmand/qm-fehlermeldeassistent). Workers on the shop floor report defects and ask what a defect code means, in German. The first version was built with Copilot Studio, Power Automate and an Excel table on OneDrive. This one runs completely on one machine with Docker Compose. It has a FastAPI backend, PostgreSQL with pgvector, a local language model in Ollama and a small TypeScript web page.

**Status: MVP, 12/2026.** It runs on a laptop without a GPU. The roadmap below lists what is still missing.

## Run it

You need Docker with Compose and about 13 GB of free disk space for the images and the models.

```
cp .env.example .env
docker compose up --build
```

Set your own `POSTGRES_PASSWORD` in `.env` before the first start. The first start downloads the two models (about 2.5 GB) and embeds the defect catalogue. After that, open

- http://localhost:8080 for the web page
- http://localhost:8000/docs for the API

## Architecture

```mermaid
flowchart LR
    browser[Browser] --> web["web<br/>nginx with the Vite build"]
    web -- /api --> api["api<br/>FastAPI"]
    api --> db[("db<br/>PostgreSQL + pgvector")]
    api -- embeddings and chat --> ollama["ollama<br/>local models on the CPU"]
    api -. optional chat .-> openrouter[OpenRouter]
    models["models<br/>one-off download"] --> ollama
```

| Service | What it does |
|---|---|
| db | PostgreSQL with pgvector. Stores the reports and the catalogue passages with their embeddings. |
| ollama | Runs the chat model and the embedding model on the CPU. |
| models | Starts once, downloads the models that are missing and exits. Later starts work offline. |
| api | FastAPI backend. On start it runs the database migrations and embeds the catalogue if needed. |
| web | The TypeScript page, built with Vite and served by nginx. nginx forwards `/api` to the backend. |

## How it works

### Explaining a defect code

1. A regular expression finds a code like `M-204`, `m204` or `k 102` in the question.
2. The code is checked against the closed list of the 11 codes in the catalogue. An unknown code is rejected with a fixed message before any model is called, so the model cannot invent an entry.
3. If the question names a station, the station is checked against the stations of the plant.
4. The question is embedded and pgvector returns the three closest passages of the catalogue, only from this code's entry and the general part, and only if they are similar enough.
5. If the code's own entry is not among them, the answer says that nothing was found instead of guessing.
6. If the question names a station the code is not listed for, a fixed hint is added. This is a rule in the code, not something the model has to notice.
7. The model writes the answer only from these passages. The page shows the passages with page number and similarity next to the answer.

### Reporting a defect

1. Line, station, type of defect, number of parts and a short description are entered in a form.
2. The backend checks that the station belongs to the line, with the same rules as the first version. Station 42 on line 3 is rejected with the list of valid stations.
3. The page shows a summary and asks "Passt das so?". The report is saved in PostgreSQL only after "Ja, speichern". The worker gets the first 8 characters of the ID as a reference number.

## API

| Method | Path | What it does |
|---|---|---|
| GET | /health | checks the database and shows which models are set |
| POST | /explain | explains a defect code from the catalogue |
| POST | /reports/check | checks a report and returns the summary, saves nothing |
| POST | /reports | checks and saves a report |
| GET | /reports | lists saved reports, newest first (`limit`, default 50) |

## Models

By default both models run locally in the Ollama container.

- chat model: `qwen2.5:3b`
- embedding model: `embeddinggemma`

Both are settings in `.env`, so another model only needs a different name there. Every catalogue passage stores which model embedded it, so after changing `EMBED_MODEL` the catalogue is embedded again on the next start.

I started with `qwen2.5:1.5b`. It found the right passages but added things that are not in the catalogue, so I switched to `qwen2.5:3b`, which sticks to the text. On a laptop CPU an answer takes about 20 to 40 seconds, the first one after a start about 2 minutes while the model loads. Note that `qwen2.5:3b` is under the Qwen Research License, which does not allow commercial use. `qwen2.5:1.5b` is under Apache 2.0.

A hosted chat model can be used instead of the local one by setting `LLM_PROVIDER=openrouter` and `OPENROUTER_API_KEY`. The embeddings stay local. Note that the catalogue passages and the question are then sent to OpenRouter.

## Tests

The backend has 50 pytest tests for the code check, the station rules, the PDF passages, the report API and the explain API. The explain tests replace the models with fakes, so no model is needed, but they do need the database.

```
docker compose up -d db
python -m venv .venv
.venv\Scripts\activate
pip install -r backend/requirements-dev.txt
cd backend
alembic upgrade head
pytest
ruff check .
```

On Linux or macOS activate the environment with `source .venv/bin/activate`.

GitHub Actions runs ruff, the migrations and the tests against a pgvector service, builds the frontend and builds the Docker images on every push.

The test cases of the first version were also sent to the running stack with the real models. The results and times are in [docs/test_protocol.md](docs/test_protocol.md).

## Differences from the first version

| | First version | This version |
|---|---|---|
| Interface | chat in Copilot Studio | web form and REST API |
| Storage | Excel table on OneDrive through Power Automate | PostgreSQL |
| Model | generative answers in Copilot Studio | local model in Ollama, optional OpenRouter |
| Knowledge source | PDF uploaded to Copilot Studio | PDF split into passages, embeddings in pgvector |
| Station hint for a code | written by the model | fixed rule, checked before the model |
| Runs on | Microsoft cloud | one machine with Docker |

The first version also has a Power BI report on the Bosch production data. It is not part of this repository.

## Roadmap

- Voice input with Whisper, so a worker can speak the report instead of typing it
- Monitoring and structured logs, for example response times, rejected codes and model errors
- A runbook for starting, updating and fixing the stack
- An evaluation set for the model answers, built from the test cases of the first version
- A guide for running it on a Linux server

## Data

The defect catalogue in `backend/knowledge` is an invented example. The lines and stations follow the Bosch Production Line Performance data on Kaggle, but no raw Kaggle data is in this repository.

## Repository

| Folder | Content |
|---|---|
| backend | FastAPI app, rules, catalogue reader, migrations and tests |
| backend/knowledge | example defect catalogue as PDF |
| frontend | TypeScript web page and the nginx config |
| docs | test protocol of the running stack |
| compose.yaml | all services |
| .github/workflows | CI |

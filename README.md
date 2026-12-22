# QM-Fehlermeldeassistent (self-hosted)

A self-hosted version of my [QM-Fehlermeldeassistent](https://github.com/Burmand/qm-fehlermeldeassistent). Workers on the shop floor report defects and ask what a defect code means, in German. The first version was built with Copilot Studio, Power Automate and an Excel table on OneDrive. This one runs completely on one machine with Docker Compose. It has a FastAPI backend, PostgreSQL with pgvector, a local language model in Ollama, a Whisper speech service for voice input and a small TypeScript web page.

**Status 12/2026:** runs on a laptop without a GPU, with an evaluation of the answers, logs and metrics. The guide for a Linux server is written but not yet tried on a real server. The roadmap below lists what is still missing.

## What it looks like

The report form shows the real stations of the plant, with gaps for S42 and S46, which do not exist. The letters K, M, U and S come from the defect catalogue and show what was last reported at a station. On the right a worker can look up a defect code. The answer there comes from the local model, the yellow hint about the station is a fixed rule.

<img src="docs/images/page.png" width="900" alt="The whole page with the station map, a spoken report before saving, the last reports and the answer about code M-204">

**A misheard report.** In this test Whisper heard "2 und 30" instead of "32". Station 2 is not on line 3, so no station is selected and the worker taps the right one. The cause was the sound processing of the browser, which is switched off now (see the [test protocol](docs/test_protocol.md)).

<img src="docs/images/misheard.png" width="700" alt="Form after a misheard station number, the station is marked as missing">

**Monitoring.** Four of the seven panels of the Grafana dashboard during an evaluation run.

<img src="docs/images/grafana.png" width="800" alt="Grafana dashboard with requests, response times, code questions and model times">

## Run it

You need Docker with Compose and about 15 GB of free disk space for the images and the models.

```
cp .env.example .env
docker compose up --build
```

Set your own passwords in `.env` before the first start. The first start downloads the language models (about 2.5 GB) and the Whisper model (about 500 MB) and embeds the defect catalogue. After that, open

- http://localhost:8080 for the web page
- http://localhost:8000/docs for the API

How to run it day to day, back it up and fix common problems is in the [runbook](docs/runbook.md). How to put it on a Linux server with HTTPS is in the [deployment guide](docs/deployment.md).

## Architecture

```mermaid
flowchart LR
    browser[Browser] --> web["web<br/>nginx with the Vite build"]
    web -- /api --> api["api<br/>FastAPI"]
    api --> db[("db<br/>PostgreSQL + pgvector")]
    api -- embeddings and chat --> ollama["ollama<br/>local models on the CPU"]
    api -- recordings --> speech["speech<br/>Whisper on the CPU"]
    api -. optional chat .-> openrouter[OpenRouter]
    models["models<br/>one-off download"] --> ollama
    prometheus["prometheus + grafana<br/>optional"] -. /metrics .-> api
```

| Service | What it does |
|---|---|
| db | PostgreSQL with pgvector. Stores the reports and the catalogue passages with their embeddings. |
| ollama | Runs the chat model and the embedding model on the CPU. |
| models | Starts once, downloads the models that are missing and exits. Later starts work offline. |
| speech | Turns recordings into text with Whisper (faster-whisper). Only voice input needs it, everything else works without it. |
| api | FastAPI backend. On start it runs the database migrations and embeds the catalogue if needed. |
| web | The TypeScript page, built with Vite and served by nginx. nginx forwards `/api` to the backend. |
| prometheus, grafana | Optional, only with `--profile monitoring`. Prometheus collects the metrics of the API, Grafana shows them on a dashboard. |

## How it works

### Explaining a defect code

1. A regular expression finds a code like `M-204`, `m204` or `k 102` in the question.
2. The code is checked against the closed list of the 11 codes in the catalogue. An unknown code is rejected with a fixed message before any model is called, so the model cannot invent an entry.
3. If the question names a station, the station is checked against the stations of the plant.
4. The question is embedded and pgvector returns the three closest passages of the catalogue, only from this code's entry and the general part, and only if they are similar enough.
5. If the code's own entry is not among them, the answer says that nothing was found instead of guessing.
6. If the question names a station the code is not listed for, a fixed hint is added. This is a rule in the code, not something the model has to notice.
7. The model writes the answer only from these passages. The page shows the passages and their page numbers below the answer.

### Reporting a defect

1. The worker taps the station on a map of the plant, which also sets the line, and enters the type of defect, the number of parts and a short description.
2. The backend checks that the station belongs to the line, with the same rules as the first version. Station 42 on line 3 is rejected with the list of valid stations.
3. The page shows a summary. The report is saved in PostgreSQL only after "Speichern". The worker gets the first 8 characters of the ID as a reference number.

### Voice input

1. The page records with the microphone of the browser and sends the recording to the backend, which passes it on to the speech service.
2. Whisper turns it into German text. The backend gives Whisper a few words of the plant as context, so it writes "Station 32" and "M-204" instead of guessing the spelling.
3. A spoken question goes into the question field. A spoken report is split into line, station, type of defect and number of parts with the same patterns and synonyms as the first version, for example "undicht" for Undichtigkeit and "zwei Teile" for 2. No model is needed for this step.
4. If only the station is said, the line follows from it, because every station belongs to exactly one line.
5. The fields are filled in and the page says what is still missing. Nothing is saved before the worker checks the fields and confirms the summary, as for a typed report.

Browsers only allow the microphone on https or on localhost.

## API

| Method | Path | What it does |
|---|---|---|
| GET | /health | checks the database and shows which models are set |
| GET | /plant | lines, stations and known codes for the web page |
| POST | /explain | explains a defect code from the catalogue |
| POST | /reports/check | checks a report and returns the summary, saves nothing |
| POST | /reports | checks and saves a report |
| GET | /reports | lists saved reports, newest first (`limit`, default 50) |
| POST | /transcribe | turns a recording into text with the speech service |
| POST | /reports/parse | reads line, station, type of defect and number of parts from a text |
| GET | /metrics | metrics in the Prometheus format |

## Models

By default both models run locally in the Ollama container.

- chat model: `qwen2.5:3b`
- embedding model: `embeddinggemma`

Both are settings in `.env`, so another model only needs a different name there. Every catalogue passage stores which model embedded it, so after changing `EMBED_MODEL` the catalogue is embedded again on the next start.

I started with `qwen2.5:1.5b`. It found the right passages but added things that are not in the catalogue, so I switched to `qwen2.5:3b`, which sticks to the text better (see the evaluation below). On a laptop CPU most answers take 20 to 40 seconds, the first one after a start 2 to 4 minutes while the model loads. Note that `qwen2.5:3b` is under the Qwen Research License, which does not allow commercial use. `qwen2.5:1.5b` is under Apache 2.0.

A hosted chat model can be used instead of the local one by setting `LLM_PROVIDER=openrouter` and `OPENROUTER_API_KEY`. The embeddings stay local. Note that the catalogue passages and the question are then sent to OpenRouter.

Speech to text uses the Whisper model `small` with int8 weights, which needs about 600 MB of memory. A recording of a few seconds takes about 4 to 11 seconds on the CPU. The model is set with `WHISPER_MODEL`. The speech service has the same endpoint as the OpenAI audio API, so a hosted Whisper can be used instead by setting `SPEECH_BASE_URL`, `SPEECH_MODEL` and `SPEECH_API_KEY`. The recordings are then sent to that service.

## Evaluation

`eval/` has 30 test cases, built from the test cases of the first version: two phrasings for each of the 11 codes, a code at a station it is not listed for, a station that does not exist, a code at its right station, three codes that are not in the catalogue and two questions without a code. `eval/run_eval.py` sends them to the running API and scores the answers with fixed rules, without a second model:

- right status and code, and the right station hint
- the entry of the asked code is the first passage found
- the facts of the entry are in the answer as whole words: name, stations, causes, first measure and escalation
- no code that was not asked, and no station that is not in the entry

```
python eval/run_eval.py --label my-change
```

writes a summary and a table per case to `eval/results/`. Results on the laptop CPU (4 cores for Docker, no GPU):

| Chat model | Passages | Facts in the answers | Answers with all facts | Answers with a station not in the entry | Median time |
|---|---|---|---|---|---|
| qwen2.5:1.5b | plain | 87 % | 8 of 25 | 2 of 25 | 37 s |
| qwen2.5:1.5b | with field names | 94 % | 18 of 25 | 1 of 25 | 28 s |
| qwen2.5:3b | plain | 89 % | 9 of 25 | 0 of 25 | 32 s |
| qwen2.5:3b | with field names | **99 %** | **24 of 25** | **0 of 25** | 34 s |

Status, code, station hints and the first passage were right in all 30 cases of every run, because rules decide them before the model is asked. No answer named a code that was not asked.

The first run showed that the missing facts were nearly always the name of the code. A passage started with "M-204 Durchmesser außerhalb der Toleranz", and the model did not take the words after the code as its name. Now every line of a passage has a field name ("Code: M-204", "Bezeichnung: Durchmesser außerhalb der Toleranz", "Stationen: ..."). With `qwen2.5:3b` the answers with all facts went from 9 to 24 of 25. `qwen2.5:1.5b` also got better, but still turned "L2 S26" into "L2 S26 und L2 S27" in one answer, so `qwen2.5:3b` stays the default. The times vary by a few seconds between runs on the same laptop, so the small differences there say little.

## Logs and metrics

The API writes one JSON line per event, for example a code question with its result, a rejected station or a failed model call. Each line has the ID of its request, and the response sends the same ID in the `X-Request-ID` header. The free text of the workers is never logged, only codes, numbers and status. `/metrics` counts requests, results of the code questions, model times and model errors for Prometheus.

```
docker compose --profile monitoring up -d
```

starts Prometheus and Grafana with a ready dashboard at http://localhost:3000. The [runbook](docs/runbook.md#logs) lists all events and metrics.

## Tests

The backend has 97 pytest tests for the code check, the station rules, the PDF passages, the report API, the explain API, voice input, the logs and the metrics. The explain and voice tests replace the models and the speech service with fakes, so no model is needed, but they do need the database. The speech service has 7 tests of its own with a fake model. One of them decodes a real WAV file, so a version conflict between faster-whisper and PyAV shows up in CI.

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

GitHub Actions runs ruff and the tests of the backend (against a pgvector service), of the speech service and of the evaluation scoring, builds the frontend, builds the Docker images and checks the Compose files for the server on every push.

The test cases of the first version were also sent to the running stack with the real models. The results and times are in [docs/test_protocol.md](docs/test_protocol.md).

## Differences from the first version

| | First version | This version |
|---|---|---|
| Interface | chat in Copilot Studio | web form and REST API |
| Storage | Excel table on OneDrive through Power Automate | PostgreSQL |
| Model | generative answers in Copilot Studio | local model in Ollama, optional OpenRouter |
| Knowledge source | PDF uploaded to Copilot Studio | PDF split into passages, embeddings in pgvector |
| Station hint for a code | written by the model | fixed rule, checked before the model |
| Checking the answers | test cases by hand | 30 test cases, scored by a script |
| Runs on | Microsoft cloud | one machine with Docker |

The first version also has a Power BI report on the Bosch production data. It is not part of this repository.

## Roadmap

- Voice input tested with real voices and the noise of a shop floor. So far only synthetic recordings were tested.
- A login with roles, so that only the quality team can read all reports
- The deployment guide tried on a real Linux server, and a GPU for faster answers
- Alerts in Grafana, for example when model errors go up

## Data

The defect catalogue in `backend/knowledge` is an invented example. The lines and stations follow the Bosch Production Line Performance data on Kaggle, but no raw Kaggle data is in this repository.

## Repository

| Folder | Content |
|---|---|
| backend | FastAPI app, rules, catalogue reader, migrations and tests |
| backend/knowledge | example defect catalogue as PDF |
| speech | speech service with faster-whisper and its tests |
| frontend | TypeScript web page and the nginx config |
| eval | evaluation cases, scoring, runner and the results per model |
| monitoring | Prometheus config and the Grafana dashboard |
| deploy | Caddy config and the backup script for a server |
| docs | test protocol, runbook, deployment guide and screenshots |
| compose.yaml | all services |
| compose.prod.yaml | changes for a server: HTTPS with Caddy, no open ports, restarts, log rotation |
| .github/workflows | CI |

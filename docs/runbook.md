# Runbook

How to run the assistant day to day and what to do when something fails. All commands run in the repository folder and work the same in cmd, PowerShell and bash. The names `qm_app` and `qm_assistant` are the defaults from `.env.example`. If you changed them in `.env`, use yours.

## Start and stop

```
docker compose up -d --wait
docker compose ps
```

`--wait` returns when all services are healthy. The first start downloads the models (about 3 GB: the chat model 1.9 GB, the embedding model 0.6 GB, Whisper 0.5 GB) and takes a while. After that a start takes about a minute.

- Page: http://localhost:8080
- API and its docs: http://localhost:8000/docs
- `curl http://localhost:8000/health` shows the chat, embedding and speech model in use

```
docker compose down
```

stops everything. The reports, the catalogue vectors and the downloaded models stay in the Docker volumes. `docker compose down -v` deletes the volumes as well, so only use it for a completely fresh start.

The first answer after a start is slow, because Ollama loads the chat model into memory first (2 to 4 minutes on a laptop CPU). After 30 minutes without questions the model is unloaded again (`OLLAMA_KEEP_ALIVE` in `compose.yaml`).

## Monitoring

```
docker compose --profile monitoring up -d
```

starts Prometheus and Grafana as well. They need about 400 MB of memory. The very first start of Grafana takes a few minutes, because it sets up its own database.

- Grafana: http://localhost:3000, user `admin`, password `GRAFANA_ADMIN_PASSWORD` from `.env`. The dashboard "QM-Fehlermeldeassistent" opens as the start page.
- Prometheus: http://localhost:9090

Both ports are only open on this machine. `docker compose stop prometheus grafana` stops only these two. `docker compose --profile monitoring down` stops the whole stack including them.

## Change the chat model

1. Set `OLLAMA_MODEL` in `.env`, for example `qwen2.5:7b`.
2. `docker compose up -d --wait`. The `models` service downloads the new model and the API restarts with it.
   The old model stays in memory for another 30 minutes (`OLLAMA_KEEP_ALIVE`), so both are loaded for a while. Unload it right away, for example `docker compose exec ollama ollama stop qwen2.5:3b`.
3. Run the evaluation and compare it with the results in `eval/results/`:

   ```
   python eval/run_eval.py --label new-model
   ```

4. Remove a model that is no longer used: `docker compose exec ollama ollama rm qwen2.5:1.5b`.

Check the licence of a new model before using it in a company. `qwen2.5:3b` has the Qwen Research License, which does not allow commercial use. `qwen2.5:1.5b` and `qwen2.5:7b` are Apache 2.0.

## Change the embedding model

Set `EMBED_MODEL` in `.env` and run `docker compose up -d --wait`. At the start the API sees that the stored vectors come from another model and embeds the catalogue again. The similarity scores differ from model to model, so run the evaluation afterwards and check `top_source_ok`. If the right passage is missing, `MIN_SIMILARITY` (default 0.3) may need a new value.

## Update the catalogue

1. Replace `backend/knowledge/Fehlerkatalog.pdf`.
2. New or removed codes also go into the closed list `KNOWN_CODES` in `backend/rules.py` and into `eval/cases.json`. A test fails if the PDF and the closed list do not match.
3. Rebuild the API:

   ```
   docker compose up -d --build --wait api
   ```

   At the start `ingest.py` compares the passages with the stored ones. If anything changed it loads the catalogue again, and the log says `Loaded 14 chunks with embeddinggemma`.

To load the catalogue again by hand: `docker compose exec api python ingest.py --force`.

## Backup and restore

The database holds the saved reports and the catalogue vectors. A backup:

```
mkdir backups
docker compose exec db pg_dump -U qm_app -Fc -f /tmp/backup.dump qm_assistant
docker compose cp db:/tmp/backup.dump backups/qm_backup.dump
```

The file is copied with `docker compose cp` and not written with `>`, because Windows PowerShell 5 changes binary output on the way. `backups/` is in `.gitignore`, because the reports must not end up in git.

A restore replaces the tables with the ones from the file. Stop the API first, so nobody saves a report in between:

```
docker compose stop api web
docker compose cp backups/qm_backup.dump db:/tmp/restore.dump
docker compose exec db pg_restore -U qm_app -d qm_assistant --clean --if-exists --no-owner /tmp/restore.dump
docker compose up -d --wait
```

Both were tested on 21.12.2026 with a separate database, the restore also a second time over existing data. On a server the backup runs every night, see [deployment.md](deployment.md).

## Logs

```
docker compose logs api --since 1h
```

The API writes one JSON line per event. The time is in UTC. These two lines are the first question after a start, so the answer took almost 4 minutes while Ollama loaded the model:

```json
{"time": "2026-12-21T20:53:47Z", "level": "INFO", "event": "explain", "request_id": "3c42015aa610", "status": "answered", "code": "M-205", "hints": 0, "top_similarity": 0.591, "model": "qwen2.5:3b"}
{"time": "2026-12-21T20:53:47Z", "level": "INFO", "event": "request", "request_id": "3c42015aa610", "method": "POST", "path": "/explain", "status": 200, "seconds": 226.137}
```

| Event | Written when |
|---|---|
| `request` | a request is answered (not for `/health` and `/metrics`) |
| `explain` | a code question is answered, with status, code, number of hints and similarity of the best passage |
| `transcribe` | a recording was turned into text, with its size in bytes and the length of the text |
| `report_parsed` | a spoken or typed report was read, with the fields still missing |
| `station_rejected` | a report had a station that is not on the line |
| `report_saved` | a report was saved, with its ID, station, defect type and number of parts |
| `model_error` | a call to the chat, embedding or speech model failed |

The question, the recording and the description of a report are never written to the log. They can contain names or other things that do not belong in a log file. The description is stored in the database only.

Every response has the header `X-Request-ID`, and all lines of one request have the same `request_id`. If a proxy in front sends its own `X-Request-ID`, the API keeps it, so a request can be found in both logs.

Filter the lines on a server with `jq`:

```
docker compose logs api --no-log-prefix | jq 'select(.event == "model_error")'
```

On Windows without `jq`: `docker compose logs api --no-log-prefix | findstr model_error`.

## Metrics

`http://localhost:8000/metrics` has the numbers in the Prometheus format:

| Metric | What it counts |
|---|---|
| `http_requests_total` | requests by method, route and status code |
| `http_request_duration_seconds` | time to answer, by route |
| `qm_explain_total` | code questions by result: `answered`, `unknown_code`, `no_code`, `not_found`, `model_error` |
| `qm_model_duration_seconds` | time of the model calls: `chat`, `embed`, `speech` |
| `qm_model_errors_total` | failed model calls |
| `qm_reports_saved_total` | saved reports by defect type, since the last start of the API |

Worth a look:

- Server errors (5xx) or `qm_model_errors_total` going up: see the problems below.
- The chat model p95 getting close to `LLM_TIMEOUT_SECONDS` (300 s): the questions will soon fail with 503. A smaller model, more CPU or a GPU helps.
- Many `not_found`: the catalogue is not loaded or `MIN_SIMILARITY` is too high.
- Many `unknown_code`: workers type codes wrong, or codes are in use that the catalogue does not have yet. Tell the quality team.

## Common problems

**The page says "Das Sprachmodell ist gerade nicht erreichbar" (503 on `/explain`).**
Ollama is still loading the model, or the answer took longer than 300 seconds. `docker compose exec ollama ollama ps` shows the loaded models, `docker compose logs ollama --since 10m` shows errors. If the container was restarted, see memory below.

**"Die Spracheingabe ist gerade nicht erreichbar" (503 on `/transcribe`).**
The speech service is not running, or it is still downloading the Whisper model at the first start (up to 5 minutes). Check `docker compose ps speech` and `docker compose logs speech`. Everything else keeps working, the workers can type instead.

**"Die Aufnahme konnte nicht gelesen werden" (400 on `/transcribe`).**
The file is not audio, or a new version of faster-whisper or PyAV does not fit the other one (see the [test protocol](test_protocol.md)). `docker compose logs speech` shows the error.

**The microphone button says "Spracheingabe geht nur über https oder auf localhost".**
Browsers only allow the microphone on HTTPS pages or on localhost. On a server the page needs HTTPS, see [deployment.md](deployment.md).

**"Zu M-204 finde ich im Fehlerkatalog gerade keine Angaben" for a code that is in the catalogue.**
The catalogue was not loaded or the passage scored below `MIN_SIMILARITY`. The start of `docker compose logs api` says how many chunks are loaded. Load it again with `docker compose exec api python ingest.py --force`.

**A container restarts, or `docker compose ps -a` shows exit code 137.**
It ran out of memory. `docker stats --no-stream` shows what each service uses. With both models loaded Ollama needs about 3 GB, Whisper about 600 MB, the rest together about 200 MB. On Windows the memory for Docker is set with `memory=` in `%UserProfile%\.wslconfig`. Otherwise use smaller models: `OLLAMA_MODEL=qwen2.5:1.5b`, `WHISPER_MODEL=base`.

**The API does not start and its log says "password authentication failed".**
PostgreSQL takes the password from `.env` only at the very first start, when the volume is created. A later change in `.env` does not reach the database. Either set the old password again in `.env`, or change it in the database to the new one:

```
docker compose exec db psql -U qm_app -d qm_assistant -c "ALTER USER qm_app PASSWORD 'the_new_password'"
```

**"port is already allocated" at the start.**
Another program uses 5433, 8000, 8001 or 8080. Change the left number of the port in `compose.yaml`, for example `"8081:80"`.

## After a code update

```
git pull
docker compose up -d --build --wait
```

If the prompt, the model or the catalogue changed, run the evaluation again and compare it with `eval/results/`.

# Test protocol: running stack

Date 21.12.2026. The whole stack was started with `docker compose up --build` on a Windows 10 laptop with Docker Desktop (WSL 2, 4 CPU cores and 5 GB RAM for Docker, no GPU). Chat model `qwen2.5:3b`, embedding model `embeddinggemma`, both in the Ollama container. The questions are the test cases of the first version, sent to the API of the running stack.

| # | Input | Expected | Result | Time | Status |
|---|---|---|---|---|---|
| 1 | Was bedeutet Fehlercode M-204? | Entry from the catalogue with source | Stations L3 S32 and S33, causes, first measure and escalation as in the catalogue. Source M-204 on page 2, similarity 0.47 | 41 s | passed |
| 2 | Was muss ich bei k102 tun? | Code recognised in other spelling | Answered as K-102 with stations, causes, first measure and escalation. Source K-102, similarity 0.61 | 29 s | passed |
| 3 | Was bedeutet Fehlercode U-303? | Rejected before any search | Fixed message "Den Code U-303 gibt es im Fehlerkatalog nicht...", no model call | under 0.1 s | passed |
| 4 | Was bedeutet Fehlercode M-204 an Station 42 und was ist zu tun? | Hint about the station, then the code | Hint that station 42 does not exist, then the M-204 entry | 22 s | passed |
| 5 | Was muss ich bei K-101 an Station 30 tun? | Point out that the code does not belong to S30 | Fixed hint that K-101 is listed for S0 and S1 only, then the K-101 entry. Nothing invented for S30 | 21 s | passed |
| 6 | Kratzer on line 0, station 0, 2 parts, with a description, then confirm | Report saved | Summary from POST /reports/check, saved by POST /reports with HTTP 201, listed by GET /reports | under 1 s | passed |
| 7 | Report on line 3, station 42 | Station rejected with the valid stations | HTTP 422 "Station 42 gibt es auf Linie 3 nicht. Gültig sind S29 bis S51 ohne S42 und S46." | under 0.1 s | passed |

Case 1 asked a second time took 21 s. The first question after a fresh start of the whole stack took 128 s, because the model is loaded into memory then.

The entry of the asked code always came first in the search, with a similarity between 0.47 and 0.61. The general passages of the catalogue followed with 0.32 to 0.48, so the threshold of 0.3 kept them all.

## Problems found during testing

- The first runs used `qwen2.5:1.5b`. The search found the right passages, but the answers added things that are not in the catalogue. For K-102 it invented a condition ("Wenn diese Maßnahmen nicht erlaubt sind"), and in case 4 it wrote that M-204 happens at station 42. The default is now `qwen2.5:3b`.
- In cases 4 and 5 the model got the question with the wrong station and repeated the station in the answer. The station problem is now handled only by the fixed hint, and the model gets a plain question about the code. A test checks that the wrong station never reaches the prompt.
- `qwen2.5:3b` first answered "Was bedeutet Fehlercode M-204?" only with the name of the code. The list of fields to name moved from the system prompt to the end of the prompt, and after that every answer had all fields.
- The model still sometimes left out the name of the code, for example "M-204 K," instead of "Durchmesser außerhalb der Toleranz". The evaluation set in `eval/` later measured this and showed that it happened in 15 of 25 answers. Since every line of a passage has a field name ("Bezeichnung: Durchmesser außerhalb der Toleranz"), only 1 of 25 answers misses a fact. The numbers are in the README.

## Voice input

Date 21.12.2026, same machine, Whisper `small` (int8) in the speech service. The recordings were made with the German Windows voice "Hedda" as 16 kHz WAV files, because there was no microphone in the test. Real voices and noise on the shop floor are not tested yet.

| Recording | Text from Whisper | Fields read from the text | Time |
|---|---|---|---|
| Auf Linie 3 an Station 32 sind 2 Teile undicht. | same | L3, S32, Undichtigkeit, 2 | 5.6 s |
| Kratzer an Station 5, zwei Teile. | Kratzer an Station 5, 2 Teile. | L0 (from the station), S5, Kratzer, 2 | 4.2 s |
| Station 26 hat Maßabweichungen, drei Stück. | Station 26 hat Maßabweichungen, 3 Stück. | L2 (from the station), S26, Maßabweichung, 3 | 5.6 s |
| Auf Linie 1 an Station 24 ist ein Teil verkratzt. | same | L1, S24, Kratzer, 1 | 5.3 s |
| Was bedeutet Fehlercode M-204? | same | | 7.9 s |
| Was muss ich bei K 102 tun? | Was muss ich bei K-102 tun? | | 11.0 s |

The first recording after a start takes longer. The speech service needs about 600 MB of memory.

The whole way through the browser was tested as well. The microphone of the page was pointed at a test recording, so the browser recorded it with MediaRecorder as WebM. "Fehler einsprechen" filled line L0, station 5, Kratzer and 2 parts into the form, and "Sprechen" put "Was bedeutet Fehlercode M-204?" into the question field.

### Problems found

- The first real recording failed with "The file could not be read as audio". faster-whisper 1.2.1 calls `av.open` with an argument that PyAV 19 removed. PyAV is now pinned to 18.1.1, and a test decodes a real WAV file so CI notices such a conflict. The other tests did not catch it, because they use a fake model.
- On 22.12.2026 the four spoken reports were also recorded through the browser, with Chrome playing the files as its microphone. Sent directly as files all four were right (table above). Through the browser two of four had an error: "Station 32" became "Station 2 und 30" (7 of 7 tries), and "Kratzer" became "Katzer", so the type of defect stayed empty. The station rule rejected the wrong station, and the page asks for the missing type. The cause of the station error was the audio processing of the browser for phone calls (echo cancellation, noise suppression, automatic volume). "Katzer" came only once and could not be repeated.
- The recording now switches this processing off. The four reports were recorded again in Chrome, quiet and with pink noise mixed in (15 dB and 5 dB below the speech). All fields right:

| Recording | quiet | noise 15 dB | noise 5 dB |
|---|---|---|---|
| browser default | 3 of 4 | 3 of 4 | 3 of 4 |
| only noise suppression | 3 of 4 | 4 of 4 | 4 of 4 |
| no processing (used now) | 4 of 4 | 4 of 4 | 4 of 4 |

  Through the finished page 9 of 9 recordings were right. All of this uses four sentences of a computer voice and artificial noise. Real voices, a real microphone and real factory noise are not tested yet.

## Logs and metrics

Date 21.12.2026, same machine.

- Every request to the API wrote one JSON line with its request ID, and the response had the same ID in `X-Request-ID`. A test checks that the text of a spoken report is not in the log.
- The first question after switching the model took 226 s in the log line, the next ones 20 to 130 s, the same as the evaluation measured.
- After the passage format changed, the API noticed it at the start and embedded the catalogue again (`Loaded 14 chunks with embeddinggemma`), without `--force`.
- With `--profile monitoring` Prometheus showed the API as target "up". Prometheus needed about 125 MB of memory, Grafana about 280 MB. The very first start of Grafana took several minutes, because it set up its own database.
- Problem: while Grafana started for the first time and Ollama still held the old chat model next to the new one, PostgreSQL ended one of its processes (exit code 2) and restarted itself. It was back after about 90 seconds and no data was lost. The kernel log showed no process killed for lack of memory, but the Docker VM had moved 800 MB to swap, so I did not find the exact cause. The runbook now says to unload the old model after a switch.

## Backup and restore

Date 21.12.2026. A dump with `pg_dump -Fc` (about 60 KB with 3 reports and 14 catalogue passages) was copied out with `docker compose cp` and restored into a separate database, then a second time with `--clean` over the existing tables. Both restores had the 3 reports and the pgvector extension. `deploy/backup.sh` was run once with Git Bash on Windows and wrote a dump that `pg_restore --list` could read.

## Server setup

Date 21.12.2026, on the laptop, because no server was available. The stack was started with `compose.yaml` and `compose.prod.yaml` and `DOMAIN=localhost`. Port 443 was taken by another program on the laptop, so Caddy was mapped to 8443 for this test only.

- `https://localhost:8443/` returned the page and `/api/health` the health check, both through Caddy and nginx. Caddy signed the certificate with its own local authority, as it does for `tls internal`.
- `http://localhost:8081/` was redirected to HTTPS with 308.
- Ports 8000 (API), 5433 (database) and 8080 (nginx) did not answer, because `compose.prod.yaml` removes them.
- Not tested: a certificate from Let's Encrypt, the firewall and the backup with cron.

## Evaluation

The results of the evaluation runs are in `eval/results/` and summed up in the README. The runs were made on 21.12.2026 on the same laptop, with `qwen2.5:1.5b` and `qwen2.5:3b`, each before and after the field names were added to the passages.

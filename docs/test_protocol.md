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
- The model still sometimes leaves out the name of the code, for example "M-204 K," instead of "Durchmesser außerhalb der Toleranz". The page shows the source passage with the full name under the answer. An evaluation set to measure this kind of error is on the roadmap.

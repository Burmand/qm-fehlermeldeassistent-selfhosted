# Evaluation: qwen2.5:3b (after)

Date 21.12.2026, chat model `qwen2.5:3b` (ollama), embedding model `embeddinggemma`.

| Measure | Result |
|---|---|
| right status and code | 30 of 30 |
| right station hints | 30 of 30 |
| entry of the code found first | 25 of 25 |
| catalogue facts in the answers | 99% |
| answers with a code that was not asked | 0 of 25 |
| answers with a station not in the entry | 0 of 25 |
| time per model answer, median and max | 33.7 s, 130.0 s |

| Case | Status | Hint | Missing facts | Made up | Time |
|---|---|---|---|---|---|
| K-101-a | ok | ok |  |  | 130.0 s |
| K-101-b | ok | ok | Oberseite |  | 18.9 s |
| K-102-a | ok | ok |  |  | 30.4 s |
| K-102-b | ok | ok |  |  | 19.0 s |
| K-103-a | ok | ok |  |  | 34.3 s |
| K-103-b | ok | ok |  |  | 25.0 s |
| K-104-a | ok | ok |  |  | 29.4 s |
| K-104-b | ok | ok |  |  | 18.5 s |
| M-201-a | ok | ok |  |  | 120.1 s |
| M-201-b | ok | ok |  |  | 70.8 s |
| M-202-a | ok | ok |  |  | 81.3 s |
| M-202-b | ok | ok |  |  | 45.1 s |
| M-203-a | ok | ok |  |  | 34.1 s |
| M-203-b | ok | ok |  |  | 22.3 s |
| M-204-a | ok | ok |  |  | 43.6 s |
| M-204-b | ok | ok |  |  | 28.7 s |
| M-205-a | ok | ok |  |  | 20.0 s |
| M-205-b | ok | ok |  |  | 25.0 s |
| M-206-a | ok | ok |  |  | 65.7 s |
| M-206-b | ok | ok |  |  | 52.6 s |
| U-301-a | ok | ok |  |  | 57.6 s |
| U-301-b | ok | ok |  |  | 43.1 s |
| station-other | ok | ok |  |  | 33.7 s |
| station-missing | ok | ok |  |  | 17.4 s |
| station-right | ok | ok |  |  | 27.4 s |
| unknown-U-303 | ok | ok |  |  | 0.2 s |
| unknown-S-101 | ok | ok |  |  | 0.0 s |
| unknown-M-207 | ok | ok |  |  | 0.0 s |
| no-code-1 | ok | ok |  |  | 0.0 s |
| no-code-2 | ok | ok |  |  | 0.0 s |

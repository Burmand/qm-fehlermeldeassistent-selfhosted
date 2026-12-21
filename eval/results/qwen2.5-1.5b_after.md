# Evaluation: qwen2.5:1.5b (after)

Date 21.12.2026, chat model `qwen2.5:1.5b` (ollama), embedding model `embeddinggemma`.

| Measure | Result |
|---|---|
| right status and code | 30 of 30 |
| right station hints | 30 of 30 |
| entry of the code found first | 25 of 25 |
| catalogue facts in the answers | 94% |
| answers with a code that was not asked | 0 of 25 |
| answers with a station not in the entry | 1 of 25 |
| time per model answer, median and max | 27.5 s, 62.4 s |

| Case | Status | Hint | Missing facts | Made up | Time |
|---|---|---|---|---|---|
| K-101-a | ok | ok |  |  | 21.0 s |
| K-101-b | ok | ok |  |  | 12.3 s |
| K-102-a | ok | ok | ausblasen, Qualitätssicherung |  | 15.6 s |
| K-102-b | ok | ok | ausblasen |  | 15.5 s |
| K-103-a | ok | ok | Lackschaden |  | 17.1 s |
| K-103-b | ok | ok |  |  | 27.5 s |
| K-104-a | ok | ok |  |  | 62.4 s |
| K-104-b | ok | ok |  |  | 36.3 s |
| M-201-a | ok | ok |  |  | 41.9 s |
| M-201-b | ok | ok |  |  | 40.8 s |
| M-202-a | ok | ok |  |  | 33.1 s |
| M-202-b | ok | ok |  |  | 33.6 s |
| M-203-a | ok | ok | Länge zu kurz |  | 30.2 s |
| M-203-b | ok | ok |  |  | 24.0 s |
| M-204-a | ok | ok |  |  | 34.9 s |
| M-204-b | ok | ok |  |  | 41.7 s |
| M-205-a | ok | ok | Flansch |  | 23.4 s |
| M-205-b | ok | ok |  | S27 | 29.2 s |
| M-206-a | ok | ok |  |  | 30.1 s |
| M-206-b | ok | ok |  |  | 21.8 s |
| U-301-a | ok | ok |  |  | 32.5 s |
| U-301-b | ok | ok |  |  | 19.6 s |
| station-other | ok | ok | reinigen |  | 23.7 s |
| station-missing | ok | ok | Flansch, Prozessingenieur |  | 17.3 s |
| station-right | ok | ok |  |  | 17.2 s |
| unknown-U-303 | ok | ok |  |  | 0.1 s |
| unknown-S-101 | ok | ok |  |  | 0.0 s |
| unknown-M-207 | ok | ok |  |  | 0.0 s |
| no-code-1 | ok | ok |  |  | 0.0 s |
| no-code-2 | ok | ok |  |  | 0.0 s |

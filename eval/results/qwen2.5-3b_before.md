# Evaluation: qwen2.5:3b (before)

Date 21.12.2026, chat model `qwen2.5:3b` (ollama), embedding model `embeddinggemma`.

| Measure | Result |
|---|---|
| right status and code | 30 of 30 |
| right station hints | 30 of 30 |
| entry of the code found first | 25 of 25 |
| catalogue facts in the answers | 89% |
| answers with a code that was not asked | 0 of 25 |
| answers with a station not in the entry | 0 of 25 |
| time per model answer, median and max | 32.3 s, 112.1 s |

| Case | Status | Hint | Missing facts | Made up | Time |
|---|---|---|---|---|---|
| K-101-a | ok | ok |  |  | 112.1 s |
| K-101-b | ok | ok | Oberseite |  | 45.7 s |
| K-102-a | ok | ok |  |  | 57.7 s |
| K-102-b | ok | ok |  |  | 23.4 s |
| K-103-a | ok | ok | Lackschaden |  | 99.4 s |
| K-103-b | ok | ok | Lackschaden |  | 50.0 s |
| K-104-a | ok | ok | Transportband |  | 67.7 s |
| K-104-b | ok | ok | Transportband |  | 31.5 s |
| M-201-a | ok | ok | Bohrung zu groß |  | 35.2 s |
| M-201-b | ok | ok | Bohrung zu groß |  | 16.7 s |
| M-202-a | ok | ok | Bohrung zu klein |  | 37.5 s |
| M-202-b | ok | ok | Bohrung zu klein |  | 31.8 s |
| M-203-a | ok | ok |  |  | 34.4 s |
| M-203-b | ok | ok | Länge zu kurz |  | 19.0 s |
| M-204-a | ok | ok | Durchmesser |  | 34.2 s |
| M-204-b | ok | ok | Durchmesser |  | 30.3 s |
| M-205-a | ok | ok | Flansch |  | 32.8 s |
| M-205-b | ok | ok | Flansch |  | 32.3 s |
| M-206-a | ok | ok |  |  | 42.6 s |
| M-206-b | ok | ok |  |  | 16.9 s |
| U-301-a | ok | ok |  |  | 31.7 s |
| U-301-b | ok | ok | Montagefett |  | 17.7 s |
| station-other | ok | ok |  |  | 23.8 s |
| station-missing | ok | ok | Flansch |  | 23.1 s |
| station-right | ok | ok |  |  | 20.8 s |
| unknown-U-303 | ok | ok |  |  | 0.1 s |
| unknown-S-101 | ok | ok |  |  | 0.0 s |
| unknown-M-207 | ok | ok |  |  | 0.0 s |
| no-code-1 | ok | ok |  |  | 0.0 s |
| no-code-2 | ok | ok |  |  | 0.0 s |

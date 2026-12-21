# Evaluation: qwen2.5:1.5b (before)

Date 21.12.2026, chat model `qwen2.5:1.5b` (ollama), embedding model `embeddinggemma`.

| Measure | Result |
|---|---|
| right status and code | 30 of 30 |
| right station hints | 30 of 30 |
| entry of the code found first | 25 of 25 |
| catalogue facts in the answers | 87% |
| answers with a code that was not asked | 0 of 25 |
| answers with a station not in the entry | 2 of 25 |
| time per model answer, median and max | 37.1 s, 111.3 s |

| Case | Status | Hint | Missing facts | Made up | Time |
|---|---|---|---|---|---|
| K-101-a | ok | ok |  |  | 84.6 s |
| K-101-b | ok | ok | sperren |  | 83.7 s |
| K-102-a | ok | ok | ausblasen, Qualitätssicherung |  | 88.4 s |
| K-102-b | ok | ok | ausblasen |  | 111.3 s |
| K-103-a | ok | ok | Lackschaden |  | 100.2 s |
| K-103-b | ok | ok | S8, S9 | S0, S23, S26, S28 | 89.3 s |
| K-104-a | ok | ok | reinigen |  | 97.1 s |
| K-104-b | ok | ok |  |  | 86.0 s |
| M-201-a | ok | ok | Bohrung zu groß |  | 55.7 s |
| M-201-b | ok | ok | Bohrung zu groß |  | 96.1 s |
| M-202-a | ok | ok | Bohrung zu klein |  | 51.5 s |
| M-202-b | ok | ok | Bohrung zu klein |  | 38.9 s |
| M-203-a | ok | ok | Länge zu kurz |  | 37.1 s |
| M-203-b | ok | ok | Länge zu kurz |  | 34.5 s |
| M-204-a | ok | ok | Durchmesser |  | 29.3 s |
| M-204-b | ok | ok | Durchmesser |  | 26.6 s |
| M-205-a | ok | ok | Flansch |  | 24.7 s |
| M-205-b | ok | ok |  | S24 | 23.0 s |
| M-206-a | ok | ok |  |  | 24.7 s |
| M-206-b | ok | ok |  |  | 21.4 s |
| U-301-a | ok | ok |  |  | 20.8 s |
| U-301-b | ok | ok |  |  | 23.6 s |
| station-other | ok | ok | reinigen |  | 25.0 s |
| station-missing | ok | ok | Flansch |  | 20.0 s |
| station-right | ok | ok |  |  | 19.3 s |
| unknown-U-303 | ok | ok |  |  | 0.1 s |
| unknown-S-101 | ok | ok |  |  | 0.0 s |
| unknown-M-207 | ok | ok |  |  | 0.0 s |
| no-code-1 | ok | ok |  |  | 0.0 s |
| no-code-2 | ok | ok |  |  | 0.0 s |

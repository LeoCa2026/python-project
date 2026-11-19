# Email Classification Experiment Summary

These are development runs, not final held-out test results.

Classification metrics exclude failed records. Correct / total counts failures as unsuccessful outcomes.

## train100.csv

| Model | Successfully processed | Correct / total | Phishing detected | False positives | Phishing F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| TF-IDF + Logistic Regression | 100 / 100 | 100 / 100 | 8 / 8 | 0 | 100.0% |
| gemma3:4b | 100 / 100 | 47 / 100 | 8 / 8 | 53 | 23.2% |
| llama3.2:3b | 96 / 100 | 72 / 100 | 6 / 8 | 22 | 33.3% |
| phi4-mini:3.8b | 100 / 100 | 52 / 100 | 8 / 8 | 48 | 25.0% |
| qwen3:4b-instruct-2507-q4_K_M | 98 / 100 | 92 / 100 | 8 / 8 | 6 | 72.7% |
| qwen3:8b | 100 / 100 | 92 / 100 | 7 / 8 | 7 | 63.6% |
| qwen3:1.7b | 100 / 100 | 89 / 100 | 3 / 8 | 6 | 35.3% |

## train1.csv

| Model | Successfully processed | Correct / total | Phishing detected | False positives | Phishing F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| llama3.2:3b | 10 / 10 | 7 / 10 | 1 / 1 | 3 | 40.0% |

## Failure categories

| Model | Input | Category | Count |
| --- | --- | --- | ---: |
| llama3.2:3b | train100.csv | invalid_evidence | 4 |
| qwen3:4b-instruct-2507-q4_K_M | train100.csv | timeout | 1 |
| qwen3:4b-instruct-2507-q4_K_M | train100.csv | context_limit | 1 |

Timing, parameters and training counts are recorded in the JSON summary.
Email content and model-written explanations are excluded from this public summary.

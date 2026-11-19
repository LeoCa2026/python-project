# TF-IDF Logistic Regression Baseline

Training set: train.csv (16612 emails)
Training records excluded for exact text overlap: 100
Evaluation set: train100.csv (100 emails)
Evaluation selection: first 100 records in file order.

Labels: 0 = legitimate email; 1 = phishing email.

| Dataset label | Predicted legitimate | Predicted phishing |
| --- | ---: | ---: |
| Legitimate | 92 | 0 |
| Phishing | 0 | 8 |

| Metric | Value |
| --- | ---: |
| Accuracy | 100.00% |
| Phishing precision | 100.00% |
| Phishing recall | 100.00% |
| Phishing F1 | 100.00% |
| False-positive rate | 0.00% |
| Balanced accuracy | 100.00% |
| Processing coverage | 100.00% |

Training time: 12.82 seconds.
Prediction time: 0.02 seconds.

Per-email predictions and the model configuration are available in the JSON file.

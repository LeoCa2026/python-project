# TF-IDF Logistic Regression Baseline

Training set: train.csv (16712 emails)
Training records excluded for exact text overlap: 0
Evaluation set: test.csv (3365 emails)
Evaluation selection: all records.

Labels: 0 = legitimate email; 1 = phishing email.

| Dataset label | Predicted legitimate | Predicted phishing |
| --- | ---: | ---: |
| Legitimate | 3098 | 17 |
| Phishing | 2 | 248 |

| Metric | Value |
| --- | ---: |
| Accuracy | 99.44% |
| Phishing precision | 93.58% |
| Phishing recall | 99.20% |
| Phishing F1 | 96.31% |
| False-positive rate | 0.55% |
| Balanced accuracy | 99.33% |
| Processing coverage | 100.00% |

Training time: 14.31 seconds.
Prediction time: 1.01 seconds.

Per-email predictions and the model configuration are available in the JSON file.

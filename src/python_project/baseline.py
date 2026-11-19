"""Train and evaluate a TF-IDF logistic regression email classifier."""

import argparse
from collections import Counter
import csv
from pathlib import Path
import time

import numpy
import scipy

from .baseline_model import BaselineModel, CLASSIFIER_OPTIONS, TFIDF_OPTIONS
from .dataset import DEFAULT_TRIAL_INPUT, PROJECT_ROOT, load_emails, save_results

METRIC_NAMES = {
    "accuracy": "Accuracy",
    "phishing_precision": "Phishing precision",
    "phishing_recall": "Phishing recall",
    "phishing_f1": "Phishing F1",
    "false_positive_rate": "False-positive rate",
    "balanced_accuracy": "Balanced accuracy",
    "coverage": "Processing coverage",
}


def summarize(labels: list[int], predictions: list[int]) -> dict:
    counts = Counter(zip(labels, predictions, strict=True))
    tn, fp, fn, tp = (counts[pair] for pair in ((0, 0), (0, 1), (1, 0), (1, 1)))

    def ratio(numerator: int, denominator: int) -> float | None:
        return numerator / denominator if denominator else None

    recall = ratio(tp, tp + fn)
    specificity = ratio(tn, tn + fp)
    return {
        "successful": len(predictions),
        "failed": 0,
        "correct": tn + tp,
        "confusion_matrix": {"tn": tn, "fp": fp, "fn": fn, "tp": tp},
        "accuracy": ratio(tn + tp, len(labels)),
        "phishing_precision": ratio(tp, tp + fp),
        "phishing_recall": recall,
        "phishing_f1": ratio(2 * tp, 2 * tp + fp + fn),
        "false_positive_rate": ratio(fp, tn + fp),
        "balanced_accuracy": (recall + specificity) / 2
        if recall is not None and specificity is not None else None,
        "coverage": ratio(len(predictions), len(labels)),
    }


def save_report(path: Path, payload: dict) -> None:
    summary = payload["summary"]
    matrix = summary["confusion_matrix"]
    lines = [
        "# TF-IDF Logistic Regression Baseline", "",
        f"Training set: {Path(payload['training_file']).name} ({payload['training_records']} emails)",
        f"Training records excluded for exact text overlap: {payload['excluded_training_records']}",
        f"Evaluation set: {Path(payload['input_file']).name} ({payload['total_records']} emails)",
        f"Evaluation selection: first {payload['evaluation_limit']} records in file order."
        if payload["evaluation_limit"] is not None else "Evaluation selection: all records.",
        "", "Labels: 0 = legitimate email; 1 = phishing email.", "",
        "| Dataset label | Predicted legitimate | Predicted phishing |",
        "| --- | ---: | ---: |",
        f"| Legitimate | {matrix['tn']} | {matrix['fp']} |",
        f"| Phishing | {matrix['fn']} | {matrix['tp']} |", "",
        "| Metric | Value |",
        "| --- | ---: |",
    ]
    for key, label in METRIC_NAMES.items():
        value = summary[key]
        lines.append(f"| {label} | {'N/A' if value is None else f'{value:.2%}'} |")
    lines.extend([
        "", f"Training time: {payload['training_seconds']:.2f} seconds.",
        f"Prediction time: {payload['prediction_seconds']:.2f} seconds.", "",
        "Per-email predictions and the model configuration are available in the JSON file.",
    ])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", type=Path, default=PROJECT_ROOT / "data/raw/train.csv",
                        help="Labelled training CSV (default: data/raw/train.csv).")
    parser.add_argument("--input", type=Path, default=DEFAULT_TRIAL_INPUT,
                        help="Evaluation CSV (default: data/raw/train100.csv).")
    parser.add_argument("--limit", type=int, default=100,
                        help="Maximum evaluation records in file order (default: 100; 0: all).")
    parser.add_argument("--output", type=Path,
                        help="Results JSON path; an English Markdown summary is written alongside it.")
    args = parser.parse_args()
    if args.limit < 0:
        parser.error("--limit must be zero or a positive integer.")
    limit = args.limit or None
    if args.train.resolve() == args.input.resolve():
        parser.error("Training and evaluation must use different files.")
    sample = f"_first{limit}" if limit is not None else ""
    output = args.output or PROJECT_ROOT / "outputs" / f"baseline_{args.input.stem}{sample}_results.json"
    if output.suffix.lower() != ".json":
        parser.error("Output must be a .json file.")

    try:
        training = load_emails(args.train)
        excluded = 0
        if args.input.resolve() == DEFAULT_TRIAL_INPUT.resolve():
            # Reserve the entire development sample, even when --limit evaluates only part of it.
            reserved = load_emails(args.input)
            reserved_texts = {row["email_text"] for row in reserved}
            before = len(training)
            training = [row for row in training if row["email_text"] not in reserved_texts]
            excluded = before - len(training)
            evaluation = reserved[:limit]
        else:
            evaluation = load_emails(args.input, limit=limit)
        train_labels = [int(row["label"]) for row in training]
        eval_labels = [int(row["label"]) for row in evaluation]
        model = BaselineModel()
        print(f"Training on {len(training)} emails...", flush=True)
        started = time.perf_counter()
        model.fit([row["email_text"] for row in training], train_labels)
        training_seconds = time.perf_counter() - started
        print(f"Classifying {len(evaluation)} emails from {args.input.name}...", flush=True)
        started = time.perf_counter()
        predictions = model.predict([row["email_text"] for row in evaluation])
        prediction_seconds = time.perf_counter() - started
        payload = {
            "model": "TF-IDF + Logistic Regression",
            "library_versions": {"numpy": numpy.__version__, "scipy": scipy.__version__},
            "options": {"tfidf": TFIDF_OPTIONS, "logistic_regression": CLASSIFIER_OPTIONS},
            "training_file": str(args.train.resolve()),
            "training_records": len(training),
            "excluded_training_records": excluded,
            "input_file": str(args.input.resolve()),
            "evaluation_limit": limit,
            "total_records": len(evaluation),
            "training_seconds": training_seconds,
            "prediction_seconds": prediction_seconds,
            "summary": summarize(eval_labels, predictions),
            "results": [
                {"row": number, "true_label": label, "predicted_label": prediction,
                 "status": "ok", "correct": label == prediction}
                for number, (label, prediction) in enumerate(zip(eval_labels, predictions, strict=True), 1)
            ],
        }
        save_results(output, payload)
        save_report(output.with_suffix(".md"), payload)
    except (OSError, ValueError, csv.Error) as error:
        print(f"Baseline failed: {error}")
        return 1
    print(f"Results: {output.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

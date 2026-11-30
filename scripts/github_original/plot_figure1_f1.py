"""Create Figure 1 from the six saved test-result JSON files.

Run from the project directory:
    uv run --locked --group plotting python scripts/plot_figure1_f1.py --results-dir PATH

Only saved predictions are read; this script does not run any models.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator, PercentFormatter


PROJECT_ROOT = Path(__file__).resolve().parents[1]
METHODS = (
    ("baseline_test_results.json", "TF-IDF + Logistic Regression", "TF-IDF +\nLogistic regression"),
    ("test_qwen17b_results.json", "qwen3:1.7b", "Qwen3\n1.7B"),
    ("test_qwen4b_results.json", "qwen3:4b-instruct-2507-q4_K_M", "Qwen3 4B\nInstruct"),
    ("test_llama32_results.json", "llama3.2:3b", "Llama 3.2\n3B"),
    ("test_phi4mini_results.json", "phi4-mini:3.8b", "Phi-4 Mini\n3.8B"),
    ("test_gemma3_results.json", "gemma3:4b", "Gemma 3\n4B"),
)


def read_metrics(directory: Path) -> tuple[list[dict], dict[int, int]]:
    """Recalculate positive-class F1; never convert request failures to class 0."""
    metrics = []
    reference_labels = None
    reference_input = None
    for filename, model, display in METHODS:
        path = directory / filename
        raw = path.read_bytes()
        data = json.loads(raw.decode("utf-8-sig"))
        if data.get("model") != model:
            raise ValueError(f"Unexpected model in {filename}: {data.get('model')!r}")
        records = data["results"]
        if not records or len(records) != data["total_records"]:
            raise ValueError(f"Incomplete or empty results: {filename}")
        labels = {}
        counts = {"tn": 0, "fp": 0, "fn": 0, "tp": 0}
        failed = 0
        for record in records:
            row = record["row"]
            actual = record["true_label"]
            if type(row) is not int or row in labels:
                raise ValueError(f"Invalid or duplicate row in {filename}")
            if type(actual) is not int or actual not in (0, 1):
                raise ValueError(f"Invalid true label in {filename}, row {row}")
            labels[row] = actual
            if record["status"] == "error":
                if record.get("predicted_label") is not None:
                    raise ValueError(f"Failed record has a prediction: {filename}, row {row}")
                failed += 1
                continue
            predicted = record.get("predicted_label")
            if record["status"] != "ok" or type(predicted) is not int or predicted not in (0, 1):
                raise ValueError(f"Invalid successful prediction in {filename}, row {row}")
            if record.get("correct") is not (actual == predicted):
                raise ValueError(f"Inconsistent correctness flag in {filename}, row {row}")
            key = {(0, 0): "tn", (0, 1): "fp", (1, 0): "fn", (1, 1): "tp"}[actual, predicted]
            counts[key] += 1
        successful = sum(counts.values())
        if data["summary"]["successful"] != successful or data["summary"]["failed"] != failed:
            raise ValueError(f"Summary disagrees with saved predictions: {filename}")
        if reference_labels is None:
            reference_labels, reference_input = labels, data["input_file"]
        elif labels != reference_labels or data["input_file"] != reference_input:
            raise ValueError(f"Methods do not use the same evaluation rows and labels: {filename}")
        denominator = 2 * counts["tp"] + counts["fp"] + counts["fn"]
        if denominator == 0:
            raise ValueError(f"Phishing F1 is undefined for {filename}")
        f1 = 2 * counts["tp"] / denominator
        saved_f1 = data["summary"].get("phishing_f1")
        if saved_f1 is not None and abs(saved_f1 - f1) > 1e-12:
            raise ValueError(f"Saved F1 disagrees with predictions: {filename}")
        metrics.append(dict(source_file=filename, model=model, display=display,
                            total=len(records), successful=successful, failed=failed,
                            **counts, phishing_f1=f1,
                            source_sha256=hashlib.sha256(raw).hexdigest()))
    return metrics, reference_labels


def render(metrics: list[dict], labels: dict[int, int], output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.spines.left": False, "axes.edgecolor": "#BDC5CD",
        "text.color": "#202B36", "axes.labelcolor": "#202B36",
        "xtick.color": "#202B36", "ytick.color": "#536171",
        "pdf.fonttype": 42, "ps.fonttype": 42,
    })
    fig, ax = plt.subplots(figsize=(8.4, 4.8), facecolor="white")
    fig.subplots_adjust(left=0.125, right=0.985, bottom=0.25, top=0.79)
    fig.text(0.09, 0.94, "Phishing Detection F1 by Method", fontsize=16, weight="bold")
    fig.text(0.09, 0.885,
             f"Test set: {len(labels):,} emails  |  {sum(labels.values()):,} phishing; "
             f"{len(labels) - sum(labels.values()):,} legitimate", fontsize=10, color="#536171")
    values = [m["phishing_f1"] * 100 for m in metrics]
    bars = ax.bar(range(len(metrics)), values, width=0.59,
                  color=["#C66B26"] + ["#347CA6"] * 5, zorder=3)
    for bar, value in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width() / 2, value + 1.7,
                f"{value:.2f}%", ha="center", va="bottom", fontsize=11, weight="bold")
    ax.set_xticks(range(len(metrics)),
                  [f"{m['display']}\n(n = {m['successful']:,})" for m in metrics], fontsize=9)
    ax.tick_params(axis="both", length=0, pad=7)
    ax.set_ylabel("Phishing F1 (%)", labelpad=9)
    ax.set_ylim(0, 107)
    ax.yaxis.set_major_locator(MultipleLocator(20))
    ax.yaxis.set_major_formatter(PercentFormatter(xmax=100, decimals=0))
    ax.grid(axis="y", color="#E3E8EC", linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)
    fig.text(0.09, 0.045,
             "Positive class: phishing (label 1). F1 uses successful analyses only; n is shown for each method.",
             fontsize=8.5, color="#536171")
    stem = output / "figure1_phishing_f1"
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for text in [ax.yaxis.label, *ax.get_xticklabels(), *ax.get_yticklabels(), *ax.texts, *fig.texts]:
        if text.get_visible() and text.get_text():
            box = text.get_window_extent(renderer)
            if box.x0 < 0 or box.y0 < 0 or box.x1 > fig.bbox.width or box.y1 > fig.bbox.height:
                raise ValueError(f"Figure text falls outside the canvas: {text.get_text()!r}")
    fig.savefig(stem.with_suffix(".png"), dpi=300, facecolor="white")
    fig.savefig(stem.with_suffix(".pdf"), facecolor="white")
    plt.close(fig)

    fields = [key for key in metrics[0] if key != "display"]
    with (output / "figure1_metrics.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(metrics)
    caption = (
        f"Figure 1. Phishing-class F1 scores for the TF-IDF logistic regression baseline and five local "
        f"LLMs on the same test set ({len(labels):,} emails: {sum(labels.values()):,} phishing and "
        f"{len(labels) - sum(labels.values()):,} legitimate). F1 = 2TP / (2TP + FP + FN), with phishing "
        "as the positive class (label 1). Scores are calculated separately on each method's successful "
        "analyses; n denotes this number. Failed analyses are excluded, so the evaluated subsets differ "
        "slightly between methods. These are single-run point estimates; repeated-run variability was not measured.\n"
    )
    (output / "figure1_caption.txt").write_text(caption, encoding="utf-8")
    for m in metrics:
        print(f"{m['model']}: F1={m['phishing_f1']:.2%}; successful={m['successful']}; failed={m['failed']}")
    print(f"Figure and supporting files saved to: {output}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", type=Path, required=True,
                        help="Directory containing the six original test-result JSON files.")
    parser.add_argument("--output-dir", type=Path, default=PROJECT_ROOT / "outputs" / "figures",
                        help="Figure destination (default: project outputs/figures).")
    args = parser.parse_args()
    try:
        metrics, labels = read_metrics(args.results_dir)
        render(metrics, labels, args.output_dir)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"Cannot create Figure 1: {exc}\n")


if __name__ == "__main__":
    main()

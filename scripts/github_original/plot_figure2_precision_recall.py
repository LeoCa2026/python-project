"""Create Figure 2: phishing precision and recall for six methods.

Run from the project directory:
    uv run --locked --group plotting python scripts/plot_figure2_precision_recall.py --results-dir outputs

The companion Figure 1 script supplies the shared input validation and counts.
Only existing results are read; no models are run.
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator, PercentFormatter

from plot_figure1_f1 import PROJECT_ROOT, read_metrics


def add_precision_recall(metrics: list[dict]) -> None:
    for metric in metrics:
        predicted_positive = metric["tp"] + metric["fp"]
        actual_positive = metric["tp"] + metric["fn"]
        if not predicted_positive or not actual_positive:
            raise ValueError(f"Precision or recall is undefined for {metric['model']}")
        metric["phishing_precision"] = metric["tp"] / predicted_positive
        metric["phishing_recall"] = metric["tp"] / actual_positive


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
    fig.subplots_adjust(left=0.125, right=0.985, bottom=0.25, top=0.75)
    fig.text(0.09, 0.94, "Phishing Precision and Recall by Method", fontsize=15, weight="bold")
    fig.text(0.09, 0.885,
             f"Test set: {len(labels):,} emails  |  {sum(labels.values()):,} phishing; "
             f"{len(labels) - sum(labels.values()):,} legitimate", fontsize=10, color="#536171")
    positions = list(range(len(metrics)))
    precision = ax.bar([x - 0.18 for x in positions],
                       [m["phishing_precision"] * 100 for m in metrics],
                       width=0.34, color="#347CA6", label="Precision", zorder=3)
    recall = ax.bar([x + 0.18 for x in positions],
                    [m["phishing_recall"] * 100 for m in metrics],
                    width=0.34, color="#C66B26", label="Recall", zorder=3)
    for bars in (precision, recall):
        for bar in bars:
            value = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, value + 1.8,
                    f"{value:.2f}%", ha="center", va="bottom", fontsize=8, weight="bold")
    legend = fig.legend(handles=[precision, recall], loc="upper left",
                        bbox_to_anchor=(0.09, 0.85), frameon=False, ncol=2,
                        borderaxespad=0, fontsize=9, handlelength=1.4)
    ax.set_xticks(positions, [f"{m['display']}\n(n = {m['successful']:,})" for m in metrics], fontsize=9)
    ax.tick_params(axis="both", length=0, pad=7)
    ax.set_ylabel("Phishing precision / recall (%)", labelpad=9)
    ax.set_ylim(0, 111)
    ax.yaxis.set_major_locator(MultipleLocator(20))
    ax.yaxis.set_major_formatter(PercentFormatter(xmax=100, decimals=0))
    ax.grid(axis="y", color="#E3E8EC", linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)
    fig.text(0.09, 0.045,
             "Positive class: phishing (label 1). Metrics use successful analyses only; n is shown for each method.",
             fontsize=8, color="#536171")
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for text in [ax.yaxis.label, *ax.get_xticklabels(), *ax.get_yticklabels(),
                 *ax.texts, *fig.texts, *legend.get_texts()]:
        box = text.get_window_extent(renderer)
        if box.x0 < 0 or box.y0 < 0 or box.x1 > fig.bbox.width or box.y1 > fig.bbox.height:
            raise ValueError(f"Figure text falls outside the canvas: {text.get_text()!r}")
    stem = output / "figure2_precision_recall"
    fig.savefig(stem.with_suffix(".png"), dpi=300, facecolor="white")
    fig.savefig(stem.with_suffix(".pdf"), facecolor="white")
    plt.close(fig)

    fields = [key for key in metrics[0] if key != "display"]
    with (output / "figure2_metrics.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(metrics)
    caption = (
        f"Figure 2. Phishing-class precision and recall for the TF-IDF logistic regression baseline "
        f"and five local LLMs on the same test set ({len(labels):,} emails: {sum(labels.values()):,} "
        f"phishing and {len(labels) - sum(labels.values()):,} legitimate). Precision = TP / (TP + FP), "
        "and recall = TP / (TP + FN), with phishing as the positive class (label 1). Metrics are "
        "calculated separately on each method's successful analyses; n denotes this number. Failed "
        "analyses are excluded, so the evaluated subsets differ slightly between methods. High recall "
        "alone does not imply high precision. These are single-run point estimates; repeated-run "
        "variability was not measured.\n"
    )
    (output / "figure2_caption.txt").write_text(caption, encoding="utf-8")
    for metric in metrics:
        print(f"{metric['model']}: precision={metric['phishing_precision']:.2%}; "
              f"recall={metric['phishing_recall']:.2%}; successful={metric['successful']}; "
              f"failed={metric['failed']}")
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
        add_precision_recall(metrics)
        render(metrics, labels, args.output_dir)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"Cannot create Figure 2: {exc}\n")


if __name__ == "__main__":
    main()

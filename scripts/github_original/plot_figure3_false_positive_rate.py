"""Create Figure 3: false-positive rates for six phishing detection methods.

Run from the project directory:
    uv run --locked --group plotting python scripts/plot_figure3_false_positive_rate.py --results-dir outputs

Keep plot_figure1_f1.py alongside this script for shared validation and counts.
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


def add_false_positive_rates(metrics: list[dict]) -> None:
    for metric in metrics:
        legitimate_successful = metric["tn"] + metric["fp"]
        if not legitimate_successful:
            raise ValueError(f"False-positive rate is undefined for {metric['model']}")
        metric["legitimate_successful"] = legitimate_successful
        metric["false_positive_rate"] = metric["fp"] / legitimate_successful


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
    fig.text(0.09, 0.94, "False-Positive Rate by Method", fontsize=16, weight="bold")
    fig.text(0.09, 0.885,
             f"Test set: {len(labels):,} emails  |  {sum(labels.values()):,} phishing; "
             f"{len(labels) - sum(labels.values()):,} legitimate", fontsize=10, color="#536171")
    values = [metric["false_positive_rate"] * 100 for metric in metrics]
    bars = ax.bar(range(len(metrics)), values, width=0.59,
                  color=["#C66B26"] + ["#347CA6"] * 5, zorder=3)
    for bar, value in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width() / 2, value + 1.7,
                f"{value:.2f}%", ha="center", va="bottom", fontsize=11, weight="bold")
    ax.set_xticks(range(len(metrics)),
                  [f"{metric['display']}\n(n = {metric['legitimate_successful']:,})"
                   for metric in metrics], fontsize=9)
    ax.tick_params(axis="both", length=0, pad=7)
    ax.set_ylabel("False-positive rate (%)", labelpad=9)
    ax.set_ylim(0, 107)
    ax.yaxis.set_major_locator(MultipleLocator(20))
    ax.yaxis.set_major_formatter(PercentFormatter(xmax=100, decimals=0))
    ax.grid(axis="y", color="#E3E8EC", linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)
    fig.text(0.09, 0.045,
             "Lower is better. n = successfully processed legitimate emails; failed analyses are excluded.",
             fontsize=8.5, color="#536171")
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for text in [ax.yaxis.label, *ax.get_xticklabels(), *ax.get_yticklabels(), *ax.texts, *fig.texts]:
        if text.get_visible() and text.get_text():
            box = text.get_window_extent(renderer)
            if box.x0 < 0 or box.y0 < 0 or box.x1 > fig.bbox.width or box.y1 > fig.bbox.height:
                raise ValueError(f"Figure text falls outside the canvas: {text.get_text()!r}")
    stem = output / "figure3_false_positive_rate"
    fig.savefig(stem.with_suffix(".png"), dpi=300, facecolor="white")
    fig.savefig(stem.with_suffix(".pdf"), facecolor="white")
    plt.close(fig)

    fields = [key for key in metrics[0] if key != "display"]
    with (output / "figure3_metrics.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(metrics)
    caption = (
        f"Figure 3. False-positive rates for the TF-IDF logistic regression baseline and five local "
        f"LLMs on the same test set ({len(labels):,} emails: {sum(labels.values()):,} phishing and "
        f"{len(labels) - sum(labels.values()):,} legitimate). FPR = FP / (FP + TN), where a false "
        "positive is a legitimate email incorrectly classified as phishing. Lower values indicate fewer "
        "false alarms among successfully processed legitimate emails. The n below each method denotes "
        "its number of successfully processed legitimate emails (FP + TN), rather than all successful "
        "analyses. Failed analyses are excluded, so the evaluated subsets differ slightly between "
        "methods. These are single-run point estimates; repeated-run variability was not measured.\n"
    )
    (output / "figure3_caption.txt").write_text(caption, encoding="utf-8")
    for metric in metrics:
        print(f"{metric['model']}: FPR={metric['false_positive_rate']:.2%}; "
              f"FP={metric['fp']}; legitimate successful={metric['legitimate_successful']}; "
              f"all failed={metric['failed']}")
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
        add_false_positive_rates(metrics)
        render(metrics, labels, args.output_dir)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"Cannot create Figure 3: {exc}\n")


if __name__ == "__main__":
    main()

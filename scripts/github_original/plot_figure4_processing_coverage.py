"""Create Figure 4: successful and failed processing across six methods.

Run from the project directory:
    uv run --locked --group plotting python scripts/plot_figure4_processing_coverage.py --results-dir outputs

Keep plot_figure1_f1.py alongside this script for shared input validation.
Only saved results are read; no models are run.
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

from plot_figure1_f1 import PROJECT_ROOT, read_metrics


def add_coverage(metrics: list[dict]) -> None:
    for metric in metrics:
        if not metric["total"] or metric["successful"] + metric["failed"] != metric["total"]:
            raise ValueError(f"Inconsistent processing counts for {metric['model']}")
        metric["processing_coverage"] = metric["successful"] / metric["total"]
        metric["failure_rate"] = metric["failed"] / metric["total"]


def render(metrics: list[dict], labels: dict[int, int], output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.spines.left": False, "axes.edgecolor": "#BDC5CD",
        "text.color": "#202B36", "axes.labelcolor": "#202B36",
        "xtick.color": "#536171", "ytick.color": "#202B36",
        "pdf.fonttype": 42, "ps.fonttype": 42,
    })
    fig, ax = plt.subplots(figsize=(8.4, 4.8), facecolor="white")
    fig.subplots_adjust(left=0.28, right=0.88, bottom=0.19, top=0.75)
    fig.text(0.09, 0.94, "Processing Coverage by Method", fontsize=16, weight="bold")
    fig.text(0.09, 0.885,
             f"Test set: {len(labels):,} emails per method  |  All attempted emails included",
             fontsize=10, color="#536171")
    positions = list(range(len(metrics)))
    coverage = [metric["processing_coverage"] * 100 for metric in metrics]
    failures = [metric["failure_rate"] * 100 for metric in metrics]
    successful_bars = ax.barh(positions, coverage, height=0.64,
                              color="#347CA6", label="Successful", zorder=3)
    failed_bars = ax.barh(positions, failures, left=coverage, height=0.64,
                          color="#C66B26", label="Failed", zorder=3)
    legend = fig.legend(handles=[successful_bars, failed_bars], loc="upper left",
                        bbox_to_anchor=(0.09, 0.835), frameon=False, ncol=2,
                        borderaxespad=0, fontsize=9, handlelength=1.4)
    for position, metric, value in zip(positions, metrics, coverage):
        ax.text(value / 2, position,
                f"{value:.2f}%  ({metric['successful']:,} / {metric['total']:,})",
                ha="center", va="center", fontsize=9, weight="bold", color="white")
        ax.text(1.045, position, f"{metric['failed']:,}",
                transform=ax.get_yaxis_transform(), ha="center", va="center", fontsize=10)
    ax.text(1.045, 1.03, "Failed\ncount", transform=ax.transAxes,
            ha="center", va="bottom", fontsize=8.5, color="#536171")
    ax.set_yticks(positions, [metric["display"] for metric in metrics], fontsize=9)
    ax.set_ylim(len(metrics) - 0.5, -0.5)
    ax.set_xlim(0, 100)
    ax.set_xticks(range(0, 101, 20))
    ax.xaxis.set_major_formatter(PercentFormatter(xmax=100, decimals=0))
    ax.tick_params(axis="both", length=0, pad=7)
    ax.set_xlabel("Share of all test emails (%)", labelpad=8)
    ax.grid(axis="x", color="#E3E8EC", linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)
    fig.text(0.09, 0.035,
             "Successful processing means a valid prediction; the prediction may still be incorrect.",
             fontsize=8.5, color="#536171")
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for text in [ax.xaxis.label, *ax.get_xticklabels(), *ax.get_yticklabels(),
                 *ax.texts, *fig.texts, *legend.get_texts()]:
        if text.get_visible() and text.get_text():
            box = text.get_window_extent(renderer)
            if box.x0 < 0 or box.y0 < 0 or box.x1 > fig.bbox.width or box.y1 > fig.bbox.height:
                raise ValueError(f"Figure text falls outside the canvas: {text.get_text()!r}")
    stem = output / "figure4_processing_coverage"
    fig.savefig(stem.with_suffix(".png"), dpi=300, facecolor="white")
    fig.savefig(stem.with_suffix(".pdf"), facecolor="white")
    plt.close(fig)

    fields = [key for key in metrics[0] if key != "display"]
    with (output / "figure4_metrics.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(metrics)
    caption = (
        f"Figure 4. Processing coverage of the TF-IDF logistic regression baseline and five local "
        f"LLMs on the same {len(labels):,}-email test set. Each horizontal bar includes all attempted "
        "emails and sums to 100%. Blue denotes successfully processed emails and orange denotes "
        "failed analyses. Labels inside the blue segments show coverage (successful / total) and "
        "the corresponding counts; the right-hand column reports failure counts. A successful "
        "analysis is one with a valid saved prediction, irrespective of classification correctness. "
        "Coverage measures processing reliability, not accuracy. These are single-run observations; "
        "repeated-run variability was not measured.\n"
    )
    (output / "figure4_caption.txt").write_text(caption, encoding="utf-8")
    for metric in metrics:
        print(f"{metric['model']}: coverage={metric['processing_coverage']:.2%}; "
              f"successful={metric['successful']}; failed={metric['failed']}; total={metric['total']}")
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
        add_coverage(metrics)
        render(metrics, labels, args.output_dir)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"Cannot create Figure 4: {exc}\n")


if __name__ == "__main__":
    main()

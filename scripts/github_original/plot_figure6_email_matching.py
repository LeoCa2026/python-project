"""Create Figure 6: email-level evidence matching for five local LLMs.

Run from the project directory:
    uv run --locked --group plotting python scripts/plot_figure6_email_matching.py --results-dir outputs

Keep plot_figure1_f1.py and plot_figure5_quote_matching.py alongside this script.
Only saved results and exact-match flags are read; no models are run.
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
from matplotlib.ticker import PercentFormatter

from plot_figure1_f1 import PROJECT_ROOT
from plot_figure5_quote_matching import read_evidence_metrics


def read_email_metrics(directory: Path) -> tuple[list[dict], dict[int, int]]:
    metrics, labels = read_evidence_metrics(directory)
    for metric in metrics:
        raw = (directory / metric["source_file"]).read_bytes()
        if hashlib.sha256(raw).hexdigest() != metric["source_sha256"]:
            raise ValueError(f"Source changed during reading: {metric['source_file']}")
        data = json.loads(raw.decode("utf-8-sig"))
        matched_emails = nonmatching_only_emails = empty_evidence_emails = 0
        for record in data["results"]:
            if record["status"] != "ok":
                continue
            if not record["evidence"]:
                empty_evidence_emails += 1
            elif any(quote["found_in_email"] for quote in record["evidence"]):
                matched_emails += 1
            else:
                nonmatching_only_emails += 1
        total = matched_emails + nonmatching_only_emails + empty_evidence_emails
        if not total or total != metric["successful"]:
            raise ValueError(f"Email evidence counts disagree with successful total: {metric['source_file']}")
        metric.update(matched_emails=matched_emails,
                      nonmatching_only_emails=nonmatching_only_emails,
                      empty_evidence_emails=empty_evidence_emails,
                      email_matching_rate=matched_emails / total)
    return metrics, labels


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
    fig.text(0.09, 0.94, "Email-Level Evidence Matching by Model", fontsize=15, weight="bold")
    fig.text(0.09, 0.885, "Unit: email  |  At least one exact-match quotation",
             fontsize=10, color="#536171")
    values = [metric["email_matching_rate"] * 100 for metric in metrics]
    bars = ax.bar(range(len(metrics)), values, width=0.59, color="#347CA6", zorder=3)
    for bar, value in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width() / 2, value + 1.7,
                f"{value:.2f}%", ha="center", va="bottom", fontsize=11, weight="bold")
    ax.set_xticks(range(len(metrics)),
                  [f"{metric['display']}\n(n = {metric['successful']:,})" for metric in metrics], fontsize=9)
    ax.tick_params(axis="both", length=0, pad=7)
    ax.set_ylabel("Emails with a matched quotation (%)", labelpad=9)
    ax.set_ylim(0, 107)
    ax.set_yticks(range(0, 101, 20))
    ax.yaxis.set_major_formatter(PercentFormatter(xmax=100, decimals=0))
    ax.grid(axis="y", color="#E3E8EC", linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)
    fig.text(0.09, 0.045,
             "n = successful analyses, including empty evidence lists. Based on saved exact-match flags.",
             fontsize=8.5, color="#536171")
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for text in [ax.yaxis.label, *ax.get_xticklabels(), *ax.get_yticklabels(), *ax.texts, *fig.texts]:
        if text.get_visible() and text.get_text():
            box = text.get_window_extent(renderer)
            if box.x0 < 0 or box.y0 < 0 or box.x1 > fig.bbox.width or box.y1 > fig.bbox.height:
                raise ValueError(f"Figure text falls outside the canvas: {text.get_text()!r}")
    stem = output / "figure6_email_matching"
    fig.savefig(stem.with_suffix(".png"), dpi=300, facecolor="white")
    fig.savefig(stem.with_suffix(".pdf"), facecolor="white")
    plt.close(fig)

    fields = [key for key in metrics[0] if key != "display"]
    with (output / "figure6_metrics.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(metrics)
    caption = (
        f"Figure 6. Email-level evidence matching rates for five local LLMs evaluated on the same "
        f"{len(labels):,}-email test set. Each rate is the number of successfully processed emails "
        "with at least one quotation marked found_in_email = true divided by all successfully "
        "processed emails (n). Each email contributes at most once to the numerator, irrespective "
        "of the number of matching quotations. Empty evidence lists and lists with no matching "
        "quotations remain in the denominator; failed analyses are excluded. The plotting script "
        "uses the saved exact, case-sensitive substring-match flags rather than rechecking email "
        "bodies. This differs from Figure 5, whose unit is an individual quotation. The baseline "
        "is omitted because it does not generate quotations. This metric describes evidence "
        "coverage, not classification accuracy or semantic support. An empty evidence list can "
        "be appropriate, especially for legitimate emails. These are single-run observations.\n"
    )
    (output / "figure6_caption.txt").write_text(caption, encoding="utf-8")
    for metric in metrics:
        print(f"{metric['model']}: email matching={metric['email_matching_rate']:.2%}; "
              f"matched emails={metric['matched_emails']}/{metric['successful']}; "
              f"nonmatching only={metric['nonmatching_only_emails']}; "
              f"empty evidence={metric['empty_evidence_emails']}")
    print(f"Figure and supporting files saved to: {output}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", type=Path, required=True,
                        help="Directory containing the six original test-result JSON files.")
    parser.add_argument("--output-dir", type=Path, default=PROJECT_ROOT / "outputs" / "figures",
                        help="Figure destination (default: project outputs/figures).")
    args = parser.parse_args()
    try:
        metrics, labels = read_email_metrics(args.results_dir)
        render(metrics, labels, args.output_dir)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"Cannot create Figure 6: {exc}\n")


if __name__ == "__main__":
    main()

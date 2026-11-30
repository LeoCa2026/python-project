"""Create Figure 5: quotation-level verbatim matching for five local LLMs.

Run from the project directory:
    uv run --locked --group plotting python scripts/plot_figure5_quote_matching.py --results-dir outputs

Keep plot_figure1_f1.py alongside this script for shared result validation.
Matching uses saved found_in_email flags, not a new check against email bodies.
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

from plot_figure1_f1 import PROJECT_ROOT, read_metrics


def read_evidence_metrics(directory: Path) -> tuple[list[dict], dict[int, int]]:
    metrics, labels = read_metrics(directory)
    llm_metrics = metrics[1:]
    for metric in llm_metrics:
        raw = (directory / metric["source_file"]).read_bytes()
        if hashlib.sha256(raw).hexdigest() != metric["source_sha256"]:
            raise ValueError(f"Source changed during reading: {metric['source_file']}")
        data = json.loads(raw.decode("utf-8-sig"))
        total_quotes = matched_quotes = 0
        for record in data["results"]:
            if record["status"] != "ok":
                continue
            evidence = record.get("evidence")
            if not isinstance(evidence, list) or len(evidence) > 3:
                raise ValueError(f"Invalid evidence list: {metric['source_file']}, row {record['row']}")
            for quote in evidence:
                if (not isinstance(quote, dict) or not isinstance(quote.get("quote"), str)
                        or not quote["quote"].strip() or type(quote.get("found_in_email")) is not bool):
                    raise ValueError(f"Invalid saved quotation: {metric['source_file']}, row {record['row']}")
                total_quotes += 1
                matched_quotes += int(quote["found_in_email"])
        if not total_quotes:
            raise ValueError(f"Quotation matching rate is undefined: {metric['source_file']}")
        unmatched_quotes = total_quotes - matched_quotes
        if data["summary"]["invalid_evidence_quotes"] != unmatched_quotes:
            raise ValueError(f"Quote summary disagrees with records: {metric['source_file']}")
        metric.update(total_quotes=total_quotes, matched_quotes=matched_quotes,
                      unmatched_quotes=unmatched_quotes,
                      quote_matching_rate=matched_quotes / total_quotes,
                      quote_nonmatching_rate=unmatched_quotes / total_quotes)
    return llm_metrics, labels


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
    fig.subplots_adjust(left=0.24, right=0.87, bottom=0.19, top=0.75)
    fig.text(0.09, 0.94, "Verbatim Quote Matching by Model", fontsize=16, weight="bold")
    fig.text(0.09, 0.885, "Unit: evidence quotation  |  Successful analyses only",
             fontsize=10, color="#536171")
    positions = list(range(len(metrics)))
    matched = [metric["quote_matching_rate"] * 100 for metric in metrics]
    unmatched = [metric["quote_nonmatching_rate"] * 100 for metric in metrics]
    matched_bars = ax.barh(positions, matched, height=0.62,
                           color="#347CA6", label="Exact match", zorder=3)
    unmatched_bars = ax.barh(positions, unmatched, left=matched, height=0.62,
                             color="#C66B26", label="No exact match", zorder=3)
    legend = fig.legend(handles=[matched_bars, unmatched_bars], loc="upper left",
                        bbox_to_anchor=(0.09, 0.835), frameon=False, ncol=2,
                        borderaxespad=0, fontsize=9, handlelength=1.4)
    for position, metric, match, nonmatch in zip(positions, metrics, matched, unmatched):
        for x, value in ((match / 2, match), (match + nonmatch / 2, nonmatch)):
            ax.text(x, position, f"{value:.2f}%", ha="center", va="center",
                    fontsize=10, weight="bold", color="white")
        ax.text(1.07, position, f"{metric['total_quotes']:,}",
                transform=ax.get_yaxis_transform(), ha="center", va="center", fontsize=10)
    ax.text(1.07, 1.03, "Quotes\n(total)", transform=ax.transAxes,
            ha="center", va="bottom", fontsize=8.5, color="#536171")
    ax.set_yticks(positions, [metric["display"] for metric in metrics], fontsize=9)
    ax.set_ylim(len(metrics) - 0.5, -0.5)
    ax.set_xlim(0, 100)
    ax.set_xticks(range(0, 101, 20))
    ax.xaxis.set_major_formatter(PercentFormatter(xmax=100, decimals=0))
    ax.tick_params(axis="both", length=0, pad=7)
    ax.set_xlabel("Share of evidence quotations (%)", labelpad=8)
    ax.grid(axis="x", color="#E3E8EC", linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)
    fig.text(0.09, 0.035,
             "Based on saved exact-match flags. Matching text does not establish support for the prediction.",
             fontsize=8, color="#536171")
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for text in [ax.xaxis.label, *ax.get_xticklabels(), *ax.get_yticklabels(),
                 *ax.texts, *fig.texts, *legend.get_texts()]:
        if text.get_visible() and text.get_text():
            box = text.get_window_extent(renderer)
            if box.x0 < 0 or box.y0 < 0 or box.x1 > fig.bbox.width or box.y1 > fig.bbox.height:
                raise ValueError(f"Figure text falls outside the canvas: {text.get_text()!r}")
    stem = output / "figure5_quote_matching"
    fig.savefig(stem.with_suffix(".png"), dpi=300, facecolor="white")
    fig.savefig(stem.with_suffix(".pdf"), facecolor="white")
    plt.close(fig)

    fields = [key for key in metrics[0] if key != "display"]
    with (output / "figure5_metrics.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(metrics)
    caption = (
        f"Figure 5. Quotation-level verbatim matching rates for five local LLMs evaluated on the same "
        f"{len(labels):,}-email test set. For each model, the matching rate is the number of evidence "
        "quotations with saved found_in_email = true divided by all evidence quotations in successful "
        "analyses. Blue and orange segments denote exact matches and nonmatches, respectively; each "
        "bar sums to 100%, and the right-hand column gives its quotation denominator. The original "
        "detector checked exact, case-sensitive substring presence in the input email; the plot reads "
        "these saved flags rather than rechecking the email bodies. Failed analyses and empty evidence "
        "lists contribute no quotations. Models therefore have different quotation denominators. The "
        "TF-IDF baseline is omitted because it does not generate quotations. Text presence does not "
        "establish semantic support for a prediction, and a nonmatch alone does not establish "
        "hallucination. These are single-run observations.\n"
    )
    (output / "figure5_caption.txt").write_text(caption, encoding="utf-8")
    for metric in metrics:
        print(f"{metric['model']}: matching={metric['quote_matching_rate']:.2%}; "
              f"matched={metric['matched_quotes']}; unmatched={metric['unmatched_quotes']}; "
              f"total quotes={metric['total_quotes']}")
    print(f"Figure and supporting files saved to: {output}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", type=Path, required=True,
                        help="Directory containing the six original test-result JSON files.")
    parser.add_argument("--output-dir", type=Path, default=PROJECT_ROOT / "outputs" / "figures",
                        help="Figure destination (default: project outputs/figures).")
    args = parser.parse_args()
    try:
        metrics, labels = read_evidence_metrics(args.results_dir)
        render(metrics, labels, args.output_dir)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"Cannot create Figure 5: {exc}\n")


if __name__ == "__main__":
    main()

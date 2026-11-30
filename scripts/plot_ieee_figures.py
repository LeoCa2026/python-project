"""Regenerate six IEEE single-column figures from published aggregate CSVs.

Run from repository root: python scripts/plot_ieee_figures.py
Requires matplotlib and pymupdf. CSV snapshots retain every original field,
row, and precision; plots use unrounded values with rounded display labels.
The original per-email JSON files are not in the public repository. This
regenerates published aggregates, not independent experiment verification.
Source SHA256 fields identify unavailable JSONs and cannot be reverified here.
No uncertainty estimates are invented. Captions are supplied separately.
TF-IDF + LR means TF-IDF + Logistic Regression. Qwen's full Instruct version
and quantization are retained in the CSV and Table II. n denotes the metric's
denominator; coverage labels give successful and failed counts instead.
"""

from pathlib import Path
import csv
import hashlib
import math
import shutil

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.text import Text
import pymupdf

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOTS = Path(__file__).resolve().parent / "metrics"
OUT = ROOT / "latex_source/figures"
PUBLIC = ROOT / "outputs/figures"
PREVIEW = ROOT / "outputs/ieee_previews"
NAMES = ["phishing_f1", "precision_recall", "false_positive_rate",
         "processing_coverage", "quote_matching", "email_matching"]
CAPTIONS = [
    "Phishing-class F1 on each method's successful predictions; n is the number scored. All methods attempted the same 3,365 emails.",
    "Phishing precision (solid) and recall (hatched). Failed analyses are excluded; n is each method's number of valid predictions.",
    "False-positive rate, FP/(FP+TN). Here n counts successfully processed legitimate emails. Lower values mean fewer false alerts.",
    "Processing coverage on 3,365 attempted emails. Labels s and f give successful and failed counts; hatching marks failures. Coverage is not accuracy.",
    "Quotation-level verbatim matching. Solid and hatched bars show matches and nonmatches; n counts returned quotations in successful analyses. Empty lists contribute no quotations.",
    "Email-level matching: the share of successful analyses (n) with at least one matching quotation. Empty evidence lists remain in the denominator. Text presence does not establish semantic support.",
]
LABELS = {
    "TF-IDF + Logistic Regression": "TF-IDF + LR",
    "qwen3:1.7b": "Qwen3 1.7B",
    "qwen3:4b-instruct-2507-q4_K_M": "Qwen3 4B Instruct",
    "llama3.2:3b": "Llama 3.2 3B",
    "phi4-mini:3.8b": "Phi-4 Mini 3.8B",
    "gemma3:4b": "Gemma 3 4B",
}
COLORS = dict(zip(LABELS, ["#555555", "#0072B2", "#D55E00", "#009E73", "#8B5099", "#946B00"]))
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.stretch": "condensed",
    "font.size": 10, "axes.labelsize": 10, "xtick.labelsize": 10,
    "ytick.labelsize": 10, "legend.fontsize": 10,
    "pdf.fonttype": 42, "ps.fonttype": 42, "axes.linewidth": .6,
    "hatch.linewidth": .5, "savefig.bbox": None,
})


def read_and_validate(log):
    datasets = []
    common = {}
    checked = 0
    for number in range(1, 7):
        path = SNAPSHOTS / f"figure{number}_metrics.csv"
        original = ROOT.parent / "reference_repo/outputs/figures" / path.name
        if original.exists():
            assert original.read_bytes() == path.read_bytes(), path
        log.append(f"{path.name}: SHA256 {hashlib.sha256(path.read_bytes()).hexdigest()}")
        with path.open(newline="", encoding="utf-8-sig") as stream:
            rows = list(csv.DictReader(stream))
        assert len(rows) == (6 if number < 5 else 5)
        assert len({r['model'] for r in rows}) == len(rows)
        for row in rows:
            # Cross-figure shared columns must also be identical.
            prior = common.setdefault(row["model"], {})
            for key, value in row.items():
                if key in prior:
                    assert prior[key] == value, (number, row["model"], key)
                prior[key] = value
            v = {k: float(x) for k, x in row.items()
                 if k not in ("model", "source_file", "source_sha256")}
            assert v["total"] == v["successful"] + v["failed"] == 3365
            assert sum(v[k] for k in ("tn", "fp", "fn", "tp")) == v["successful"]
            tp, fp, fn, tn = (v[k] for k in ("tp", "fp", "fn", "tn"))
            expected = {"phishing_f1": 2*tp/(2*tp+fp+fn),
                        "phishing_precision": tp/(tp+fp),
                        "phishing_recall": tp/(tp+fn),
                        "false_positive_rate": fp/(fp+tn),
                        "legitimate_successful": fp+tn,
                        "processing_coverage": v["successful"]/v["total"],
                        "failure_rate": v["failed"]/v["total"]}
            if "total_quotes" in v:
                assert v["total_quotes"] == v["matched_quotes"] + v["unmatched_quotes"]
                expected.update(quote_matching_rate=v["matched_quotes"]/v["total_quotes"],
                                quote_nonmatching_rate=v["unmatched_quotes"]/v["total_quotes"])
            if "matched_emails" in v:
                assert v["successful"] == sum(v[k] for k in
                    ("matched_emails", "nonmatching_only_emails", "empty_evidence_emails"))
                expected["email_matching_rate"] = v["matched_emails"]/v["successful"]
            for key, value in expected.items():
                if key in v:
                    assert math.isclose(v[key], value, rel_tol=1e-12, abs_tol=1e-14), (row, key)
                    checked += 1
        datasets.append(rows)
    log.append(f"PASS: {checked} metric/denominator formulas; count partitions; cross-figure consistency; all 34 rows.")
    return datasets


def make_axes(rows, number):
    height = 2.6 if number in (2, 5) else 2.3
    fig, ax = plt.subplots(figsize=(3.5, height), dpi=150)
    grouped = number in (2, 5)
    fig.subplots_adjust(left=.445, right=.94, bottom=.19,
                        top=.87 if grouped else .97)
    labels = []
    for r in rows:
        if number == 4:
            extra = f"s={int(r['successful']):,}; f={int(r['failed'])}"
        else:
            key = "legitimate_successful" if number == 3 else "total_quotes" if number == 5 else "successful"
            extra = f"n={int(r[key]):,}"
        labels.append(LABELS[r["model"]] + "\n" + extra)
    # Allocate more space to the versioned Qwen label.
    positions, cursor = [], 0
    for label in labels:
        extent = 1.3 if label.count("\n") == 2 else 1.0
        positions.append(cursor + extent/2)
        cursor += extent
    ax.set_yticks(positions, labels, linespacing=1.02)
    ax.set_ylim(cursor+.03, -.03)
    ax.set_xlim(0, 100)
    ax.set_xticks([0, 50, 100])
    ax.tick_params(axis="y", length=0, pad=5)
    ax.tick_params(axis="x", length=3, pad=3)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis="x", color="#dddddd", linewidth=.5)
    return fig, ax, positions


def bar(ax, y, value, color, height=.54, hatch=None, decimals=1):
    ax.barh(y, value, height=height, color=color if hatch is None else "white",
            edgecolor=color, linewidth=.7, hatch=hatch, zorder=3)
    inside = value >= 42
    ax.text(value-2 if inside else value+2, y, f"{value:.{decimals}f}%",
            va="center", ha="right" if inside else "left",
            color="white" if inside and hatch is None else "black", zorder=4,
            bbox=dict(facecolor="white", edgecolor="none", pad=.1) if hatch else None)


def render(number, rows, log):
    fig, ax, ys = make_axes(rows, number)
    if number in (2, 5):
        keys = ("phishing_precision", "phishing_recall") if number == 2 else ("quote_matching_rate", "quote_nonmatching_rate")
        names = ("Precision", "Recall") if number == 2 else ("Exact match", "No exact match")
        fig.legend(handles=[Patch(facecolor="#666666", label=names[0]),
                            Patch(facecolor="white", edgecolor="#666666", hatch="////", label=names[1])],
                   loc="upper center", bbox_to_anchor=(.5, 1.0), ncol=2,
                   frameon=False, handlelength=1.1, handletextpad=.4, columnspacing=.8)
        for r, y in zip(rows, ys):
            for key, offset, hatch in zip(keys, [-.24, .24], [None, "////"]):
                bar(ax, y+offset, 100*float(r[key]), COLORS[r["model"]], .43, hatch)
        ax.set_xlabel("Phishing-class score (%)" if number == 2 else "Evidence quotations (%)", labelpad=5)
    else:
        key, label = {
            1: ("phishing_f1", "Phishing F1 (%)"),
            3: ("false_positive_rate", "False-positive rate (%)"),
            4: ("processing_coverage", "Processing coverage (%)"),
            6: ("email_matching_rate", "Emails with a match (%)"),
        }[number]
        for r, y in zip(rows, ys):
            value = 100*float(r[key])
            if number == 4:
                ax.barh(y, 100*float(r["failure_rate"]), left=value, height=.54,
                        facecolor="white", edgecolor=COLORS[r["model"]], hatch="////", linewidth=.7)
            bar(ax, y, value, COLORS[r["model"]], decimals=2 if number in (3, 4) else 1)
        ax.set_xlabel(label, labelpad=5)
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    boxes = []
    for text in fig.findobj(Text):
        if not text.get_visible() or not text.get_text():
            continue
        box = text.get_window_extent(renderer)
        assert box.x0 >= 0 and box.y0 >= 0 and box.x1 <= fig.bbox.width and box.y1 <= fig.bbox.height, text.get_text()
        assert text.get_fontsize() >= 10
        boxes.append((text.get_text(), box))
    # Catch text collisions as well as clipping (ignore invisible duplicate tick labels).
    for i, (a, boxa) in enumerate(boxes):
        for b, boxb in boxes[i+1:]:
            assert not boxa.overlaps(boxb), (a, b)
    stem = f"figure{number}_{NAMES[number-1]}"
    target = OUT / f"{stem}.pdf"
    fig.savefig(target, metadata={"Title": label if number not in (2, 5) else names[0]+" and "+names[1],
                                 "Creator": "Matplotlib; published aggregate CSV snapshots"})
    shutil.copy2(target, PUBLIC / target.name)
    plt.close(fig)
    with pymupdf.open(target) as doc:
        assert len(doc) == 1
        page = doc[0]
        assert abs(page.rect.width-252) < .001
        expected_height = 187.2 if number in (2, 5) else 165.6
        assert abs(page.rect.height-expected_height) < .001
        spans = [s for block in page.get_text("dict")["blocks"] if "lines" in block
                 for line in block["lines"] for s in line["spans"]]
        smallest = min(s["size"] for s in spans)
        assert smallest >= 10-.001
        assert not page.get_images(), "Unexpected raster image"
        assert page.get_drawings(), "No vector drawing content"
        for s in spans:
            assert page.rect.contains(pymupdf.Rect(s["bbox"])), s
        page.get_pixmap(matrix=pymupdf.Matrix(2, 2), alpha=False).save(PREVIEW / f"{stem}.png")
        shutil.copy2(PREVIEW / f"{stem}.png", PUBLIC / f"{stem}.png")
        log.append(f"{stem}.pdf: {page.rect.width/72:.3f} x {page.rect.height/72:.3f} in; min font {smallest:.2f} PDF pt; vector; no clipped/overlapping text.")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    PUBLIC.mkdir(parents=True, exist_ok=True)
    PREVIEW.mkdir(parents=True, exist_ok=True)
    log = ["Validation of published aggregate snapshots (not independent experiment verification).",
           "Per-email source JSONs are absent from the public repository; their hashes cannot be verified.",
           "Formulas: F1=2TP/(2TP+FP+FN); P=TP/(TP+FP); R=TP/(TP+FN); FPR=FP/(FP+TN).",
           "Coverage=successful/total; failure=failed/total; quote match=matched/total quotes; email match=matched emails/successful.",
           "All figures use 0-100% axes and unrounded CSV rates; only display labels are rounded.",
           "Caption changes: model colors are consistent; solid/hatched grouped bars in Figs 2 and 5;",
           "Fig 4 s/f labels are successful/failed counts; hatched remainder denotes failures.",
           "n appears beside model labels, not in a right-hand column. No uncertainty estimates."]
    data = read_and_validate(log)
    for number, rows in enumerate(data, 1):
        render(number, rows, log)
        (PUBLIC / f"figure{number}_caption.txt").write_text(CAPTIONS[number-1]+"\n", encoding="utf-8")
        shutil.copy2(SNAPSHOTS / f"figure{number}_metrics.csv", PUBLIC / f"figure{number}_metrics.csv")
    (PREVIEW / "validation.txt").write_text("\n".join(log)+"\n", encoding="utf-8")
    print("\n".join(log))


if __name__ == "__main__":
    main()

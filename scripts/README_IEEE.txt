IEEE figure regeneration

From the repository root:
  python -m pip install -r scripts/requirements.txt
  python scripts/plot_ieee_figures.py
  python scripts/architecture_figures.py

plot_ieee_figures.py reads the six unchanged CSV snapshots in scripts/metrics.
It validates 95 aggregate formulas and writes the six vector PDFs used by LaTeX.
PNG previews and a validation log are written to outputs/ieee_previews.
The script uses matplotlib and checks text bounding boxes and minimum font size.

These CSVs are the published aggregates from LeoCa2026/python-project. The six
per-email result JSONs referenced by the original plotting scripts are absent
from the public repository. Replotting CSVs does NOT independently reproduce
inference, common-set F1, or exact quotation checks. No experiment was rerun.

architecture_figures.py transcribes and reflows the existing diagrams:
https://www.figma.com/file/Ozv37gsppBMaej5wLFoKeD/Phishing-Detection-Benchmark-Architecture
https://www.figma.com/file/5BZk5NNa18XAU49hSt9He0/Local-LLM-and-Quotation-Verification-Architecture
Component meanings and connector directions are preserved; labels are shortened
for the compact layout (e.g. Labels = predicted labels, Text + quotes = original
text and quotations). This includes outgoing "Reads"
arrows denoting component access to a data store, not data transport direction.
Original Figma vector exports are retained in latex_source/figures.

Actual plot numbers in the paper are Fig. 3-8; the original data-figure filenames
remain figure1-figure6 to preserve their mapping to the repository's scripts.

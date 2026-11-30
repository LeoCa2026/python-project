# Evaluation figures

`plot_figure1_f1.py` uses matplotlib to generate Figure 1 from six completed
test-result JSON files. It reads the saved predictions without running Ollama
or training the baseline. The Markdown result files are not required.

From the project directory, run the following in PowerShell, replacing the
results directory with the location of your six JSON files:

```powershell
uv run --locked --group plotting python scripts/plot_figure1_f1.py --results-dir "D:\path\to\results"
```

The required filenames are:

- `baseline_test_results.json`
- `test_qwen17b_results.json`
- `test_qwen4b_results.json`
- `test_llama32_results.json`
- `test_phi4mini_results.json`
- `test_gemma3_results.json`

Outputs are saved in `outputs/figures/` by default:

- `figure1_phishing_f1.png`: 300 dpi image for the report.
- `figure1_phishing_f1.pdf`: vector version of the same plot.
- `figure1_caption.txt`: English figure caption.
- `figure1_metrics.csv`: calculated counts, F1 scores, and source SHA-256 hashes.

Use `--output-dir PATH` to choose another destination. The script checks model
identities, common evaluation row IDs and labels, processing counts, and saved
correctness flags. It recalculates phishing-class F1 from successful predictions:
`2 * TP / (2 * TP + FP + FN)`. Failed requests are excluded from F1 and remain
visible through the per-method sample sizes and the metrics CSV. Thus the
successful evaluation subsets differ slightly between methods. No raw email
content is copied into the generated files.

## Figure 2: Precision and recall

Run from the project directory using the six result files copied to `outputs/`:

```powershell
uv run --locked --group plotting python scripts/plot_figure2_precision_recall.py --results-dir outputs
```

`plot_figure2_precision_recall.py` reuses the input validation and confusion
counts from `plot_figure1_f1.py`; keep both scripts together in `scripts/`.
Precision is `TP / (TP + FP)` and recall is `TP / (TP + FN)`, calculated from
successful analyses with phishing as the positive class. The output directory
and failure-handling conventions are the same as Figure 1.

Outputs: `figure2_precision_recall.png` (300 dpi),
`figure2_precision_recall.pdf` (vector), `figure2_metrics.csv`, and
`figure2_caption.txt`, all in `outputs/figures/` by default.

On the current old PC, Windows application control blocks the uv-managed Python
3.11.17 executable. Until that interpreter issue is resolved, this verified local
alternative uses the Codex Python runtime and the already installed plotting
packages. These paths are specific to this PC:

```powershell
$plotPython = "C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1123-915-0_26.1123.915.0_x64__3k8sg7r9htsxt\dependencies\python\python.exe"
& $plotPython -c "import sys,runpy; sys.path[:0]=[r'C:\Users\Leo\Documents\Codex\2026-10-09\new-chat\.figure1-packages','scripts']; runpy.run_path('scripts/plot_figure2_precision_recall.py',run_name='__main__')" --results-dir outputs
```

## Figure 3: False-positive rate

```powershell
uv run --locked --group plotting python scripts/plot_figure3_false_positive_rate.py --results-dir outputs
```

`plot_figure3_false_positive_rate.py` reuses the validation and confusion counts
from `plot_figure1_f1.py`; keep both scripts together. FPR is `FP / (FP + TN)`.
Only successfully processed legitimate emails enter its denominator; failed
analyses are excluded. In this figure, `n` below each method specifically means
successfully processed legitimate emails, unlike the all-class successful count
used in Figures 1 and 2. Lower FPR is better.

Outputs: `figure3_false_positive_rate.png` (300 dpi),
`figure3_false_positive_rate.pdf` (vector), `figure3_metrics.csv`, and
`figure3_caption.txt`, all in `outputs/figures/` by default.

For the current old PC's interpreter restriction, use the verified local
alternative described above with the Figure 3 script:

```powershell
$plotPython = "C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1123-915-0_26.1123.915.0_x64__3k8sg7r9htsxt\dependencies\python\python.exe"
& $plotPython -c "import sys,runpy; sys.path[:0]=[r'C:\Users\Leo\Documents\Codex\2026-10-09\new-chat\.figure1-packages','scripts']; runpy.run_path('scripts/plot_figure3_false_positive_rate.py',run_name='__main__')" --results-dir outputs
```

## Figure 4: Processing coverage

```powershell
uv run --locked --group plotting python scripts/plot_figure4_processing_coverage.py --results-dir outputs
```

`plot_figure4_processing_coverage.py` reuses the result validation in
`plot_figure1_f1.py`; keep both scripts together. Coverage is
`successful / total`, and failure rate is `failed / total`. All attempted emails
are included in these denominators. Stacked horizontal bars show both shares;
labels show coverage, successful/total counts, and failure counts. A successful
analysis may be correctly or incorrectly classified; coverage is not accuracy.

Outputs: `figure4_processing_coverage.png` (300 dpi),
`figure4_processing_coverage.pdf` (vector), `figure4_metrics.csv`, and
`figure4_caption.txt`, all in `outputs/figures/` by default.

For the current old PC's interpreter restriction:

```powershell
$plotPython = "C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1123-915-0_26.1123.915.0_x64__3k8sg7r9htsxt\dependencies\python\python.exe"
& $plotPython -c "import sys,runpy; sys.path[:0]=[r'C:\Users\Leo\Documents\Codex\2026-10-09\new-chat\.figure1-packages','scripts']; runpy.run_path('scripts/plot_figure4_processing_coverage.py',run_name='__main__')" --results-dir outputs
```

## Figure 5: Quotation-level matching

```powershell
uv run --locked --group plotting python scripts/plot_figure5_quote_matching.py --results-dir outputs
```

`plot_figure5_quote_matching.py` uses the saved `found_in_email` flags for
quotations from successful LLM analyses. Matching rate is matched quotations
divided by total quotations, not by the number of emails. Empty evidence lists
and failed analyses contribute no quotations. Blue/orange stacked bars show
matching/nonmatching proportions and a separate column gives quotation totals.
The TF-IDF baseline is omitted because it does not generate quotations.

Keep `plot_figure1_f1.py` alongside the script for shared validation. The original
detector checks exact, case-sensitive substring presence; the plotting script
validates and counts its saved flags without reading the original email bodies.
It also checks that nonmatching counts agree with the saved result summaries.
An exact match does not prove semantic support, and a nonmatch alone does not
prove hallucination.

Outputs: `figure5_quote_matching.png` (300 dpi),
`figure5_quote_matching.pdf` (vector), `figure5_metrics.csv`, and
`figure5_caption.txt`, all in `outputs/figures/` by default.

For the current old PC's interpreter restriction:

```powershell
$plotPython = "C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1123-915-0_26.1123.915.0_x64__3k8sg7r9htsxt\dependencies\python\python.exe"
& $plotPython -c "import sys,runpy; sys.path[:0]=[r'C:\Users\Leo\Documents\Codex\2026-10-09\new-chat\.figure1-packages','scripts']; runpy.run_path('scripts/plot_figure5_quote_matching.py',run_name='__main__')" --results-dir outputs
```

## Figure 6: Email-level evidence matching

```powershell
uv run --locked --group plotting python scripts/plot_figure6_email_matching.py --results-dir outputs
```

`plot_figure6_email_matching.py` counts each successful email with at least one
quotation whose saved `found_in_email` flag is true. The matching rate is this
email count divided by all successful analyses. An email counts at most once,
even if several quotations match. Empty evidence lists remain in the denominator
and contribute zero to the numerator. Failed analyses are excluded. This is an
email-level coverage metric, not the quotation-level proportion in Figure 5.

Keep `plot_figure1_f1.py` and `plot_figure5_quote_matching.py` alongside this
script for shared validation. The CSV also includes counts of emails with
quotations but no matches and emails with empty evidence, so the denominator can
be checked. Text presence does not establish semantic support. Empty evidence
can be appropriate, especially for legitimate emails. The baseline is omitted
because it does not generate quotations.

Outputs: `figure6_email_matching.png` (300 dpi),
`figure6_email_matching.pdf` (vector), `figure6_metrics.csv`, and
`figure6_caption.txt`, all in `outputs/figures/` by default.

For the current old PC's interpreter restriction:

```powershell
$plotPython = "C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1123-915-0_26.1123.915.0_x64__3k8sg7r9htsxt\dependencies\python\python.exe"
& $plotPython -c "import sys,runpy; sys.path[:0]=[r'C:\Users\Leo\Documents\Codex\2026-10-09\new-chat\.figure1-packages','scripts']; runpy.run_path('scripts/plot_figure6_email_matching.py',run_name='__main__')" --results-dir outputs
```

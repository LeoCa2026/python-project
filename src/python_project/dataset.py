"""Shared dataset and result I/O for the email classifiers."""

import csv
import json
from itertools import islice
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_TRIAL_INPUT = PROJECT_ROOT / "data/raw/train100.csv"


def load_emails(path: Path, *, limit: int | None = None) -> list[dict[str, str]]:
    csv.field_size_limit(100_000_000)
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if not {"email_text", "label"}.issubset(reader.fieldnames or []):
            raise ValueError("CSV must contain email_text and label columns.")
        rows = list(islice(reader, limit))
    if not rows:
        raise ValueError("CSV has no email records.")
    for number, row in enumerate(rows, 1):
        if row.get("label") not in ("0", "1") or not (row.get("email_text") or "").strip():
            raise ValueError(f"Invalid label or empty email_text in record {number}.")
    return rows


def save_results(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(path)

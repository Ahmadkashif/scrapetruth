"""Read scraped records from CSV, JSON or JSON lines."""
import csv
import json
from pathlib import Path


def records(path) -> list[dict]:
    path = Path(path)
    text = path.read_text(encoding="utf-8-sig")
    kind = path.suffix.lower()
    if kind == ".csv":
        rows = list(csv.DictReader(text.splitlines(keepends=True)))
        if any(None in r for r in rows):
            raise ValueError(f"{path}: a row has more cells than the header")
    elif kind in (".jsonl", ".ndjson"):
        rows = [json.loads(line) for line in text.splitlines() if line.strip()]
    elif kind == ".json":
        rows = json.loads(text)
    else:
        raise ValueError(f"{path}: expected .csv, .json or .jsonl")
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        raise ValueError(f"{path}: expected a list of records")
    if not rows:
        raise ValueError(f"{path}: no records")
    return rows

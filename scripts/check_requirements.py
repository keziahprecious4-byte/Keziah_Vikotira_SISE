"""Every requirement ID in docs/requirements.csv must appear in a test (name or comment), e.g. test_FR_09_... or # FR-09."""
import csv
import re
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
ids = [r["id"].strip() for r in csv.DictReader((root / "docs/requirements.csv").open()) if r["id"].strip()]
tests = "\n".join(p.read_text() for p in (root / "tests").glob("test_*.py")).upper().replace("_", "-")
missing = [i for i in ids if not re.search(re.escape(i.upper().replace("_", "-")) + r"\b", tests)]
print(f"{len(ids)} requirements, {len(ids) - len(missing)} have a test")
if not ids:
    print("WARNING: docs/requirements.csv is empty, nothing is checked yet")
if missing:
    print("NO TEST FOR:", ", ".join(missing))
sys.exit(1 if missing else 0)
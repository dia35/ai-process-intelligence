"""
BPIC 2017 file check — looks for a raw event log file in data/raw/.
"""

import os
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"

BPIC2017_KEYWORDS = ["bpic", "bpi", "2017", "loan", "application"]
SUPPORTED_EXTENSIONS = [".csv", ".xes", ".xes.gz", ".parquet", ".xlsx"]

print("=" * 55)
print("AI Process Intelligence MVP — BPIC 2017 File Check")
print("=" * 55)
print(f"Looking in: {RAW_DIR}")
print("-" * 55)

if not RAW_DIR.exists():
    print(f"[ERROR] Directory not found: {RAW_DIR}")
    print("Run the setup script or create the folder manually.")
    raise SystemExit(1)

all_files = list(RAW_DIR.iterdir())

if not all_files:
    print("No files found in data/raw/.")
else:
    print("Files found in data/raw/:")
    for f in all_files:
        print(f"  - {f.name}")

print("-" * 55)

candidates = [
    f for f in all_files
    if f.suffix.lower() in SUPPORTED_EXTENSIONS
    or f.name.lower().endswith(".xes.gz")
]

bpic_candidates = [
    f for f in candidates
    if any(kw in f.name.lower() for kw in BPIC2017_KEYWORDS)
]

if bpic_candidates:
    print("BPIC 2017 candidate file(s) detected:")
    for f in bpic_candidates:
        size_mb = f.stat().st_size / (1024 * 1024)
        print(f"  [FOUND]  {f.name}  ({size_mb:.2f} MB)")
    print("\nProceed to: python scripts/03_week1_eda.py")
elif candidates:
    print("Supported event log files found (not BPIC 2017 by name):")
    for f in candidates:
        print(f"  - {f.name}")
    print("\nIf one of these is the BPIC 2017 file, rename it to include 'bpic2017'")
    print("or update the BPIC2017_KEYWORDS list in this script.")
else:
    print("[NOT FOUND] No BPIC 2017 file detected in data/raw/.")
    print()
    print("Manual download instructions:")
    print("  1. Visit: https://data.4tu.nl/articles/dataset/BPI_Challenge_2017/12696884")
    print("  2. Download the XES file (.xes or .xes.gz) or a pre-converted CSV.")
    print("  3. Place the downloaded file in: data/raw/")
    print("  4. Re-run this script to verify detection.")
    print("  5. Then run: python scripts/03_week1_eda.py")

# Assumptions — Week 1 Setup

This file documents explicit assumptions made during the Week 1 setup phase.

## A1 — Operating System
**Assumption:** Windows 10/11 with PowerShell available.
**Basis:** Detected from environment context.

## A2 — Python Installation
**Assumption:** Python 3.8+ is installed and accessible via the system PATH.
**Verification:** Run `python --version` to confirm.

## A3 — Dataset Not Yet Downloaded
**Assumption:** The BPIC 2017 raw file is not present in `data/raw/` at setup time.
**Action Required:** See `docs/dataset_selection_rationale.md` for download instructions.

## A4 — No BPIC 2017 Schema Assumed
**Assumption:** Column names, event counts, and case counts are not hardcoded anywhere.
All schema details will be confirmed by `scripts/03_week1_eda.py` after data is loaded.

## A5 — No Company-Specific Data
**Assumption:** This project uses only public, anonymized data in Phase 1.
No Gelin Tekstil, IoT, or camera data will be used.

---

*Last updated: Week 1 setup*

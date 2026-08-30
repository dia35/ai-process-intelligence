# Dataset Selection Rationale — BPIC 2017

## Selected Dataset: BPIC 2017

The Business Process Intelligence Challenge 2017 (BPIC 2017) dataset is the primary candidate for Phase 1 of this project.

## Why BPIC 2017?

| Criterion | Assessment |
|---|---|
| **Publicly available** | Yes — hosted on 4TU Research Data repository |
| **Process-mining oriented** | Yes — event log format with Case ID, Activity, Timestamp, Resource |
| **Real-world process** | Yes — loan application process from a Dutch financial institution |
| **Portfolio suitability** | High — well-known benchmark in the process mining community |
| **Complexity** | Moderate — multiple sub-processes (Application, Offer, Workflow) |
| **License** | Open for research and educational use |

## Process Context

BPIC 2017 captures a loan application process including:
- Application creation and submission
- Offer generation and negotiation
- Validation and underwriting steps
- Acceptance, rejection, and cancellation outcomes

This makes it ideal for demonstrating process discovery, performance analysis, and conformance checking.

## Dataset Size — Confirmed by Python EDA

The following numbers were confirmed by loading the raw XES file in Python using PM4Py and running `scripts/03_week1_eda.py`. These are not assumptions.

| Metric | Value |
|---|---|
| Source file | `BPI Challenge 2017.xes` |
| File size | 552.12 MB |
| Total events (rows) | 1,202,267 |
| Unique cases | 31,509 |
| Unique activities | 26 |
| Avg events per case | 38.2 |
| Min trace length | 10 events |
| Max trace length | 180 events |
| Median trace length | 35.0 events |
| Date range | 2016-01-01 to 2017-02-01 |
| Columns | 19 |

*All values come from local EDA output — not from literature or assumptions.*

## How to Download

1. Visit the official 4TU data repository:
   `https://data.4tu.nl/articles/dataset/BPI_Challenge_2017/12696884`
2. Download the XES file (`.xes` or `.xes.gz`).
3. Place the downloaded file in `data/raw/`.
4. Run `scripts/02_bpic2017_file_check.py` to verify the file is detected.
5. Run `scripts/03_week1_eda.py` to begin exploratory analysis.

## Alternatives Considered

| Dataset | Reason Not Selected for Phase 1 |
|---|---|
| BPIC 2012 | Older, similar domain — BPIC 2017 is more complete |
| BPIC 2019 (Purchase-to-Pay) | Higher complexity — better for Phase 2 |
| Sepsis Cases | Healthcare domain — different audience |
| Synthetic datasets | Not real-world — less portfolio value |

---

*Last updated: Week 1 EDA — dataset size confirmed from local Python EDA, not assumed.*

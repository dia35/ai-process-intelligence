# Week 1 EDA Summary

**Completed:** 2026-05-30  
**Script:** `scripts/03_week1_eda.py`  
**All values observed from loaded data — nothing assumed.**

---

## Dataset File Used

| Field | Value |
|---|---|
| File name | `BPI Challenge 2017.xes` |
| Format | XES (loaded via PM4Py) |
| File size | 552.12 MB |
| Location | `data/raw/` |

---

## Actual Observed Shape

| Metric | Value |
|---|---|
| Total events | 1,202,267 |
| Total columns | 19 |
| Unique cases | 31,509 |
| Unique activities | 26 |
| Avg events per case | 38.2 |
| Min trace length | 10 |
| Max trace length | 180 |
| Median trace length | 35.0 |
| Date range | 2016-01-01 → 2017-02-01 |
| Duplicate rows | 0 |

---

## Detected Process Mining Columns

| Role | Column | Notes |
|---|---|---|
| Case ID | `case:concept:name` | 31,509 unique values — PM4Py standard |
| Activity | `concept:name` | 26 unique activities, prefix-based naming (A_, O_, W_) |
| Timestamp | `time:timestamp` | UTC, 0 parse failures, full range 2016-01-01 to 2017-02-01 |
| Resource | `org:resource` | 149 unique users (anonymized) |

---

## Key Data Quality Findings

1. **Missing values are structural, not errors.** 7 offer-level columns (e.g., `OfferedAmount`, `CreditScore`) are ~96% empty because they only apply to `O_` (Offer) events — 3 sub-processes share one flat event log.
2. **No duplicate rows.** Data integrity is good.
3. **Timestamp parsing: clean.** Zero parse failures. UTC timezone handled correctly.
4. **Activity naming is consistent.** `A_`, `O_`, `W_` prefixes clearly identify sub-process origin.
5. **All 4 core PM columns are 100% populated.** No imputation needed for basic process mining.
6. **`O_Created` and `O_Create Offer` both appear** with identical counts (42,995) — warrants investigation in Week 2.

---

## Generated Output Files

### Tables (`outputs/tables/`)

| File | Description |
|---|---|
| `week1_dataset_overview.csv` | Key metrics: shape, case count, date range, column roles |
| `week1_missing_values.csv` | Missing count and % per column |
| `week1_column_summary.csv` | Full column metadata with PM roles |
| `week1_activity_frequency.csv` | Event count per activity |
| `week1_case_length_distribution.csv` | Number of cases per trace length |
| `week1_events_over_time.csv` | Monthly event counts |

### Plots (`outputs/plots/`)

| File | Description |
|---|---|
| `week1_missing_values.png` | Bar chart of missing % by column |
| `week1_activity_frequency_top20.png` | Top 20 activities by event count |
| `week1_case_length_distribution.png` | Histogram of trace lengths |
| `week1_events_over_time.png` | Monthly event volume over 2016-2017 |

---

## Is the Dataset Ready for Week 2?

**Yes — with conditions.**

The dataset is well-structured and all core PM columns are populated. Before starting process discovery:

- [ ] Filter to `lifecycle:transition = 'complete'` events only.
- [ ] Decide whether to analyze the full log or split by `EventOrigin` (Application / Offer / Workflow).
- [ ] Investigate `O_Created` vs `O_Create Offer` (same event or duplicate step?).

---

## Remaining Risks / Open Questions

| Item | Priority | Notes |
|---|---|---|
| `O_Created` vs `O_Create Offer` overlap | Medium | Same count (42,995) — possibly XES import artifact |
| Cases with trace length > 100 | Low | Max = 180; check for rework loops in Week 2 |
| `lifecycle:transition` filtering | High | Standard PM4Py practice — filter to `complete` before discovery |
| Offer sub-process analysis | Medium | Offer columns require sub-log filtering to use correctly |

---

*Week 1 complete. Do not proceed to Week 2 until the above items are reviewed.*

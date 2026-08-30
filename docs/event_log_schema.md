# Event Log Schema Documentation

**Dataset:** BPIC 2017 — BPI Challenge 2017  
**Source file:** `BPI Challenge 2017.xes`  
**Schema confirmed by:** `scripts/03_week1_eda.py` — all values observed from loaded data, not assumed.

---

## Schema Table

| # | Column Name | Data Type | Example Value | Missing Count | Missing % | PM Role |
|---|---|---|---|---|---|---|
| 0 | `concept:name` | str | A_Create Application | 0 | 0.00 | **Activity** |
| 1 | `case:concept:name` | str | Application_652823628 | 0 | 0.00 | **Case ID** |
| 2 | `time:timestamp` | datetime64[us, UTC] | 2016-01-01 09:51:15.304000+00:00 | 0 | 0.00 | **Timestamp** |
| 3 | `org:resource` | str | User_1 | 0 | 0.00 | **Resource** |
| 4 | `Action` | str | Created | 0 | 0.00 | Attribute |
| 5 | `EventOrigin` | str | Application | 0 | 0.00 | Attribute |
| 6 | `EventID` | str | Application_652823628 | 0 | 0.00 | Attribute |
| 7 | `lifecycle:transition` | str | complete | 0 | 0.00 | Attribute |
| 8 | `case:LoanGoal` | str | Existing loan takeover | 0 | 0.00 | Case Attribute |
| 9 | `case:ApplicationType` | str | New credit | 0 | 0.00 | Case Attribute |
| 10 | `case:RequestedAmount` | float64 | 20000.0 | 0 | 0.00 | Case Attribute |
| 11 | `FirstWithdrawalAmount` | float64 | 20000.0 | 1,159,272 | 96.42 | Attribute (offer-level) |
| 12 | `NumberOfTerms` | float64 | 44.0 | 1,159,272 | 96.42 | Attribute (offer-level) |
| 13 | `Accepted` | object | True | 1,159,272 | 96.42 | Attribute (offer-level) |
| 14 | `MonthlyCost` | float64 | 498.29 | 1,159,272 | 96.42 | Attribute (offer-level) |
| 15 | `Selected` | object | True | 1,159,272 | 96.42 | Attribute (offer-level) |
| 16 | `CreditScore` | float64 | 979.0 | 1,159,272 | 96.42 | Attribute (offer-level) |
| 17 | `OfferedAmount` | float64 | 20000.0 | 1,159,272 | 96.42 | Attribute (offer-level) |
| 18 | `OfferID` | str | Offer_148581083 | 1,051,413 | 87.45 | Attribute (offer-level) |

---

## PM Role Definitions

| Role | Meaning |
|---|---|
| **Case ID** | Unique identifier for a process instance (`case:concept:name` — PM4Py standard) |
| **Activity** | Name of the process step (`concept:name` — PM4Py standard) |
| **Timestamp** | Date/time the event occurred (`time:timestamp` — PM4Py standard) |
| **Resource** | Anonymized user who performed the activity (`org:resource`) |
| **Case Attribute** | A property of the entire case (constant within a case) |
| **Attribute** | Event-level or offer-level property (may vary per event) |

---

## Key Observations

- The **offer-level columns** (`FirstWithdrawalAmount`, `NumberOfTerms`, `Accepted`, `MonthlyCost`, `Selected`, `CreditScore`, `OfferedAmount`) have **96.42% missing values** because they only apply to `O_` (offer) events — not to `A_` (application) or `W_` (work item) events.
- `OfferID` has **87.45% missing** — same reason.
- `lifecycle:transition` captures the XES lifecycle (e.g., `complete`, `start`) — useful for filtering to completed events.
- `EventOrigin` has 3 distinct values (`Application`, `Offer`, `Workflow`), corresponding to the three sub-processes in BPIC 2017.
- All 4 mandatory PM columns (`case:concept:name`, `concept:name`, `time:timestamp`, `org:resource`) are **fully populated (0% missing)**.

---

*Last updated: Week 1 EDA — values confirmed from local data, not assumed.*

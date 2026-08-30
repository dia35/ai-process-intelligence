# State Machine Concept — Transforming Raw Records into Event Logs

## Why This Matters

Many real-world business systems (ERP, CRM, ticketing) store process data as **status change records** rather than clean event logs. A loan application in a banking system might be stored as rows like:

```
case_id | status      | updated_at          | updated_by
A001    | CREATED     | 2024-01-10 09:00:00 | UserA
A001    | IN_REVIEW   | 2024-01-10 11:30:00 | UserB
A001    | APPROVED    | 2024-01-11 14:00:00 | UserC
```

This is a state machine representation. Transforming it into an event log is a critical preprocessing step before process mining can be applied.

---

## SQL Approach: Window Functions

SQL window functions are ideal for this transformation when working with database exports.

### Key Functions

| Function | Purpose |
|---|---|
| `ROW_NUMBER() OVER (PARTITION BY case_id ORDER BY updated_at)` | Assign event sequence number within each case |
| `LAG(status) OVER (PARTITION BY case_id ORDER BY updated_at)` | Look back at the previous status (useful for detecting transitions) |
| `LEAD(updated_at) OVER (PARTITION BY case_id ORDER BY updated_at)` | Look ahead at next event time (useful for computing waiting time) |
| `PARTITION BY case_id` | Ensure window calculations reset for each case |

### Example: Computing Waiting Time Between Steps

```sql
SELECT
    case_id,
    status AS activity,
    updated_at AS timestamp,
    updated_by AS resource,
    LEAD(updated_at) OVER (PARTITION BY case_id ORDER BY updated_at) AS next_event_time,
    DATEDIFF(
        SECOND,
        updated_at,
        LEAD(updated_at) OVER (PARTITION BY case_id ORDER BY updated_at)
    ) AS waiting_seconds
FROM status_log
ORDER BY case_id, updated_at;
```

---

## Python/Pandas Equivalent

When working with a CSV or DataFrame, the equivalent operations use `groupby`, `shift`, and `diff`.

```python
import pandas as pd

df = df.sort_values(['case_id', 'timestamp'])

# Event sequence number within each case
df['event_seq'] = df.groupby('case_id').cumcount() + 1

# Previous activity (LAG equivalent)
df['prev_activity'] = df.groupby('case_id')['activity'].shift(1)

# Time difference between consecutive events (LEAD/LAG equivalent)
df['time_since_prev'] = df.groupby('case_id')['timestamp'].diff()

# Next event timestamp (LEAD equivalent)
df['next_event_time'] = df.groupby('case_id')['timestamp'].shift(-1)
```

---

## Why This Matters for ERP/CRM/Process Data

Most enterprise data does not arrive in PM4Py-ready format. Typical scenarios:

- **ERP (SAP, Oracle):** Status and document flow tables need to be joined and pivoted.
- **CRM (Salesforce, Dynamics):** Opportunity stage history needs to be converted to activity sequences.
- **Ticketing (Jira, ServiceNow):** Issue state transitions need timestamp ordering and deduplication.

Understanding the state machine → event log transformation is a foundational skill for any real-world process mining project.

---

*Last updated: Week 1 setup*

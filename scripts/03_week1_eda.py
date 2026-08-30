"""
Week 1 EDA script — loads BPIC 2017 (CSV, XES, XES.GZ, or ZIP) and produces
exploratory statistics, column summaries, and initial plots.
"""

import sys
import zipfile
from pathlib import Path

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
TABLES_DIR = PROJECT_ROOT / "outputs" / "tables"
PLOTS_DIR = PROJECT_ROOT / "outputs" / "plots"

BPIC2017_KEYWORDS = ["bpic", "bpi", "2017", "loan", "application"]
CSV_EXTENSIONS = [".csv", ".parquet", ".xlsx"]
XES_EXTENSIONS = [".xes", ".xes.gz"]
ZIP_EXTENSION = ".zip"

# Exact PM4Py standard column names — checked first (highest priority)
PM4PY_CASEID    = "case:concept:name"
PM4PY_ACTIVITY  = "concept:name"
PM4PY_TIMESTAMP = "time:timestamp"
PM4PY_RESOURCE  = "org:resource"

# Fallback keyword lists used when exact names are absent
CASEID_KEYWORDS    = ["case_id", "caseid", "traceid"]
ACTIVITY_KEYWORDS  = ["activity", "task"]
TIMESTAMP_KEYWORDS = ["timestamp", "datetime"]
RESOURCE_KEYWORDS  = ["resource", "performer"]


# ---------------------------------------------------------------------------
# File finding
# ---------------------------------------------------------------------------

def find_raw_file():
    if not RAW_DIR.exists():
        return None
    files = [f for f in RAW_DIR.iterdir() if f.is_file()]

    # Prefer BPIC-named files
    for f in files:
        nl = f.name.lower()
        is_known = (f.suffix.lower() in CSV_EXTENSIONS + XES_EXTENSIONS
                    or nl.endswith(".xes.gz")
                    or f.suffix.lower() == ZIP_EXTENSION)
        if is_known and any(kw in nl for kw in BPIC2017_KEYWORDS):
            return f

    # Fall back to any supported file
    for f in files:
        nl = f.name.lower()
        if (f.suffix.lower() in CSV_EXTENSIONS + XES_EXTENSIONS
                or nl.endswith(".xes.gz")
                or f.suffix.lower() == ZIP_EXTENSION):
            return f
    return None


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------

def load_csv(path: Path) -> pd.DataFrame:
    ext = path.suffix.lower()
    if ext == ".csv":
        return pd.read_csv(path, low_memory=False)
    elif ext == ".parquet":
        return pd.read_parquet(path)
    elif ext == ".xlsx":
        return pd.read_excel(path)
    raise ValueError(f"Unsupported CSV-like extension: {ext}")


def load_xes(path: Path) -> pd.DataFrame:
    import pm4py
    print(f"  Loading XES with PM4Py: {path.name}")
    log = pm4py.read_xes(str(path))
    df = pm4py.convert_to_dataframe(log)
    return df


def load_zip(path: Path) -> pd.DataFrame:
    with zipfile.ZipFile(path, "r") as zf:
        names = zf.namelist()
        print(f"  ZIP contents: {names}")
        for name in names:
            nl = name.lower()
            if nl.endswith(".csv"):
                with zf.open(name) as f:
                    return pd.read_csv(f, low_memory=False)
            if nl.endswith(".xes") or nl.endswith(".xes.gz"):
                extract_path = RAW_DIR / name
                zf.extract(name, RAW_DIR)
                print(f"  Extracted {name} to {RAW_DIR}")
                return load_xes(extract_path)
    raise ValueError("No loadable CSV or XES file found inside the ZIP.")


def load_file(path: Path) -> pd.DataFrame:
    nl = path.name.lower()
    if nl.endswith(".xes.gz") or nl.endswith(".xes"):
        return load_xes(path)
    if path.suffix.lower() == ".zip":
        return load_zip(path)
    return load_csv(path)


# ---------------------------------------------------------------------------
# Column role detection
# ---------------------------------------------------------------------------

def guess_roles(df: pd.DataFrame):
    cols = list(df.columns)

    def exact_or_keyword(exact, keywords):
        # Exact PM4Py name takes priority
        result = [exact] if exact in cols else []
        for c in cols:
            if c == exact:
                continue
            cl = c.lower().replace(" ", "_")
            if any(kw in cl for kw in keywords):
                result.append(c)
        return result

    case_cols = exact_or_keyword(PM4PY_CASEID,    CASEID_KEYWORDS)
    act_cols  = exact_or_keyword(PM4PY_ACTIVITY,  ACTIVITY_KEYWORDS)
    ts_cols   = exact_or_keyword(PM4PY_TIMESTAMP, TIMESTAMP_KEYWORDS)
    res_cols  = exact_or_keyword(PM4PY_RESOURCE,  RESOURCE_KEYWORDS)
    return case_cols, act_cols, ts_cols, res_cols


def assign_pm_role(col, case_cols, act_cols, ts_cols, res_cols):
    # Only the first (highest-priority) column in each list gets the primary role
    if case_cols and col == case_cols[0]:
        return "Case ID"
    if act_cols and col == act_cols[0]:
        return "Activity"
    if ts_cols and col == ts_cols[0]:
        return "Timestamp"
    if res_cols and col == res_cols[0]:
        return "Resource"
    if col in case_cols:
        return "Case Attribute"
    return "Attribute"


# ---------------------------------------------------------------------------
# Timestamp parsing
# ---------------------------------------------------------------------------

def parse_timestamps(df: pd.DataFrame, ts_cols: list):
    results = {}
    for col in ts_cols:
        try:
            parsed = pd.to_datetime(df[col], utc=True, errors="coerce")
            n_fail = int(parsed.isna().sum() - df[col].isna().sum())
            df[col] = parsed
            results[col] = {"status": "ok", "parse_failures": max(0, n_fail),
                            "min": str(parsed.min()), "max": str(parsed.max())}
        except Exception as e:
            results[col] = {"status": "error", "error": str(e)}
    return results


# ---------------------------------------------------------------------------
# Output helpers
# ---------------------------------------------------------------------------

def save_fig(fig, name: str):
    out = PLOTS_DIR / name
    fig.savefig(out, dpi=120, bbox_inches="tight")
    plt.close(fig)
    print(f"  Saved plot: {out.name}")


def plot_missing(missing_df: pd.DataFrame):
    cols = missing_df[missing_df["missing_count"] > 0]
    if cols.empty:
        print("  No missing values — skipping missing values chart.")
        return
    fig, ax = plt.subplots(figsize=(max(8, len(cols) * 0.7), 5))
    ax.bar(cols["column"], cols["missing_pct"], color="steelblue")
    ax.set_xlabel("Column")
    ax.set_ylabel("Missing %")
    ax.set_title("Missing Values by Column (%)")
    plt.xticks(rotation=45, ha="right")
    save_fig(fig, "week1_missing_values.png")


def plot_activity_freq(df: pd.DataFrame, col: str):
    top_n = 20
    counts = df[col].value_counts().head(top_n).sort_values()
    fig, ax = plt.subplots(figsize=(10, max(5, len(counts) * 0.4)))
    counts.plot(kind="barh", ax=ax, color="darkorange")
    ax.set_xlabel("Event Count")
    ax.set_title(f"Top {top_n} Activities — {col}")
    save_fig(fig, "week1_activity_frequency_top20.png")


def plot_case_length(series: pd.Series):
    fig, ax = plt.subplots(figsize=(10, 5))
    series.plot(kind="hist", bins=50, ax=ax, color="mediumseagreen", edgecolor="white")
    ax.set_xlabel("Events per Case")
    ax.set_ylabel("Number of Cases")
    ax.set_title("Case Length Distribution (events per case)")
    save_fig(fig, "week1_case_length_distribution.png")


def plot_events_over_time(df: pd.DataFrame, col: str):
    ts = df[col].dropna()
    if ts.empty:
        print(f"  No valid timestamps in {col} — skipping events over time chart.")
        return
    monthly = ts.dt.to_period("M").value_counts().sort_index()
    fig, ax = plt.subplots(figsize=(12, 4))
    monthly.plot(ax=ax, color="steelblue", marker="o", markersize=4)
    ax.set_xlabel("Month")
    ax.set_ylabel("Event Count")
    ax.set_title(f"Events Over Time — {col}")
    plt.xticks(rotation=45, ha="right")
    save_fig(fig, "week1_events_over_time.png")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    print("=" * 65)
    print("AI Process Intelligence MVP — Week 1 EDA")
    print("=" * 65)

    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)

    raw_file = find_raw_file()
    if raw_file is None:
        print("[ERROR] No suitable file found in data/raw/.")
        print("Download BPIC 2017 and place it in data/raw/.")
        print("See docs/dataset_selection_rationale.md for instructions.")
        sys.exit(1)

    size_mb = raw_file.stat().st_size / (1024 * 1024)
    print(f"\nFile detected : {raw_file.name}")
    print(f"Extension     : {raw_file.suffix}")
    print(f"Size          : {size_mb:.2f} MB")

    print("\nLoading file...")
    try:
        df = load_file(raw_file)
    except Exception as e:
        print(f"[ERROR] Failed to load file: {e}")
        sys.exit(1)

    print(f"\n{'='*65}")
    print("SHAPE")
    print(f"{'='*65}")
    print(f"  Rows (events) : {df.shape[0]:,}")
    print(f"  Columns       : {df.shape[1]}")

    print(f"\n{'='*65}")
    print("COLUMNS & DTYPES")
    print(f"{'='*65}")
    for i, col in enumerate(df.columns):
        print(f"  [{i:02d}] {col}  ({df[col].dtype})")

    print(f"\n{'='*65}")
    print("FIRST 10 ROWS")
    print(f"{'='*65}")
    print(df.head(10).to_string())

    # Missing values
    missing_counts = df.isna().sum()
    missing_pct = (missing_counts / len(df) * 100).round(2)
    missing_df = pd.DataFrame({
        "column": df.columns,
        "missing_count": missing_counts.values,
        "missing_pct": missing_pct.values,
    })
    print(f"\n{'='*65}")
    print("MISSING VALUES")
    print(f"{'='*65}")
    print(missing_df.to_string(index=False))

    # Duplicates
    dup_count = int(df.duplicated().sum())
    print(f"\n{'='*65}")
    print("DUPLICATE ROWS")
    print(f"{'='*65}")
    print(f"  Duplicate rows: {dup_count:,}")

    # Column role detection
    case_cols, act_cols, ts_cols, res_cols = guess_roles(df)

    print(f"\n{'='*65}")
    print("DETECTED COLUMN ROLES")
    print(f"{'='*65}")
    print(f"  Case ID     : {case_cols or 'None detected'}")
    print(f"  Activity    : {act_cols or 'None detected'}")
    print(f"  Timestamp   : {ts_cols or 'None detected'}")
    print(f"  Resource    : {res_cols or 'None detected'}")

    # Timestamp parsing
    ts_parse_results = {}
    if ts_cols:
        print(f"\n{'='*65}")
        print("TIMESTAMP PARSING")
        print(f"{'='*65}")
        ts_parse_results = parse_timestamps(df, ts_cols)
        for col, res in ts_parse_results.items():
            if res["status"] == "ok":
                print(f"  [OK] {col}")
                print(f"       Range: {res['min']}  ->  {res['max']}")
                if res["parse_failures"] > 0:
                    print(f"       Parse failures: {res['parse_failures']}")
            else:
                print(f"  [ERROR] {col}: {res['error']}")

    # Case-level stats
    case_length_series = None
    if case_cols:
        case_col = case_cols[0]
        unique_cases = df[case_col].nunique()
        avg_events = df.shape[0] / unique_cases if unique_cases > 0 else 0
        case_length_series = df.groupby(case_col).size()
        print(f"\n{'='*65}")
        print("CASE-LEVEL STATS")
        print(f"{'='*65}")
        print(f"  Unique cases         : {unique_cases:,}")
        print(f"  Avg events per case  : {avg_events:.1f}")
        print(f"  Min trace length     : {int(case_length_series.min())}")
        print(f"  Max trace length     : {int(case_length_series.max())}")
        print(f"  Median trace length  : {case_length_series.median():.1f}")

    # Activity stats
    if act_cols:
        act_col = act_cols[0]
        unique_acts = df[act_col].nunique()
        print(f"\n{'='*65}")
        print("ACTIVITY STATS")
        print(f"{'='*65}")
        print(f"  Unique activities: {unique_acts}")
        print(f"\n  Top 20:")
        print(df[act_col].value_counts().head(20).to_string())

    # -----------------------------------------------------------------------
    # Save tables
    # -----------------------------------------------------------------------
    print(f"\n{'='*65}")
    print("SAVING OUTPUT TABLES")
    print(f"{'='*65}")

    # Dataset overview
    overview_rows = [
        ("file_name", raw_file.name),
        ("file_size_mb", f"{size_mb:.2f}"),
        ("total_events", str(df.shape[0])),
        ("total_columns", str(df.shape[1])),
        ("duplicate_rows", str(dup_count)),
        ("detected_case_col", str(case_cols[0]) if case_cols else ""),
        ("detected_activity_col", str(act_cols[0]) if act_cols else ""),
        ("detected_timestamp_col", str(ts_cols[0]) if ts_cols else ""),
        ("detected_resource_col", str(res_cols[0]) if res_cols else ""),
    ]
    if case_cols:
        overview_rows += [
            ("unique_cases", str(df[case_cols[0]].nunique())),
            ("avg_events_per_case", f"{df.shape[0] / df[case_cols[0]].nunique():.1f}"),
        ]
    if act_cols:
        overview_rows.append(("unique_activities", str(df[act_cols[0]].nunique())))
    if ts_cols and ts_parse_results.get(ts_cols[0], {}).get("status") == "ok":
        r = ts_parse_results[ts_cols[0]]
        overview_rows += [("date_range_min", r["min"]), ("date_range_max", r["max"])]

    overview_df = pd.DataFrame(overview_rows, columns=["metric", "value"])
    overview_df.to_csv(TABLES_DIR / "week1_dataset_overview.csv", index=False)
    print(f"  Saved: week1_dataset_overview.csv")

    # Missing values
    missing_df.to_csv(TABLES_DIR / "week1_missing_values.csv", index=False)
    print(f"  Saved: week1_missing_values.csv")

    # Column summary with PM roles
    summary = pd.DataFrame({
        "column": df.columns,
        "dtype": [str(df[c].dtype) for c in df.columns],
        "unique_values": [df[c].nunique() for c in df.columns],
        "missing_count": missing_counts.values,
        "missing_pct": missing_pct.values,
        "sample_value": [str(df[c].dropna().iloc[0]) if df[c].notna().any() else "" for c in df.columns],
        "pm_role": [assign_pm_role(c, case_cols, act_cols, ts_cols, res_cols) for c in df.columns],
    })
    summary.to_csv(TABLES_DIR / "week1_column_summary.csv", index=False)
    print(f"  Saved: week1_column_summary.csv")

    if act_cols:
        act_freq = df[act_cols[0]].value_counts().reset_index()
        act_freq.columns = ["activity", "count"]
        act_freq.to_csv(TABLES_DIR / "week1_activity_frequency.csv", index=False)
        print(f"  Saved: week1_activity_frequency.csv")

    if case_length_series is not None:
        cl_dist = case_length_series.value_counts().sort_index().reset_index()
        cl_dist.columns = ["trace_length", "case_count"]
        cl_dist.to_csv(TABLES_DIR / "week1_case_length_distribution.csv", index=False)
        print(f"  Saved: week1_case_length_distribution.csv")

    if ts_cols:
        ts_col_name = ts_cols[0]
        ts_valid = df[ts_col_name].dropna()
        if not ts_valid.empty:
            events_by_month = ts_valid.dt.to_period("M").value_counts().sort_index().reset_index()
            events_by_month.columns = ["month", "event_count"]
            events_by_month["month"] = events_by_month["month"].astype(str)
            events_by_month.to_csv(TABLES_DIR / "week1_events_over_time.csv", index=False)
            print(f"  Saved: week1_events_over_time.csv")

    # -----------------------------------------------------------------------
    # Save plots
    # -----------------------------------------------------------------------
    print(f"\n{'='*65}")
    print("GENERATING PLOTS")
    print(f"{'='*65}")

    plot_missing(missing_df)

    if act_cols:
        plot_activity_freq(df, act_cols[0])

    if case_length_series is not None:
        plot_case_length(case_length_series)

    if ts_cols and df[ts_cols[0]].notna().any():
        plot_events_over_time(df, ts_cols[0])

    # -----------------------------------------------------------------------
    # Final summary
    # -----------------------------------------------------------------------
    print(f"\n{'='*65}")
    print("WEEK 1 EDA COMPLETE")
    print(f"{'='*65}")
    print(f"  Tables : {TABLES_DIR}")
    print(f"  Plots  : {PLOTS_DIR}")
    print()
    print("Next:")
    print("  1. Fill docs/event_log_schema.md from week1_column_summary.csv")
    print("  2. Fill docs/data_quality_report.md from week1_missing_values.csv")
    print("  3. Review plots for patterns")
    print("  4. Proceed to Week 2 when ready")

    return {
        "df": df,
        "case_cols": case_cols,
        "act_cols": act_cols,
        "ts_cols": ts_cols,
        "res_cols": res_cols,
        "missing_df": missing_df,
        "ts_parse_results": ts_parse_results,
        "case_length_series": case_length_series,
    }


if __name__ == "__main__":
    main()

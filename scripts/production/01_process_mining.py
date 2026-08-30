"""
Faz 1 - Process Mining: Production.xes'ten istasyon bazli islem suresi
dagilimlari + kaynak kapasiteleri cikarimi.

Girdi:  data/raw/production/Production.xes
Ciktilar:
  - outputs/production/activity_stats.csv         (tum aktiviteler icin ozet istatistik)
  - outputs/production/high_volume_distributions.json (10 yuksek hacimli aktivite icin fit edilmis dagilim)
  - outputs/production/low_volume_branching.json      (16 dusuk hacimli aktivite icin frekans + gozlemlenen aralik)
  - outputs/production/resource_capacity.json         (aktivite basina kaynak sayisi/kapasitesi)

Yontem (bkz. docs/production/project_charter.md):
  - >=90 tamamlanmis cift olan aktiviteler icin lognormal ve gamma fit edilir,
    KS istatistigi en dusuk olan (en iyi uyum) secilir.
  - <90 cift olan aktiviteler icin dagilim fit ETMEZ; sadece frekans ve
    gozlemlenen sure araligi (min/max/mean) kaydedilir.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pm4py
from pm4py.objects.log.util import interval_lifecycle
from scipy import stats

PROJECT_ROOT = Path(__file__).resolve().parents[2]
XES_PATH = PROJECT_ROOT / "data" / "raw" / "production" / "Production.xes"
OUT_DIR = PROJECT_ROOT / "outputs" / "production"
OUT_DIR.mkdir(parents=True, exist_ok=True)

HIGH_VOLUME_THRESHOLD = 90  # >=90 gozlem -> istatistiksel dagilim fit et
CONTROL_ACTIVITIES = {"Start", "End"}

# KS testi sonrasi netlesen karar (bkz. docs/production/proje-sartnamesi_1.md):
# Sadece bu iki istasyonda gamma iyi uyum verdi (p>=0.05, buyuk marjla).
# Digerlerinde gamma yapisal olarak uymuyor (cok-modlu olabilir) -> ampirik/
# bootstrap orneklemeye (gozlemlenen degerlerden dogrudan cekim) gecildi.
GAMMA_FIT_ACTIVITIES = {"Turning", "Grinding Rework"}


def load_interval_log() -> pd.DataFrame:
    log = pm4py.read_xes(str(XES_PATH), return_legacy_log_object=True)
    ilog = interval_lifecycle.to_interval(log)
    df = pm4py.convert_to_dataframe(ilog)
    df = df[~df["concept:name"].isin(CONTROL_ACTIVITIES)].copy()
    df["duration_min"] = (
        df["time:timestamp"] - df["start_timestamp"]
    ).dt.total_seconds() / 60.0
    return df


def fit_best_distribution(activity: str, durations: np.ndarray) -> dict:
    durations = durations[durations > 0]

    if np.std(durations) == 0:
        # Sabit sure (varyans sifir) - dagilim fit etmek anlamsiz, DES'te
        # sabit gecikme olarak modellenecek.
        return {
            "method": "deterministic",
            "distribution": "constant",
            "params": [float(durations[0])],
            "ks_stat": 0.0,
            "ks_pvalue": 1.0,
            "n_obs": int(len(durations)),
            "mean_min": float(durations[0]),
            "std_min": 0.0,
        }

    candidates = {}
    for dist_name in ("lognorm", "gamma"):
        dist = getattr(stats, dist_name)
        params = dist.fit(durations, floc=0)
        ks_stat, ks_pvalue = stats.kstest(durations, dist_name, args=params)
        candidates[dist_name] = {
            "params": params,
            "ks_stat": ks_stat,
            "ks_pvalue": ks_pvalue,
        }
    best_name = min(candidates, key=lambda k: candidates[k]["ks_stat"])
    best = candidates[best_name]

    if activity in GAMMA_FIT_ACTIVITIES:
        return {
            "method": "gamma",
            "distribution": best_name,
            "params": list(best["params"]),
            "ks_stat": best["ks_stat"],
            "ks_pvalue": best["ks_pvalue"],
            "n_obs": int(len(durations)),
            "mean_min": float(np.mean(durations)),
            "std_min": float(np.std(durations)),
        }

    # Gamma/lognormal yapisal olarak uymuyor -> DES'te bootstrap orneklemesi
    # icin gozlemlenen ham degerleri sakla.
    return {
        "method": "empirical",
        "distribution": best_name,
        "params": list(best["params"]),
        "ks_stat": best["ks_stat"],
        "ks_pvalue": best["ks_pvalue"],
        "n_obs": int(len(durations)),
        "mean_min": float(np.mean(durations)),
        "std_min": float(np.std(durations)),
        "samples": [float(x) for x in durations],
    }


def summarize_low_volume(durations: np.ndarray) -> dict:
    return {
        "method": "probabilistic_branching",
        "n_obs": int(len(durations)),
        "min_min": float(np.min(durations)),
        "max_min": float(np.max(durations)),
        "mean_min": float(np.mean(durations)),
        "samples": [float(x) for x in durations],
    }


def max_concurrent_instances(grp: pd.DataFrame) -> int:
    """Gozlemlenen zaman cizgisinde bu aktivite icin en fazla kac islem
    ES ZAMANLI aktifti. `n_resources` (3 aylik logda o aktiviteyi YAPMIS
    TUM farkli kaynak sayisi) DES kapasitesi icin yaniltici - bir kaynak
    o gorevi nadiren yapmis olabilir. Gercek paralel kapasite proxy'si
    budur."""
    events = []
    for start, end in zip(grp["start_timestamp"], grp["time:timestamp"]):
        events.append((start, 1))
        events.append((end, -1))
    events.sort(key=lambda x: (x[0], x[1]))  # ayni anda ise once bitenler (-1) once islensin
    cur = 0
    peak = 0
    for _, delta in events:
        cur += delta
        peak = max(peak, cur)
    return peak


def resource_capacity(df: pd.DataFrame) -> dict:
    cap = {}
    for activity, grp in df.groupby("concept:name"):
        resources = grp["org:resource"].dropna().unique().tolist()
        cap[activity] = {
            "n_resources": len(resources),
            "max_concurrent": max_concurrent_instances(grp),
            "resources": sorted(resources),
        }
    return cap


def main():
    df = load_interval_log()

    counts = df["concept:name"].value_counts()
    high_volume_activities = counts[counts >= HIGH_VOLUME_THRESHOLD].index.tolist()
    low_volume_activities = counts[counts < HIGH_VOLUME_THRESHOLD].index.tolist()

    print(f"Yuksek hacimli aktivite sayisi: {len(high_volume_activities)}")
    print(f"Dusuk hacimli aktivite sayisi: {len(low_volume_activities)}")

    high_volume_dists = {}
    for activity in high_volume_activities:
        durations = df.loc[df["concept:name"] == activity, "duration_min"].to_numpy()
        high_volume_dists[activity] = fit_best_distribution(activity, durations)
        print(
            f"  [high] {activity}: n={high_volume_dists[activity]['n_obs']}, "
            f"method={high_volume_dists[activity]['method']}"
        )

    low_volume_branching = {}
    for activity in low_volume_activities:
        durations = df.loc[df["concept:name"] == activity, "duration_min"].to_numpy()
        low_volume_branching[activity] = summarize_low_volume(durations)
        print(f"  [low]  {activity}: n={low_volume_branching[activity]['n_obs']}")

    cap = resource_capacity(df)

    # Ozet CSV
    summary_rows = []
    for activity in counts.index:
        row = {
            "activity": activity,
            "n_obs": int(counts[activity]),
            "category": "high_volume" if activity in high_volume_activities else "low_volume",
            "n_resources": cap[activity]["n_resources"],
        }
        if activity in high_volume_dists:
            row["method"] = high_volume_dists[activity]["method"]
            row["mean_min"] = high_volume_dists[activity]["mean_min"]
        else:
            row["method"] = "probabilistic_branching"
            row["mean_min"] = low_volume_branching[activity]["mean_min"]
        summary_rows.append(row)
    summary_df = pd.DataFrame(summary_rows).sort_values("n_obs", ascending=False)
    summary_df.to_csv(OUT_DIR / "activity_stats.csv", index=False)

    with open(OUT_DIR / "high_volume_distributions.json", "w", encoding="utf-8") as f:
        json.dump(high_volume_dists, f, ensure_ascii=False, indent=2)

    with open(OUT_DIR / "low_volume_branching.json", "w", encoding="utf-8") as f:
        json.dump(low_volume_branching, f, ensure_ascii=False, indent=2)

    with open(OUT_DIR / "resource_capacity.json", "w", encoding="utf-8") as f:
        json.dump(cap, f, ensure_ascii=False, indent=2)

    print(f"\nCiktilar yazildi: {OUT_DIR}")


if __name__ == "__main__":
    main()

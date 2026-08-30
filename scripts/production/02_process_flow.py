"""
Faz 1b - Surec Akisi Cikarimi: DES routing icin gerekli olan directly-follows
gecis olasiliklari + vaka varis (inter-arrival) sureci.

Girdi:  data/raw/production/Production.xes
Cikti:  outputs/production/process_flow.json
  - transitions: {aktivite: {sonraki_aktivite: olasilik}} (Start/End dahil,
    routing icin SimPy'de kullanilacak)
  - inter_arrival: vaka giris sureci - ham gozlemlenen saat farklari (ampirik,
    exponansiyel varsayimi test edildi ve reddedildi - bkz. asagida)
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pm4py
from scipy import stats

PROJECT_ROOT = Path(__file__).resolve().parents[2]
XES_PATH = PROJECT_ROOT / "data" / "raw" / "production" / "Production.xes"
OUT_DIR = PROJECT_ROOT / "outputs" / "production"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def build_transitions(log: pd.DataFrame) -> dict:
    # Sadece 'complete' olaylarini kullan (her aktivite bir kez sayilsin,
    # start/complete ciftinden cift sayim olmasin)
    df = log[log["lifecycle:transition"] == "complete"].sort_values(
        ["case:concept:name", "time:timestamp"]
    )
    counts: dict[str, dict[str, int]] = {}
    for _, grp in df.groupby("case:concept:name"):
        seq = grp["concept:name"].tolist()
        for a, b in zip(seq[:-1], seq[1:]):
            counts.setdefault(a, {}).setdefault(b, 0)
            counts[a][b] += 1

    probs = {}
    for a, next_counts in counts.items():
        total = sum(next_counts.values())
        probs[a] = {b: c / total for b, c in sorted(next_counts.items(), key=lambda kv: -kv[1])}
    return probs


def inter_arrival_stats(log: pd.DataFrame) -> dict:
    starts = (
        log[log["concept:name"] == "Start"]
        .groupby("case:concept:name")["time:timestamp"]
        .min()
        .sort_values()
    )
    gaps_hours = starts.diff().dropna().dt.total_seconds().to_numpy() / 3600.0
    gaps_hours = gaps_hours[gaps_hours > 0]  # ayni saatte gelen vakalari (0 fark) cikar

    # exponansiyel (Poisson varis) varsayimini test et
    exp_params = stats.expon.fit(gaps_hours, floc=0)
    ks_stat, ks_pvalue = stats.kstest(gaps_hours, "expon", args=exp_params)

    return {
        "n_gaps": int(len(gaps_hours)),
        "mean_hours": float(np.mean(gaps_hours)),
        "std_hours": float(np.std(gaps_hours)),
        "exponential_fit_rate_per_hour": 1.0 / exp_params[1],
        "exponential_ks_stat": ks_stat,
        "exponential_ks_pvalue": ks_pvalue,
        "method": "exponential" if ks_pvalue >= 0.05 else "empirical",
        "samples_hours": [float(x) for x in gaps_hours],
    }


def main():
    log = pm4py.read_xes(str(XES_PATH))

    transitions = build_transitions(log)
    inter_arrival = inter_arrival_stats(log)

    print("Ilk aktivite (Start sonrasi) dagilimi:")
    for act, p in sorted(transitions.get("Start", {}).items(), key=lambda kv: -kv[1])[:5]:
        print(f"  {act}: {p:.3f}")

    print(
        f"\nInter-arrival: mean={inter_arrival['mean_hours']:.2f}h "
        f"std={inter_arrival['std_hours']:.2f}h "
        f"exponential_ks_p={inter_arrival['exponential_ks_pvalue']:.4f} "
        f"-> yontem={inter_arrival['method']}"
    )

    with open(OUT_DIR / "process_flow.json", "w", encoding="utf-8") as f:
        json.dump(
            {"transitions": transitions, "inter_arrival": inter_arrival},
            f,
            ensure_ascii=False,
            indent=2,
        )
    print(f"\nCikti yazildi: {OUT_DIR / 'process_flow.json'}")


if __name__ == "__main__":
    main()

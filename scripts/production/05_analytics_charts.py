"""
Faz 4a - Analitik Grafikler: des_kpi_summary.json'dan matplotlib ile 3
grafik uretir (bkz. Downloads/faz4-baslangic.md, garanti teslimat #1).

Renk/stil kurallari: dataviz skill referans paleti (references/palette.md).
Sabit senaryo->renk esleme TUM grafiklerde ayni (kategori kimligi renkle
tasinir, sirayla degil).

Ciktilar: outputs/production/figures/{utilization_by_station.png,
bottleneck_heatmap.png, before_after_comparison.png}
"""
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = PROJECT_ROOT / "outputs" / "production"
FIG_DIR = OUT_DIR / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

BOTTLENECK_ACTIVITY = "Turning & Milling"

# --- dataviz skill referans paleti (references/palette.md), light mode ---
SURFACE = "#fcfcfb"
INK_PRIMARY = "#0b0b0b"
INK_SECONDARY = "#52514e"
INK_MUTED = "#898781"
GRIDLINE = "#e1e0d9"
BASELINE_AXIS = "#c3c2b7"

# Sabit senaryo -> kategorik slot eslemesi (kimlik, sira degil)
SCENARIO_COLORS = {
    "baseline": "#2a78d6",  # slot 1 blue
    "demand_+20pct": "#eb6834",  # slot 2 orange
    "demand_+40pct": "#1baf7a",  # slot 3 aqua
    "capacity_+1": "#eda100",  # slot 4 yellow
    "capacity_+2": "#e87ba4",  # slot 5 magenta
    "combined_+40pct_+2cap": "#008300",  # slot 6 green
}
SCENARIO_LABELS = {
    "baseline": "Baseline",
    "demand_+20pct": "Talep +%20",
    "demand_+40pct": "Talep +%40",
    "capacity_+1": "Kapasite +1",
    "capacity_+2": "Kapasite +2",
    "combined_+40pct_+2cap": "Talep+%40 & Kapasite+2",
}

# Sequential mavi tonlama (heatmap icin, references/palette.md "Sequential hue")
SEQ_BLUE = ["#cde2fb", "#9ec5f4", "#5598e7", "#2a78d6", "#184f95", "#0d366b"]
SEQ_CMAP = plt.matplotlib.colors.LinearSegmentedColormap.from_list("seq_blue", SEQ_BLUE)

plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "figure.facecolor": SURFACE,
        "axes.facecolor": SURFACE,
        "axes.edgecolor": BASELINE_AXIS,
        "axes.labelcolor": INK_SECONDARY,
        "text.color": INK_PRIMARY,
        "xtick.color": INK_MUTED,
        "ytick.color": INK_MUTED,
        "grid.color": GRIDLINE,
        "axes.grid": True,
        "grid.linewidth": 0.8,
        "axes.spines.top": False,
        "axes.spines.right": False,
    }
)


def load_summary() -> dict:
    with open(OUT_DIR / "des_kpi_summary.json", encoding="utf-8") as f:
        return json.load(f)


# Faz 2/3'ten tasinan sinirlama notu - dipnot olarak her grafige eklenir
LIMITATION_NOTE = (
    "Kapasite (max_concurrent) gozlemlenen maksimum es-zamanlilktan turetilen "
    "bir ALT SINIR tahminidir. Sure/varis dagilimlari buyuk olcude ampirik "
    "(bootstrap) orneklemeye dayanir."
)


def add_limitation_footnote(fig):
    fig.text(0.01, 0.01, LIMITATION_NOTE, fontsize=7, color=INK_MUTED, ha="left", va="bottom")


def chart_utilization_by_station(summary: dict):
    """Grup bar: dikkat cekici 3 istasyon (Faz 3 esik bulgularinda isaretlenen)
    x 6 senaryo, utilization karsilastirmasi."""
    stations = [BOTTLENECK_ACTIVITY, "Round Grinding", "Turning"]
    scenarios = list(SCENARIO_COLORS.keys())

    fig, ax = plt.subplots(figsize=(9, 5))
    n_scenarios = len(scenarios)
    bar_width = 0.8 / n_scenarios
    x = np.arange(len(stations))

    for i, scenario in enumerate(scenarios):
        vals = [
            summary[scenario]["station_kpis"].get(st, {}).get("utilization", 0.0) * 100
            for st in stations
        ]
        offset = (i - n_scenarios / 2 + 0.5) * bar_width
        ax.bar(
            x + offset,
            vals,
            width=bar_width * 0.9,
            color=SCENARIO_COLORS[scenario],
            label=SCENARIO_LABELS[scenario],
        )

    ax.set_xticks(x)
    ax.set_xticklabels(stations)
    ax.set_ylabel("Kullanim orani (%)")
    ax.set_title("Istasyon Kullanim Orani - Senaryo Karsilastirmasi\n(esik bulgularinda isaretlenen 3 istasyon)")
    ax.legend(frameon=False, fontsize=8, ncol=3, loc="upper left")
    ax.grid(axis="x", visible=False)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    add_limitation_footnote(fig)
    fig.savefig(FIG_DIR / "utilization_by_station.png", dpi=150)
    plt.close(fig)


def chart_bottleneck_heatmap(summary: dict):
    """Isi haritasi: 10 yuksek hacimli istasyon x 6 senaryo, utilization."""
    high_volume_stations = [
        "Turning & Milling", "Round Grinding", "Final Inspection Q.C.",
        "Turning & Milling Q.C.", "Lapping", "Packing", "Laser Marking",
        "Turning", "Flat Grinding", "Grinding Rework",
    ]
    scenarios = list(SCENARIO_COLORS.keys())

    matrix = np.array(
        [
            [summary[sc]["station_kpis"].get(st, {}).get("utilization", 0.0) * 100 for sc in scenarios]
            for st in high_volume_stations
        ]
    )

    fig, ax = plt.subplots(figsize=(9, 6))
    im = ax.imshow(matrix, cmap=SEQ_CMAP, aspect="auto", vmin=0, vmax=matrix.max())

    ax.set_xticks(range(len(scenarios)))
    ax.set_xticklabels([SCENARIO_LABELS[s] for s in scenarios], rotation=30, ha="right")
    ax.set_yticks(range(len(high_volume_stations)))
    ax.set_yticklabels(high_volume_stations)
    ax.grid(False)

    for i in range(matrix.shape[0]):
        for j in range(matrix.shape[1]):
            val = matrix[i, j]
            text_color = INK_PRIMARY if val < matrix.max() * 0.6 else "#fcfcfb"
            ax.text(j, i, f"{val:.1f}", ha="center", va="center", fontsize=7, color=text_color)

    cbar = fig.colorbar(im, ax=ax, shrink=0.8)
    cbar.set_label("Kullanim orani (%)", color=INK_SECONDARY)
    cbar.ax.yaxis.set_tick_params(color=INK_MUTED)

    ax.set_title("Darbogaz Isi Haritasi - Istasyon x Senaryo (Kullanim Orani %)")
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    add_limitation_footnote(fig)
    fig.savefig(FIG_DIR / "bottleneck_heatmap.png", dpi=150)
    plt.close(fig)


def chart_before_after_comparison(summary: dict):
    """3 panel: lead time, throughput, T&M utilization - baseline vs
    demand+40% vs combined."""
    compare_scenarios = ["baseline", "demand_+40pct", "combined_+40pct_+2cap"]

    metrics = [
        ("mean_lead_time_min", "Ort. Lead Time (dk)", lambda k: k["mean_lead_time_min"]),
        ("throughput_per_day", "Throughput (vaka/gun)", lambda k: k["throughput_per_day"]),
        (
            "tm_utilization",
            f"{BOTTLENECK_ACTIVITY} Kullanim (%)",
            lambda k: k["station_kpis"].get(BOTTLENECK_ACTIVITY, {}).get("utilization", 0.0) * 100,
        ),
    ]

    fig, axes = plt.subplots(1, 3, figsize=(12, 4.5))
    for ax, (_, ylabel, extractor) in zip(axes, metrics):
        vals = [extractor(summary[sc]) for sc in compare_scenarios]
        colors = [SCENARIO_COLORS[sc] for sc in compare_scenarios]
        bars = ax.bar(
            [SCENARIO_LABELS[sc] for sc in compare_scenarios], vals, color=colors, width=0.6
        )
        ax.set_ylabel(ylabel)
        ax.tick_params(axis="x", rotation=20)
        ax.grid(axis="x", visible=False)
        for bar, v in zip(bars, vals):
            ax.text(
                bar.get_x() + bar.get_width() / 2, bar.get_height(),
                f"{v:.1f}", ha="center", va="bottom", fontsize=8, color=INK_SECONDARY,
            )

    fig.suptitle("Once/Sonra Karsilastirmasi: Baseline vs Talep+%40 vs Kombine Senaryo")
    fig.tight_layout(rect=(0, 0.05, 1, 0.95))
    add_limitation_footnote(fig)
    fig.savefig(FIG_DIR / "before_after_comparison.png", dpi=150)
    plt.close(fig)


def main():
    summary = load_summary()
    chart_utilization_by_station(summary)
    chart_bottleneck_heatmap(summary)
    chart_before_after_comparison(summary)
    print(f"3 grafik yazildi: {FIG_DIR}")


if __name__ == "__main__":
    main()

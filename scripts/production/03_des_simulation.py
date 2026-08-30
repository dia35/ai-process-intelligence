"""
Faz 2 - SimPy DES Motoru: Production.xes'ten kalibre edilmis dijital ikiz
uzerinde what-if senaryo karsilastirmasi (CRN ile).

Girdi (Faz 1 / 1b ciktilari):
  - outputs/production/high_volume_distributions.json
  - outputs/production/low_volume_branching.json
  - outputs/production/process_flow.json
  - outputs/production/resource_capacity.json

Cikti:
  - outputs/production/des_event_log_<senaryo>.csv   (Faz 4 animasyonu icin ham event log)
  - outputs/production/des_kpi_summary.json           (senaryo karsilastirmali KPI ozeti)

Tasarim kararlari (bkz. docs/production/project_charter.md "Faz 2 On Kosullari"):
  - CRN: her vaka kendi bagimsiz rng akisina sahip
    (np.random.SeedSequence(seed).spawn(n_cases)) - tek paylasilan global rng
    DEGIL, cunku kuyruklama dinamigi senaryolar arasi event sirasini
    degistirebilir.
  - Talep artisi (%20/%40), AYNI 225 vaka sablonunu (ayni case rng akislari)
    kullanip sadece varis-arasi sureyi olcekleyerek modellenir - boylece
    vaka i'nin routing/sure cekimleri butun senaryolarda birebir ayni kalir,
    sadece ne zaman sisteme girdigi degisir. Sisteme yeni, hayali vakalar
    EKLENMEZ.
  - Kapasite mudahalesi: sadece "Turning & Milling" kaynagina ekstra kapasite
    eklenir (birincil darbogaz adayi, bkz. Faz 1 sonuclari).
  - 4 sure orneklemesi yontemi (gamma / empirical / deterministic /
    probabilistic_branching) sample_duration() icinde method alanina gore
    dispatch edilir.
"""
import csv
import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import simpy
from scipy import stats

PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = PROJECT_ROOT / "outputs" / "production"

CONTROL_START = "Start"
CONTROL_END = "End"
BOTTLENECK_ACTIVITY = "Turning & Milling"


# ---------------------------------------------------------------------------
# Veri yukleme
# ---------------------------------------------------------------------------

def load_stats_lookup() -> dict:
    with open(OUT_DIR / "high_volume_distributions.json", encoding="utf-8") as f:
        high = json.load(f)
    with open(OUT_DIR / "low_volume_branching.json", encoding="utf-8") as f:
        low = json.load(f)
    return {**high, **low}


def load_process_flow() -> dict:
    with open(OUT_DIR / "process_flow.json", encoding="utf-8") as f:
        return json.load(f)


def load_resource_capacity() -> dict:
    with open(OUT_DIR / "resource_capacity.json", encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# Sure orneklemesi - method-bazli dispatch (dict-based factory)
# ---------------------------------------------------------------------------

def _sample_gamma(entry: dict, rng: np.random.Generator) -> float:
    shape, loc, scale = entry["params"]
    return float(stats.gamma.rvs(shape, loc=loc, scale=scale, random_state=rng))


def _sample_empirical(entry: dict, rng: np.random.Generator) -> float:
    return float(rng.choice(entry["samples"]))


def _sample_deterministic(entry: dict, rng: np.random.Generator) -> float:
    return float(entry["params"][0])


def _sample_probabilistic_branching(entry: dict, rng: np.random.Generator) -> float:
    return float(rng.choice(entry["samples"]))


_SAMPLERS = {
    "gamma": _sample_gamma,
    "empirical": _sample_empirical,
    "deterministic": _sample_deterministic,
    "probabilistic_branching": _sample_probabilistic_branching,
}


def sample_duration(activity: str, stats_lookup: dict, rng: np.random.Generator) -> float:
    """
    SADECE "ne kadar surer" sorusunu cozer. "Bu aktivite bu vakada hic
    gerceklesecek mi" sorusu BURADA degil, routing/transition seciminde
    (choose_next_activity) cevaplanir - iki mekanizma birbirine
    karistirilmamalidir.

    CRN UYARISI: `rng`, cagiran vakaya ozel akis olmalidir VE bu fonksiyon
    o vakanin kendi SimPy process fonksiyonu icinde, program akisi sirasiyla
    (varis -> istasyon 1 routing -> istasyon 1 sure -> istasyon 2 routing ->
    ...) cagrilmalidir. Performans icin "tum routing kararlarini/sureleri
    bastan topluca cek" gibi bir optimizasyon YAPILMAMALIDIR - bu, rng
    akisinin tuketim sirasini bozar ve senaryolar arasi CRN hizalamasini
    kirar.
    """
    entry = stats_lookup[activity]
    return _SAMPLERS[entry["method"]](entry, rng)


def choose_next_activity(current_activity: str, transitions: dict, rng: np.random.Generator) -> str:
    """Vaka rng'sinden TEK bir agirlikli secim cekimi yapar (routing karari).
    CRN sirasi icin: sample_duration'dan ONCE cagrilmalidir."""
    next_probs = transitions.get(current_activity)
    if not next_probs:
        return CONTROL_END
    activities = list(next_probs.keys())
    probs = list(next_probs.values())
    choice_idx = rng.choice(len(activities), p=probs)
    return str(activities[choice_idx])


# ---------------------------------------------------------------------------
# KPI toplama
# ---------------------------------------------------------------------------

@dataclass
class ActivityEvent:
    case_id: int
    activity: str
    queue_start: float
    service_start: float
    service_end: float

    @property
    def queue_wait_min(self) -> float:
        return self.service_start - self.queue_start

    @property
    def duration_min(self) -> float:
        return self.service_end - self.service_start


@dataclass
class CaseRecord:
    case_id: int
    arrival_time: float
    completion_time: float | None = None


@dataclass
class KPIRecorder:
    events: list = field(default_factory=list)
    cases: dict = field(default_factory=dict)

    def record_event(self, event: ActivityEvent):
        self.events.append(event)

    def record_arrival(self, case_id: int, t: float):
        self.cases[case_id] = CaseRecord(case_id=case_id, arrival_time=t)

    def record_completion(self, case_id: int, t: float):
        self.cases[case_id].completion_time = t


# ---------------------------------------------------------------------------
# SimPy surecleri
# ---------------------------------------------------------------------------

def case_process(env, case_id, case_rng, resources, stats_lookup, transitions, kpi: KPIRecorder):
    kpi.record_arrival(case_id, env.now)
    current = CONTROL_START
    while True:
        next_activity = choose_next_activity(current, transitions, case_rng)
        if next_activity == CONTROL_END:
            break
        duration = sample_duration(next_activity, stats_lookup, case_rng)

        resource = resources[next_activity]
        queue_start = env.now
        with resource.request() as req:
            yield req
            service_start = env.now
            yield env.timeout(duration)
            service_end = env.now

        kpi.record_event(
            ActivityEvent(
                case_id=case_id,
                activity=next_activity,
                queue_start=queue_start,
                service_start=service_start,
                service_end=service_end,
            )
        )
        current = next_activity

    kpi.record_completion(case_id, env.now)


def arrival_process(env, case_streams, inter_arrival_samples_min, demand_scale, resources,
                     stats_lookup, transitions, kpi: KPIRecorder):
    for case_id, case_rng in enumerate(case_streams):
        # Vaka rng akisinin ILK cekimi: varis gecikmesi (CRN sirasi geregi).
        gap = float(case_rng.choice(inter_arrival_samples_min)) / demand_scale
        yield env.timeout(gap)
        env.process(case_process(env, case_id, case_rng, resources, stats_lookup, transitions, kpi))


# ---------------------------------------------------------------------------
# Senaryo calistirici
# ---------------------------------------------------------------------------

def make_case_streams(seed: int, n_cases: int) -> list:
    ss = np.random.SeedSequence(seed)
    return [np.random.default_rng(s) for s in ss.spawn(n_cases)]


def build_resources(env, resource_capacity: dict, capacity_overrides: dict):
    """Kapasite = gozlemlenen max_concurrent (ayni anda aktif islem sayisi),
    n_resources DEGIL. n_resources 3 aylik logda o aktiviteyi YAPMIS TUM
    farkli kaynak sayisidir (Turning & Milling icin 22) ve DES kapasitesi
    icin yaniltici - gercek es-zamanli kapasite cok daha dusuk (8). Bu ayrim
    dogrulanmadan once tum senaryolarda sifir kuyruklama gorulmustu (bkz.
    project_charter.md "Faz 2 Kalibrasyon Duzeltmesi")."""
    resources = {}
    for activity, info in resource_capacity.items():
        capacity = info["max_concurrent"]
        capacity += capacity_overrides.get(activity, 0)
        capacity = max(capacity, 1)
        resources[activity] = simpy.Resource(env, capacity=capacity)
    return resources


def run_scenario(name: str, seed: int, n_cases: int, demand_scale: float,
                  capacity_overrides: dict, stats_lookup: dict, transitions: dict,
                  resource_capacity: dict, inter_arrival_samples_min: list,
                  sim_horizon_min: float) -> tuple[KPIRecorder, dict]:
    env = simpy.Environment()
    resources = build_resources(env, resource_capacity, capacity_overrides)
    kpi = KPIRecorder()
    case_streams = make_case_streams(seed, n_cases)

    env.process(
        arrival_process(
            env, case_streams, inter_arrival_samples_min, demand_scale,
            resources, stats_lookup, transitions, kpi,
        )
    )
    env.run(until=sim_horizon_min)

    resource_capacities = {a: r.capacity for a, r in resources.items()}
    return kpi, resource_capacities


# ---------------------------------------------------------------------------
# KPI hesaplama
# ---------------------------------------------------------------------------

def compute_kpis(kpi: KPIRecorder, resource_capacities: dict, sim_horizon_min: float) -> dict:
    completed = [c for c in kpi.cases.values() if c.completion_time is not None]
    lead_times = [c.completion_time - c.arrival_time for c in completed]

    # Sabit sim_horizon (arbitrer, guvenli-pay ufku) DEGIL, gercek operasyon
    # penceresi (ilk varis -> son servisin bittigi an) kullanilir - hem
    # utilization hem throughput icin. Aksi halde ayni sabit ufka bolunen
    # utilization, talep sikistirildiginda (ayni is daha kisa surede
    # yapildiginda) degismez gibi yanlis gorunur.
    span_min = max((ev.service_end for ev in kpi.events), default=0.0)
    span_min = max(span_min, max((c.arrival_time for c in kpi.cases.values()), default=0.0))

    station_stats = {}
    busy_time = {}
    for ev in kpi.events:
        station_stats.setdefault(ev.activity, {"durations": [], "waits": []})
        station_stats[ev.activity]["durations"].append(ev.duration_min)
        station_stats[ev.activity]["waits"].append(ev.queue_wait_min)
        busy_time[ev.activity] = busy_time.get(ev.activity, 0.0) + ev.duration_min

    station_kpis = {}
    for activity, vals in station_stats.items():
        capacity = resource_capacities.get(activity, 1)
        utilization = busy_time[activity] / (capacity * span_min) if span_min > 0 else None
        station_kpis[activity] = {
            "mean_processing_min": float(np.mean(vals["durations"])),
            "mean_queue_wait_min": float(np.mean(vals["waits"])),
            "utilization": float(utilization) if utilization is not None else None,
            "n_events": len(vals["durations"]),
        }

    throughput_per_day = len(completed) / (span_min / (60 * 24)) if span_min > 0 else None

    return {
        "n_arrived": len(kpi.cases),
        "n_completed": len(completed),
        "mean_lead_time_min": float(np.mean(lead_times)) if lead_times else None,
        "std_lead_time_min": float(np.std(lead_times)) if lead_times else None,
        "throughput_per_day": throughput_per_day,
        "station_kpis": station_kpis,
    }


def write_event_log_csv(kpi: KPIRecorder, path: Path):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["case_id", "activity", "queue_start_min", "service_start_min", "service_end_min"])
        for ev in kpi.events:
            writer.writerow([ev.case_id, ev.activity, ev.queue_start, ev.service_start, ev.service_end])


# ---------------------------------------------------------------------------
# Ana calistirma
# ---------------------------------------------------------------------------

def main():
    stats_lookup = load_stats_lookup()
    flow = load_process_flow()
    transitions = flow["transitions"]
    inter_arrival_samples_min = [h * 60.0 for h in flow["inter_arrival"]["samples_hours"]]
    resource_capacity = load_resource_capacity()

    n_cases = 225
    # Gozlemlenen 225 vakalik pencere ~3 ay surdu; guvenli pay birakmak icin
    # ufuk, baseline ortalama varis hizinin cok uzerinde tutuluyor.
    sim_horizon_min = 200 * 24 * 60  # 200 gun

    scenarios = {
        "baseline": dict(demand_scale=1.0, capacity_overrides={}),
        "demand_+20pct": dict(demand_scale=1.20, capacity_overrides={}),
        "demand_+40pct": dict(demand_scale=1.40, capacity_overrides={}),
        "capacity_+1": dict(demand_scale=1.0, capacity_overrides={BOTTLENECK_ACTIVITY: 1}),
        "capacity_+2": dict(demand_scale=1.0, capacity_overrides={BOTTLENECK_ACTIVITY: 2}),
        "combined_+40pct_+2cap": dict(demand_scale=1.40, capacity_overrides={BOTTLENECK_ACTIVITY: 2}),
    }

    summary = {}
    BASE_SEED = 42
    for name, cfg in scenarios.items():
        kpi, resource_capacities = run_scenario(
            name=name,
            seed=BASE_SEED,  # tum senaryolar AYNI seed -> CRN
            n_cases=n_cases,
            demand_scale=cfg["demand_scale"],
            capacity_overrides=cfg["capacity_overrides"],
            stats_lookup=stats_lookup,
            transitions=transitions,
            resource_capacity=resource_capacity,
            inter_arrival_samples_min=inter_arrival_samples_min,
            sim_horizon_min=sim_horizon_min,
        )
        kpis = compute_kpis(kpi, resource_capacities, sim_horizon_min)
        summary[name] = kpis
        write_event_log_csv(kpi, OUT_DIR / f"des_event_log_{name}.csv")

        bottleneck = kpis["station_kpis"].get(BOTTLENECK_ACTIVITY, {})
        print(
            f"[{name}] tamamlanan={kpis['n_completed']}/{kpis['n_arrived']} "
            f"ort.lead_time={kpis['mean_lead_time_min']:.0f}dk "
            f"throughput/gun={kpis['throughput_per_day']:.2f} "
            f"| {BOTTLENECK_ACTIVITY} util={bottleneck.get('utilization', float('nan')):.2%}"
        )

    with open(OUT_DIR / "des_kpi_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(f"\nKPI ozeti yazildi: {OUT_DIR / 'des_kpi_summary.json'}")


if __name__ == "__main__":
    main()

"""
Faz 3 - Agent Katmani: Faz 2 DES KPI ciktisini okuyup, kural-bazli esik
tespiti + Claude API ile dogal dil KAPASITE PLANLAMA / DARBOGAZ ANALIZI
raporu uretir.

ONEMLI TERMINOLOJI NOTU (bkz. docs/production/project_charter.md): Bu bir
S&OP (Sales & Operations Planning) raporu DEGIL. S&OP capraz fonksiyonel,
talep tahmini + finansal boyutu olan bir is surecidir; burada bunlarin
hicbiri yok. Agent'a "S&OP analisti" DEGIL, "kapasite planlama analisti"
cercevesi verilir.

Mimari: KPI esik asimlari Python'da (deterministik, guvenilir) tespit
edilir; LLM'nin gorevi SADECE bu yapilandirilmis bulgulari dogal dil
rapora donusturmektir - sayilari LLM'nin uydurmasina/yanlis hesaplamasina
izin verilmez.

Girdi:  outputs/production/des_kpi_summary.json
Cikti:  outputs/production/capacity_planning_report.md

Kurulum: ANTHROPIC_API_KEY ortam degiskeni gerekli (proje kokune .env
dosyasi olarak da konabilir, bkz. .env.example).
"""
import json
from pathlib import Path

import anthropic
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = PROJECT_ROOT / "outputs" / "production"

MODEL = "claude-sonnet-5"
BOTTLENECK_ACTIVITY = "Turning & Milling"

# Kural-bazli esik degerleri (deterministik, LLM'e degil buraya ait).
#
# MUTLAK degil GORELI (baseline'a gore artis) esik kullaniliyor - bkz.
# docs/production/project_charter.md "Faz 3 Esik Kalibrasyonu". Mutlak bir
# "utilization >= %60" esiginin nereden geldigi sorulunca savunulabilir bir
# cevap yok. Ayrica dogrulandi: mutlak esikle (eski QUEUE_WAIT_WARN_MIN=2dk)
# BASELINE'IN KENDISI bile "uyari" olarak isaretleniyordu (Turning istasyonu
# baseline'da zaten 6.3dk bekliyor, sadece %10.4 kullanimda) - baseline
# referans noktasi oldugu icin kendine gore "bulgu" uretmesi anlamsizdi. Bu,
# sadece savunulabilirlik degil, yapisal bir hataydi.
#
# Kalibrasyon: Faz 2'nin gozlemlenen senaryo araligina gore secildi (bkz.
# outputs/production/des_kpi_summary.json) - demand_+20pct T&M icin
# +5.3pp/+1.1dk, demand_+40pct icin +10.2pp/+4.1dk uretiyor; esikler bu ikisi
# arasinda net bir ayrim yapacak sekilde konumlandirildi.
UTILIZATION_DELTA_WARN_PP = 0.05  # baseline'a gore +5 yuzde puan
UTILIZATION_DELTA_CRITICAL_PP = 0.10  # baseline'a gore +10 yuzde puan
QUEUE_WAIT_DELTA_WARN_MIN = 1.0  # baseline'a gore +1 dk
QUEUE_WAIT_DELTA_CRITICAL_MIN = 3.0  # baseline'a gore +3 dk


def load_kpi_summary() -> dict:
    with open(OUT_DIR / "des_kpi_summary.json", encoding="utf-8") as f:
        return json.load(f)


def detect_threshold_findings(summary: dict) -> list[dict]:
    """Her senaryo/istasyon icin, BASELINE'A GORE artisi deterministik olarak
    tespit eder (mutlak esik degil - bkz. yukaridaki yorum). Baseline'in
    kendisi hic bir zaman kendine gore bulgu uretmez (delta=0). LLM'e bu
    bulgular yapilandirilmis veri olarak verilir - LLM sayi URETMEZ, sadece
    yorumlar/yazar."""
    findings = []
    baseline_stations = summary["baseline"]["station_kpis"]

    for scenario_name, kpis in summary.items():
        if scenario_name == "baseline":
            continue
        for activity, station in kpis["station_kpis"].items():
            baseline_station = baseline_stations.get(activity)
            if baseline_station is None:
                continue

            util = station["utilization"]
            wait = station["mean_queue_wait_min"]
            d_util = util - baseline_station["utilization"]
            d_wait = wait - baseline_station["mean_queue_wait_min"]

            level = None
            if d_util >= UTILIZATION_DELTA_CRITICAL_PP or d_wait >= QUEUE_WAIT_DELTA_CRITICAL_MIN:
                level = "critical"
            elif d_util >= UTILIZATION_DELTA_WARN_PP or d_wait >= QUEUE_WAIT_DELTA_WARN_MIN:
                level = "warn"
            if level:
                findings.append(
                    {
                        "scenario": scenario_name,
                        "activity": activity,
                        "level": level,
                        "utilization": round(util, 4),
                        "utilization_delta_vs_baseline_pp": round(d_util * 100, 2),
                        "mean_queue_wait_min": round(wait, 2),
                        "mean_queue_wait_delta_vs_baseline_min": round(d_wait, 2),
                    }
                )
    return findings


def build_prompt_payload(summary: dict, findings: list[dict]) -> dict:
    scenario_overview = {
        name: {
            "n_completed": kpis["n_completed"],
            "mean_lead_time_min": round(kpis["mean_lead_time_min"], 1),
            "throughput_per_day": round(kpis["throughput_per_day"], 3),
            f"{BOTTLENECK_ACTIVITY}_utilization": round(
                kpis["station_kpis"].get(BOTTLENECK_ACTIVITY, {}).get("utilization", 0.0), 4
            ),
            f"{BOTTLENECK_ACTIVITY}_mean_queue_wait_min": round(
                kpis["station_kpis"].get(BOTTLENECK_ACTIVITY, {}).get("mean_queue_wait_min", 0.0), 2
            ),
        }
        for name, kpis in summary.items()
    }
    return {
        "scenario_overview": scenario_overview,
        "threshold_findings": findings,
        "known_limitations": [
            "Kapasite degerleri (max_concurrent), 3 aylik pencerede gozlemlenen "
            "maksimum es-zamanlilik uzerinden turetilen bir ALT SINIR tahminidir; "
            "gercek kurulu kapasite (fiziksel makine/operator sayisi) daha "
            "yuksek olabilir.",
            "Sure ve varis-arasi dagilimlari buyuk olcude ampirik/bootstrap "
            "ornekleme kullaniyor (Poisson/parametrik varsayimlar KS testiyle "
            "reddedildi) - bu, dusuk ortalama kullanimda bile gecici "
            "kuyruklanma (burstiness) etkisini yakalar, ama sonuclarin "
            "gozlemlenen 225 vakalik pencereye bagimli oldugu anlamina da gelir.",
        ],
    }


SYSTEM_PROMPT = """\
Sen bir KAPASITE PLANLAMA / DARBOGAZ ANALIZI uzmanisin. S&OP (Sales & \
Operations Planning) analisti DEGILSIN - bu rapor S&OP'nin kendisi degil, \
boyle bir surece GIRDI olabilecek teknik bir kapasite analizidir. \
Raporunda talep tahmini, finansal etki veya capraz fonksiyonel \
uzlasma iddialarinda BULUNMA - bunlar bu analizin kapsaminda degil.

Sana yapilandirilmis JSON veri verilecek: senaryo bazli KPI ozeti, kural-bazli \
(Python tarafinda hesaplanmis) esik asim bulgulari, ve bilinen sinirlamalar. \
Butun sayisal degerler zaten hesaplanmis - SEN YENI SAYI URETME, SADECE \
verilen sayilari dogru sekilde aktarip yorumla ve is onerisi yaz.

Rapor Turkce olsun ve su bolumleri icersin:
1. Yonetici Ozeti (3-4 cumle)
2. Senaryo Karsilastirmasi (baseline vs digerleri, verilen sayilarla)
3. Darbogaz Tespiti (esik asim bulgularina dayanarak)
4. Oneri (hangi senaryo/mudahale ne zaman gerekli - kosullu oneri, "su anda X \
gerekmez ama Y durumunda gerekir" formatinda)
5. Sinirlamalar (verilen bilinen sinirlamalari mutlaka dahil et, uydurma \
sinirlama ekleme)

Markdown formatinda yaz."""


def generate_report(payload: dict) -> str:
    client = anthropic.Anthropic()  # ANTHROPIC_API_KEY ortam degiskeninden okunur
    response = client.messages.create(
        model=MODEL,
        max_tokens=4096,
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": (
                    "Asagidaki DES simulasyon KPI verisinden kapasite planlama "
                    "raporu yaz:\n\n" + json.dumps(payload, ensure_ascii=False, indent=2)
                ),
            }
        ],
    )
    return next(block.text for block in response.content if block.type == "text")


def main():
    load_dotenv(PROJECT_ROOT / ".env")

    summary = load_kpi_summary()
    findings = detect_threshold_findings(summary)
    print(f"Esik asimlari tespit edildi: {len(findings)} bulgu")
    for f in findings:
        print(f"  [{f['level']}] {f['scenario']} / {f['activity']}: util={f['utilization']:.1%}")

    payload = build_prompt_payload(summary, findings)
    report_text = generate_report(payload)

    out_path = OUT_DIR / "capacity_planning_report.md"
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(report_text)
    print(f"\nRapor yazildi: {out_path}")


if __name__ == "__main__":
    main()

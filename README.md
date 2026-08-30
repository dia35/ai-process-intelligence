# Kapasite Planlama / Darboğaz Analizi — Gerçek Üretim Verisiyle Process Mining + DES Simülasyon + LLM Agent Raporlama

Bu proje gerçek bir üretim event log'undan (Production.xes) süreç madenciliği
ile darboğaz/kapasite istatistikleri çıkarır, bu istatistiklerle kalibre
edilmiş bir discrete-event simülasyon (SimPy) kurar, ve bir LLM agent'ı bu
simülasyonun KPI çıktısını otomatik olarak kapasite planlama raporuna
dönüştürür.

**Bu bir S&OP (Sales & Operations Planning) raporu DEĞİLDİR** — talep
tahmini, çapraz fonksiyonel uzlaşma veya finansal boyut içermez. Doğru
çerçeve: **kapasite planlama / darboğaz analizi**, gerçek bir S&OP sürecine
girdi olabilecek teknik bir bileşen. Detay için `docs/production/technical_report.md`.

## Mimari

```
Production.xes (gerçek ERP üretim event log'u, 225 vaka, 26 aktivite)
        │  process mining (PM4Py) — 4 farklı süre modelleme yöntemi
        ▼
SimPy DES simülasyonu — CRN ile 6 senaryo (baseline, talep +%20/+%40,
        kapasite +1/+2, kombine)
        │
        ├─▶ Agent katmanı (Claude API) → capacity_planning_report.md
        └─▶ Görselleştirme → analitik grafikler + HTML/SVG replay
```

## İlgili Çalışmalar — dürüstlük notu

Production.xes, akademik süreç madenciliği literatüründe tanınan bir
benchmark veri setidir (Camargo/Dumas/González-Rojas grubunun Simod/
DeepSimulator araçları; Bejarano ve diğerleri 2023, aynı veri setiyle "what-if
kaynak tahsisi" konusunu inceliyor). Bu proje **"gerçek bir şirketin kararını
çözdüm"** iddiasında bulunmuyor — veri seti zaten bir araştırma benchmark'ı.
Projenin özgün katkısı: bu bilinen analiz yaklaşımını standart araçlarla
(SimPy) yeniden ele almak ve literatürde olmayan bir katman eklemek — **LLM
tabanlı otomatik raporlama agent'ı**. Detay: `docs/production/technical_report.md`
"İlgili Çalışmalar" bölümü.

## Klasör Yapısı

```
scripts/production/
  01_process_mining.py      # Faz 1: süre dağılımları, kaynak kapasitesi
  02_process_flow.py        # Faz 1b: routing olasılıkları, varış süreci
  03_des_simulation.py      # Faz 2: SimPy DES motoru, 6 senaryo
  04_agent_report.py        # Faz 3: KPI → doğal dil kapasite planlama raporu
  05_analytics_charts.py    # Faz 4: analitik grafikler (matplotlib/plotly)
  06_build_replay_html.py   # Faz 4: HTML/SVG event-log replay üretici

outputs/production/
  activity_stats.csv, high_volume_distributions.json,
  low_volume_branching.json, resource_capacity.json   # Faz 1 çıktıları
  process_flow.json                                    # Faz 1b çıktısı
  des_kpi_summary.json, des_event_log_<senaryo>.csv     # Faz 2 çıktıları
  capacity_planning_report.md                           # Faz 3 çıktısı
  figures/*.png, replay.html                            # Faz 4 çıktıları

docs/production/project_charter.md   # Tüm karar noktaları, düzeltmeler,
                                       # bulgular — kronolojik proje günlüğü
docs/production/technical_report.md  # Bu projenin nihai, okunabilir raporu
```

## Nasıl Çalıştırılır

```bash
cd ai-process-intelligence
source venv/Scripts/activate   # veya Windows'ta venv\Scripts\activate

python scripts/production/01_process_mining.py
python scripts/production/02_process_flow.py
python scripts/production/03_des_simulation.py
python scripts/production/05_analytics_charts.py
python scripts/production/06_build_replay_html.py

# Faz 3 (agent raporu) için ANTHROPIC_API_KEY gerekli (.env dosyasına ekleyin,
# bkz. .env.example). NOT: depodaki örnek capacity_planning_report.md bu
# script çalıştırılarak DEĞİL, geliştirme sırasında API maliyetinden kaçınmak
# için Claude üzerinden eşdeğer şekilde üretildi — script kodu gerçek
# kullanım için doğru ve çalışır durumda.
python scripts/production/04_agent_report.py
```

`replay.html`'i doğrudan bir tarayıcıda açarak görüntüleyebilirsiniz (sunucu
gerekmez, tüm veri dosyaya gömülü).

## Bilinen Sınırlamalar

- **Kapasite (`max_concurrent`)** gözlemlenen 3 aylık pencerede görülen
  maksimum eş-zamanlılıktan türetildi — bu bir **alt sınır** tahminidir,
  gerçek kurulu kapasite daha yüksek olabilir.
- **Süre ve varış dağılımları** büyük ölçüde ampirik/bootstrap örnekleme
  kullanıyor (parametrik varsayımlar KS testiyle reddedildi) — sonuçlar
  gözlemlenen 225 vakalık pencereye bağımlı.
- **Tek replikasyon (seed=42)** kullanıldı; CRN ile gürültü büyük ölçüde
  azaltılsa da tamamen sıfırlanmadı — güven aralığı için çoklu replikasyon
  önerilir, bu projede yapılmadı.
- **Faz 3 agent raporu**, gerçek Anthropic API çağrısıyla değil, Claude
  üzerinden (abonelik kapsamında, ücretsiz) eşdeğer şekilde üretildi — script
  kodu gerçek kullanım için doğru, ama depodaki örnek çıktı bu şekilde
  üretilmedi.
- **HTML replay'in etkileşimli akışı** (play/pause/hız/scrubber) headless
  ortamda test edilemedi; statik render doğrulandı ama etkileşimli kullanım
  kullanıcı tarafından manuel test edilmedi.

## Eski Faz (arşiv)

Bu projenin ilk kapsamı BPI Challenge 2017 (kredi başvuru süreci) event
log'uyla başladı (`scripts/`, `docs/`, `data/raw/BPI Challenge 2017.xes`).
Bu, mevcut Production.xes çalışmasının yerini almadı — ayrı, tamamlanmamış
bir ilk deneme olarak saklı kalıyor.

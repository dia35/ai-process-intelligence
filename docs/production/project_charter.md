# Proje Sartnamesi: Production.xes Sureç Madenciligi + DES + Agent Raporlama

Kaynak: `proje-sartnamesi.md` (Claude.ai oturumunda tasarlandi, 2026-08-30'da
Claude Code'a devredildi). Bu dosya, o tasarimin projeye islenmis, karar
noktalari netlesmis halidir.

## Pivot Notu

Bu, onceki BPI Challenge 2017 fazinin (bkz. `docs/dataset_selection_rationale.md`,
`docs/week1_eda_summary.md`) yerini alan yeni bir kapsam degil, projeye eklenen
**ikinci, daha ileri bir hat**: gercek uretim event log'u (Production.xes) uzerinde
process mining + DES simulasyon + LLM agent raporlama + gorsellestirme. Eski
BPIC 2017 EDA calismasi `scripts/`, `docs/`, `data/raw/BPI Challenge 2017.xes`
altinda saklı kaliyor; yeni calisma `scripts/production/`, `docs/production/`,
`data/raw/production/`, `outputs/production/` altinda ilerliyor.

## Amac

Gercek bir uretim event log'undan sureç madenciligi ile darbogaz/kapasite
istatistikleri cikarmak, bu istatistiklerle kalibre edilmis bir discrete-event
simulasyon (dijital ikiz) kurmak, ve bir LLM agent'inin bu simulasyonun KPI
ciktisini otomatik olarak kapasite planlama / darbogaz analizi raporu +
oneriye donusturmesini saglamak.

**Terminoloji duzeltmesi (2026-08-30, `faz2-sonrasi-duzeltmeler.md`):** Bu
proje bir S&OP (Sales & Operations Planning) sureci DEGIL. S&OP; talep
tahmini + kapasite + finansal plani capraz fonksiyonel (satis, pazarlama,
uretim, finans) olarak uzlastiran, aylik dongusu olan bir is surecidir.
Burada talep tahmini yok (senaryo olarak %20/%40 varsayiliyor), capraz
fonksiyonel uzlasma yok, finansal boyut yok. Dogru isim: **kapasite planlama /
darbogaz analizi**. Boyle bir analiz, gercek bir S&OP surecinin "Supply
Review / Capacity Reconciliation" adimina GIRDI olabilir — S&OP'nin kendisi
degil. Faz 3'te agent'a "sen bir S&OP analistisin" DEGIL, "sen bir kapasite
planlama analistisin" cercevesi verilecek.

**Nihai cikti:** GitHub reposu + statik yazili teknik rapor (canli demo degil).

## Ilgili Calismalar (2026-08-30)

Production.xes (MP - Manufacturing Production log), akademik surec madenciligi
literaturunde tanidik bir kiyaslama (benchmark) veri setidir - orijinal amaci
gercek bir sirketin uretim kararini desteklemek DEGIL, otomatik BPS (Business
Process Simulation) model kesif algoritmalarini test etmektir:

- Camargo, Dumas, Gonzalez-Rojas (2020), "Automated discovery of business
  process simulation models from event logs" (Decision Support Systems) -
  Simod aracinin kiyaslama veri setlerinden biri.
- Camargo, Dumas, Gonzalez-Rojas (2022), DeepSimulator (CAiSE'22) - ayni
  veri seti, DL+DDS hibrit yaklasimla.
- **Bejarano, Baron, Gonzalez-Rojas, Camargo (2023), "Discovering optimal
  resource allocations for what-if scenarios using data-driven simulation"**
  (Frontiers in Computer Science) - bu MP event log'unu vaka calismasi
  olarak kullanarak, TAM OLARAK bu projenin sorusunu (kaynak tahsisi
  what-if senaryolari) inceliyor.

**Durustluk notu:** Bu projenin "gercek bir sirketin kapasite kararini
 cozdum" gibi bir iddiasi yok - boyle bir iddia savunmasiz olur, cunku veri
seti zaten bir arastirma benchmark'i. Projenin gercek katkisi/farkliligi:
Bejarano ve digerlerinin akademik makalesindeki soruyu (kaynak tahsisi
what-if analizi) standart araclarla (Simod gibi ozellesmis bir arac yerine
SimPy) yeniden ele almak, VE literaturde olmayan bir katman eklemek: **LLM
tabanli otomatik yorumlama/raporlama agent'i** (Faz 3). Ne Simod ne
DeepSimulator ne de Bejarano'nun calismasi, simulasyon ciktisini dogal dilde
kapasite planlama raporuna donusturmuyor - bu, bu projenin ozgun katkisi.

## Veri Seti — Production.xes

- Kaynak: `AdaptiveBProcess/DeepSimulator` GitHub reposu,
  `input_files/event_logs/Production.xes`
- Yerel kopya: `data/raw/production/Production.xes`
- Dogrulanmis yapi (2026-08-30, PM4Py ile): 225 vaka, 9,906 olay, 26 aktivite
  (Start/End kontrol olaylari dahil), 48 kaynak, 2012-01-02 → 2012-03-31
- `lifecycle:transition` = start/complete ciftleri → gercek islem suresi
  hesaplanabiliyor (`pm4py.objects.log.util.interval_lifecycle.to_interval`)
- `org:resource` → DES kaynak kapasitesi buradan turetiliyor

## Aktivite Frekans Dagilimi — Faz 1 Sonucu (dogrulandi, bkz. altta)

Sartnamedeki tahmin "10 yuksek hacimli + 16 dusuk hacimli = 26" idi; gercek
calisma sonucu **10 yuksek hacimli + 14 dusuk hacimli + 2 kontrol olayi
(Start/End) = 26**. Fark onemsiz (sartnamedeki ornek listesi zaten 14 aktivite
iceriyordu, "16" toplam sayisi ufak bir hesap sapmasiydi) — modelleme
yaklasimini etkilemiyor.

- **Yuksek hacimli (>=90 gozlem, istatistiksel dagilim fit edildi):**
  Turning & Milling (1269), Round Grinding (774), Final Inspection Q.C. (550),
  Turning & Milling Q.C. (522), Lapping (370), Packing (277), Laser Marking
  (252), Turning (127), Flat Grinding (114), Grinding Rework (97)
  - Tumune gamma dagilimi en iyi uyumu verdi (KS istatistigi lognormal'dan
    dusuk), **Packing haric**: Packing'in 277 gozleminin tamami tam olarak
    60 dakika (varyans sifir) → sabit gecikme olarak modellendi, dagilim fit
    edilmedi.
- **Dusuk hacimli (<90 gozlem, frekans + gozlemlenen aralik):**
  Turning Q.C. (55), Turn & Mill & Screw Assem (35), Milling (30), Fix (6),
  Change Version (4), Nitration Q.C. (4), SETUP Turning & Milling (3), Stress
  Relief (3), Turning Rework (3), Setup (2), Rework Milling (2), Round Q.C. (2),
  Final Inspection (1), Milling Q.C. (1)

## Karar Noktalari — NETLESTI (2026-08-30, kullanici onayi)

- **What-if senaryo tipi:** (c) İkisi birlikte — talep artisi + kapasite
  mudahalesi, once-sonra karsilastirmasi. Faz 2'de uygulanacak.
- **KPI seti:** Sartnamede onerilen 5 KPI aynen onaylandi:
  istasyon bazli ortalama islem/kuyruk suresi, istasyon kullanim orani, vaka
  bazli lead time, WIP, throughput.

## Teknoloji Kararlari

- DES: SimPy (Arena/AnyLogic degil — otomasyon hikayesi icin agent'in
  simulasyonu Python icinden tetikleyip okuyabilmesi kritik)
- Gorsellestirme: SimPy event log → HTML/SVG/Canvas replay + matplotlib/plotly
  analitik grafikler (ikisi de garanti teslimat)
- Agent: Claude API, basit tool-use (LangGraph/CrewAI gibi framework yok)

## Guncelleme (2026-08-30) — proje-sartnamesi_1.md ile revize

Claude.ai oturumunda Faz 1 KS testi sonuclari degerlendirilip dagilim
stratejisi revize edildi ve senaryo netlesti. Kaynak: `proje-sartnamesi_1.md`
(proje kokune eklendi).

**Dagilim stratejisi (nihai, 4 farkli yontem):**
- **Gamma (2 istasyon, iyi uyum, p>=0.05):** Turning (p=0.458),
  Grinding Rework (p=0.960)
- **Ampirik/bootstrap (7 istasyon — sartnamede "8" deniyor, gercekte 7,
  yine kucuk bir sayim sapmasi):** Turning & Milling, Round Grinding,
  Final Inspection Q.C., Turning & Milling Q.C., Lapping, Laser Marking,
  Flat Grinding — gamma/lognormal yapisal olarak uymuyor, DES'te gozlemlenen
  degerlerden dogrudan rastgele cekim yapilacak
- **Deterministik (1 istasyon):** Packing, sabit 60 dk (dogrulandi, veri
  artefakti degil)
- **Olasiliksal dallanma (14 aktivite):** dusuk hacim, gozlemlenen degerlerden
  dogrudan cekim + frekans agirlikli routing

`scripts/production/01_process_mining.py` bu stratejiye gore guncellendi;
JSON ciktilarina artik `method` alani (`gamma`/`empirical`/`deterministic`/
`probabilistic_branching`) ve ampirik/dallanma durumlari icin ham `samples`
dizisi ekleniyor (SimPy'de bootstrap orneklemesi icin).

**Senaryo (kesinlesti):** Talep artisi (%20 ve %40) + Turning & Milling
istasyonuna kapasite ekleme (1-2 kaynak) — ayri ayri ve birlikte calistirilip
KPI etkisi karsilastirilacak. Turning & Milling secildi cunku ayni anda en
yuksek hacim (1269), en uzun ortalama sure (305 dk) ve en genis kaynak
havuzuna (22) sahip — birincil darbogaz adayi.

## Faz 1b — Surec Akisi Cikarimi (yeni, Faz 2 on kosulu)

`scripts/production/02_process_flow.py` eklendi. Cikti: `outputs/production/process_flow.json`
- **Directly-follows gecis olasiliklari:** her aktivite icin bir sonraki
  aktivitenin frekans agirlikli olasilik dagilimi (Start dahil — ornegin
  Start sonrasi %61.3 ihtimalle Turning & Milling ile basliyor)
- **Vaka varis sureci (inter-arrival):** ortalama 9.86 saat, std 13.88 saat.
  Exponansiyel (Poisson varis) varsayimi KS testiyle reddedildi (p=0.034) →
  ampirik/bootstrap orneklemeye gecildi (gozlemlenen saat farklarindan
  dogrudan cekim).

## Faz 2 On Kosullari (2026-08-30, `faz2-on-kosullar.md`'den)

**CRN (Common Random Numbers) stratejisi:** Senaryolar (baseline, talep artisi,
kapasite ekleme, birlikte) karsilastirilirken KPI farkinin gercek mudahaleden
mi gurultuden mi geldigini ayirt etmek icin vaka basina bagimsiz rng akisi
kullanilacak (`np.random.SeedSequence(seed).spawn(n_cases)`), TEK paylasilan
global rng degil — cunku kuyruklama dinamigi senaryolar arasi event sirasini
degistirir, tek akis kullanilirsa CRN hizalamasi bozulur. Replication basina
seed = BASE_SEED + replication_id, ayni seed baseline ve tum what-if
varyantlari arasinda paylasilir.

**Olma olasiligi vs. sure ayrimi (dogrulandi):** Nadir aktivitelerin bir
vakada gerceklesip gerceklesmeyecegi `process_flow.json`'daki directly-follows
gecis olasiliklariyla (routing katmani) kontrol ediliyor (orn. "Turning &
Milling Q.C. -> Fix: p=0.0019"). `sample_duration` sadece routing zaten "evet"
dedikten sonra sureyi orneklemekle sorumlu — iki mekanizma karismiyor. Kod
tarafinda bu ayrim `sample_duration` docstring'inde acikca belirtilecek.

**Kritik uyari (tuketim sirasi):** Vaka-ozel rng, SADECE o vakanin kendi SimPy
process fonksiyonu icinde, program akisi sirasiyla (varis gecikmesi -> her
istasyonda once routing cekimi sonra sure cekimi) tuketilmelidir. "Performans
icin tum routing kararlarini/sureleri bastan topluca cek" gibi bir
optimizasyon YAPILMAMALIDIR — sirayi bozar ve CRN hizalamasini kirar.

## Faz 2 — SimPy DES Motoru (tamamlandi)

`scripts/production/03_des_simulation.py` yazildi. Mimari: `sample_duration()`
dict-based factory (`_SAMPLERS`) ile 4 yontemi dispatch ediyor, vaka-ozel rng
akislari (`np.random.SeedSequence(seed).spawn(n_cases)`) ile CRN saglaniyor,
talep artisi ayni 225 vaka sablonunun varis-arasi suresini olcekleyerek
modelleniyor (yeni hayali vaka eklenmiyor).

### Kalibrasyon Duzeltmesi (kritik, kodlama sirasinda bulundu)

Ilk calistirmada TUM senaryolarda lead time ve throughput birebir ayniydi
(fark: 3.6e-11, yani sifir) — kuyruklama hic olusmuyordu. Kok neden:
`resource_capacity.json`'daki `n_resources` (bir aktiviteyi 3 aylik logda
YAPMIS TUM farkli kaynak sayisi, orn. Turning & Milling icin 22) DES kapasitesi
olarak kullanilmisti. Bu yanlis — gercek es-zamanli kapasite cok daha dusuk.

Dogrulama: Turning & Milling icin ham start/complete zaman cizgisinde
gercek maksimum es-zamanli aktif islem sayisi hesaplandi (interval overlap
sayimi) = **8**, kayitli 22 degil.

Duzeltme: `01_process_mining.py`'ye `max_concurrent_instances()` eklendi,
`resource_capacity.json`'a her aktivite icin `max_concurrent` alani eklendi.
`03_des_simulation.py` artik kapasite olarak `max_concurrent` kullaniyor
(`n_resources` referans/raporlama icin JSON'da duruyor). Ayrica throughput ve
utilization hesaplari, yapay olarak sabit tutulan `sim_horizon_min` (200 gun
guvenlik payi) yerine gercek operasyon penceresine (ilk varis -> son servisin
bittigi an) gore duzeltildi — aksi halde ayni sabit paydaya bolundukleri icin
senaryolar arasi fark maskeleniyordu.

### Sonuclar (duzeltme sonrasi, tum senaryolar seed=42, CRN)

| Senaryo | Lead time (dk, ort.) | Throughput/gun | T&M utilization | T&M kuyruk bekleme (dk) |
|---|---|---|---|---|
| baseline | 3483 | 2.24 | 33.50% | 0.00 |
| demand +20% | 3492 | 2.59 | 38.76% | ~2 (ara deger) |
| demand +40% | 3510 | 2.92 | 43.69% | 4.07 |
| capacity +1 | 3483 | 2.24 | 29.78% | 0.00 |
| capacity +2 | 3483 | 2.24 | 26.80% | 0.00 |
| demand+40% & capacity+2 (birlikte) | 3491 | 2.92 | 34.95% | ~dusuk |

**Yorum:** Baseline'da (gercek gozlemlenen 3 aylik talep) Turning & Milling'de
kuyruklama pratikte yok (%33.5 kullanim, 0 dk bekleme) — sistem zaten
gevsek/bol kapasiteli. Bu yuzden capacity_+1/+2 tek basina baseline talebinde
KPI'yi degistirmiyor (cozecek bir kuyruklama sorunu yok). Talep %40 arttiginda
gercek kuyruklama ortaya cikiyor (4.07 dk ort. bekleme, utilization %43.7'ye
cikiyor); kapasite eklemesi bu durumda utilization'i %34.95'e geri cekiyor.
Bu, savunulabilir bir kapasite planlama anlatisi: "mevcut talepte ek
kapasiteye gerek yok, ama %40 buyume senaryosunda kapasite eklemesi
darbogazi onliyor."

**Sinirlama notu (kapasite):** `max_concurrent` (T&M icin 8), 3 aylik
pencerede gozlemlenen maksimum es-zamanliliktan turetildi — bu bir ALT SINIR
tahminidir, gercek kurulu kapasite (fiziksel makine/operator sayisi) daha
yuksek olabilir; o donemde 9+ makine hic ayni anda calismamis olabilir, bu
sistemin 9 makineye "sahip olmadigi" anlamina gelmez.

**Dikkat cekici bulgu:** T&M utilization %40 talep artisinda bile sadece
%43.7 (teorik kapasitenin yarisindan az), ama buna ragmen bekleme suresi ve
throughput olculebilir sekilde degisiyor. Klasik kuyruk teorisinde (M/M/c)
dusuk ortalama kullanimda darbogaz beklenmez — ama model gercek, ampirik
(Poisson olmayan) varis ve sure dagilimlarini kullandigi icin, gercek
dunyadaki degiskenlik ("burstiness") dusuk ortalama kullanimda bile gecici
kuyruklanma yaratabiliyor. Bu, idealize edilmis (Poisson/ussel) varsayimlarla
kacirilacak bir etki — ampirik dagilim kullanma kararinin somut kaniti.

Ciktilar: `outputs/production/des_kpi_summary.json`,
`outputs/production/des_event_log_<senaryo>.csv` (Faz 4 animasyonu icin).

## Faz 3 — Agent Katmani (kod tamamlandi, calistirma icin API anahtari bekliyor)

`scripts/production/04_agent_report.py` yazildi. Model: `claude-sonnet-5`
(kullanici tercihi — Opus 5 varsayilan onerilen olsa da maliyet/performans
dengesi icin Sonnet 5 secildi).

**Mimari:** KPI esik asimlari Python'da deterministik olarak tespit edilir
(`detect_threshold_findings`) — LLM'e bu bulgular hazir yapilandirilmis veri
olarak verilir, LLM SAYI URETMEZ, sadece yorumlayip dogal dil rapora
donusturur. Sistem promptu acikca "sen bir kapasite planlama analistisin,
S&OP analisti degilsin" cercevesini veriyor ve bilinen sinirlamalari
(max_concurrent alt sinir, ampirik dagilim) rapora dahil etmesini zorunlu
kiliyor.

**Esik Kalibrasyonu (revize edildi):** Ilk versiyon mutlak esik kullaniyordu
(utilization >=60%/80%, kuyruk bekleme >=2dk). Bu YANLIS bulundu: mutlak bir
"%60" esiginin nereden geldigi sorulunca savunulabilir cevap yok, ustelik
dogrulama sirasinda BASELINE'IN KENDISI bile bu esikle "uyari" olarak
isaretleniyordu (Turning istasyonu baseline'da zaten 6.3dk bekliyor, sadece
%10.4 kullanimda — dusuk-hacim/yuksek-degiskenlik kombinasyonu boyle).
Baseline referans noktasi oldugu icin kendine gore bulgu uretmesi yapisal
bir hataydi, sadece savunulabilirlik sorunu degil.

Duzeltme: esikler artik BASELINE'A GORE GORELI ARTIS olarak tanimli —
utilization icin +5pp (warn) / +10pp (critical), kuyruk bekleme icin +1dk
(warn) / +3dk (critical). Bu sekilde baseline hicbir zaman kendine gore
bulgu uretmez (delta=0), ve esik degerleri Faz 2'nin gozlemlenen senaryo
araligina (demand+20%: +5.3pp/+1.1dk, demand+40%: +10.2pp/+4.1dk) gore
kalibre edildi — "baseline'a gore X puan artti" sorusu her zaman veriye
dayali cevaplanabilir.

Yeniden calistirilan tespit sonuclari (des_kpi_summary.json'a karsi):
- demand+20%: T&M warn (+5.3pp), Turning warn (+2.19dk bekleme artisi)
- demand+40%: T&M critical (+10.2pp), Turning critical (+3.76dk), Round
  Grinding warn (+6.2pp)
- capacity+1/+2 (tek basina): HICBIR bulgu yok (beklenen — sadece iyilesme var)
- combined (+40% talep & T&M'ye +2 kapasite): Round Grinding ve Turning HALA
  isaretleniyor — cunku kapasite SADECE T&M'ye eklendi, digerlerine degil.
  Bu, agent'in raporunda vurgulayabilecegi ayri bir bulgu: tek istasyona
  kapasite eklemek, talep artisinda digerlerine tasan kuyruklama etkisini
  cozmuyor.

**Kurulum:** `ANTHROPIC_API_KEY` ortam degiskeni (veya proje kokunde `.env`,
bkz. `.env.example`) gerekli — kullanici kendi ortaminda tanimlayacak.
`.gitignore` eklendi (`.env`, `venv/`, ham `.xes` dosyalari).

**Calistirma notu (2026-08-30) — SEFFAFLIK ICIN ONEMLI:** Depodaki
`outputs/production/capacity_planning_report.md`, `04_agent_report.py`
gercekten calistirilarak (Anthropic API'sine ucretli cagri yaparak)
URETILMEDI — kullanici API maliyetinden kacinmak istedi. Bunun yerine,
Claude (Claude.ai/Desktop uzerinden, abonelik kapsaminda ucretsiz) ayni
girdiyi (`des_kpi_summary.json`) okuyup, script'in `detect_threshold_findings`
mantigini elle (Python calistirmadan, hesaplayarak) dogrulayip, ayni sistem
promptu cercevesiyle esdeger bir rapor uretti. Script kodu REPO'DA KALIYOR
ve projenin "production" implementasyonunu temsil ediyor — bu, gercek
kullanimda API'nin nasil cagrilacagini gosteren calisan kod. Teknik raporda/
README'de bu ayrim acikca belirtilmeli: "Bu depodaki ornek rapor, gelistirme
surecinde API maliyetinden kacinmak icin Claude uzerinden esdeger sekilde
uretilmistir; gercek kullanimda script dogrudan Anthropic API'sini cagirir."

Cikti: `outputs/production/capacity_planning_report.md` (yukaridaki notla
birlikte degerlendirilmeli).

## Faz 4 — Gorsellestirme ve Entegrasyon (tamamlandi)

Karar noktalari (kullanici onayli, 2026-08-30, `faz4-baslangic.md`):
- **Karsilastirma modu:** Dropdown ile tek senaryo secimi + yaninda KPI ozet
  paneli (yan yana iki panel DEGIL — daha basit, KPI farki zaten grafiklerle
  gorulebiliyor).
- **Teknoloji:** Saf SVG + vanilla JS (D3 yok, harici bagimlilik yok, tek
  HTML dosyasi).
- **Layout:** 10 yuksek hacimli istasyon ana akista (soldan saga, gozlemlenen
  ortalama sira indeksine gore siralanmis: Turning -> Turning & Milling ->
  Grinding Rework -> Turning & Milling Q.C. -> Packing -> Lapping -> Final
  Inspection Q.C. -> Laser Marking -> Flat Grinding -> Round Grinding), 14
  dusuk hacimli aktivite ikinci sirada kucuk kutular.
- **Performans:** Her senaryo ~4109 event satiri (CRN sayesinde tum
  senaryolarda ayni sayida, sadece zamanlama farkli) — zaman penceresi
  sinirlamasina GEREK YOK, tum 77 gunluk veri tek seferde yuklenebiliyor.

**Teslimat 1 — Analitik grafikler** (`scripts/production/05_analytics_charts.py`):
dataviz skill referans paleti kullanildi (sabit senaryo->renk eslemesi tum
grafiklerde ayni — kimlik renkle tasiniyor, sira ile degil). 3 grafik:
`utilization_by_station.png` (esik bulgularinda isaretlenen 3 istasyonun
senaryo karsilastirmasi), `bottleneck_heatmap.png` (10 istasyon x 6 senaryo),
`before_after_comparison.png` (baseline/demand+40%/combined, 3 KPI paneli).
Her grafikte Faz 2 sinirlama notu dipnot olarak var.

**Teslimat 2 — HTML/SVG/JS replay** (`scripts/production/06_build_replay_html.py`
→ `outputs/production/replay.html`, ~1.7MB, tum 6 senaryo verisi gomulu):
istasyon kutulari + vaka isaretleri (bekleyen=sari, isleyen=yesil, status
rengi tek basina anlam tasimasin diye legend'de etiketli). Play/pause, hiz
secimi, scrubber, senaryo dropdown + KPI paneli.

## Faz 4 Gorsel Revizyon (2026-08-30, `faz4-tasarim-iyilestirme.md`)

Ilk surumun elestirisi hakli cikti: (1) 10/14 istasyon ayrimi gorsel olarak
ayirt edilemiyordu (hepsi ayni boyuttaydi), (2) vaka isaretleri kutudan
kutuya ANLIK geciyordu, gercek hareket yoktu, (3) KPI paneli duz metin
listesiydi, (4) genel gorsel dil jenerik/konusuz.

**Uygulanan duzeltmeler:**
- Kutu genisligi artik `n_obs`'a (Faz 1'in gercek gozlemlenen aktivite
  frekansi) gore logaritmik olcekleniyor (`74 + ln(n_obs)*20`) — Turning &
  Milling (n=1269) ile Turning Q.C. (n=55) artik gorsel olarak ayirt
  edilebiliyor.
- Vaka isaretleri artik GERCEKTEN hareket ediyor: istasyon/durum degisimi
  tespit edildiginde 280ms'lik duvar-saati interpolasyonuyla eski konumdan
  yeni konuma kayiyor (sim zamanindan bagimsiz gorsel katman, veriye
  dokunmuyor).
- KPI paneli "gosterge karti" formatina cevrildi: buyuk monospace sayi +
  etiket + (T&M kullanim icin) mini bar.
- Estetik yon: "teknik sema / atolye gosterge paneli" — koyu blueprint
  lacivert zemin (#14213D), mat amber/yesil durum lambalari (#E3A008 /
  #4C9A6B), kondanse baslik tipografisi + monospace veri/etiket tipografisi.
  Baglanti hatlari (dimension-line stili) ana akis istasyonlari arasina
  eklendi.
- Turkce karakterler duzeltildi (onceki ASCII indirgeme sadece .py yorum
  alsikanligindan kaynaklaniyordu, teknik bir gerekce yoktu — HTML zaten
  UTF-8).

**Bulunan ve duzeltilen bir kod hatasi (bu revizyon sirasinda):** Ilk hareket
animasyonu denemesinde gecis tetikleme kosulu yanlis yazilmisti
(`prev.activity !== target.activityKey` - `prev` nesnesinde hic `activity`
alani yoktu, bu yuzden kosul HER ZAMAN true donuyor ve her karede gereksiz
yeni gecis baslatiliyordu). Duzeltme: durum karsilastirmasi icin ayri bir
`key` alani (`activity+"|"+state`) eklendi.

**Dogrulama (bu surumde GERCEKTEN yapildi, bir onceki turda eksik
bulunmustu):** headless Chrome (`chrome.exe --headless --screenshot`) ile
ekran goruntusu alinip gorsel olarak kontrol edildi — hem t=0 hem de
simTime manuel ilerletilmis bir ara zaman noktasinda (kutu icinde yesil
noktalar goruldu, dogru sayida ve konumda). Konsol hatasi kontrolu (`--dump-dom`
+ stderr) temiz cikti. Yan istasyon etiketlerinin ilk surumde ust uste
bindigi tespit edilip (kelime-bazli 2 satira sarma + kucuk font + daha
genis bosluk ile) duzeltildi.

**Kalan sinirlama:** Play/pause dugmesiyle tetiklenen GERCEK ZAMANLI oynatma
animasyonu (requestAnimationFrame donguleri) headless ortamda etkilesimli
olarak test edilemedi — sadece statik zaman noktalarinda render() dogrulugu
kontrol edildi. Kullanicinin dosyayi acip Oynat/Duraklat/hiz/scrubber
kontrollerini fiilen denemesi onerilir.

## Faz Plani ve Durum

- [x] Faz 0 — Kapsam ve Senaryo Tasarimi (karar noktalari netlesti)
- [x] Faz 1 — Process Mining (istasyon bazli sure/kapasite, revize edildi)
- [x] Faz 1b — Surec Akisi (routing + varis sureci)
- [x] Faz 2 — DES Simulasyon (SimPy, CRN, kapasite kalibrasyonu duzeltildi,
      6 senaryo calistirildi)
- [x] Faz 3 — Agent Katmani (kod tamamlandi; ornek cikti Claude uzerinden
      API'siz uretildi, bkz. "Calistirma notu" yukarida)
- [x] Faz 4 — Gorsellestirme ve Entegrasyon (grafikler + replay kodlandi;
      statik render headless Chrome ekran goruntusuyle GORSEL OLARAK
      dogrulandi; play/pause/hiz gibi ETKILESIMLI akıs headless ortamda
      test edilemedi, kullanici tarafindan manuel denenmedi)
- [x] Faz 5 — Belgeleme (README, teknik rapor) — **TAMAMLANDI (Claude.ai
      uzerinden, Filesystem baglantisiyla):** `README.md` (proje koku,
      onceki BPIC2017-odakli stale icerik degistirildi) ve
      `docs/production/technical_report.md` (nihai, okunabilir teknik rapor)
      yazildi.

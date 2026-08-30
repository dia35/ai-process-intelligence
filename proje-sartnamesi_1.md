# Proje: Gerçek Üretim Verisiyle Süreç Madenciliği + DES Simülasyonu + Agent Raporlama

## Amaç ve Anlatı
Endüstri Mühendisliği kariyer anlatısı için portfolio projesi. Amaç: gerçek bir
üretim event log'undan süreç madenciliği ile darboğaz/kapasite istatistikleri
çıkarmak, bu istatistiklerle kalibre edilmiş bir discrete-event simülasyon (dijital
ikiz) kurmak, ve bir LLM agent'ının bu simülasyonun KPI çıktısını otomatik olarak
S&OP tarzı rapor + öneriye dönüştürmesini sağlamak. Vurgu: "mühendis angarya
yapmasın, karar destek otomatize edilsin" — insan sistemi tasarlar/onaylar, agent
rutin analiz+raporlamayı üstlenir.

**Nihai çıktı:** GitHub reposu + statik yazılı teknik rapor (canlı/interaktif demo
DEĞİL — iş başvurusunda link olarak paylaşılabilir bir paket).

## Mimari
```
[Production.xes - gerçek ERP üretim event log'u]
        │  (Faz 1: PM4Py ile süreç madenciliği)
        │  → istasyon bazlı işlem süresi dağılımları + kaynak kapasiteleri
        ▼
[SimPy DES simülasyonu - AYNI atölyenin "what-if" senaryosu]
        │  (Faz 2: gerçek veriden kalibre edilmiş, kurgusal fabrika DEĞİL)
        │  → KPI zaman serisi + event log (JSON/CSV, animasyon için)
        ▼
[Agent katmanı - Claude API]
        │  (Faz 3: KPI eşik aşımı tespiti + doğal dil rapor/öneri üretimi)
        ▼
[Görselleştirme katmanı]
        (Faz 4: analitik grafikler + HTML/SVG/Canvas event-log replay animasyonu)
```

## Veri Seti — KESİNLEŞTİ: Production.xes
- **Kaynak:** AdaptiveBProcess/DeepSimulator GitHub reposu (akademik BPS
  literatüründe "MP - Manufacturing Production" olarak da anılır; Camargo, Dumas,
  González-Rojas grubunun Simod/DeepSimulator araçlarında benchmark veri seti)
- **Gerçek doğrulanmış yapı** (indirilip Python/ElementTree ile parse edildi):
  - 225 vaka (case), 9,906 olay, 26 aktivite, 48 kaynak (makine/operatör ID)
  - Tarih aralığı: 2012-01-02 → 2012-03-31 (gerçek 3 aylık üretim penceresi)
  - Her aktivite `lifecycle:transition` = start/complete çifti içeriyor → gerçek
    işlem süresi hesaplanabiliyor (çoğu gerçek event log'da bu yok)
  - `org:resource` alanı gerçek makine/operatör kimliği → DES'teki kaynak
    kapasitesi buradan türetiliyor (kurgusal varsayım değil)
  - Aktiviteler gerçek bir hassas metal işleme atölyesi süreci: Turning & Milling,
    Round Grinding, Final Inspection Q.C., Lapping, Laser Marking, Packing,
    Flat Grinding, Grinding Rework, Turning, Turn & Mill & Screw Assem, Milling,
    + 16 düşük frekanslı istisna/rework aktivitesi (Fix, Change Version, Nitration
    Q.C., Setup varyasyonları, Rework'ler — bkz. aşağıda)
- **Neden BPI 2019 ve AdventureWorks ELENDİ (test edildi, kanıtlı sebep):**
  - BPI 2019: satın alma-fatura süreci (SAP MM), üretim/istasyon verisi değil —
    tematik uyum zayıf, zorlama bağlantı gerekirdi
  - AdventureWorks `WorkOrderRouting`: her (OperationSequence, LocationID)
    kombinasyonu için TÜM iş emirlerinde birebir aynı `ActualResourceHrs` değeri
    (varyans sıfır — şablon/standart süre verisi, gerçek execution verisi değil).
    Gün bazlı tarih hassasiyeti (saat:dakika yok). DES kalibrasyonu için kullanılamaz.

### Aktivite frekans dağılımı (kritik — modelleme yaklaşımını belirliyor)
Yüksek hacimli 10 aktivite (97-1269 tamamlanmış işlem çifti) → istatistiksel
dağılım (lognormal/gamma) fit edilecek:
Turning & Milling (1269), Round Grinding (774), Final Inspection Q.C. (550),
Turning & Milling Q.C. (522), Lapping (370), Packing (277), Laser Marking (252),
Turning (127), Flat Grinding (114), Grinding Rework (97)

Düşük hacimli 16 aktivite (1-55 tamamlanmış işlem çifti) → **KARAR: olasılıksal
dallanma olarak modellenecek** (frekans + gözlemlenen süre aralığı, dağılım fit
ETMEDEN — n çok küçük, dağılım fit etmek gürültüyü model olarak sunmak olur).
Örnek: Turning Q.C. (55), Turn & Mill & Screw Assem (35), Milling (30), Fix (6),
Change Version (4), Nitration Q.C. (4), SETUP Turning & Milling (3), Stress
Relief (3), Turning Rework (3), Setup (2), Rework Milling (2), Round Q.C. (2),
Final Inspection (1), Milling Q.C. (1)

Bu ayrım teknik raporda açıkça belirtilecek: "26 aktivitenin tamamı sürece dahil
edildi; yüksek hacimli 10 istasyon istatistiksel dağılım fit edilerek, düşük
hacimli 16 aktivite gözlemlenen frekans + gözlemlenen süre aralığı temelinde
olasılıksal dallanma olarak modellendi."

## Senaryo Çerçevesi — KESİNLEŞTİ
Kurgusal/ilgisiz bir fabrika İCAT EDİLMEYECEK. Bunun yerine: **aynı atölyenin
"what-if" senaryo simülasyonu.** Gerçek geçmiş veriden kalibre edilmiş dijital
ikiz üzerinde senaryo analizi yapılacak (örn. talep artışı ve/veya kapasite
müdahalesinin darboğaz üzerindeki etkisi). Bu, savunulabilir bir anlatı: "gerçek
veriden kalibre ettim, üzerinde senaryo analizi yaptım" — zorlama bağlantı yok.

**KESİNLEŞTİ:** Talep artışı (%20 ve %40 senaryoları) + Turning & Milling
istasyonuna kapasite ekleme (1-2 kaynak) — önce-sonra karşılaştırması. Her iki
müdahale hem ayrı ayrı hem birlikte çalıştırılıp KPI etkisi karşılaştırılacak.

## KPI Seti — KESİNLEŞTİ
- İstasyon bazlı ortalama işlem süresi ve kuyruk bekleme süresi
- İstasyon kullanım oranı (utilization)
- Vaka bazlı toplam çevrim süresi (lead time, Start→End)
- WIP (o anda sistemde bekleyen/işlenen vaka sayısı)
- Throughput (birim zamanda tamamlanan vaka sayısı)

## Faz 1 Sonuçları — TAMAMLANDI
Dosyalar: `outputs/production/{activity_stats.csv, high_volume_distributions.json,
low_volume_branching.json, resource_capacity.json}`

**Dağılım fit stratejisi (KS testi sonrası revize edildi):**
- **Gamma dağılımı korundu (2 istasyon, iyi uyum):** Turning (n=127, p=0.458),
  Grinding Rework (n=97, p=0.960)
- **Ampirik/bootstrap örnekleme kullanılacak (8 istasyon, KS p<0.05, gamma
  yapısal olarak uymuyor — muhtemelen çok-modlu dağılım):** Turning & Milling
  (n=1269, p=1.6e-08), Round Grinding (n=774, p=0.086 sınırda), Final Inspection
  Q.C. (n=549, p=3.1e-04), Turning & Milling Q.C. (n=522, p=1.4e-05), Lapping
  (n=365, p=3.3e-10), Laser Marking (n=252, p=0.0037), Flat Grinding (n=112,
  p=0.0092). Karar gerekçesi: parametrik dağılımı zorlamak yerine gerçek
  gözlemlenen 1269 (vb.) değerden yerine koyarak rastgele örnekleme yapmak,
  gözlemlenen veriye daha sadık.
- **Deterministik (1 istasyon, doğrulandı — veri artefaktı DEĞİL):** Packing
  (n=277, tamamı tam 60.0 dk). Ham timestamp'lerden doğrulandı, lifecycle
  eşleştirme hatası değil. Yorum belirsizliği var (gerçek saatlik parti işlemi mi,
  ERP'nin saatlik loglama granülaritesi mi — ayırt edilemiyor) — raporda bu
  sınırlama tek cümleyle belirtilecek, DES'te gözlemlenen değer (60 dk sabit)
  esas alınacak.
- **Olasılıksal dallanma (14 düşük hacimli aktivite):** frekans + gözlemlenen
  aralık, dağılım fit edilmedi. En dikkat çekenler: Change Version (n=4, ort.
  491.8 dk), Milling (n=30, ort. 328.6 dk), Turn & Mill & Screw Assem (n=35,
  ort. 319.5 dk).

**Kaynak kapasitesi:** Turning & Milling en geniş kaynak havuzuna (22) sahip
ama aynı zamanda en yüksek hacim (1269) ve en uzun ortalama süreyi (305 dk)
taşıyor — birincil darboğaz adayı, kapasite müdahalesi senaryosunun bu
istasyona uygulanmasının gerekçesi budur. Milling Q.C., Round Q.C., Rework
Milling, Turning Rework, SETUP Turning & Milling tek kaynağa bağlı (n=1) —
düşük hacimli olsalar da DES'te dikkatli modellenmeli (tekil kaynak darboğazı
riski).

## Teknoloji Kararları (gerekçeli)
- **DES aracı: SimPy** (Arena/AnyLogic DEĞİL) — agent'ın simülasyonu otomatik
  tetikleyip Python içinden sonucu okuyabilmesi otomasyon hikayesi için kritik;
  Arena/AnyLogic manuel export gerektirir, hikayeyi zayıflatır
- **Görselleştirme: SimPy event log → HTML/SVG/Canvas replay** (AnyLogic'in
  animasyon gücünün sadeleştirilmiş versiyonu) + matplotlib/plotly analitik
  grafikler. İKİSİ DE GARANTİ TESLİMAT (stretch goal değil) — kullanıcı AI kod
  asistanlı geliştirmenin bu efor tahminini düşürdüğünü belirtti
- **Agent: Claude API, tool-use/basit fonksiyon çağırma** — karmaşık multi-agent
  framework (LangGraph, CrewAI) KULLANILMAYACAK, gereksiz karmaşıklık

## Kullanıcı Bağlamı (Claude Code oturumu için)
- Python deneyimi: Huawei/TYZA ML bootcamp (pandas, EDA, sklearn — preprocessing,
  feature engineering, hyperparameter tuning). SimPy/DES ve API entegrasyonu
  YENİ alan — sistem tasarımı kavramsal olarak biliniyor (Arena/DES deneyimi var,
  Romesta Coffee projesi), ama SimPy syntax'ı öğrenilmemiş.
- Tercih: syntax'a takılmadan sistem tasarımını netleştirip sonra kodlamaya geçmek
- IE arka planı: MILP/JuMP (Europtec projesi), VSM/Kaizen (Gelin Tekstil), Arena
  DES (Romesta Coffee), Power BI (AdventureWorks — 93 DAX ölçüsü)

## Faz Planı
- **Faz 0 — Kapsam ve Senaryo Tasarımı:** TAMAMLANDI
- **Faz 1 — Process Mining:** TAMAMLANDI (bkz. yukarıdaki "Faz 1 Sonuçları")
- **Faz 2 — DES Simülasyon (SIRADA):** SimPy'de üretim hattının kodlanması,
  Faz 1'deki üç modelleme türünün (gamma/ampirik/deterministik/olasılıksal
  dallanma) doğru şekilde uygulanması, talep artışı (%20/%40) + Turning &
  Milling kapasite müdahalesi senaryolarının çalıştırılması
- **Faz 3 — Agent Katmanı:** KPI eşik izleme + Claude API ile rapor/öneri üretimi
- **Faz 4 — Görselleştirme ve Entegrasyon:** analitik grafikler + HTML/SVG/Canvas
  animasyon, üç bileşenin pipeline olarak birleştirilmesi
- **Faz 5 — Belgeleme:** README (mimari diyagramı, kurulum), yazılı teknik rapor

## Devam Etme Notu
Bu dosya, sohbette (Claude.ai) yapılan tasarım kararlarının özetidir ve Faz 1
tamamlandıktan sonra güncellenmiştir. Faz 2'ye (SimPy DES) başlarken dikkat
edilmesi gereken kritik nokta: 8 istasyon için ampirik/bootstrap örnekleme, 2
istasyon için gamma, 1 istasyon için deterministik, 14 aktivite için olasılıksal
dallanma — dördü de FARKLI kod yolu gerektirir, hepsini aynı "dağılımdan çek"
mantığıyla kodlamak yanlış olur. Kullanıcı tercihi: adım adım ilerleme, her
aşamada onay; syntax değil sistem tasarımı öncelikli; doğrudan/yalın geri
bildirim; ham veriyi doğrulamadan bulguyu kabul etmeme (bkz. Packing örneği).

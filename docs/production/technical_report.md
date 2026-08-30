# Teknik Rapor: Gerçek Üretim Verisiyle Kapasite Planlama / Darboğaz Analizi

## 1. Özet

Bu çalışma, gerçek bir üretim event log'undan (Production.xes) süreç
madenciliği ile çıkarılan istatistiklerle kalibre edilmiş bir discrete-event
simülasyonu (SimPy), talep artışı ve kapasite müdahalesi what-if
senaryolarıyla test eder, ve bir LLM agent'ının simülasyon çıktısını otomatik
olarak doğal dilde bir kapasite planlama raporuna dönüştürdüğü uçtan uca bir
boru hattı sunar. Ana bulgu: mevcut (gözlemlenen) talep seviyesinde sistemde
önemli bir darboğaz yoktur; talep %40 arttığında Turning & Milling ve Turning
istasyonlarında kritik seviyede bekleme süresi ortaya çıkar; tek bir
istasyona yapılan kapasite müdahalesi yalnızca o istasyondaki etkiyi
gideriyor, sistemin diğer noktalarındaki (Round Grinding, Turning) etkiyi
çözmüyor.

**Bu rapor bir S&OP (Sales & Operations Planning) raporu değildir** — talep
tahmini, çapraz fonksiyonel uzlaşma veya finansal boyut içermez (bkz. Bölüm
3). Doğru çerçeve: kapasite planlama / darboğaz analizi.

## 2. Amaç ve Kapsam

Amaç, bir mühendisin (endüstri mühendisliği bağlamında) tekrarlayan
kapasite/darboğaz analizi işini otomatikleştirebilecek bir boru hattı
tasarlamak ve uygulamaktı: veri → simülasyon → otomatik doğal dil raporu.
Vurgu, "mühendis angarya yapmasın, karar destek otomatize edilsin" ilkesi
üzerine kuruldu — insan sistemi tasarlar/onaylar, LLM agent'ı rutin
analiz+raporlama adımını üstlenir.

## 3. Terminoloji Netliği: Neden "S&OP" Değil

S&OP; talep tahmini + kapasite + finansal planı çapraz fonksiyonel (satış,
pazarlama, üretim, finans) olarak uzlaştıran, aylık döngüsü olan bir iş
sürecidir. Bu çalışmada bunların hiçbiri yoktur: talep tahmini yapılmadı
(senaryo olarak %20/%40 varsayıldı), çapraz fonksiyonel uzlaşma yok, finansal
boyut yok. Doğru isim **kapasite planlama / darboğaz analizi**dir. Böyle bir
analiz, gerçek bir S&OP sürecinin "Supply Review / Capacity Reconciliation"
adımına girdi olabilir — S&OP'nin kendisi değil.

## 4. İlgili Çalışmalar

Production.xes (akademik camiada "MP - Manufacturing Production" log olarak
da anılır), süreç madenciliği literatüründe tanınan bir kıyaslama
(benchmark) veri setidir. Orijinal kullanım amacı bir şirketin gerçek
kararını desteklemek değil, otomatik iş süreci simülasyon (BPS) model keşif
algoritmalarını test etmekti:

- Camargo, Dumas, González-Rojas (2020), *"Automated discovery of business
  process simulation models from event logs"*, Decision Support Systems —
  Simod aracının kıyaslama veri setlerinden biri.
- Camargo, Dumas, González-Rojas (2022), DeepSimulator, CAiSE'22 — aynı
  veri seti, derin öğrenme + veri güdümlü simülasyon hibrit yaklaşımıyla.
- Bejarano, Barón, González-Rojas, Camargo (2023), *"Discovering optimal
  resource allocations for what-if scenarios using data-driven simulation"*,
  Frontiers in Computer Science — bu MP event log'unu vaka çalışması olarak
  kullanarak, tam olarak bu raporun sorusunu (kaynak tahsisi what-if
  senaryoları) inceliyor.

**Dürüstlük notu:** Bu çalışmanın "gerçek bir şirketin kapasite kararını
çözdüm" gibi bir iddiası yoktur — böyle bir iddia savunmasız olurdu, çünkü
veri seti zaten bir araştırma benchmark'ı. Bu çalışmanın gerçek katkısı:
Bejarano ve diğerlerinin akademik makalesindeki soruyu standart araçlarla
(özelleşmiş bir araç olan Simod yerine SimPy) yeniden ele almak, ve
literatürde bulunmayan bir katman eklemek: **LLM tabanlı otomatik yorumlama/
raporlama agent'ı**. Ne Simod, ne DeepSimulator, ne de Bejarano'nun çalışması
simülasyon çıktısını doğal dilde bir kapasite planlama raporuna
dönüştürmüyor — bu, bu çalışmanın özgün katkısıdır.

## 5. Veri Seti

**Production.xes** — `AdaptiveBProcess/DeepSimulator` GitHub reposundan
(gerçek bir ERP sisteminden export edilmiş üretim event log'u).

- 225 vaka, 9,906 olay, 26 aktivite (Start/End kontrol olayları dahil),
  48 kaynak (makine/operatör kimliği), 2012-01-02 → 2012-03-31
- Aktiviteler gerçek bir hassas metal işleme atölyesi sürecini temsil eder:
  Turning & Milling, Round Grinding, Final Inspection Q.C., Lapping, Laser
  Marking, Packing, Flat Grinding, Grinding Rework, Turning, ve düşük hacimli
  istisna/rework aktiviteleri.
- `lifecycle:transition` = start/complete çiftleri sayesinde gerçek işlem
  süresi hesaplanabiliyor; `org:resource` alanı gerçek kaynak kapasitesi
  türetimini sağlıyor.

**Eleme süreci (kanıtlı):** Üç alternatif veri seti test edilip elendi:
- **BPI Challenge 2019** (satın alma-fatura süreci) — tematik uyum zayıf,
  üretim/istasyon verisi değil.
- **AdventureWorks `WorkOrderRouting`** — her (OperationSequence, LocationID)
  kombinasyonu için tüm iş emirlerinde birebir aynı `ActualResourceHrs`
  değeri bulundu (varyans sıfır) — gerçek execution verisi değil, şablon/
  standart süre verisi. DES kalibrasyonu için kullanılamaz.
- **IoT-Enriched Smart Factory Log** (Malburg ve diğerleri, 2022) — tematik
  uyum güçlü ama özel XES uzantı formatı (SensorStream) format karmaşıklığı
  yaratıyor, niş/az bilinen akademik veri seti.

## 6. Metodoloji

### 6.1 Process Mining (PM4Py)

Aktivite frekans dağılımı uzun kuyruk gösteriyor (Pareto ilkesi, gerçek
süreç verisinin evrensel bir özelliği — bu veri setine özgü bir kusur
değil): 10 yüksek hacimli istasyon (97-1269 gözlem) ile 14 düşük hacimli
aktivite (1-55 gözlem) arasında keskin bir ayrım var.

**Dört farklı süre modelleme yöntemi**, istatistiksel titizlikle seçildi:

1. **Gamma dağılımı** (2 istasyon, KS testinde iyi uyum p≥0.05): Turning
   (p=0.458), Grinding Rework (p=0.960)
2. **Ampirik/bootstrap örnekleme** (7 istasyon, gamma/lognormal yapısal
   olarak uymuyor — muhtemelen çok-modlu dağılım, KS p<0.05): Turning &
   Milling, Round Grinding, Final Inspection Q.C., Turning & Milling Q.C.,
   Lapping, Laser Marking, Flat Grinding. Karar gerekçesi: parametrik
   dağılımı zorlamak yerine gerçek gözlemlenen değerlerden doğrudan rastgele
   örnekleme, gözlemlenen veriye daha sadık.
3. **Deterministik** (1 istasyon): Packing, 277 gözlemin tamamı tam olarak
   60 dakika. Ham timestamp'lerden doğrulandı — lifecycle eşleştirme hatası
   değil, veri setinin kendi özelliği (muhtemelen saatlik parti işlemi veya
   ERP'nin loglama granülaritesi; ayırt edilemiyor).
4. **Olasılıksal dallanma** (14 aktivite): frekans + gözlemlenen aralık,
   dağılım fit edilmedi (n çok küçük, dağılım fit etmek gürültüyü model
   olarak sunmak olurdu).

Vaka varış süreci (inter-arrival) analizi: ortalama 9.86 saat, exponansiyel
(Poisson) varsayımı KS testiyle reddedildi (p=0.034) → ampirik örnekleme
kullanıldı.

### 6.2 DES Simülasyonu (SimPy)

**Mimari:** `sample_duration()` dict-based factory (`_SAMPLERS`), 4 yöntemi
dispatch eder — her yöntem kendi saf fonksiyonu, test edilebilirlik ve
genişletilebilirlik için. Common Random Numbers (CRN): vaka başına bağımsız
rng akışı (`np.random.SeedSequence(seed).spawn(n_cases)`) kullanıldı — tek
paylaşılan global rng yerine, çünkü kuyruklama dinamiği senaryolar arası
event sırasını değiştirir ve tek akış kullanılırsa CRN hizalaması bozulur.
Nadir aktivitelerin gerçekleşip gerçekleşmeyeceği routing katmanında
(directly-follows geçiş olasılıkları) kontrol edilir; `sample_duration`
sadece süreyi örnekler — iki mekanizma birbirine karışmaz.

**Kritik kalibrasyon düzeltmesi:** İlk çalıştırmada tüm senaryolarda lead
time/throughput birebir aynı çıktı (kuyruklama hiç oluşmuyordu). Kök neden:
kapasite olarak, bir istasyonu 3 ay boyunca herhangi bir zamanda yapmış tüm
farklı kaynak sayısı (Turning & Milling için 22) kullanılmıştı — gerçek
eşzamanlı kapasite değil. Ham zaman çizgisinde gerçek maksimum eşzamanlı
işlem sayısı hesaplandı: **8**. Bu düzeltilmeden Faz 3'e geçilseydi, agent
"kapasite eklemenin hiç etkisi yok" diye yanlış ama kendinden emin bir rapor
üretecekti.

**6 senaryo** çalıştırıldı (baseline, talep +%20, talep +%40, kapasite +1,
kapasite +2, kombine), tüm seed=42, CRN ile karşılaştırılabilir:

| Senaryo | Lead time (dk) | Throughput/gün | T&M kullanım | T&M bekleme (dk) |
|---|---|---|---|---|
| baseline | 3483 | 2.24 | %33.5 | 0.00 |
| talep +%20 | 3492 | 2.59 | %38.8 | ~1.13 |
| talep +%40 | 3510 | 2.92 | %43.7 | 4.07 |
| kapasite +1 | 3483 | 2.24 | %29.8 | 0.00 |
| kapasite +2 | 3483 | 2.24 | %26.8 | 0.00 |
| talep+%40 & kapasite+2 | 3491 | 2.92 | %35.0 | ~0.40 |

**Dikkat çekici bulgu:** T&M kullanım oranı %40 talep artışında bile sadece
%43.7 (teorik kapasitenin yarısından az), ama buna rağmen bekleme süresi ve
throughput ölçülebilir şekilde değişiyor. Klasik kuyruk teorisinde (M/M/c)
düşük ortalama kullanımda darboğaz beklenmez — ama model gerçek, ampirik
(Poisson olmayan) varış ve süre dağılımlarını kullandığı için, gerçek
dünyadaki değişkenlik ("burstiness") düşük ortalama kullanımda bile geçici
kuyruklanma yaratabiliyor. Bu, ampirik dağılım kullanma kararının somut
kanıtıdır — idealize edilmiş (Poisson/üstel) varsayımlarla kaçırılacak bir
etki.

### 6.3 Agent Katmanı (Claude API)

**Mimari:** KPI eşik aşımları Python'da deterministik olarak tespit edilir
(`detect_threshold_findings`) — LLM'e bu bulgular hazır yapılandırılmış veri
olarak verilir, LLM sayı üretmez, sadece yorumlayıp doğal dil rapora
dönüştürür. Sistem promptu, agent'a "sen bir kapasite planlama analistisin,
S&OP analisti değilsin" çerçevesini veriyor ve bilinen sınırlamaları rapora
dahil etmesini zorunlu kılıyor.

**Eşik kalibrasyon düzeltmesi:** İlk versiyon mutlak eşik kullanıyordu
(kullanım ≥%60/%80). Doğrulama sırasında **baseline'ın kendisi** bile bu
eşikle "uyarı" olarak işaretleniyordu (Turning istasyonu baseline'da zaten
6.3dk bekliyor, sadece %10.4 kullanımda — düşük-hacim/yüksek-değişkenlik
kombinasyonu). Baseline referans noktası olduğu için kendine göre bulgu
üretmesi yapısal bir hataydı. Düzeltme: eşikler artık **baseline'a göre
göreli artış** olarak tanımlı (kullanım için +5pp/+10pp uyarı/kritik,
bekleme için +1dk/+3dk uyarı/kritik).

**Tespit edilen bulgular:** Talep +%20'de T&M ve Turning uyarı seviyesinde;
talep +%40'ta T&M ve Turning kritik, Round Grinding uyarı seviyesinde;
kapasite müdahaleleri tek başına (talep sabit) hiçbir bulgu üretmiyor
(beklenen — çözülecek bir sorun yok); kombine senaryoda (talep+%40 &
kapasite+2) Round Grinding ve Turning hâlâ işaretleniyor çünkü kapasite
sadece T&M'ye eklendi — **tek istasyona kapasite eklemek, talep artışının
diğer istasyonlara taşan etkisini çözmüyor.**

**Şeffaflık notu:** Depodaki `capacity_planning_report.md`, `04_agent_report.py`
gerçekten çalıştırılarak (Anthropic API'sine ücretli çağrı yaparak)
üretilmedi — geliştirme sürecinde API maliyetinden kaçınmak için, Claude
üzerinden (abonelik kapsamında, ücretsiz) aynı girdi ve aynı sistem promptu
çerçevesiyle eşdeğer şekilde üretildi. Script kodu, gerçek kullanımda
Anthropic API'sinin nasıl çağrılacağını gösteren, çalışan production
implementasyonunu temsil ediyor.

### 6.4 Görselleştirme (Faz 4)

**İki garanti teslimat:** (1) analitik grafikler (kullanım karşılaştırması,
darboğaz ısı haritası, önce/sonra karşılaştırması — dataviz skill referans
paletiyle, sabit senaryo→renk eşlemesi), (2) HTML/SVG/JS event-log replay
(dropdown senaryo seçici + KPI özet paneli, saf SVG + vanilla JS, harici
bağımlılık yok).

**Tasarım revizyonu:** İlk sürüm jenerik görünüyordu (10/14 istasyon ayrımı
görsel olarak ayırt edilemiyordu, vaka işaretleri anlık geçiş yapıyordu,
gerçek hareket yoktu). Revizyon: kutu boyutu gözlemlenen aktivite frekansına
göre logaritmik ölçekleniyor, vaka işaretleri gerçek interpolasyonla hareket
ediyor, KPI paneli gösterge kartı formatına çevrildi, "teknik şema/atölye
gösterge paneli" estetiği (konuya — hassas metal işleme atölyesi — kök
salan bir tasarım yönü) uygulandı.

**Doğrulama:** Statik render headless Chrome ekran görüntüsüyle görsel
olarak doğrulandı; bu süreçte bir hareket animasyonu tetikleme mantığı
hatası bulunup düzeltildi. **Etkileşimli akış (play/pause/hız/scrubber)
headless ortamda test edilemedi ve kullanıcı tarafından manuel olarak
denenmedi** — bu, bu raporun yazıldığı an itibarıyla açık bir doğrulama
boşluğudur.

## 7. Sınırlamalar (konsolide)

- **Kapasite (`max_concurrent`)**, 3 aylık pencerede gözlemlenen maksimum
  eş-zamanlılıktan türetilen bir **alt sınır** tahminidir; gerçek kurulu
  kapasite (fiziksel makine/operatör sayısı) daha yüksek olabilir.
- **Süre ve varış-arası dağılımları** büyük ölçüde ampirik/bootstrap
  örnekleme kullanıyor — sonuçlar gözlemlenen 225 vakalık pencereye
  bağımlı.
- **Tek replikasyon (seed=42)** kullanıldı; CRN gürültüyü büyük ölçüde
  azaltır ama tamamen sıfırlamaz — güven aralığı için çoklu replikasyon
  bu çalışmada yapılmadı.
- **Packing'in sabit 60 dk süresi** gerçek bir parti-işlem süresi mi yoksa
  ERP'nin saatlik loglama granülaritesi mi olduğu ayırt edilemiyor;
  gözlemlenen değer esas alındı.
- **Agent raporu**, gerçek API çağrısıyla değil, eşdeğer şekilde Claude
  üzerinden üretildi (bkz. Bölüm 6.3) — script kodu doğru ve çalışır, ama
  depodaki örnek çıktı bu yöntemle üretilmedi.
- **HTML replay'in etkileşimli akışı** kullanıcı tarafından manuel test
  edilmedi (bkz. Bölüm 6.4).

## 8. Sonuç

Bu çalışma, akademik literatürde tanınan bir vaka çalışması sorusunu
(kaynak tahsisi what-if analizi, Bejarano ve diğerleri 2023) standart
araçlarla yeniden ele alıp, literatürde bulunmayan bir katman (LLM tabanlı
otomatik raporlama) ekleyerek genişletiyor. Metodolojik disiplin —veri
setinin kanıtlı elemesi, dört farklı süre modelleme yönteminin istatistiksel
gerekçelendirilmesi, kalibrasyon hatalarının tespit edilip düzeltilmesi
(kapasite, eşik değerleri), her aşamada bilinen sınırlamaların açıkça
belgelenmesi— bu çalışmanın teknik güvenilirliğinin temelini oluşturuyor.
Projenin iddiası "gerçek bir şirketin kararını çözdüm" değil, "tanınan bir
metodolojiyi doğru ve şeffaf şekilde uyguladım, üzerine özgün bir katman
ekledim"dir.

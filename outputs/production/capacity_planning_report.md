# Kapasite Planlama / Darboğaz Analizi Raporu

*Not: Bu bir S&OP (Sales & Operations Planning) raporu değildir. S&OP çapraz
fonksiyonel, talep tahmini ve finansal boyutu olan bir iş sürecidir; bu
analizde bunların hiçbiri yoktur. Bu, böyle bir sürece girdi olabilecek teknik
bir kapasite/darboğaz analizidir.*

## 1. Yönetici Özeti

Mevcut (gözlemlenen, gerçek) talep seviyesinde atölye sisteminde önemli bir
darboğaz bulunmuyor — en yoğun istasyon olan Turning & Milling bile %33.5
kullanım oranıyla çalışıyor. Talep %20 arttığında sistem hâlâ yönetilebilir
düzeyde kalıyor, ancak %40 artışta Turning & Milling ve Turning istasyonlarında
kritik seviyede bekleme süresi artışı ortaya çıkıyor. Tek başına kapasite
eklemenin (bugünkü talepte) ölçülebilir bir faydası yok, çünkü çözülecek bir
kuyruklanma yok; kapasitenin değeri yalnızca yüksek talep senaryosunda ortaya
çıkıyor. Kombine senaryo (talep +%40 ve Turning & Milling'e +2 kaynak), o
istasyondaki darboğazı gideriyor ama sistemin başka noktalarındaki (Round
Grinding, Turning) kuyruklanmayı çözmüyor.

## 2. Senaryo Karşılaştırması

| Senaryo | Ort. Çevrim Süresi (dk) | Throughput/gün | T&M Kullanım | T&M Ort. Bekleme (dk) |
|---|---|---|---|---|
| Baseline (gözlemlenen) | 3482.9 | 2.24 | %33.5 | 0.00 |
| Talep +%20 | 3491.7 | 2.59 | %38.8 | 1.13 |
| Talep +%40 | 3509.9 | 2.92 | %43.7 | 4.07 |
| Kapasite +1 (T&M) | 3482.9 | 2.24 | %29.8 | 0.00 |
| Kapasite +2 (T&M) | 3482.9 | 2.24 | %26.8 | 0.00 |
| Talep +%40 & Kapasite +2 | 3491.1 | 2.92 | %35.0 | 0.40 |

Throughput, talep artışıyla orantılı şekilde yükseliyor (baseline 2.24 →
+%40'ta 2.92/gün) — sistem, artan talebi işleme kapasitesi anlamında
karşılayabiliyor. Ancak bu artış bedelsiz değil: ortalama çevrim süresi ve
özellikle T&M bekleme süresi de birlikte yükseliyor. Kapasite +1/+2
senaryolarında (talep değişmeden), çevrim süresi ve throughput baseline'la
birebir aynı kalıyor — beklenen bir sonuç, çünkü işlenecek vaka sayısı ve akış
hızı değişmedi, sadece T&M'nin kullanım oranı düştü (%33.5 → %29.8 → %26.8).

## 3. Darboğaz Tespiti

Kural bazlı eşik analizi (baseline'a göre göreli artış: kullanım için
+5pp/+10pp uyarı/kritik, bekleme süresi için +1dk/+3dk uyarı/kritik) şu
bulguları üretti:

**Talep +%20:**
- Turning & Milling — **uyarı** (kullanım +5.3pp, bekleme +1.13dk)
- Turning — **uyarı** (bekleme +2.19dk)

**Talep +%40:**
- Turning & Milling — **kritik** (kullanım +10.2pp, bekleme +4.07dk)
- Turning — **kritik** (bekleme +3.76dk)
- Round Grinding — **uyarı** (kullanım +6.2pp, bekleme +1.08dk)

**Kapasite +1 / Kapasite +2 (tek başına):** Bulgu yok — beklenen sonuç, çünkü
bugünkü talep seviyesinde çözülecek bir kuyruklanma zaten yok.

**Talep +%40 & Kapasite +2 (kombine):**
- Round Grinding — **uyarı** (kullanım +6.2pp, bekleme +1.39dk) — değişmedi
- Turning — **kritik** (bekleme +3.76dk) — değişmedi
- Turning & Milling — **bulgu yok** — kapasite eklemesi bu istasyondaki
  darboğazı tamamen gideriyor

Bu son nokta önemli bir yapısal gözlem: kapasite müdahalesi *sadece*
uygulandığı istasyondaki (T&M) etkiyi çözüyor. Round Grinding ve Turning'deki
kritik/uyarı seviyesindeki bekleme süreleri, talep artışının **T&M'den
bağımsız olarak** bu istasyonları da etkilediğini gösteriyor — tek istasyona
yapılan kapasite müdahalesi, sistemin diğer noktalarındaki kuyruklanmayı
çözmüyor.

## 4. Öneri

- **Bugünkü talep seviyesinde:** Ek kapasiteye gerek yok. Turning & Milling
  dahil hiçbir istasyon kritik/uyarı eşiğini aşmıyor; kapasite eklemenin
  ölçülebilir bir faydası yok.
- **Talep %20 artarsa:** Turning & Milling ve Turning istasyonları izlenmeli
  (uyarı seviyesi) ama henüz müdahale gerektirmiyor.
- **Talep %40 artarsa:** Turning & Milling ve Turning istasyonlarında kritik
  seviyede bekleme süresi artışı bekleniyor — bu noktada kapasite müdahalesi
  gerekli hale geliyor.
- **Kapasite müdahalesi planlanıyorsa:** Sadece Turning & Milling'e kapasite
  eklemek yeterli değil. Round Grinding ve Turning istasyonları da talep
  artışından bağımsız olarak etkileniyor; kapsamlı bir kapasite planı bu iki
  istasyonu da değerlendirmeli, sadece en yüksek hacimli istasyona
  odaklanmamalı.

## 5. Sınırlamalar

- Kapasite değerleri (`max_concurrent`), 3 aylık pencerede gözlemlenen
  maksimum eş-zamanlılık üzerinden türetilen bir **alt sınır** tahminidir;
  gerçek kurulu kapasite (fiziksel makine/operatör sayısı) daha yüksek
  olabilir.
- Süre ve varış-arası dağılımları büyük ölçüde ampirik/bootstrap örnekleme
  kullanıyor (Poisson/parametrik varsayımlar KS testiyle reddedildi) — bu,
  düşük ortalama kullanımda bile geçici kuyruklanma (burstiness) etkisini
  yakalar, ama sonuçların gözlemlenen 225 vakalık pencereye bağımlı olduğu
  anlamına da gelir.

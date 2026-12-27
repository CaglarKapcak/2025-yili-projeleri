# Kalite Raporu Otomasyonu

Ölçüm CSV'sinden **Excel ve PDF kalite raporu** üreten Python aracı: toleranslara göre uygun/red, süreç yeterlilik indeksleri (Cp, Cpk) ve kontrol kartı. Her ay elle ölçüm tablosu toplayıp rapor hazırlama işini tek komuta indirir.

> Bu proje 2025'te yapıldı; 2026'da yeniden yazıldı ve revize edildi.

![Kontrol kartı ve dağılım](docs/kontrol_karti.png)

*Örnek: takım aşınmasıyla yavaş kayan bir ölçü. Kontrol sınırı dışındaki nokta (kırmızı daire) ve ortalamanın aynı yanındaki 7 noktalık seri (turuncu kare) işaretlenir.*

## Kullanım
    python -m pip install -r requirements.txt
    python -m kalite_rapor ornek/olcumler.csv -o kalite_raporu          # kalite_raporu.xlsx + kalite_raporu.pdf
    python -m kalite_rapor veri.csv --yalniz excel --baslik "Nisan Kalite Raporu"

`ornek/olcumler.csv` (4 özellik × 30 ölçüm) ve ondan üretilmiş `ornek/kalite_raporu.xlsx` / `.pdf` repoda durur. Örnek veriyi yeniden üretmek için: `python ornek/veri_uret.py`.

## Girdi
`Tarih; Parça; Özellik; Nominal; Alt Tolerans; Üst Tolerans; Ölçüm` sütunları (sırası ve büyük/küçük harf önemsiz). Toleranslar nominale göre sapmadır: Ø25 h7 için `-0,021` ve `0`. Ayraç otomatik anlaşılır; `0,05` ve `1.234,5` biçimleri kabul edilir. Hatalı satırlar satır numarasıyla toplu bildirilir; aynı parça/özellik için farklı tolerans yazılmışsa rapor üretilmez.

## Raporlar
**Excel:** `Özet` (özellik başına n, ortalama, standart sapma, min/max, tolerans dışı sayısı ve oranı, Cp, Cpk, yeterlilik; renkli), `Ölçümler` (her ölçümün UYGUN/RED durumu) ve `Grafikler` (kontrol kartı + histogram). Özet'teki sayıların hepsi Ölçümler sayfasına bağlı **Excel formülleridir**; bir ölçümü düzeltince rapor güncellenir.
**PDF:** özet tablosu ve her özellik için grafik ile yorum notları (kontrol dışı noktalar, kayma, tolerans dışı ölçümler).

## İstatistik
- **Cp** = (USL − LSL) / 6σ · **Cpk** = min(USL − ort, ort − LSL) / 3σ (σ: örnek standart sapması)
- **Yeterlilik:** Cpk ≥ 1,33 yeterli · 1,00–1,33 sınırda · < 1,00 yetersiz · n < 10 ise "Veri az" (indeks güvenilir sayılmaz)
- **Kontrol kartı (I-MR):** σ̂ = ortalama hareketli aralık / 1,128; sınırlar ort ± 3σ̂. İşaretlenen kurallar: sınır dışı nokta ve ortalamanın aynı yanında 7 ardışık nokta.

Cp/Cpk normal dağılım ve kararlı süreç varsayar; kontrol kartında kararsızlık görünüyorsa indekslere temkinli yaklaşılmalıdır. Karar yetkisi rapor değil, kalite sorumlusundadır.

## Yapı
| Dosya | Görevi |
|---|---|
| `kalite_rapor/okuma.py` | CSV okuma ve doğrulama |
| `kalite_rapor/istatistik.py` | Gruplama, Cp/Cpk, kontrol kartı kuralları |
| `kalite_rapor/excel.py` · `pdf.py` · `grafik.py` | Çıktılar |
| `tests/test_kalite.py` | Testler |

## Test
    python -m pip install -r requirements-dev.txt
    python -m pytest tests -q
18 test: Cp/Cpk'nın elle hesapla aynı çıkması, yeterlilik sınıfları, sabit/az veri uç durumları, kontrol kartı kuralları, okuma hataları, Excel yapısı, PDF içeriği. Biri Excel'i formül motoruyla (`formulas`) hesaplatıp Özet'teki tüm sayıları Python'daki bağımsız hesapla karşılaştırır.

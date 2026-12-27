# Görüntü İşlemeyle Kalite Kontrol

Kameradan alınan görüntüdeki parçaların **ölçüsünü, şeklini ve rengini** OpenCV ile denetleyen, tolerans dışı ya da yanlış renkli parçayı **RED** olarak işaretleyen Python uygulaması.

> Bu proje 2025'te yapıldı; 2026'da yeniden yazıldı ve revize edildi.

![Kontrol sonucu](docs/sonuc.png)

*Sentetik konveyör görüntüsü: 20 ± 0,5 mm çaplı kırmızı parça isteniyor. #3 büyük, #4 küçük, #5 ve #6 yanlış renkte.*

## Nasıl çalışır
1. **Parçaları bulma:** arka plan rengi görüntü kenarlarından kestirilir; Lab renk uzayında arka plandan uzak pikseller parça sayılır. Parlaklık farkına düşük ağırlık verildiği için **gölge parça sayılmaz**.
2. **Hassas sınır:** her parçanın sınırı kendi kontrastının yarısında yeniden kesilir; bulanıklık ve eşik yüzünden ölçü şişmez.
3. **Ölçü:** daire için alan eşdeğeri çap, dikdörtgen için en küçük dönük dikdörtgenin kenarları (parça dönük olsa da ölçü aynı). Piksel → mm dönüşümü `olcek_px_mm` ile; boyutu bilinen bir referanstan `olcek_hesapla(piksel, mm)` ile bulunur.
4. **Şekil:** daire şartında parça alanı / çevreleyen en küçük daire alanı (kare ≈ 0,64, daire ≈ 0,98) `min_dairesellik` altındaysa red.
5. **Renk:** parçanın iç bölgesinde (kenar pikselleri hariç) ortalama HSV; ton farkı dairesel hesaplanır (kırmızı 0 ve 179 çevresinde de doğru), doygunluk çok düşükse "soluk/gri".
6. **Karar:** her parça için UYGUN ya da RED + nedenler. Görüntü kenarına değen parça ölçülemeyeceği için RED sayılır.

## Kullanım
    python -m pip install -r requirements.txt
    python -m kalite_goruntu uret -o konveyor.png                                 # örnek sahne
    python -m kalite_goruntu kontrol konveyor.png --sart ornek/sart.json -o sonuc.png --csv sonuc.csv

Çıkış kodu: hepsi uygunsa 0, ayıklanacak parça varsa 2, hata varsa 1 (hat otomasyonunda kullanmak için). Kamera karesi için aynı işlev kullanılır: `kontrol_et(kare_bgr, sart)`.

`ornek/sart.json`:

    {"sekil": "daire", "olcu_mm": [20.0], "tolerans_mm": 0.5, "olcek_px_mm": 4.0,
     "renk": {"ad": "kırmızı", "hue": 0, "hue_tol": 12, "min_doygunluk": 60}}

`sekil` `daire` ya da `dikdortgen` (`olcu_mm`: kısa ve uzun kenar). `hue`, OpenCV ölçeğindedir (0–179): kırmızı 0, sarı ≈ 26, yeşil ≈ 60, mavi ≈ 108.

## Sınırlar
- Parçalar birbirine değmemeli, arka plan düz ve tek renk olmalı; ışık ve kamera mesafesi sabit varsayılır.
- Ölçek sabit bir düzlem için geçerlidir (merceğe dik, parçalar aynı yükseklikte).
- Örnek görüntüler **sentetiktir** (`sentetik.py`: ışık gradyanı, gölge, doku, gürültü). Gerçek kamera görüntüsünde eşikler (`fark > 18`, `hue_tol`, `min_doygunluk`) ayarlanmalıdır.

## Yapı
| Dosya | Görevi |
|---|---|
| `kalite_goruntu/kontrol.py` | Parça bulma, ölçü / şekil / renk kontrolü, karar |
| `kalite_goruntu/sentetik.py` | Sentetik konveyör sahnesi |
| `kalite_goruntu/isaretle.py` | Sonuçları görüntü üzerine işaretleme |
| `tests/test_goruntu.py` | Testler |

## Test
    python -m pip install pytest
    python -m pytest tests -q
39 test: 5 çap × 3 gürültü tohumunda ölçü doğruluğu (±0,25 mm), dönük dikdörtgen, farklı ölçek, tolerans sınırları, renk tanıma ve kırmızı ton sarması, soluk parça, şekil denetimi, gölge, kenara değen parça, parça yokken, yüksek gürültü, şart dosyası hataları, komut satırı.

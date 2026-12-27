"""Örnek ölçüm verisi: python ornek/veri_uret.py ornek/olcumler.csv (tohum sabit, 4 özellik × 30 ölçüm)."""
import csv
import random
import sys
from datetime import date, timedelta

# parça, özellik, nominal, alt tol, üst tol, süreç ortalaması sapması, std, kayma (ölçüm başına)
OZELLIKLER = [
    ("Mil A-30", "Çap Ø25 h7", 25.000, -0.021, 0.000, -0.0105, 0.0020, 0.0),      # iyi süreç
    ("Mil A-30", "Boy", 120.0, -0.10, 0.10, 0.012, 0.020, 0.0),                    # sınırda
    ("Flanş F-120", "Delik Ø12 H7", 12.000, 0.000, 0.018, 0.0125, 0.0035, 0.0),    # merkezden kaymış (yetersiz)
    ("Burç B-25", "Et kalınlığı", 2.50, -0.05, 0.05, -0.020, 0.008, 0.0012),       # takım aşınması: yavaş kayma
]


def uret(yol, tohum=2026):
    rnd = random.Random(tohum)
    satirlar = []
    for parca, ozellik, nom, alt, ust, sapma, std, kayma in OZELLIKLER:
        for i in range(30):
            gun = date(2026, 4, 1) + timedelta(days=i // 2)
            deger = nom + sapma + kayma * i + rnd.gauss(0, std)
            satirlar.append([gun.strftime("%d.%m.%Y"), parca, ozellik, nom, alt, ust, round(deger, 4)])
    with open(yol, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Tarih", "Parça", "Özellik", "Nominal", "Alt Tolerans", "Üst Tolerans", "Ölçüm"])
        for s in satirlar:
            w.writerow([str(x).replace(".", ",") if isinstance(x, float) else x for x in s])


if __name__ == "__main__":
    uret(sys.argv[1] if len(sys.argv) > 1 else "ornek/olcumler.csv")

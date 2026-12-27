from __future__ import annotations

import argparse
import csv
import sys

import cv2

from .isaretle import isaretle
from .kontrol import SartHatasi, kontrol_et, sart_oku
from .sentetik import KIRMIZI, MAVI, SARI, sahne_uret


def demo_sahne(tohum=1):
    """6 parça: 2 uygun, 1 büyük, 1 küçük, 1 yanlış renk (mavi), 1 yanlış renk (sarı)."""
    p = [(150, 150, "daire", (20.0,), KIRMIZI, 0), (450, 150, "daire", (20.2,), KIRMIZI, 0),
         (750, 150, "daire", (22.0,), KIRMIZI, 0), (150, 350, "daire", (18.6,), KIRMIZI, 0),
         (450, 350, "daire", (20.0,), MAVI, 0), (750, 350, "daire", (20.0,), SARI, 0)]
    return sahne_uret(p, tohum=tohum)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="kalite_goruntu", description="Görüntüden ölçü, şekil ve renk kontrolü")
    alt = ap.add_subparsers(dest="komut", required=True)
    u = alt.add_parser("uret", help="örnek (sentetik) konveyör görüntüsü üret")
    u.add_argument("-o", "--cikti", required=True)
    u.add_argument("--tohum", type=int, default=1)
    k = alt.add_parser("kontrol", help="görüntüdeki parçaları şarta göre kontrol et")
    k.add_argument("goruntu")
    k.add_argument("--sart", required=True, help="şart JSON dosyası")
    k.add_argument("-o", "--cikti", help="işaretli görüntünün yolu")
    k.add_argument("--csv", help="sonuç tablosunun yolu")
    p = ap.parse_args(argv)

    if p.komut == "uret":
        cv2.imwrite(p.cikti, demo_sahne(p.tohum))
        print(f"Örnek görüntü -> {p.cikti}")
        return 0
    try:
        sart = sart_oku(p.sart)
    except (SartHatasi, OSError) as e:
        print(f"Hata: {e}", file=sys.stderr)
        return 1
    img = cv2.imread(p.goruntu)
    if img is None:
        print(f"Hata: görüntü okunamadı: {p.goruntu}", file=sys.stderr)
        return 1
    sonuclar = kontrol_et(img, sart)
    for s in sonuclar:
        olcu = " × ".join(f"{o:.2f}" for o in s.olculer_mm) + " mm" if s.olculer_mm else "—"
        print(f"#{s.no}  {s.durum:5}  {olcu:>14}  {s.renk_ad or '—':9}  {'; '.join(s.nedenler)}")
    kabul = sum(s.uygun for s in sonuclar)
    print(f"Toplam {len(sonuclar)} parça: {kabul} uygun, {len(sonuclar) - kabul} red")
    if p.cikti:
        cv2.imwrite(p.cikti, isaretle(img, sonuclar))
    if p.csv:
        with open(p.csv, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["no", "durum", "olcu_mm", "renk", "dairesellik", "nedenler"])
            for s in sonuclar:
                w.writerow([s.no, s.durum, " x ".join(f"{o:.2f}" for o in s.olculer_mm), s.renk_ad,
                            f"{s.dairesellik:.3f}".replace(".", ","), " | ".join(s.nedenler)])
    return 0 if kabul == len(sonuclar) else 2          # 2: ayıklanacak parça var


if __name__ == "__main__":
    sys.exit(main())

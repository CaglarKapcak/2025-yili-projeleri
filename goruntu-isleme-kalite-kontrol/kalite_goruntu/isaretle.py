"""Sonuçları görüntü üzerine işaretler: yeşil = UYGUN, kırmızı = RED. Türkçe metin için PIL + DejaVu Sans kullanılır
(OpenCV'nin yerleşik yazı tipleri ş, ğ, ı gibi harfleri çizemez)."""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .kontrol import Sonuc

YESIL, KIRMIZI = (46, 160, 90), (214, 69, 65)       # RGB


def _font(boyut: int):
    import matplotlib
    return ImageFont.truetype(str(Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSans-Bold.ttf"), boyut)


def isaretle(bgr: np.ndarray, sonuclar: list[Sonuc]) -> np.ndarray:
    cikti = bgr.copy()
    for s in sonuclar:
        renk = YESIL if s.uygun else KIRMIZI
        cv2.drawContours(cikti, [s.kontur], -1, renk[::-1], 3, cv2.LINE_AA)
    resim = Image.fromarray(cv2.cvtColor(cikti, cv2.COLOR_BGR2RGB))
    cizim, f = ImageDraw.Draw(resim), _font(15)
    for s in sonuclar:
        renk = YESIL if s.uygun else KIRMIZI
        x, y, w, h = s.kutu
        satirlar = [f"#{s.no} {s.durum}"]
        if s.olculer_mm:
            satirlar.append(" × ".join(f"{o:.2f}" for o in s.olculer_mm) + " mm")
        if not s.uygun:
            kisa = {"Çap": "Ölçü tolerans dışı", "Kıs": "Ölçü tolerans dışı", "Uzu": "Ölçü tolerans dışı"}
            satirlar += list(dict.fromkeys(kisa.get(n[:3], n.split(" (")[0]) for n in s.nedenler))[:2]
        yy = max(2, y - 18 * len(satirlar) - 4)
        for i, t in enumerate(satirlar):
            kutu = cizim.textbbox((x, yy + 18 * i), t, font=f)
            cizim.rectangle((kutu[0] - 3, kutu[1] - 2, kutu[2] + 3, kutu[3] + 2), fill=renk)
            cizim.text((x, yy + 18 * i), t, font=f, fill=(255, 255, 255))
    return cv2.cvtColor(np.array(resim), cv2.COLOR_RGB2BGR)

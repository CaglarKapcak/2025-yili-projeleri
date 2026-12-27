"""Konveyör görüntüsü benzeri sentetik sahne üretir (gerçek kamera olmadan hattı denemek için).
Her parça: (şekil, ölçü mm, renk BGR, açı°). Işık gradyanı, gölge, gürültü ve hafif bulanıklık eklenir."""
from __future__ import annotations

import cv2
import numpy as np

KIRMIZI, MAVI, YESIL, SARI = (40, 40, 200), (200, 90, 30), (60, 160, 50), (30, 200, 230)


def sahne_uret(parcalar, genislik=900, yukseklik=500, olcek=4.0, tohum=0, gurultu=4.0) -> np.ndarray:
    """parcalar: [(x_px, y_px, sekil, olcu_mm(tuple), bgr, aci_derece), ...]"""
    rnd = np.random.default_rng(tohum)
    gy, gx = np.mgrid[0:yukseklik, 0:genislik].astype(np.float32)
    zemin = 205 + 12 * (gx / genislik) - 8 * (gy / yukseklik)                 # hafif ışık gradyanı
    img = np.dstack([zemin - 3, zemin, zemin + 3]).clip(0, 255).astype(np.uint8)
    S = 4                                                                       # alt piksel doğruluğu için 4× büyük çizim
    img = img.astype(np.float32)
    for (x, y, sekil, olcu, renk, aci) in parcalar:
        buyuk = np.zeros((yukseklik * S, genislik * S), np.uint8)
        if sekil == "daire":
            cv2.circle(buyuk, (int(x * S), int(y * S)), int(round(olcu[0] / 2 * olcek * S)), 255, -1, cv2.LINE_AA)
        else:
            kutu = cv2.boxPoints(((x * S, y * S), (olcu[1] * olcek * S, olcu[0] * olcek * S), aci)).astype(np.int32)
            cv2.fillPoly(buyuk, [kutu], 255, cv2.LINE_AA)
        maske = cv2.resize(buyuk, (genislik, yukseklik), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        golge = cv2.GaussianBlur(np.roll(np.roll(maske, 5, 0), 5, 1), (0, 0), 4) * 0.30
        img *= (1 - golge[..., None])
        doku = 1 + 0.04 * rnd.standard_normal(maske.shape).astype(np.float32)           # yüzey dokusu
        parca = np.array(renk, np.float32)[None, None, :] * doku[..., None]
        img = img * (1 - maske[..., None]) + parca * maske[..., None]
    img = img.clip(0, 255).astype(np.uint8)
    img = cv2.GaussianBlur(img, (0, 0), 0.8)
    img = (img.astype(np.float32) + rnd.normal(0, gurultu, img.shape)).clip(0, 255).astype(np.uint8)
    return img

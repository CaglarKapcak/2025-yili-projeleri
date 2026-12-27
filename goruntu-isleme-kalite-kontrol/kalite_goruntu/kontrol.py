"""Parça bulma ve kontrol hattı:

1. Arka plan rengi görüntü kenarlarından kestirilir; Lab renk uzayında arka plana uzak pikseller parça sayılır.
2. Morfolojik temizlik, dış konturlar, küçük lekeler elenir.
3. Her parça için: ölçü (mm), dairesellik, ortalama renk (HSV) ölçülür ve şartla karşılaştırılır.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np

RENK_ADLARI = [(10, "kırmızı"), (25, "turuncu"), (35, "sarı"), (85, "yeşil"), (100, "camgöbeği"), (130, "mavi"),
               (160, "mor"), (180, "kırmızı")]


class SartHatasi(ValueError):
    pass


@dataclass(frozen=True)
class Sart:
    sekil: str                     # "daire" | "dikdortgen"
    olcu_mm: tuple[float, ...]     # daire: (çap,)   dikdörtgen: (kısa kenar, uzun kenar)
    tolerans_mm: float
    renk_ad: str
    hue: float                     # OpenCV ölçeği 0–179
    hue_tol: float = 12.0
    min_doygunluk: int = 60
    olcek_px_mm: float = 4.0
    min_alan_mm2: float = 20.0
    min_dairesellik: float = 0.92  # yalnızca daire şartında (alan / çevreleyen daire alanı)


@dataclass
class Sonuc:
    no: int
    uygun: bool
    nedenler: list[str]
    olculer_mm: tuple[float, ...]
    renk_ad: str
    hue: float
    dairesellik: float
    kutu: tuple[int, int, int, int]          # x, y, g, y
    kontur: np.ndarray = field(repr=False, default=None)

    @property
    def durum(self) -> str:
        return "UYGUN" if self.uygun else "RED"


def sart_oku(yol: str | Path) -> Sart:
    try:
        d = json.loads(Path(yol).read_text(encoding="utf-8"))
        renk = d["renk"]
        sart = Sart(d["sekil"], tuple(float(x) for x in d["olcu_mm"]), float(d["tolerans_mm"]), renk["ad"], float(renk["hue"]),
                    float(renk.get("hue_tol", 12)), int(renk.get("min_doygunluk", 60)), float(d["olcek_px_mm"]),
                    float(d.get("min_alan_mm2", 20)), float(d.get("min_dairesellik", 0.92)))
    except (KeyError, TypeError, json.JSONDecodeError) as e:
        raise SartHatasi(f"Şart dosyası geçersiz: {e!r}") from e
    return _dogrula(sart)


def _dogrula(s: Sart) -> Sart:
    beklenen = {"daire": 1, "dikdortgen": 2}
    if s.sekil not in beklenen:
        raise SartHatasi("sekil 'daire' ya da 'dikdortgen' olmalı")
    if len(s.olcu_mm) != beklenen[s.sekil]:
        raise SartHatasi(f"{s.sekil} için {beklenen[s.sekil]} ölçü gerekli")
    if min(s.olcu_mm) <= 0 or s.tolerans_mm <= 0 or s.olcek_px_mm <= 0:
        raise SartHatasi("ölçüler, tolerans ve ölçek pozitif olmalı")
    if not 0 <= s.hue < 180:
        raise SartHatasi("hue 0–179 aralığında olmalı (OpenCV ölçeği)")
    return s


def olcek_hesapla(referans_piksel: float, referans_mm: float) -> float:
    """Boyutu bilinen bir referanstan piksel/mm ölçeği (kalibrasyon)."""
    if referans_piksel <= 0 or referans_mm <= 0:
        raise ValueError("değerler pozitif olmalı")
    return referans_piksel / referans_mm


def renk_adi(hue: float) -> str:
    for ust, ad in RENK_ADLARI:
        if hue <= ust:
            return ad
    return "kırmızı"


def hue_farki(a: float, b: float) -> float:
    d = abs(a - b) % 180
    return min(d, 180 - d)


def parcalari_bul(bgr: np.ndarray, min_alan_px: float) -> list[np.ndarray]:
    lab = cv2.cvtColor(cv2.GaussianBlur(bgr, (5, 5), 0), cv2.COLOR_BGR2LAB).astype(np.float32)
    kenar = np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])
    arka = np.median(kenar, axis=0)
    fark = lab - arka
    fark[..., 0] *= 0.4                          # parlaklık farkına az ağırlık: gölge parça sayılmasın
    fark = np.linalg.norm(fark, axis=2)
    maske = (fark > 18).astype(np.uint8) * 255
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    maske = cv2.morphologyEx(cv2.morphologyEx(maske, cv2.MORPH_OPEN, k), cv2.MORPH_CLOSE, k)
    konturlar, _ = cv2.findContours(maske, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    return [_incelt(c, fark) for c in konturlar if cv2.contourArea(c) >= min_alan_px]


def _incelt(kontur: np.ndarray, fark: np.ndarray) -> np.ndarray:
    """Kaba konturu parçanın kendi kontrastının yarısında yeniden keser: sınır, bulanıklık ve eşik yüzünden dışa kaymaz."""
    h, w = fark.shape
    ic = np.zeros((h, w), np.uint8)
    cv2.drawContours(ic, [kontur], -1, 255, -1)
    cekirdek = cv2.erode(ic, np.ones((9, 9), np.uint8))
    if not cekirdek.any():
        return kontur
    yari = 0.5 * float(np.median(fark[cekirdek > 0]))
    x, y, bw, bh = cv2.boundingRect(kontur)
    pay = 6
    x0, y0, x1, y1 = max(0, x - pay), max(0, y - pay), min(w, x + bw + pay), min(h, y + bh + pay)
    yerel = ((fark[y0:y1, x0:x1] > yari) & (cv2.dilate(ic, np.ones((9, 9), np.uint8))[y0:y1, x0:x1] > 0)).astype(np.uint8) * 255
    yerel = cv2.morphologyEx(yerel, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    adaylar, _ = cv2.findContours(yerel, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not adaylar:
        return kontur
    en_buyuk = max(adaylar, key=cv2.contourArea)
    return en_buyuk + np.array([[[x0, y0]]], dtype=en_buyuk.dtype)


def kontrol_et(bgr: np.ndarray, sart: Sart) -> list[Sonuc]:
    """Görüntüdeki her parçayı şarta göre değerlendirir (soldan sağa, yukarıdan aşağı sıralı)."""
    if bgr is None or bgr.ndim != 3 or bgr.shape[2] != 3:
        raise ValueError("Renkli (BGR) görüntü gerekli")
    h, w = bgr.shape[:2]
    olcek = sart.olcek_px_mm
    konturlar = parcalari_bul(bgr, sart.min_alan_mm2 * olcek ** 2)
    konturlar.sort(key=lambda c: (cv2.boundingRect(c)[1] // 80, cv2.boundingRect(c)[0]))
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    sonuclar = []
    for no, c in enumerate(konturlar, 1):
        x, y, bw, bh = cv2.boundingRect(c)
        alan = cv2.contourArea(c)
        (_, _), r_min = cv2.minEnclosingCircle(c)
        dairesellik = float(alan / (math.pi * r_min ** 2)) if r_min else 0.0   # parça alanı / çevreleyen en küçük daire alanı
        nedenler = []
        if x <= 1 or y <= 1 or x + bw >= w - 1 or y + bh >= h - 1:
            sonuclar.append(Sonuc(no, False, ["Görüntü kenarına değiyor, ölçülemedi"], (), "", 0.0, dairesellik, (x, y, bw, bh), c))
            continue
        if sart.sekil == "daire":
            olculer = (2 * math.sqrt(alan / math.pi) / olcek,)       # alan eşdeğer çap
            if dairesellik < sart.min_dairesellik:
                nedenler.append(f"Şekil daire değil (dairesellik {dairesellik:.2f})")
        else:
            (_, _), (a, b), _ = cv2.minAreaRect(c)
            olculer = tuple(sorted((a / olcek, b / olcek)))
        for ol, bek, ad in zip(olculer, sart.olcu_mm, ("Çap",) if sart.sekil == "daire" else ("Kısa kenar", "Uzun kenar")):
            if abs(ol - bek) > sart.tolerans_mm:
                nedenler.append(f"{ad} {ol:.2f} mm (beklenen {bek:g} ± {sart.tolerans_mm:g})")
        maske = np.zeros((h, w), np.uint8)
        cv2.drawContours(maske, [c], -1, 255, -1)
        maske = cv2.erode(maske, np.ones((7, 7), np.uint8))               # kenar piksellerini (karışık renk) dışarıda bırak
        pikseller = hsv[maske > 0]
        if len(pikseller) == 0:
            pikseller = hsv[cv2.drawContours(np.zeros((h, w), np.uint8), [c], -1, 255, -1) > 0]
        hue_ort = math.degrees(math.atan2(np.sin(np.radians(pikseller[:, 0].astype(np.float64) * 2)).mean(),
                                          np.cos(np.radians(pikseller[:, 0].astype(np.float64) * 2)).mean())) % 360 / 2 % 180    # dairesel ortalama
        doygunluk = float(pikseller[:, 1].mean())
        bulunan = renk_adi(hue_ort)
        if doygunluk < sart.min_doygunluk or hue_farki(hue_ort, sart.hue) > sart.hue_tol:
            nedenler.append(f"Renk uyuşmuyor (beklenen {sart.renk_ad}, bulunan {bulunan if doygunluk >= sart.min_doygunluk else 'soluk/gri'})")
        sonuclar.append(Sonuc(no, not nedenler, nedenler, olculer, bulunan, float(hue_ort), dairesellik, (x, y, bw, bh), c))
    return sonuclar

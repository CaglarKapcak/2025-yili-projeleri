"""Süreç yeterlilik indeksleri (Cp, Cpk) ve bireysel değerler kontrol kartı (I-MR)."""
from __future__ import annotations

import statistics
from dataclasses import dataclass, field

from .okuma import Olcum

D2 = 1.128                    # ardışık iki ölçümün aralığı (n=2) için sabit
MIN_N = 10                    # bundan az ölçümle yeterlilik indeksi güvenilir sayılmaz


@dataclass
class Grup:
    parca: str
    ozellik: str
    nominal: float
    lsl: float
    usl: float
    olcumler: list[Olcum]
    n: int = 0
    ort: float = 0.0
    std: float = 0.0
    en_az: float = 0.0
    en_cok: float = 0.0
    tolerans_disi: int = 0
    cp: float | None = None
    cpk: float | None = None
    yeterlilik: str = ""
    ucl: float = 0.0
    lcl: float = 0.0
    kontrol_disi: list[int] = field(default_factory=list)      # 1. kural: sınır dışı noktaların sırası (0'dan)
    seri: list[int] = field(default_factory=list)              # 2. kural: aynı yanda 7 ardışık noktanın sonu

    @property
    def deger(self) -> list[float]:
        return [o.deger for o in self.olcumler]

    @property
    def oran(self) -> float:
        return self.tolerans_disi / self.n


def yeterlilik_sinifi(cpk: float | None, n: int) -> str:
    if n < MIN_N or cpk is None:
        return f"Veri az (n<{MIN_N})"
    if cpk >= 1.33:
        return "Yeterli"
    if cpk >= 1.0:
        return "Sınırda"
    return "Yetersiz"


def grup_analizi(olcumler: list[Olcum]) -> list[Grup]:
    """Ölçümleri (parça, özellik) çiftine göre gruplar; her grubun istatistiklerini ve kontrol kartı sınırlarını hesaplar.
    Gruplar içinde ölçümler tarih sırasındadır (sıralama kararlı: aynı günde dosya sırası korunur)."""
    sirali = sorted(olcumler, key=lambda o: o.tarih)
    gruplar: dict[tuple[str, str], list[Olcum]] = {}
    for o in sirali:
        gruplar.setdefault((o.parca, o.ozellik), []).append(o)
    sonuc = []
    for (parca, ozellik), liste in sorted(gruplar.items()):
        ilk = liste[0]
        g = Grup(parca, ozellik, ilk.nominal, ilk.lsl, ilk.usl, liste)
        v = g.deger
        g.n, g.ort, g.en_az, g.en_cok = len(v), statistics.fmean(v), min(v), max(v)
        g.std = statistics.stdev(v) if g.n > 1 else 0.0
        g.tolerans_disi = sum(not o.uygun for o in liste)
        if g.std > 0:
            g.cp = (g.usl - g.lsl) / (6 * g.std)
            g.cpk = min(g.usl - g.ort, g.ort - g.lsl) / (3 * g.std)
        g.yeterlilik = yeterlilik_sinifi(g.cpk, g.n)
        if g.n > 1:
            mr = statistics.fmean(abs(a - b) for a, b in zip(v[1:], v))
            sigma = mr / D2
            g.ucl, g.lcl = g.ort + 3 * sigma, g.ort - 3 * sigma
            g.kontrol_disi = [i for i, x in enumerate(v) if x > g.ucl or x < g.lcl]
            yan = [1 if x > g.ort else -1 if x < g.ort else 0 for x in v]
            seri = 1
            for i in range(1, len(v)):
                seri = seri + 1 if yan[i] != 0 and yan[i] == yan[i - 1] else 1
                if seri == 7:
                    g.seri.append(i)
        sonuc.append(g)
    return sonuc

"""Ölçüm CSV'sini okur ve doğrular. Sütunlar: Tarih; Parça; Özellik; Nominal; Alt Tolerans; Üst Tolerans; Ölçüm.
Toleranslar nominale göre sapmadır (örn. -0,05 ve +0,05)."""
from __future__ import annotations

import csv
import math
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

ALANLAR = {"tarih": ("tarih",), "parca": ("parça", "parca"), "ozellik": ("özellik", "ozellik"),
           "nominal": ("nominal",), "alt": ("alt tolerans", "alt_tolerans", "alt"),
           "ust": ("üst tolerans", "ust tolerans", "ust_tolerans", "üst"), "olcum": ("ölçüm", "olcum", "ölçülen")}


class OlcumHatasi(ValueError):
    pass


@dataclass(frozen=True)
class Olcum:
    tarih: date
    parca: str
    ozellik: str
    nominal: float
    alt: float            # nominale göre alt sapma (≤ 0 olması beklenir ama zorunlu değil)
    ust: float
    deger: float

    @property
    def lsl(self) -> float:
        return round(self.nominal + self.alt, 10)

    @property
    def usl(self) -> float:
        return round(self.nominal + self.ust, 10)

    @property
    def uygun(self) -> bool:
        return self.lsl <= self.deger <= self.usl


def kucuk(m: str) -> str:
    return m.strip().replace("İ", "i").replace("I", "ı").lower()


def _sayi(m: str) -> float:
    m = m.strip().replace(" ", "")
    m = m.replace(".", "").replace(",", ".") if "," in m and "." in m else m.replace(",", ".")
    x = float(m)
    if not math.isfinite(x):
        raise ValueError("sayı sonlu olmalı")
    return x


def _tarih(m: str) -> date:
    for b in ("%d.%m.%Y", "%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(m.strip(), b).date()
        except ValueError:
            pass
    raise ValueError(f"tarih anlaşılamadı: {m!r}")


def csv_oku(yol: str | Path) -> list[Olcum]:
    yol = Path(yol)
    satirlar = yol.read_text(encoding="utf-8-sig").splitlines()
    if not satirlar:
        raise OlcumHatasi(f"{yol.name}: dosya boş")
    ayrac = max(";,\t", key=satirlar[0].count)
    okuyucu = csv.reader(satirlar, delimiter=ayrac)
    baslik = [kucuk(h) for h in next(okuyucu)]
    idx, eksik = {}, []
    for alan, adaylar in ALANLAR.items():
        i = next((baslik.index(a) for a in adaylar if a in baslik), None)
        (eksik.append(adaylar[0]) if i is None else idx.__setitem__(alan, i))
    if eksik:
        raise OlcumHatasi(f"{yol.name}: şu sütunlar yok: {', '.join(eksik)}")
    sonuc, hatalar = [], []
    for no, s in enumerate(okuyucu, 2):
        if not any(h.strip() for h in s):
            continue
        try:
            al = lambda a: s[idx[a]].strip()                                    # noqa: E731
            parca, ozellik = al("parca"), al("ozellik")
            if not parca or not ozellik:
                raise ValueError("parça ve özellik boş olamaz")
            o = Olcum(_tarih(al("tarih")), parca, ozellik, _sayi(al("nominal")), _sayi(al("alt")), _sayi(al("ust")),
                      _sayi(al("olcum")))
            if o.ust <= o.alt:
                raise ValueError("üst tolerans, alt toleransdan büyük olmalı")
            sonuc.append(o)
        except (ValueError, IndexError) as e:
            hatalar.append(f"{yol.name}, satır {no}: {e}")
    if hatalar:
        raise OlcumHatasi("\n".join(hatalar))
    if not sonuc:
        raise OlcumHatasi(f"{yol.name}: ölçüm satırı yok")
    tutarsiz = {}
    for o in sonuc:                                    # aynı parça+özellik için tolerans değişmemeli
        tutarsiz.setdefault((o.parca, o.ozellik), set()).add((o.nominal, o.alt, o.ust))
    kotu = [f"{p} / {oz}" for (p, oz), v in tutarsiz.items() if len(v) > 1]
    if kotu:
        raise OlcumHatasi("Aynı parça ve özellik için farklı nominal/tolerans değerleri var: " + "; ".join(kotu))
    return sonuc

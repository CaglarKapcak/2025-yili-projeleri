import json

import cv2
import numpy as np
import pytest

from kalite_goruntu import Sart, kontrol_et, olcek_hesapla, sahne_uret, sart_oku
from kalite_goruntu.__main__ import demo_sahne, main
from kalite_goruntu.isaretle import isaretle
from kalite_goruntu.kontrol import SartHatasi, hue_farki
from kalite_goruntu.sentetik import KIRMIZI, MAVI, SARI, YESIL

KIRMIZI_SART = Sart("daire", (20.0,), 0.5, "kırmızı", 0, 12, 60, 4.0)


def daire(x, y, cap, renk=KIRMIZI):
    return (x, y, "daire", (cap,), renk, 0)


# --------------------------------------------------------------- ölçüm
@pytest.mark.parametrize("cap", [10.0, 14.0, 20.0, 26.0, 32.0])
@pytest.mark.parametrize("tohum", [0, 1, 2])
def test_cap_olcumu_dogru(cap, tohum):
    (s,) = kontrol_et(sahne_uret([daire(300, 250, cap)], tohum=tohum), Sart("daire", (cap,), 0.5, "kırmızı", 0))
    assert s.olculer_mm[0] == pytest.approx(cap, abs=0.25)
    assert s.uygun


@pytest.mark.parametrize("aci", [0, 17, 45, 80])
def test_dikdortgen_olcumu_aciya_bagli_degil(aci):
    sart = Sart("dikdortgen", (15.0, 30.0), 0.5, "mavi", 108)
    img = sahne_uret([(450, 250, "dikdortgen", (15.0, 30.0), MAVI, aci)], tohum=3)
    (s,) = kontrol_et(img, sart)
    assert s.olculer_mm == pytest.approx((15.0, 30.0), abs=0.3) and s.uygun


def test_olcek_degisince_ayni_gercek_olcu():
    for olcek in (3.0, 5.0):
        img = sahne_uret([daire(400, 250, 20.0)], olcek=olcek, tohum=1)
        (s,) = kontrol_et(img, Sart("daire", (20.0,), 0.5, "kırmızı", 0, olcek_px_mm=olcek))
        assert s.olculer_mm[0] == pytest.approx(20.0, abs=0.3)


def test_olcek_hesapla():
    assert olcek_hesapla(80, 20) == 4.0
    with pytest.raises(ValueError):
        olcek_hesapla(0, 20)


# --------------------------------------------------------------- karar
def test_tolerans_ici_uygun_disi_red():
    img = sahne_uret([daire(150, 150, 20.0), daire(450, 150, 20.3), daire(750, 150, 21.5), daire(150, 350, 18.4)], tohum=4)
    durum = [s.uygun for s in kontrol_et(img, KIRMIZI_SART)]
    assert durum == [True, True, False, False]


@pytest.mark.parametrize("renk, ad", [(KIRMIZI, "kırmızı"), (MAVI, "mavi"), (SARI, "sarı"), (YESIL, "yeşil")])
def test_renk_tanima(renk, ad):
    (s,) = kontrol_et(sahne_uret([daire(300, 250, 20.0, renk)], tohum=5), KIRMIZI_SART)
    assert s.renk_ad == ad
    assert s.uygun == (ad == "kırmızı")
    if ad != "kırmızı":
        assert any("Renk" in n and ad in n for n in s.nedenler)


def test_kirmizi_hue_sarmasi_iki_taraftan_da_calisir():
    assert hue_farki(178, 2) == pytest.approx(4) and hue_farki(0, 90) == 90
    for bgr in ((40, 40, 200), (60, 30, 200)):                       # hue ≈ 0 ve ≈ 175: ikisi de kırmızı
        (s,) = kontrol_et(sahne_uret([daire(300, 250, 20.0, bgr)], tohum=6), KIRMIZI_SART)
        assert s.uygun, (bgr, s.nedenler, s.hue)


def test_soluk_gri_parca_renk_hatasi():
    (s,) = kontrol_et(sahne_uret([daire(300, 250, 20.0, (110, 110, 112))], tohum=1), KIRMIZI_SART)
    assert not s.uygun and any("soluk/gri" in n for n in s.nedenler)


def test_sekil_denetimi():
    img = sahne_uret([(200, 250, "dikdortgen", (20.0, 20.0), KIRMIZI, 30), daire(500, 250, 20.0)], tohum=7)
    kare, yuvarlak = kontrol_et(img, KIRMIZI_SART)
    assert not kare.uygun and any("daire değil" in n for n in kare.nedenler)
    assert yuvarlak.uygun


def test_golge_parcaya_katilmaz():
    """Gölge ölçüyü şişirmemeli: 20 mm'lik parça gölgeyle bile 20 ± 0,25 çıkmalı."""
    (s,) = kontrol_et(sahne_uret([daire(300, 250, 20.0)], tohum=8), KIRMIZI_SART)
    assert abs(s.olculer_mm[0] - 20.0) < 0.25


def test_kenara_degen_parca_olculemez_red():
    (s,) = kontrol_et(sahne_uret([daire(12, 250, 20.0)], tohum=1), KIRMIZI_SART)
    assert not s.uygun and "kenarına" in s.nedenler[0] and s.olculer_mm == ()


def test_parca_yoksa_bos_liste_ve_kucuk_leke_elenir():
    assert kontrol_et(sahne_uret([], tohum=1), KIRMIZI_SART) == []
    assert kontrol_et(sahne_uret([daire(300, 250, 2.0)], tohum=1), KIRMIZI_SART) == []      # 2 mm'lik leke (< 20 mm²)


def test_siralama_soldan_saga_yukaridan_asagi():
    img = sahne_uret([daire(700, 350, 20.0), daire(150, 350, 20.0), daire(450, 150, 20.0)], tohum=1)
    xler = [s.kutu[0] + s.kutu[2] // 2 for s in kontrol_et(img, KIRMIZI_SART)]
    assert xler == pytest.approx([450, 150, 700], abs=5)           # önce üst satır, her satırda soldan sağa


def test_gurultuye_dayaniklilik():
    for tohum in range(8):
        img = sahne_uret([daire(300, 250, 20.0)], tohum=tohum, gurultu=9.0)
        (s,) = kontrol_et(img, KIRMIZI_SART)
        assert s.uygun, (tohum, s.nedenler)


def test_gecersiz_goruntu():
    with pytest.raises(ValueError):
        kontrol_et(np.zeros((50, 50), np.uint8), KIRMIZI_SART)


# ----------------------------------------------------------------- şart
def test_sart_dosyasi(tmp_path):
    d = {"sekil": "daire", "olcu_mm": [20], "tolerans_mm": 0.5, "olcek_px_mm": 4, "renk": {"ad": "kırmızı", "hue": 0}}
    yol = tmp_path / "s.json"
    yol.write_text(json.dumps(d), encoding="utf-8")
    assert sart_oku(yol).olcu_mm == (20.0,)
    for degisim, parca in (({"sekil": "ucgen"}, "sekil"), ({"olcu_mm": [20, 30]}, "ölçü gerekli"),
                           ({"tolerans_mm": 0}, "pozitif"), ({"renk": {"ad": "x", "hue": 200}}, "0–179")):
        yol.write_text(json.dumps({**d, **degisim}), encoding="utf-8")
        with pytest.raises(SartHatasi, match=parca):
            sart_oku(yol)
    yol.write_text("{bozuk", encoding="utf-8")
    with pytest.raises(SartHatasi):
        sart_oku(yol)


# ----------------------------------------------------- işaretleme ve CLI
def test_isaretli_goruntu_uretilir():
    img = demo_sahne()
    sonuc = kontrol_et(img, KIRMIZI_SART)
    out = isaretle(img, sonuc)
    assert out.shape == img.shape and np.abs(out.astype(int) - img).sum() > 0


def test_demo_sahne_beklenen_sonuc():
    sonuc = kontrol_et(demo_sahne(), KIRMIZI_SART)
    assert [s.uygun for s in sonuc] == [True, True, False, False, False, False]


def test_cli(tmp_path, capsys):
    from pathlib import Path
    sart = Path(__file__).resolve().parent.parent / "ornek" / "sart.json"
    g = tmp_path / "s.png"
    assert main(["uret", "-o", str(g)]) == 0
    assert main(["kontrol", str(g), "--sart", str(sart), "-o", str(tmp_path / "i.png"), "--csv", str(tmp_path / "s.csv")]) == 2
    out = capsys.readouterr().out
    assert "2 uygun, 4 red" in out and (tmp_path / "i.png").exists()
    satirlar = (tmp_path / "s.csv").read_text(encoding="utf-8-sig").splitlines()
    assert len(satirlar) == 7 and satirlar[0].startswith("no;durum")
    cv2.imwrite(str(tmp_path / "bos.png"), sahne_uret([], tohum=1))
    assert main(["kontrol", str(tmp_path / "bos.png"), "--sart", str(sart)]) == 0
    assert main(["kontrol", str(tmp_path / "yok.png"), "--sart", str(sart)]) == 1
    assert main(["kontrol", str(g), "--sart", str(tmp_path / "yok.json")]) == 1

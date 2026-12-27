import statistics
import sys
from datetime import date
from pathlib import Path

import pytest
from openpyxl import load_workbook

from kalite_rapor import OlcumHatasi, csv_oku, grup_analizi
from kalite_rapor.__main__ import main
from kalite_rapor.excel import excel_rapor
from kalite_rapor.okuma import Olcum
from kalite_rapor.pdf import pdf_rapor

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ornek"))
from veri_uret import uret  # noqa: E402

BASLIK = "Tarih;Parça;Özellik;Nominal;Alt Tolerans;Üst Tolerans;Ölçüm\n"


@pytest.fixture(scope="module")
def ornek(tmp_path_factory):
    yol = tmp_path_factory.mktemp("o") / "olcumler.csv"
    uret(yol)
    return yol


def olcumler(degerler, nominal=10.0, alt=-0.1, ust=0.1, parca="P", ozellik="Ö"):
    return [Olcum(date.fromordinal(date(2026, 1, 1).toordinal() + i), parca, ozellik, nominal, alt, ust, v) for i, v in enumerate(degerler)]


# ------------------------------------------------------------ istatistik
def test_cp_cpk_elle_hesapla_ayni():
    # 10 değer: ortalama 10.02, tolerans 9.9–10.1
    v = [9.99, 10.01, 10.03, 10.00, 10.05, 10.02, 9.98, 10.04, 10.06, 10.02]
    (g,) = grup_analizi(olcumler(v))
    ort, s = statistics.mean(v), statistics.stdev(v)
    assert g.ort == pytest.approx(ort) and g.std == pytest.approx(s)
    assert g.cp == pytest.approx(0.2 / (6 * s))
    assert g.cpk == pytest.approx(min(10.1 - ort, ort - 9.9) / (3 * s))
    assert g.cpk < g.cp                                     # ortalama merkezde olmadığı için


def test_ortalama_merkezde_ise_cp_cpk_esit():
    v = [9.98, 10.02, 9.99, 10.01, 10.0, 10.0, 9.97, 10.03, 10.01, 9.99]
    (g,) = grup_analizi(olcumler(v))
    assert g.ort == pytest.approx(10.0) and g.cpk == pytest.approx(g.cp)


@pytest.mark.parametrize("sapma, sinif", [(0.01, "Yeterli"), (0.035, "Sınırda"), (0.06, "Yetersiz")])
def test_yeterlilik_siniflari(sapma, sinif):
    taban = [-0.02, 0.02, -0.01, 0.01, 0.0, 0.0, -0.03, 0.03, 0.01, -0.01]       # σ ≈ 0.019
    (g,) = grup_analizi(olcumler([10 + sapma + x for x in taban]))
    assert g.yeterlilik == sinif, (g.cpk, sinif)


def test_az_veri_ve_sabit_deger():
    (g,) = grup_analizi(olcumler([10.0, 10.01, 9.99]))
    assert g.yeterlilik.startswith("Veri az")
    (g,) = grup_analizi(olcumler([10.0] * 12))                  # σ = 0: indeks tanımsız, çökmez
    assert g.cp is None and g.cpk is None and g.std == 0
    (g,) = grup_analizi(olcumler([10.0]))
    assert g.n == 1 and g.ucl == 0


def test_tolerans_disi_sayimi_sinirlar_dahil():
    (g,) = grup_analizi(olcumler([10.1, 9.9, 10.1001, 9.8999, 10.0], nominal=10.0))
    assert g.tolerans_disi == 2                                   # sınırın kendisi uygundur


def test_kontrol_karti_sinirlari_ve_tek_nokta_kurali():
    v = [10.0 + 0.01 * ((-1) ** i) for i in range(30)]
    v[15] = 10.09
    (g,) = grup_analizi(olcumler(v))
    assert 15 in g.kontrol_disi
    mr = statistics.mean(abs(a - b) for a, b in zip(v[1:], v))
    assert g.ucl - g.ort == pytest.approx(3 * mr / 1.128)


def test_yedi_nokta_ayni_yan_kurali():
    v = [10.0 - 0.01, 10.0 + 0.01] * 3 + [10.02 + 0.001 * i for i in range(8)] + [9.99, 10.01]
    (g,) = grup_analizi(olcumler(v))
    assert g.seri and not g.kontrol_disi


def test_gruplama_ve_tarih_sirasi():
    o = [Olcum(date(2026, 3, 5), "B", "x", 1, -1, 1, 1.0), Olcum(date(2026, 3, 1), "A", "y", 1, -1, 1, 1.0),
         Olcum(date(2026, 3, 2), "A", "y", 1, -1, 1, 0.5), Olcum(date(2026, 3, 1), "A", "x", 1, -1, 1, 1.2)]
    g = grup_analizi(o)
    assert [(x.parca, x.ozellik) for x in g] == [("A", "x"), ("A", "y"), ("B", "x")]
    assert [x.tarih.day for x in g[1].olcumler] == [1, 2]


# ----------------------------------------------------------------- okuma
def yaz(tmp_path, govde, baslik=BASLIK):
    yol = tmp_path / "o.csv"
    yol.write_text(baslik + govde, encoding="utf-8")
    return yol


def test_ornek_okunur_ve_beklenen_sonuclar(ornek):
    g = {(x.parca, x.ozellik): x for x in grup_analizi(csv_oku(ornek))}
    assert len(g) == 4 and all(x.n == 30 for x in g.values())
    assert g[("Mil A-30", "Çap Ø25 h7")].yeterlilik == "Yeterli"
    assert g[("Flanş F-120", "Delik Ø12 H7")].yeterlilik == "Yetersiz"
    assert g[("Burç B-25", "Et kalınlığı")].seri                    # takım aşınmasından kayma görülür


def test_virgullu_sayilar_ve_tarih_bicimleri(tmp_path):
    o = csv_oku(yaz(tmp_path, "05.01.2026;P;Ö;10,5;-0,1;0,1;10,52\n2026-01-06;P;Ö;10,5;-0,1;0,1;1.010,0\n"))
    assert o[0].deger == 10.52 and o[1].deger == 1010.0 and o[1].tarih == date(2026, 1, 6)
    assert o[0].lsl == 10.4 and o[0].usl == 10.6 and o[0].uygun


def test_okuma_hatalari_satir_numarali(tmp_path):
    govde = ("05.01.2026;P;Ö;10;-0,1;0,1;10,0\n31.02.2026;P;Ö;10;-0,1;0,1;10,0\n05.01.2026;P;Ö;10;0,1;-0,1;10,0\n"
             "05.01.2026;;Ö;10;-0,1;0,1;10,0\n05.01.2026;P;Ö;10;-0,1;0,1;abc\n")
    with pytest.raises(OlcumHatasi) as e:
        csv_oku(yaz(tmp_path, govde))
    m = str(e.value)
    assert all(f"satır {n}" in m for n in (3, 4, 5, 6)) and "satır 2" not in m


def test_eksik_sutun_ve_bos_dosya_ve_tutarsiz_tolerans(tmp_path):
    with pytest.raises(OlcumHatasi, match="sütunlar yok"):
        csv_oku(yaz(tmp_path, "", "Tarih;Parça\n"))
    with pytest.raises(OlcumHatasi, match="ölçüm satırı yok"):
        csv_oku(yaz(tmp_path, ""))
    with pytest.raises(OlcumHatasi, match="farklı nominal"):
        csv_oku(yaz(tmp_path, "05.01.2026;P;Ö;10;-0,1;0,1;10\n06.01.2026;P;Ö;10;-0,2;0,1;10\n"))


# --------------------------------------------------------------- raporlar
def test_excel_yapisi(ornek, tmp_path):
    gr = grup_analizi(csv_oku(ornek))
    kitap = load_workbook(excel_rapor(gr, tmp_path / "r.xlsx"))
    assert kitap.sheetnames == ["Özet", "Ölçümler", "Grafikler"]
    assert kitap["Ölçümler"].max_row == 121 and kitap["Ölçümler"]["J2"].value.startswith("=IF(AND(")
    assert kitap["Özet"]["H5"].value.startswith("=IF(F5>1,STDEV(")
    assert len(kitap["Grafikler"]._images) == 4


def test_excel_formulleri_python_istatistikleriyle_ayni(ornek, tmp_path):
    """Excel'deki formüller formül motoruyla hesaplanır; Python'daki bağımsız hesapla karşılaştırılır."""
    formulas = pytest.importorskip("formulas")
    gr = grup_analizi(csv_oku(ornek))
    yol = excel_rapor(gr, tmp_path / "r.xlsx")
    sol = formulas.ExcelModel().loads(str(yol)).finish().calculate()

    def hucre(adres):
        for k in sol:
            if k.upper().endswith(f"ÖZET'!{adres}"):
                v = sol[k].value
                return v[0][0] if hasattr(v, "__len__") else v
        raise KeyError(adres)

    for i, g in enumerate(gr):
        r = 5 + i
        assert hucre(f"F{r}") == g.n
        assert hucre(f"G{r}") == pytest.approx(g.ort) and hucre(f"H{r}") == pytest.approx(g.std)
        assert hucre(f"I{r}") == pytest.approx(g.en_az) and hucre(f"J{r}") == pytest.approx(g.en_cok)
        assert hucre(f"K{r}") == g.tolerans_disi
        assert hucre(f"M{r}") == pytest.approx(g.cp) and hucre(f"N{r}") == pytest.approx(g.cpk)
        assert hucre(f"O{r}") == g.yeterlilik


def test_pdf_uretilir(ornek, tmp_path):
    import fitz
    yol = pdf_rapor(grup_analizi(csv_oku(ornek)), tmp_path / "r.pdf")
    d = fitz.open(yol)
    metin = "".join(s.get_text() for s in d)
    assert d.page_count == 3 and "Kalite Raporu" in metin and "Çap Ø25 h7" in metin and "Yetersiz" in metin


def test_cli(ornek, tmp_path, capsys):
    cikti = tmp_path / "rapor"
    assert main([str(ornek), "-o", str(cikti)]) == 0
    assert (tmp_path / "rapor.xlsx").exists() and (tmp_path / "rapor.pdf").exists()
    assert "Cpk=" in capsys.readouterr().out
    assert main([str(tmp_path / "yok.csv")]) == 1

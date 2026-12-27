"""Excel kalite raporu. İstatistikler Python'da değil, Ölçümler sayfasındaki verilere bağlı Excel formülleridir;
böylece veriyi düzeltince rapor da güncellenir."""
from __future__ import annotations

import tempfile
from pathlib import Path

from openpyxl import Workbook
from openpyxl.drawing.image import Image
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from .grafik import grup_grafigi
from .istatistik import MIN_N, Grup

LACIVERT = "1F3A5F"
BASLIK = PatternFill("solid", fgColor=LACIVERT)
ince = Side(style="thin", color="D0D7E2")
KENAR = Border(left=ince, right=ince, top=ince, bottom=ince)
YESIL, SARI, KIRMIZI, GRI = (PatternFill("solid", fgColor=c) for c in ("D8F0DF", "FFF1C9", "F8D4D1", "ECEFF4"))
MAKS_GRAFIK = 12


def excel_rapor(gruplar: list[Grup], yol: str | Path, baslik: str = "Kalite Raporu") -> Path:
    kitap = Workbook()
    ozet, olc = kitap.active, kitap.create_sheet("Ölçümler")
    ozet.title = "Özet"

    # --------------------------------------------------------- Ölçümler
    basliklar = ["Tarih", "Parça", "Özellik", "Nominal", "Alt tol.", "Üst tol.", "LSL", "USL", "Ölçüm", "Durum"]
    for j, b in enumerate(basliklar, 1):
        h = olc.cell(1, j, b)
        h.font, h.fill, h.border = Font(bold=True, color="FFFFFF"), BASLIK, KENAR
        h.alignment = Alignment(horizontal="center")
    r, bloklar = 2, []
    for g in gruplar:                                # her grup ardışık satırlarda: Özet formülleri blok aralığı kullanır
        ilk = r
        for o in g.olcumler:
            olc.append([o.tarih, o.parca, o.ozellik, o.nominal, o.alt, o.ust, f"=D{r}+E{r}", f"=D{r}+F{r}", o.deger,
                        f'=IF(AND(I{r}>=G{r},I{r}<=H{r}),"UYGUN","RED")'])
            olc.cell(r, 1).number_format = "dd.mm.yyyy"
            r += 1
        bloklar.append((ilk, r - 1))
    olc.freeze_panes, olc.auto_filter.ref = "A2", f"A1:J{r - 1}"
    for c, w in zip("ABCDEFGHIJ", (12, 16, 24, 10, 9, 9, 10, 10, 10, 10)):
        olc.column_dimensions[c].width = w
    olc.conditional_formatting.add(f"J2:J{r - 1}", CellIsRule(operator="equal", formula=['"RED"'], fill=KIRMIZI,
                                                              font=Font(bold=True, color="9C1C1C")))

    # -------------------------------------------------------------- Özet
    ozet["A1"], ozet["A1"].font = baslik, Font(size=18, bold=True, color=LACIVERT)
    tarihler = [o.tarih for g in gruplar for o in g.olcumler]
    toplam = len(tarihler)
    ozet["A2"] = f"Dönem: {min(tarihler):%d.%m.%Y} – {max(tarihler):%d.%m.%Y}  ·  {toplam} ölçüm  ·  {len(gruplar)} özellik"
    ozet["A2"].font = Font(color="666666")
    ust = ["Parça", "Özellik", "Nominal", "LSL", "USL", "n", "Ortalama", "Std. sapma", "Min", "Max", "Tol. dışı",
           "Tol. dışı %", "Cp", "Cpk", "Yeterlilik"]
    for j, b in enumerate(ust, 1):
        h = ozet.cell(4, j, b)
        h.font, h.fill, h.border = Font(bold=True, color="FFFFFF"), BASLIK, KENAR
        h.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for i, (g, (a, z)) in enumerate(zip(gruplar, bloklar)):
        s = 5 + i
        olcum, durum = f"'Ölçümler'!$I${a}:$I${z}", f"'Ölçümler'!$J${a}:$J${z}"
        deger = [g.parca, g.ozellik, f"='Ölçümler'!D{a}", f"='Ölçümler'!G{a}", f"='Ölçümler'!H{a}",
                 f"=COUNT({olcum})", f"=AVERAGE({olcum})", f"=IF(F{s}>1,STDEV({olcum}),0)", f"=MIN({olcum})",
                 f"=MAX({olcum})", f'=COUNTIF({durum},"RED")', f"=K{s}/F{s}",
                 f'=IF(H{s}>0,(E{s}-D{s})/(6*H{s}),"")',
                 f'=IF(H{s}>0,MIN(E{s}-G{s},G{s}-D{s})/(3*H{s}),"")',
                 f'=IF(OR(F{s}<{MIN_N},N{s}=""),"Veri az (n<{MIN_N})",IF(N{s}>=1.33,"Yeterli",IF(N{s}>=1,"Sınırda","Yetersiz")))']
        for j, d in enumerate(deger, 1):
            c = ozet.cell(s, j, d)
            c.border = KENAR
            c.number_format = {3: "0.000", 4: "0.000", 5: "0.000", 7: "0.0000", 8: "0.0000", 9: "0.000", 10: "0.000",
                               12: "0.0%", 13: "0.00", 14: "0.00"}.get(j, "General")
            if j >= 6:
                c.alignment = Alignment(horizontal="center")
    son = 4 + len(gruplar)
    ozet.conditional_formatting.add(f"O5:O{son}", FormulaRule(formula=['O5="Yeterli"'], fill=YESIL))
    ozet.conditional_formatting.add(f"O5:O{son}", FormulaRule(formula=['O5="Sınırda"'], fill=SARI))
    ozet.conditional_formatting.add(f"O5:O{son}", FormulaRule(formula=['O5="Yetersiz"'], fill=KIRMIZI))
    ozet.conditional_formatting.add(f"O5:O{son}", FormulaRule(formula=['LEFT(O5,8)="Veri az "'], fill=GRI))
    ozet.conditional_formatting.add(f"K5:L{son}", CellIsRule(operator="greaterThan", formula=["0"], font=Font(bold=True, color="9C1C1C")))
    for c, w in zip("ABCDEFGHIJKLMNO", (16, 24, 10, 9, 9, 6, 11, 11, 9, 9, 10, 11, 7, 7, 17)):
        ozet.column_dimensions[c].width = w
    ozet.row_dimensions[4].height = 30
    n0 = son + 2
    ozet.cell(n0, 1, "Yeterlilik ölçütü: Cpk ≥ 1,33 yeterli · 1,00–1,33 sınırda · < 1,00 yetersiz. "
                     f"n < {MIN_N} ise indeks güvenilir sayılmaz. Cp ve Cpk, ölçümlerin normal dağıldığı ve sürecin kararlı olduğu "
                     "varsayımıyla yorumlanmalıdır (kontrol kartı için Grafikler sayfasına bakın).").font = Font(italic=True, color="666666")
    ozet.sheet_view.showGridLines = False

    # --------------------------------------------------------- Grafikler
    gr = kitap.create_sheet("Grafikler")
    gr.sheet_view.showGridLines = False
    gecici = Path(tempfile.mkdtemp())
    satir = 1
    for g in gruplar[:MAKS_GRAFIK]:
        gr.cell(satir, 1, f"{g.parca} · {g.ozellik}").font = Font(bold=True, size=12, color=LACIVERT)
        gr.cell(satir + 1, 1, f"Cpk: {'—' if g.cpk is None else f'{g.cpk:.2f}'} · Kontrol sınırı dışı: {len(g.kontrol_disi)} nokta · "
                              f"Aynı yanda 7 nokta serisi: {len(g.seri)}").font = Font(color="666666")
        png = gecici / f"g{satir}.png"
        grup_grafigi(g, str(png), dpi=80)
        gr.add_image(Image(str(png)), f"A{satir + 2}")
        satir += 22
    if len(gruplar) > MAKS_GRAFIK:
        gr.cell(satir, 1, f"Not: yalnızca ilk {MAKS_GRAFIK} özelliğin grafiği gösterildi.")
    yol = Path(yol)
    kitap.save(yol)
    return yol

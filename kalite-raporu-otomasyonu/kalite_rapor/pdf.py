"""PDF kalite raporu (reportlab). Türkçe karakterler için matplotlib'in içindeki DejaVu Sans gömülür."""
from __future__ import annotations

import tempfile
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .grafik import grup_grafigi
from .istatistik import MIN_N, Grup

LACIVERT = colors.HexColor("#1F3A5F")


def _fontlar():
    import matplotlib
    kok = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
    for ad, dosya in (("DejaVu", "DejaVuSans.ttf"), ("DejaVu-Bold", "DejaVuSans-Bold.ttf")):
        if ad not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(ad, str(kok / dosya)))


def _f(x, b="{:.3f}"):
    return "—" if x is None else b.format(x)


def pdf_rapor(gruplar: list[Grup], yol: str | Path, baslik: str = "Kalite Raporu") -> Path:
    _fontlar()
    st = {"h1": ParagraphStyle("h1", fontName="DejaVu-Bold", fontSize=20, leading=26, textColor=LACIVERT, spaceAfter=6),
          "h2": ParagraphStyle("h2", fontName="DejaVu-Bold", fontSize=12.5, textColor=LACIVERT, spaceAfter=3, spaceBefore=6),
          "p": ParagraphStyle("p", fontName="DejaVu", fontSize=9, leading=12.5),
          "k": ParagraphStyle("k", fontName="DejaVu", fontSize=7.5, leading=10, textColor=colors.HexColor("#666666"))}
    tarihler = [o.tarih for g in gruplar for o in g.olcumler]
    toplam = len(tarihler)
    dis = sum(g.tolerans_disi for g in gruplar)
    ogeler = [Paragraph(baslik, st["h1"]),
              Paragraph(f"Dönem: {min(tarihler):%d.%m.%Y} – {max(tarihler):%d.%m.%Y} · {toplam} ölçüm · {len(gruplar)} özellik · "
                        f"toleransı aşan ölçüm: {dis} (%{100 * dis / toplam:.1f})", st["p"]), Spacer(1, 6 * mm)]
    satirlar = [["Parça", "Özellik", "n", "Ortalama", "Std.", "Tol. dışı", "Cp", "Cpk", "Yeterlilik"]]
    renkler = []
    for i, g in enumerate(gruplar, 1):
        satirlar.append([g.parca, g.ozellik, g.n, f"{g.ort:.4f}", f"{g.std:.4f}", f"{g.tolerans_disi}", _f(g.cp, "{:.2f}"),
                         _f(g.cpk, "{:.2f}"), g.yeterlilik])
        renk = {"Yeterli": "#D8F0DF", "Sınırda": "#FFF1C9", "Yetersiz": "#F8D4D1"}.get(g.yeterlilik, "#ECEFF4")
        renkler.append(("BACKGROUND", (8, i), (8, i), colors.HexColor(renk)))
    tablo = Table(satirlar, repeatRows=1, colWidths=[24 * mm, 38 * mm, 9 * mm, 20 * mm, 16 * mm, 16 * mm, 12 * mm, 12 * mm, 28 * mm])
    tablo.setStyle(TableStyle([("FONTNAME", (0, 0), (-1, -1), "DejaVu"), ("FONTNAME", (0, 0), (-1, 0), "DejaVu-Bold"),
                               ("FONTSIZE", (0, 0), (-1, -1), 7.5), ("BACKGROUND", (0, 0), (-1, 0), LACIVERT),
                               ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("GRID", (0, 0), (-1, -1), .4, colors.HexColor("#D0D7E2")),
                               ("ALIGN", (2, 0), (-1, -1), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), *renkler]))
    ogeler += [Paragraph("Özet", st["h2"]), tablo, Spacer(1, 4 * mm),
               Paragraph(f"Yeterlilik ölçütü: Cpk ≥ 1,33 yeterli · 1,00–1,33 sınırda · &lt; 1,00 yetersiz. n &lt; {MIN_N} ise indeks "
                         "güvenilir sayılmaz. Cp ve Cpk, ölçümlerin normal dağıldığı ve sürecin kararlı olduğu varsayımıyla "
                         "yorumlanmalıdır.", st["k"])]
    gecici = Path(tempfile.mkdtemp())
    for i, g in enumerate(gruplar):
        if i % 2 == 0:
            ogeler.append(PageBreak())
        png = gecici / f"g{i}.png"
        grup_grafigi(g, str(png), genislik=9, yukseklik=3.4, dpi=110)
        notlar = []
        if g.kontrol_disi:
            notlar.append(f"{len(g.kontrol_disi)} nokta kontrol sınırları dışında (ölçüm no: " +
                          ", ".join(str(k + 1) for k in g.kontrol_disi[:10]) + (" …" if len(g.kontrol_disi) > 10 else "") + ").")
        if g.seri:
            notlar.append(f"Ortalamanın aynı yanında 7 ardışık nokta serisi var ({len(g.seri)} kez): süreçte kayma olabilir.")
        if g.tolerans_disi:
            notlar.append(f"{g.tolerans_disi} ölçüm tolerans dışında (%{100 * g.oran:.1f}).")
        if g.ort > g.usl or g.ort < g.lsl:
            notlar.append("Ortalama tolerans bandının dışında.")
        ogeler += [Paragraph(f"{g.parca} · {g.ozellik}", st["h2"]),
                   Paragraph(f"Nominal {g.nominal:g} · LSL {g.lsl:.4g} · USL {g.usl:.4g} · n = {g.n} · ort. {g.ort:.4f} · "
                             f"σ {g.std:.4f} · Cp {_f(g.cp, '{:.2f}')} · Cpk {_f(g.cpk, '{:.2f}')} · <b>{g.yeterlilik}</b>", st["p"]),
                   Image(str(png), width=175 * mm, height=175 * mm * 3.4 / 9),
                   Paragraph(" ".join(notlar) or "Kontrol kartında olağan dışı durum yok.", st["p"]), Spacer(1, 6 * mm)]
    dok = SimpleDocTemplate(str(yol), pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm, topMargin=15 * mm,
                            bottomMargin=15 * mm, title=baslik, author="")
    dok.build(ogeler)
    return Path(yol)

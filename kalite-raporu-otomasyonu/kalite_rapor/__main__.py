from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .excel import excel_rapor
from .istatistik import grup_analizi
from .okuma import OlcumHatasi, csv_oku
from .pdf import pdf_rapor


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="kalite_rapor", description="Ölçüm CSV'sinden Excel ve PDF kalite raporu üretir.")
    ap.add_argument("csv")
    ap.add_argument("-o", "--cikti", default="kalite_raporu", help="çıktı dosya adı (uzantısız)")
    ap.add_argument("--baslik", default="Kalite Raporu")
    ap.add_argument("--yalniz", choices=("excel", "pdf"))
    a = ap.parse_args(argv)
    try:
        gruplar = grup_analizi(csv_oku(a.csv))
        cikti = []
        if a.yalniz != "pdf":
            cikti.append(excel_rapor(gruplar, Path(a.cikti).with_suffix(".xlsx"), a.baslik))
        if a.yalniz != "excel":
            cikti.append(pdf_rapor(gruplar, Path(a.cikti).with_suffix(".pdf"), a.baslik))
    except (OlcumHatasi, OSError) as e:
        print(f"Hata:\n{e}", file=sys.stderr)
        return 1
    for g in gruplar:
        cpk = "—" if g.cpk is None else f"{g.cpk:.2f}"
        print(f"{g.parca} / {g.ozellik}: n={g.n}, Cpk={cpk}, {g.yeterlilik}, tolerans dışı {g.tolerans_disi}")
    print("Oluşturuldu: " + ", ".join(map(str, cikti)))
    return 0


if __name__ == "__main__":
    sys.exit(main())

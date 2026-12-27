from __future__ import annotations

from .istatistik import Grup


def grup_grafigi(g: Grup, yol: str, genislik=9.0, yukseklik=3.6, dpi=100):
    """Solda bireysel değerler kontrol kartı, sağda histogram; ikisinde de tolerans sınırları görünür."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    v = g.deger
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(genislik, yukseklik), gridspec_kw={"width_ratios": [2.2, 1]},
                                 sharey=True)
    x = list(range(1, g.n + 1))
    a1.plot(x, v, "-o", color="#1F3A5F", ms=3.5, lw=1)
    kd = set(g.kontrol_disi)
    if kd:
        a1.plot([i + 1 for i in kd], [v[i] for i in kd], "o", color="#d9534f", ms=7, mfc="none", mew=1.8,
                label="Kontrol sınırı dışı")
    if g.seri:
        a1.plot([i + 1 for i in g.seri], [v[i] for i in g.seri], "s", color="#e08a00", ms=7, mfc="none", mew=1.8,
                label="Aynı yanda 7 nokta")
    a1.axhline(g.ort, color="#2e8b57", lw=1.2, label=f"Ortalama {g.ort:.4f}")
    for s, ad in ((g.ucl, "UCL"), (g.lcl, "LCL")):
        a1.axhline(s, color="#2e8b57", ls=":", lw=1.2)
        a1.text(g.n + .4, s, ad, color="#2e8b57", va="center", fontsize=8)
    for s, ad in ((g.usl, "USL"), (g.lsl, "LSL")):
        a1.axhline(s, color="#d9534f", ls="--", lw=1.2)
        a1.text(g.n + .4, s, ad, color="#d9534f", va="center", fontsize=8)
    a1.set(xlabel="Ölçüm sırası", ylabel="Ölçülen değer", title="Bireysel değerler kontrol kartı", xlim=(0.5, g.n + 3))
    a1.grid(alpha=.3)
    if kd or g.seri:
        a1.legend(fontsize=7, loc="best")
    a2.hist(v, bins=min(12, max(4, g.n // 3)), orientation="horizontal", color="#8FA8C8", edgecolor="white")
    a2.axhline(g.usl, color="#d9534f", ls="--", lw=1.2)
    a2.axhline(g.lsl, color="#d9534f", ls="--", lw=1.2)
    a2.axhline(g.nominal, color="#555", lw=.8)
    a2.set(xlabel="Adet", title="Dağılım")
    pay = (g.usl - g.lsl) * 0.25
    a1.set_ylim(min(g.lsl, g.en_az) - pay, max(g.usl, g.en_cok) + pay)
    fig.tight_layout()
    fig.savefig(yol, dpi=dpi)
    plt.close(fig)

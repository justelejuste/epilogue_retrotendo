"""Schémas des dispositions possibles (vue de dessus + coupe de côté). Lancer : python dispositions.py
Résultat : dispositions/disposition_A.png, _B.png, _C.png
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle

SORTIE = Path(__file__).parent / "dispositions"
SORTIE.mkdir(exist_ok=True)
JAUNE, NOIR = "#F5B800", "#1A1A1A"


def rect(ax, x0, x1, y0, y1, **k):
    k.setdefault("lw", 1.2)
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, **k))


def txt(ax, x, y, s, **k):
    k.setdefault("ha", "center"); k.setdefault("va", "center"); k.setdefault("fontsize", 8)
    ax.text(x, y, s, **k)


def carte_dessus(ax, uv, tournee=False):
    """Dessine la carte et ses composants. uv(u, v) -> (x, y) console."""
    def zone(u0, u1, v0, v1, **k):
        (xa, ya), (xb, yb) = uv(u0, v0), uv(u1, v1)
        rect(ax, min(xa, xb), max(xa, xb), min(ya, yb), max(ya, yb), **k)
        return (xa + xb) / 2, (ya + yb) / 2
    zone(0, 175, 0, 230, fc="#27402f", ec="#16261c", alpha=0.9)
    zone(2, 108, 0, 18, fc="#2d4f8a", ec="none")
    for v0, v1 in ((91.45, 108.55), (112.25, 125.75), (132.25, 145.75), (190.8, 206.2), (211.85, 226.15)):
        zone(-3, 16, v0, v1, fc="#9aa", ec="#445")
    c = zone(36.5, 131.5, 107, 199, fc="#b9c4cc", ec="#556", alpha=0.85)
    ax.add_patch(Circle(c, 42, fc="none", ec="#556"))
    txt(ax, *c, "ventirad")
    c = zone(120, 160, 7.5, 52.5, fc="#6d7780", ec="none"); txt(ax, *c, "chipset", color="w", fontsize=7)
    zone(143, 149, 85, 222, fc="#3f8a55", ec="none")
    c = zone(162, 168, 139, 191, fc="#d8c98a", ec="#665"); txt(ax, *c, "PicoPSU", fontsize=6)
    for u, v in ((9, 20), (33, 224), (165.5, 224.4), (165.7, 65), (165.4, 19.7)):
        ax.add_patch(Circle(uv(u, v), 2.5, fc="none", ec=JAUNE, lw=1.5))


def boite(ax, w, d, titre):
    rect(ax, -w / 2, w / 2, -d / 2, d / 2, fc="none", ec=NOIR, lw=3)
    ax.set_xlim(-w / 2 - 22, w / 2 + 22); ax.set_ylim(-d / 2 - 26, d / 2 + 22)
    ax.set_aspect("equal"); ax.axis("off"); ax.set_title(titre, fontsize=10)
    txt(ax, 0, -d / 2 - 10, f"FAÇADE : {w} mm", fontsize=9, weight="bold")
    txt(ax, -w / 2 - 10, 0, f"{d} mm", rotation=90, fontsize=9)


def operateur(ax, x0, x1, y0, y1, nom, prise_x=None, prise_dir=1):
    rect(ax, x0, x1, y0, y1, fc=JAUNE, ec=NOIR, alpha=0.75, lw=1.5)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    lf = (140, 24) if nom.startswith("SN") else (60, 11)
    if (x1 - x0) >= (y1 - y0):
        rect(ax, cx - lf[0] / 2, cx + lf[0] / 2, cy - lf[1] / 2, cy + lf[1] / 2, fc=NOIR, ec="none")
    else:
        rect(ax, cx - lf[1] / 2, cx + lf[1] / 2, cy - lf[0] / 2, cy + lf[0] / 2, fc=NOIR, ec="none")
    txt(ax, cx, cy, nom, color="w", fontsize=7)
    if prise_x is not None:
        ya = y1 if prise_dir > 0 else y0
        rect(ax, prise_x - 6, prise_x + 6, ya, ya + prise_dir * 30, fc="#c33", ec="none", alpha=0.6)
        txt(ax, prise_x, ya + prise_dir * 15, "USB-C", fontsize=5, rotation=90, color="w")


def coupe(ax, d, h, blocs, titre):
    """Coupe de côté : y = profondeur (façade à gauche), z = hauteur."""
    rect(ax, -d / 2, d / 2, 6, 52, fc="none", ec=NOIR, lw=3)
    rect(ax, -d / 2, d / 2, 52, h, fc="none", ec=JAUNE, lw=3)
    for (y0, y1, z0, z1, nom, coul) in blocs:
        rect(ax, y0, y1, z0, z1, fc=coul, ec="#333", alpha=0.85)
        txt(ax, (y0 + y1) / 2, (z0 + z1) / 2, nom, fontsize=6.5)
    ax.plot([-d / 2 - 12, d / 2 + 12], [52, 52], ls="--", c="#888", lw=0.8)
    txt(ax, d / 2 + 14, 52, "coupe\n52", fontsize=7)
    txt(ax, -d / 2 - 14, h / 2, f"{h} mm", rotation=90, fontsize=9)
    txt(ax, -d / 2 + 4, h + 6, "façade", fontsize=7, ha="left"); txt(ax, d / 2 - 4, h + 6, "arrière", fontsize=7, ha="right")
    ax.set_xlim(-d / 2 - 24, d / 2 + 24); ax.set_ylim(-4, h + 14)
    ax.set_aspect("equal"); ax.axis("off"); ax.set_title(titre, fontsize=10)


def figure(nom, titre, w, d, h, uv, ops, blocs, notes, eclair_x):
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 6.2), gridspec_kw={"width_ratios": [1.25, 1]})
    boite(a1, w, d, "Vue de dessus (dessus transparent)")
    carte_dessus(a1, uv)
    for o in ops:
        operateur(a1, *o)
    if eclair_x is not None:
        pts = [(0, 14), (7, 14), (3, 4), (9, 4), (-3, -14), (1, -1), (-5, -1)]
        a1.fill([eclair_x + x * 3.4 for x, _ in pts], [y * (d - 20) / 28 for _, y in pts], fc=NOIR, alpha=0.55)
    coupe(a2, d, h, blocs, "Coupe de côté")
    fig.suptitle(titre, fontsize=13, weight="bold")
    fig.text(0.02, 0.02, notes, fontsize=8.5, va="bottom", family="DejaVu Sans")
    fig.subplots_adjust(left=0.02, right=0.98, top=0.9, bottom=0.2, wspace=0.05)
    fig.savefig(SORTIE / f"disposition_{nom}.png", dpi=110)
    plt.close(fig)


# ---------------------------------------------------------------- A : en file, SN devant
W, D, H = 252, 189, 116
yb = D / 2 - 2.5                                   # paroi arrière intérieure = bord des ports
uvA = lambda u, v: (v - 115, yb - u)
figure("A", "A : Operators en file, SN devant et GB derrière  ·  252 × 189 × 116 mm", W, D, H, uvA,
       [(-117.5, 67.5, -86.5, -16.5, "SN Operator", 28.5, 1), (-107, -17, 21.5, 56.5, "GB Operator", -39, 1)],
       [(-83, 92, 13.5, 15.1, "", "#27402f"), (-39.5, 55.5, 21, 57.1, "ventirad", "#b9c4cc"),
        (-76, -70, 29, 69.1, "Pico", "#d8c98a"), (-86.5, -16.5, 74.5, 111.5, "SN", JAUNE),
        (21.5, 56.5, 79.5, 111.5, "GB", JAUNE), (-86.5, -16.5, 64, 71.5, "SSD", "#99c"), (21.5, 56.5, 64.5, 76.5, "hub", "#99c")],
       "+ Chaque moitié tient à plat sur le plateau (252 × 189 dans la zone 256 × 228), sans tour de purge.\n"
       "+ Ports à l'arrière, comme la v1. 8,5 mm libres de chaque côté de la carte : colonnes de vissage, comme la v1.\n"
       "+ Le ventirad n'est couvert qu'à 25 % (coin du SN) : il respire mieux que dans la v1.\n"
       "+ La façade garde le panneau de 198 × 58 et le bouton Power à droite.\n"
       "- Le GB est derrière le SN : la cartouche SNES le cache un peu vu de face. L'éclair du dessus passe à droite des fentes.",
       82)

# ---------------------------------------------------------------- B : carte tournée de 90°
W, D, H = 200, 252, 116
uvB = lambda u, v: (W / 2 - 2.5 - u, v - 115)       # ports sur le côté droit
figure("B", "B : carte tournée de 90°, ports sur le côté droit  ·  200 × 252 × 116 mm", W, D, H, uvB,
       [(-96, 89, -112, -42, "SN Operator", 50, 1), (-90, 0, 40, 75, "GB Operator", -68, 1)],
       [(-115, 115, 13.5, 15.1, "", "#27402f"), (-8, 84, 21, 57.1, "ventirad", "#b9c4cc"),
        (24, 76, 29, 69.1, "Pico", "#d8c98a"), (-112, -42, 74.5, 111.5, "SN", JAUNE),
        (40, 75, 79.5, 111.5, "GB", JAUNE), (-112, -42, 64, 71.5, "SSD", "#99c"), (40, 75, 64.5, 76.5, "hub", "#99c")],
       "+ Console étroite (200 mm de façade). Tient aussi sur le plateau (200 × 252 dans la zone 238 × 256).\n"
       "- Les câbles HDMI, réseau et USB sortent sur le côté droit : moins propre sur un meuble. Le jack 12 V aussi, ou à l'arrière avec un câble plus long.\n"
       "- Façade trop étroite pour le panneau de 198 mm avec le bouton : panneau réduit à environ 150 × 44.\n"
       "- Console profonde de 252 mm, sans aucune marge sur le plateau dans ce sens (2 mm).\n"
       "- Le SN couvre davantage le ventirad.",
       None)

# ---------------------------------------------------------------- C : en file, GB devant
W, D, H = 252, 189, 124
yb = D / 2 - 2.5
uvC = lambda u, v: (v - 115, yb - u)
figure("C", "C : Operators en file, GB devant et SN derrière  ·  252 × 189 × 124 mm", W, D, H, uvC,
       [(-107, -17, -86.5, -51.5, "GB Operator", -39, 1), (-117.5, 67.5, -12, 58, "SN Operator", 28.5, 1)],
       [(-83, 92, 13.5, 15.1, "", "#27402f"), (-39.5, 55.5, 21, 57.1, "ventirad", "#b9c4cc"),
        (-76, -70, 29, 69.1, "Pico", "#d8c98a"), (-12, 58, 82.5, 119.5, "SN", JAUNE),
        (-86.5, -51.5, 87.5, 119.5, "GB", JAUNE), (-12, 58, 72, 79.5, "SSD", "#99c"), (-86.5, -51.5, 72.5, 84.5, "hub", "#99c")],
       "+ La petite cartouche est devant, la grande derrière : les deux fentes sont bien visibles et accessibles.\n"
       "+ Même boîte que A en largeur et en profondeur, mêmes avantages d'impression.\n"
       "- Le SN doit garder 30 mm derrière lui pour sa fiche USB-C : il se retrouve au-dessus de 70 % du ventirad.\n"
       "- Pour que le ventirad respire, il faut monter les Operators de 8 mm : console de 124 mm de haut au lieu de 116.\n"
       "- Le SSD ne peut plus être sous le SN sans gêner le ventirad : à déplacer sous le GB, avec le hub à côté.",
       92)
print("OK :", [p.name for p in SORTIE.glob("*.png")])

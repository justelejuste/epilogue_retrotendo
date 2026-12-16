"""Schéma de la plaque fusionnée : coupe du toit avant / après, et première couche du plateau 2 lue dans le G-code.

Lancer :  python schema_fusion.py     (après python export_3mf.py --tranche)  -> plan_images/fusion_dessus.png
"""
import math
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import parametres as p

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.patches import Patch, Polygon, Rectangle

JAUNE, NOIR, ROUGE, VERT, BLEU = "#f5b800", "#1a1a1a", "#d32f2f", "#2e7d32", "#1565c0"
GCODE = ICI / "Export" / "tranche" / "plate_2.gcode"
DECAL_Y = 2.0                      # décalage de la buse de la P1S : y du plateau = y du G-code + 2


def arc(x, y, nx, ny, i, j, horaire):
    """Points intermédiaires d'un arc G2 (horaire) ou G3 de centre (x + i, y + j)."""
    cx, cy, ray = x + i, y + j, math.hypot(i, j)
    a0, a1 = math.atan2(y - cy, x - cx), math.atan2(ny - cy, nx - cx)
    if horaire and a1 >= a0:
        a1 -= 2 * math.pi
    if not horaire and a1 <= a0:
        a1 += 2 * math.pi
    n = max(2, int(abs(a1 - a0) / math.radians(6)))
    return [(cx + ray * math.cos(a0 + (a1 - a0) * k / n), cy + ray * math.sin(a0 + (a1 - a0) * k / n)) for k in range(1, n)]


def premiere_couche():
    """Segments déposés jusqu'à la fin de la couche 1 : {"depart" | "tour" | 0 (jaune) | 1 (noir): [((x0, y0), (x1, y1)), ...]}."""
    seg, x, y, feat, outil, couche = {}, 0.0, 0.0, "Custom", 0, 0
    with open(GCODE, encoding="utf-8", errors="ignore") as f:
        for l in f:
            if l.startswith("; FEATURE:"):
                feat = l.split(":", 1)[1].strip()
            elif l.startswith("; layer num/total_layer_count"):
                couche = int(re.search(r": (\d+)/", l).group(1))
                if couche > 1:
                    break
            elif re.match(r"^T\d+\s*(;|$)", l):
                t = int(re.match(r"^T(\d+)", l).group(1))
                outil = t if t < 16 else outil
            elif l.startswith(("G0 ", "G1 ", "G2 ", "G3 ")):
                v = {k: float(n) for k, n in re.findall(r"([XYEIJ])(-?\d*\.?\d+)", l.split(";")[0])}
                nx, ny = v.get("X", x), v.get("Y", y)
                if v.get("E", 0) > 0 and ("X" in v or "Y" in v):
                    cle = "depart" if feat == "Custom" else "tour" if feat == "Prime tower" else outil
                    pts = [(x, y)]
                    if l[1] in "23" and ("I" in v or "J" in v):
                        pts += arc(x, y, nx, ny, v.get("I", 0.0), v.get("J", 0.0), l[1] == "2")
                    pts.append((nx, ny))
                    seg.setdefault(cle, []).append([(px, py + DECAL_Y) for px, py in pts])
                x, y = nx, ny
    return seg


fig, (a1, a2) = plt.subplots(1, 2, figsize=(18, 9.4), gridspec_kw={"width_ratios": [1, 1.2]})

# ------------------------------------------------------------------ 1. coupe du toit (épaisseurs à l'échelle entre elles, largeur réduite)
T, E, N = p.TOIT, p.PLAQUE_EP, p.NOIR_PROF


def note(ax, texte, xy, xyt, coul="black", ha="left"):
    ax.annotate(texte, xy, xyt, fontsize=13, color=coul, ha=ha, va="center", weight="bold",
                arrowprops=dict(arrowstyle="->", color=coul, lw=1.8))


def toit(y0, z0, z1, **k):
    """Deux morceaux de toit, de chaque côté de la fente (y0 = bas du dessin)."""
    for x0, x1 in ((0, 9), (13, 17)):
        a1.add_patch(Rectangle((x0, y0 + z0), x1 - x0, z1 - z0, lw=1.6, **k))


# avant : toit et plaque séparés, dessinés avec un petit écart
Y0, ECART = 9.0, 0.9
toit(Y0, 0, T, fc=JAUNE, ec="#8a6d00")
toit(Y0 + ECART, T, T + E, fc=JAUNE, ec="#8a6d00")
for x0, x1 in ((6.2, 9), (13, 15.8)):
    a1.add_patch(Rectangle((x0, Y0 + ECART + T + E - N), x1 - x0, N, fc=NOIR, ec=NOIR))
for x0, x1 in ((0, 9), (13, 17)):
    a1.plot([x0, x1], [Y0 + T + ECART / 2] * 2, color=ROUGE, lw=4, ls=(0, (2, 1)))
a1.add_patch(Rectangle((2.6, Y0 + 0.5), 1.1, T + ECART + 0.5, fc="white", ec=ROUGE, lw=2, zorder=5))
a1.text(8.5, Y0 + T + E + ECART + 1.5, "AVANT : 2 pièces à coller", ha="center", fontsize=16, weight="bold")
note(a1, "plaque (plateau 3)", (16.6, Y0 + T + ECART + 0.5), (18.2, Y0 + T + ECART + 1.2), "#8a6d00")
note(a1, "colle", (16.9, Y0 + T + ECART / 2), (18.2, Y0 + T - 0.5), ROUGE)
note(a1, "toit du dessus\n(plateau 2)", (16.6, Y0 + 0.7), (18.2, Y0 + 0.1), "#8a6d00")
note(a1, "pion de centrage (4)", (3.15, Y0 + 0.5), (3.15, Y0 - 1.3), ROUGE, ha="center")

# maintenant : une seule pièce
Y1 = 0.6
toit(Y1, 0, T + E, fc=JAUNE, ec="#8a6d00")
for x0, x1 in ((6.2, 9), (13, 15.8)):
    a1.add_patch(Rectangle((x0, Y1 + T + E - N), x1 - x0, N, fc=NOIR, ec=NOIR))
a1.text(8.5, Y1 + T + E + 0.75, "MAINTENANT : 1 seule pièce", ha="center", fontsize=16, weight="bold", color=VERT)
a1.annotate("", (-0.7, Y1), (-0.7, Y1 + T + E), arrowprops=dict(arrowstyle="<->", lw=1.8))
a1.text(-1.0, Y1 + (T + E) / 2, f"{T + E:.1f} mm".replace(".", ","), rotation=90, ha="right", va="center", fontsize=13, weight="bold")
note(a1, f"motifs noirs\n({N:.1f} mm)".replace(".", ","), (15.3, Y1 + T + E - N / 2), (18.2, Y1 + T + E - 0.5), "black")
note(a1, "jaune d'un seul tenant,\nni colle ni pion", (16.6, Y1 + 1.0), (18.2, Y1 + 0.8), VERT)
a1.text(11, Y1 + (T + E) / 2, "fente", ha="center", va="center", fontsize=12, rotation=90)
a1.set_xlim(-2.2, 27.5); a1.set_ylim(-0.6, 16.0)
a1.axis("off")
a1.set_title("1. Le toit vu en coupe", fontsize=17, weight="bold", pad=14)

# ------------------------------------------------------------------ 2. première couche du plateau 2
seg = premiere_couche()
a2.add_patch(Rectangle((0, 0), 256, 256, fc="#e9ecef", ec="black", lw=1.5))
a2.add_patch(Rectangle((0, 0), 18, 28, fc="#ffcdd2", ec=ROUGE, lw=1.2, hatch="//"))
for cle, coul, larg in ((0, JAUNE, 2.1), (1, NOIR, 2.1), ("tour", BLEU, 1.2), ("depart", ROUGE, 2.5)):
    a2.add_collection(LineCollection(seg.get(cle, []), colors=coul, linewidths=larg, capstyle="round"))
note(a2, "ligne de purge\nde départ", (216, 3.5), (214, 20.5), ROUGE, ha="center")
note(a2, "tour de purge", (129, 16.5), (129, 26.8), BLEU, ha="center")
a2.text(128, -9, "AVANT de l'imprimante", ha="center", va="center", fontsize=14, weight="bold")
a2.text(98, 144, "La face visible est contre le plateau :\nvu de dessus, l'éclair est donc inversé.\nC'est normal.", ha="center", va="center", fontsize=13,
        bbox=dict(fc="white", ec="black", boxstyle="round,pad=0.4"))
a2.text(106, 196, "fente SNES", ha="center", va="center", fontsize=13)
a2.text(66, 97.5, "fente GB", ha="center", va="center", fontsize=12)
a2.legend(handles=[Patch(fc=JAUNE, ec="black", label="jaune (AMS 1)"), Patch(fc=NOIR, ec="black", label="noir (AMS 2)"),
                   Patch(fc="#ffcdd2", ec=ROUGE, hatch="//", label="coin interdit")],
          loc="upper center", bbox_to_anchor=(0.5, -0.03), ncol=3, fontsize=13, frameon=False)
a2.set_xlim(-3, 259); a2.set_ylim(-14, 259)
a2.set_aspect("equal"); a2.axis("off")
a2.set_title("2. Plateau 2 : la 1re couche, lue dans le G-code", fontsize=17, weight="bold")
fig.tight_layout()
sortie = ICI / "plan_images" / "fusion_dessus.png"
fig.savefig(sortie, dpi=80)
print(sortie, {k: len(v) for k, v in seg.items()})

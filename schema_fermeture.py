"""Coupe d'une colonne de fermeture (côté droit) : comment le dessus se fixe sur le dessous.
Lancer : python schema_fermeture.py -> plan_images/fermeture_coupe.png
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle

from parametres import *

NOIR, JAUNE, LAITON, ACIER = "#3a3a3e", "#F5B800", "#c9a227", "#9aa0a6"
xc = X_COL
fig, ax = plt.subplots(figsize=(9, 9.5))


def r(x0, x1, z0, z1, c, **k):
    ax.add_patch(Rectangle((x0, z0), x1 - x0, z1 - z0, fc=c, ec="#111", lw=0.8, **k))


# --- dessous (noir) : fond, paroi, lèvre, colonne percée
r(100, X_EXT, Z_BAS, Z_SOL, NOIR)
r(X_INT, X_EXT, Z_SOL, Z_COUPE, NOIR)
r(X_INT, X_INT + LEVRE_EP, Z_COUPE, Z_COUPE + LEVRE_H, NOIR)
r(COL_X_INT, X_INT, Z_SOL, Z_COUPE + LEVRE_H, NOIR)
r(xc - TETE_D / 2, xc + TETE_D / 2, Z_BAS - 0.2, Z_TETE_VIS, "white", zorder=3)          # puits de la tête
r(xc - VIS_D / 2, xc + VIS_D / 2, Z_TETE_VIS, Z_COUPE + LEVRE_H, "white", zorder=3)
# --- dessus (jaune) : paroi avec la feuillure, bossage en biais, insert
g = LEVRE_EP + JEU_LEVRE
r(X_INT + g, X_EXT, Z_COUPE, Z_BOSSAGE, JAUNE)
r(X_INT, X_EXT, Z_BOSSAGE, 84, JAUNE)
zb, zh = Z_BOSSAGE, Z_BOSSAGE + BOSSAGE_H
ax.add_patch(Polygon([(X_INT, zb), (COL_X_INT, zb), (COL_X_INT, zh), (X_INT, zh + X_INT - COL_X_INT)], fc=JAUNE, ec="#111", lw=0.8))
r(xc - 2.25, xc + 2.25, zb, zb + 6, LAITON, zorder=4)                                    # insert
# --- vis M3 x 16
r(xc - 2.75, xc + 2.75, Z_TETE_VIS - 3, Z_TETE_VIS, ACIER, zorder=5)
r(xc - 1.5, xc + 1.5, Z_TETE_VIS, Z_TETE_VIS + 16, ACIER, zorder=5)
# --- carte
r(100, CARTE_L / 2, Z_PCB, Z_PCB_HAUT, "#26603e")
ax.plot([96, 132], [0, 0], c="#777", lw=2)


def note(txt, xy, xt):
    ax.annotate(txt, xy=xy, xytext=xt, fontsize=10.5, va="center", arrowprops=dict(arrowstyle="-", color="#444", lw=0.9))


note("DESSUS (jaune)", (125.5, 76), (131, 76))
note("bossage du dessus,\nsur la paroi de côté", (118.5, 67), (131, 68))
note("insert M3 en laiton,\nposé au fer par-dessous", (xc + 2, 58.5), (131, 60))
note("ligne jaune / noir (52 mm)\nla lèvre du dessous entre\ndans le dessus : feuillure", (124.2, 53.5), (131, 51))
note("vis M3 × 16, vissée\npar le dessous de la console", (xc + 1.5, 49), (131, 42))
note("puits Ø 6,2 dans la colonne :\nle tournevis passe par le fond", (xc + 3, 25), (131, 28))
note("DESSOUS (noir)", (125.5, 16), (131, 17))
note("carte mère", (106, 14.3), (97, 24))
note("sol", (100, 0), (97, 4))
ax.annotate("", xy=(xc, 6.5), xytext=(xc, -7), arrowprops=dict(arrowstyle="->", color="#d9480f", lw=2.5))
ax.text(xc, -9.5, "tournevis", ha="center", color="#d9480f", fontsize=11, weight="bold")
ax.set_xlim(88, 168); ax.set_ylim(-13, 87); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("Coupe d'une des 4 colonnes de fermeture (côté droit, vue de face)", fontsize=12, weight="bold")
sortie = Path(__file__).parent / "plan_images" / "fermeture_coupe.png"
fig.savefig(sortie, dpi=120, bbox_inches="tight", facecolor="white")
print(sortie)

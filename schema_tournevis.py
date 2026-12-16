"""Schéma : visser la fermeture avec un tournevis fin, avec ou sans entretoise (console retournée, coupe d'un puits).

Lancer :  python schema_tournevis.py   -> plan_images/vis_tournevis.png
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import parametres as p

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle

JAUNE, NOIR, LAITON, ACIER, OUTIL = "#f5b800", "#4a4a4a", "#c9973a", "#b0bec5", "#78909c"
ROUGE, VERT, BLEU = "#d32f2f", "#2e7d32", "#1565c0"
BAS, APPUI = p.Z_BAS, p.Z_TETE_VIS
HAUT_COL = p.Z_COUPE + p.LEVRE_H
FOND = p.Z_BOSSAGE - 1 + 14
INSERT = 5.7
R_TETE, R_VIS, R_TROU = 2.75, 1.5, p.VIS_D / 2
CONE = R_TETE - R_TROU                         # la tête fraisée (90°) dépasse de son appui de cette hauteur
LAME = 2.5                                     # rayon de la lame du tournevis (5 mm)
K = 1.75                                       # largeur agrandie

fig, axes = plt.subplots(1, 3, figsize=(17, 13.4))


def panneau(ax, L, ent, titre, coul, bilan, outil=True):
    r = lambda x0, x1, z0, z1, **k: ax.add_patch(Rectangle((x0 * K, -z1), (x1 - x0) * K, z1 - z0, **k))
    for s in (-1, 1):
        r(*sorted((s * p.TETE_D / 2, s * 5)), BAS, APPUI, fc=NOIR, ec="black")
        r(*sorted((s * R_TROU, s * 5)), APPUI, HAUT_COL, fc=NOIR, ec="black")
        r(*sorted((s * 2.25, s * 5)), p.Z_BOSSAGE, p.Z_BOSSAGE + INSERT, fc=JAUNE, ec="#8a6d00")
        r(*sorted((s * R_VIS, s * 2.25)), p.Z_BOSSAGE, p.Z_BOSSAGE + INSERT, fc=LAITON, ec="#6d4c1d", hatch="///")
        r(*sorted((s * R_TROU, s * 5)), p.Z_BOSSAGE + INSERT, FOND, fc=JAUNE, ec="#8a6d00")
        if ent:
            r(*sorted((s * 1.8, s * 2.85)), APPUI - ent, APPUI, fc=BLEU, ec="black", zorder=4)
    r(-5, 5, FOND, 74, fc=JAUNE, ec="#8a6d00")
    haut = min(APPUI - ent - CONE, FOND - L)                       # dessus de la tête (z) ; trop longue : elle bute au fond
    h = R_TETE - R_VIS
    r(-R_VIS, R_VIS, haut + h, haut + L, fc=ACIER, ec="black", lw=1.3, zorder=6)
    for i in range(int((L - h) / 1.3)):
        z = haut + h + 0.9 + 1.3 * i
        if z + 0.5 < haut + L:
            ax.plot([-R_VIS * K, R_VIS * K], [-z, -z - 0.5], color="#607d8b", lw=0.8, zorder=7)
    ax.add_patch(Polygon([(-R_TETE * K, -haut), (R_TETE * K, -haut), (R_VIS * K, -haut - h), (-R_VIS * K, -haut - h)],
                         fc=ACIER, ec="black", lw=1.3, zorder=6))
    if outil:
        ax.add_patch(Polygon([(-LAME * K, 14), (LAME * K, 14), (LAME * K, -haut + 4.5), (0.9 * K, -haut + 0.2), (-0.9 * K, -haut + 0.2),
                              (-LAME * K, -haut + 4.5)], fc=OUTIL, ec="black", lw=1.3, zorder=5))
        ax.add_patch(Rectangle((-4.6 * K, 14), 9.2 * K, 12, fc="#263238", ec="black", zorder=5))
        ax.text(0, 20, "TOURNEVIS", color="white", fontsize=13, weight="bold", ha="center", va="center", zorder=6)
        ax.annotate("", (6.2 * K, -BAS), (6.2 * K, -haut), arrowprops=dict(arrowstyle="<->", color=coul, lw=2.6))
        ax.plot([LAME * K, 6.5 * K], [-haut, -haut], color=coul, lw=1.4, ls="--", zorder=8)
        ax.text(6.8 * K, -(BAS + haut) / 2, f"{haut - BAS:.0f} mm", fontsize=18, weight="bold", color=coul, ha="left", va="center")
    else:
        ecart = APPUI - (haut + CONE)
        ax.annotate("", (3.55 * K, -(haut + CONE)), (3.55 * K, -APPUI), arrowprops=dict(arrowstyle="<->", color=ROUGE, lw=2.4), zorder=9)
        ax.plot([R_TROU * K, 3.9 * K], [-(haut + CONE)] * 2, color=ROUGE, lw=1.4, ls="--", zorder=9)
        ax.text(5.4 * K, -(haut + CONE + APPUI) / 2, f"vide de\n{ecart:.0f} mm", fontsize=15, weight="bold", color=ROUGE, ha="left", va="center")
        ax.annotate("elle bute ici", (0.3 * K, -FOND), (8.1 * K, -65.5), fontsize=14, weight="bold", color=ROUGE, ha="center", va="center",
                    arrowprops=dict(arrowstyle="-|>", color=ROUGE, lw=2.2), zorder=9)
    if ent:
        ax.annotate(f"entretoise\nde {ent:.0f} mm", (-2.5 * K, -(APPUI - ent / 2)), (-8.1 * K, -(APPUI - ent / 2)), fontsize=14.5, weight="bold",
                    color=BLEU, ha="center", va="center", arrowprops=dict(arrowstyle="-|>", color=BLEU, lw=2.2), zorder=9)
    ax.text(-4.05 * K, -25, "DESSOUS", rotation=90, color="white", fontsize=12, weight="bold", ha="center", va="center", zorder=9)
    ax.text(-3.35 * K, -71.2, "DESSUS", fontsize=12.5, weight="bold", ha="center", va="center", zorder=9)
    ax.set_title(titre, fontsize=19, weight="bold", color=coul, pad=10)
    ax.text(0, -77, bilan, fontsize=15.5, weight="bold", color=coul, ha="center", va="top", linespacing=1.35)
    ax.set_xlim(-19, 19); ax.set_ylim(-87, 27)
    ax.axis("off")


panneau(axes[0], 20, 0, "1. M3 × 20\nLE PLUS SIMPLE", VERT, "Rien à imprimer.\nIl faut un tournevis fin.")
panneau(axes[1], 30, 12, "2. M3 × 30\n+ entretoise imprimée", BLEU, "La tête est 12 mm plus près.\nIl faut aussi un tournevis fin.")
panneau(axes[2], 30, 0, "3. M3 × 30\nSANS entretoise", ROUGE, "NON : la vis bute au fond,\nrien n'est serré.", outil=False)
fig.suptitle("Console retournée : la tige du tournevis doit faire 6 mm de diamètre au maximum", fontsize=22, weight="bold", y=0.985)
fig.text(0.5, 0.945, "Le Dexter PH1 de 80 mm a une lame de 5 mm : il passe dans le puits de 6,2 mm et il est bien assez long.",
         fontsize=16, ha="center", va="center", color="#333333")
fig.tight_layout(rect=(0, 0, 1, 0.93))
sortie = ICI / "plan_images" / "vis_tournevis.png"
fig.savefig(sortie, dpi=80)
print(sortie)

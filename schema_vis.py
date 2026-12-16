"""Schéma : longueur des vis de fermeture, trous à vérifier sur un dessous imprimé avant le 30/11/2026 au soir, guides de perçage.

Lancer :  python schema_vis.py   -> plan_images/vis_fermeture.png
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
from matplotlib.patches import Circle, FancyBboxPatch, Patch, Polygon, Rectangle

JAUNE, NOIR, LAITON, ACIER = "#f5b800", "#4a4a4a", "#c9973a", "#b0bec5"
ROUGE, VERT, BLEU = "#d32f2f", "#2e7d32", "#1565c0"
HAUT_COL = p.Z_COUPE + p.LEVRE_H                   # sommet de la colonne du dessous
FOND = p.Z_BOSSAGE - 1 + 14                        # fond du trou dans le bossage du dessus
INSERT = 5.7
BOUCHES_COL = {0, 2}                               # colonnes 1 et 3 (numéros de parametres.py, à partir de 0)
BOUCHES_ENT = {1, 2, 3, 4}

fig = plt.figure(figsize=(18, 15.5))
gs = fig.add_gridspec(2, 8, height_ratios=[1.15, 1], hspace=0.16, wspace=0.25)


# ------------------------------------------------------------------ 1. longueurs (coupe d'une colonne, largeur agrandie)
def coupe(ax, L, titre, coul, texte):
    e = 1.9                                                          # agrandissement horizontal
    r = lambda x0, x1, z0, z1, **k: ax.add_patch(Rectangle((x0 * e, z0), (x1 - x0) * e, z1 - z0, **k))
    for s in (-1, 1):
        r(*sorted((s * 3.1, s * 5)), 30, p.Z_TETE_VIS, fc=NOIR, ec="black", lw=1)
        r(*sorted((s * 1.7, s * 5)), p.Z_TETE_VIS, HAUT_COL, fc=NOIR, ec="black", lw=1)
        r(*sorted((s * 1.7, s * 5)), p.Z_BOSSAGE + INSERT, FOND, fc=JAUNE, ec="#8a6d00", lw=1)
        r(*sorted((s * 2.25, s * 5)), p.Z_BOSSAGE, p.Z_BOSSAGE + INSERT, fc=JAUNE, ec="#8a6d00", lw=1)
        r(*sorted((s * 1.5, s * 2.25)), p.Z_BOSSAGE, p.Z_BOSSAGE + INSERT, fc=LAITON, ec="#6d4c1d", lw=1, hatch="///")
    r(-5, 5, FOND, 73, fc=JAUNE, ec="#8a6d00", lw=1)
    bout = min(p.Z_TETE_VIS + L, FOND)
    dz = p.Z_TETE_VIS + L - bout                                     # trop longue : la tête reste en dessous de son appui
    r(-2.75, 2.75, p.Z_TETE_VIS - 3 - dz, p.Z_TETE_VIS - dz, fc=ACIER, ec="black", lw=1.4, zorder=6)
    r(-1.5, 1.5, p.Z_TETE_VIS - dz, bout, fc=ACIER, ec="black", lw=1.4, zorder=6)
    for k in range(int(L / 1.2)):
        z = p.Z_TETE_VIS - dz + 0.8 + k * 1.2
        if z < bout - 0.2:
            ax.plot([-1.5 * e, 1.5 * e], [z, z + 0.5], color="#607d8b", lw=0.8, zorder=7)
    ax.set_title(titre, fontsize=19, weight="bold", color=coul, pad=8)
    ax.text(0, 27.6, texte, ha="center", va="top", fontsize=13.5, weight="bold", color=coul)
    ax.set_xlim(-11, 11); ax.set_ylim(21.5, 73.5)
    ax.axis("off")


for i, (L, coul, texte) in enumerate(((12, ROUGE, "TROP COURTE\n1,8 mm dans l'insert"), (16, VERT, "BIEN\ninsert traversé"),
                                      (20, VERT, "BIEN\ninsert traversé"), (25, ROUGE, "TROP LONGUE\nelle bute au fond"))):
    ax = fig.add_subplot(gs[0, 2 * i:2 * i + 2])
    coupe(ax, L, f"M3 × {L}", coul, texte)
    if i == 0:
        ax.text(0, 70.6, "DESSUS", fontsize=12.5, weight="bold", ha="center", va="center", zorder=9)
        ax.annotate("insert", (-3.7, 58), (-6.4, 65.2), fontsize=12.5, weight="bold", ha="center", va="center", zorder=9,
                    arrowprops=dict(arrowstyle="->", lw=1.6))
        ax.text(6.4, 50, "DESSOUS", fontsize=10, weight="bold", ha="center", va="center", color="white", zorder=9)
        ax.text(0, 34.5, "puits", fontsize=12.5, weight="bold", ha="center", va="center")

# ------------------------------------------------------------------ 2. trous à vérifier (dessous vu de dessus)
ax = fig.add_subplot(gs[1, 0:4])
ax.add_patch(FancyBboxPatch((-p.X_EXT + 4, p.Y_AVANT + 4), p.LARGEUR - 8, p.PROFONDEUR - 8, boxstyle="round,pad=4,rounding_size=4",
                            fc=NOIR, ec="black"))
ax.add_patch(Rectangle((-p.X_INT, p.Y_INT_AV), 2 * p.X_INT, p.Y_INT_AR - p.Y_INT_AV, fc="#eceff1", ec="black"))
for i, (x, y) in enumerate(p.COLONNES):
    s = 1 if x > 0 else -1
    ax.add_patch(Rectangle((min(s * p.COL_X_INT, s * p.X_INT), y - p.COL_LARG / 2), p.X_INT - p.COL_X_INT, p.COL_LARG, fc=NOIR, ec="black"))
    c = ROUGE if i in BOUCHES_COL else VERT
    ax.add_patch(Circle((x, y), 4.4, fc=c, ec="white", lw=1.5, zorder=5))
    ax.add_patch(Circle((x, y), 10, fc="none", ec=c, lw=3.5, zorder=5))
    ax.text(x - s * 14, y, "vis" + (" : BOUCHÉ ?" if i in BOUCHES_COL else " : ouvert"), ha="right" if s > 0 else "left", va="center",
            fontsize=13.5, weight="bold", color=c)
for i, (uu, vv) in enumerate(p.TROUS_CARTE):
    x, y = p.carte(uu, vv)
    c = ROUGE if i in BOUCHES_ENT else VERT
    ax.add_patch(Circle((x, y), 5, fc="white", ec=c, lw=3.2, zorder=4))
    ax.add_patch(Circle((x, y), 2, fc=c, ec="none", zorder=5))
ax.text(0, 8, "Petits ronds = trous d'inserts\nde la carte mère", ha="center", va="center", fontsize=13.5)
ax.legend(handles=[Patch(fc=ROUGE, label="à vérifier : sans doute bouché"), Patch(fc=VERT, label="ouvert")],
          loc="center", bbox_to_anchor=(0.5, 0.34), fontsize=13, framealpha=1)
ax.text(0, p.Y_ARRIERE + 8, "ARRIÈRE (prises HDMI, réseau...)", ha="center", va="center", fontsize=13.5, weight="bold")
ax.text(0, p.Y_AVANT - 9, "FAÇADE", ha="center", va="center", fontsize=13.5, weight="bold")
ax.set_xlim(-131, 131); ax.set_ylim(-118, 118)
ax.set_aspect("equal"); ax.axis("off")
ax.set_title("Les trous à vérifier sur le dessous", fontsize=18, weight="bold", pad=8)

# ------------------------------------------------------------------ 3. guides de perçage (coupes)
ax = fig.add_subplot(gs[1, 4:6])
e = 1.5
r = lambda x0, x1, z0, z1, **k: ax.add_patch(Rectangle((x0 * e, z0), (x1 - x0) * e, z1 - z0, **k))
H, PLAST = p.Z_TETE_VIS - p.Z_BAS, HAUT_COL - p.Z_TETE_VIS            # dessin retourné : le dessous de la console est en haut
for s in (-1, 1):
    r(*sorted((s * 3.1, s * 6)), PLAST, PLAST + H, fc=NOIR, ec="black")
r(-6, 6, 0, PLAST, fc=NOIR, ec="black")
r(-1.7, 1.7, 0, PLAST, fc="#ef9a9a", ec=ROUGE, hatch="xx", lw=1)
for s in (-1, 1):
    r(*sorted((s * 1.9, s * 2.85)), PLAST + 5, PLAST + H, fc=BLEU, ec="black")
    r(*sorted((s * 1.9, s * 7.5)), PLAST + H, PLAST + H + 3, fc=BLEU, ec="black")
r(-1.75, 1.75, PLAST + 2.2, PLAST + H + 17, fc="#cfd8dc", ec="black", lw=1.2)
ax.add_patch(Polygon([(-1.75 * e, PLAST + 2.2), (1.75 * e, PLAST + 2.2), (0, PLAST + 0.4)], fc="#cfd8dc", ec="black", lw=1.2))
ax.annotate("foret\n3,5 mm", (1.6 * e, PLAST + H + 11), (7.4 * e, PLAST + H + 13), fontsize=13, weight="bold", ha="center", va="center",
            arrowprops=dict(arrowstyle="->", lw=1.6))
ax.annotate("guide", (-5 * e, PLAST + H + 1.6), (-6.2 * e, PLAST + H + 10), fontsize=13, weight="bold", color=BLEU, ha="center", va="center",
            arrowprops=dict(arrowstyle="->", color=BLEU, lw=1.8))
ax.annotate("bouchon\n(10 mm)", (1.2 * e, 5), (9.2 * e, 5), fontsize=13, weight="bold", color=ROUGE, ha="center", va="center",
            arrowprops=dict(arrowstyle="->", color=ROUGE, lw=1.8))
ax.set_xlim(-14, 19); ax.set_ylim(-5, 71)
ax.axis("off")
ax.set_title("Trou de vis\n(dessous retourné)", fontsize=16, weight="bold", pad=8)

ax = fig.add_subplot(gs[1, 6:8])
e = 1.0
G, CREUX, EH, TROU = 8.0, p.ENTRETOISE_H - 0.6, p.ENTRETOISE_H, 6.2
r = lambda x0, x1, z0, z1, **k: ax.add_patch(Rectangle((x0, z0), x1 - x0, z1 - z0, **k))
r(-12, 12, -p.SOL, 0, fc=NOIR, ec="black")
r(-4, 4, 0, EH, fc=NOIR, ec="black")
r(-2, 2, EH - TROU, EH, fc="#ef9a9a", ec=ROUGE, hatch="xx", lw=1)
for s in (-1, 1):
    r(*sorted((s * 4.2, s * 7.5)), EH - CREUX, EH, fc=BLEU, ec="black")
    r(*sorted((s * 2.15, s * 7.5)), EH, EH + G, fc=BLEU, ec="black")
r(-2, 2, EH + 1.2, EH + G + 11, fc="#cfd8dc", ec="black", lw=1.2)
ax.add_patch(Polygon([(-2, EH + 1.2), (2, EH + 1.2), (0, EH + 0.2)], fc="#cfd8dc", ec="black", lw=1.2))
z_ruban = EH + 0.2 + G + TROU
r(-2.35, 2.35, z_ruban, z_ruban + 1.6, fc="#ff9800", ec="black", lw=1, zorder=6)
ax.annotate("ruban à 14 mm\nde la pointe", (2.3, z_ruban + 0.8), (8.6, z_ruban + 5.0), fontsize=12.5, weight="bold", color="#e65100",
            ha="center", va="center", arrowprops=dict(arrowstyle="->", color="#e65100", lw=1.8))
ax.annotate("guide", (-6.5, EH + 5), (-9.2, EH + 11.5), fontsize=13, weight="bold", color=BLEU, ha="center", va="center",
            arrowprops=dict(arrowstyle="->", color=BLEU, lw=1.8))
ax.text(0, -p.SOL - 1.7, "foret de 4 mm : arrête-toi\nquand le ruban touche le guide", ha="center", va="top", fontsize=13, weight="bold")
ax.set_xlim(-13, 14); ax.set_ylim(-10.5, 28)
ax.axis("off")
ax.set_title("Trou d'insert\n(entretoise de la carte)", fontsize=16, weight="bold", pad=8)

fig.suptitle("Vis de fermeture : prends du M3 × 16 ou du M3 × 20, jamais du M3 × 25", fontsize=23, weight="bold", y=0.975)
fig.text(0.5, 0.936, "Avec une tête fraisée (en cône), la vis entre environ 1 mm de moins : le M3 × 20 est alors le meilleur choix.",
         fontsize=15.5, ha="center", va="center", color="#333333")
sortie = ICI / "plan_images" / "vis_fermeture.png"
fig.savefig(sortie, dpi=78, bbox_inches="tight", pad_inches=0.25)
print(sortie)

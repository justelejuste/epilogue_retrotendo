"""Cross-section of a closing column (right side): how the top is fixed to the bottom.
Run: python diagram_closing.py -> guide_images/closing_section.png
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle

from parameters import *

BLACK, YELLOW, BRASS, STEEL = "#3a3a3e", "#F5B800", "#c9a227", "#9aa0a6"
xc = X_COL
fig, ax = plt.subplots(figsize=(9, 9.5))


def r(x0, x1, z0, z1, c, **k):
    ax.add_patch(Rectangle((x0, z0), x1 - x0, z1 - z0, fc=c, ec="#111", lw=0.8, **k))


# --- bottom (black): floor, wall, lip, drilled column
r(100, X_OUT, Z_BOTTOM, Z_FLOOR, BLACK)
r(X_IN, X_OUT, Z_FLOOR, Z_SPLIT, BLACK)
r(X_IN, X_IN + LIP_T, Z_SPLIT, Z_SPLIT + LIP_H, BLACK)
r(COL_X_IN, X_IN, Z_FLOOR, Z_SPLIT + LIP_H, BLACK)
r(xc - HEAD_D / 2, xc + HEAD_D / 2, Z_BOTTOM - 0.2, Z_SCREW_HEAD, "white", zorder=3)     # head well
r(xc - SCREW_D / 2, xc + SCREW_D / 2, Z_SCREW_HEAD, Z_SPLIT + LIP_H, "white", zorder=3)
# --- top (yellow): wall with the rabbet, slanted boss, insert
g = LIP_T + LIP_GAP
r(X_IN + g, X_OUT, Z_SPLIT, Z_BOSS, YELLOW)
r(X_IN, X_OUT, Z_BOSS, 84, YELLOW)
zb, zh = Z_BOSS, Z_BOSS + BOSS_H
ax.add_patch(Polygon([(X_IN, zb), (COL_X_IN, zb), (COL_X_IN, zh), (X_IN, zh + X_IN - COL_X_IN)], fc=YELLOW, ec="#111", lw=0.8))
r(xc - 2.25, xc + 2.25, zb, zb + 6, BRASS, zorder=4)                                     # insert
# --- M3 x 16 screw
r(xc - 2.75, xc + 2.75, Z_SCREW_HEAD - 3, Z_SCREW_HEAD, STEEL, zorder=5)
r(xc - 1.5, xc + 1.5, Z_SCREW_HEAD, Z_SCREW_HEAD + 16, STEEL, zorder=5)
# --- board
r(100, BOARD_W / 2, Z_PCB, Z_PCB_TOP, "#26603e")
ax.plot([96, 132], [0, 0], c="#777", lw=2)


def note(txt, xy, xt):
    ax.annotate(txt, xy=xy, xytext=xt, fontsize=10.5, va="center", arrowprops=dict(arrowstyle="-", color="#444", lw=0.9))


note("TOP (yellow)", (125.5, 76), (131, 76))
note("boss of the top,\non the side wall", (118.5, 67), (131, 68))
note("brass M3 insert,\nset with the iron from below", (xc + 2, 58.5), (131, 60))
note("yellow / black line (52 mm)\nthe lip of the bottom fits\ninside the top: rabbet", (124.2, 53.5), (131, 51))
note("M3 × 16 screw, driven\nfrom under the console", (xc + 1.5, 49), (131, 42))
note("6.2 mm well in the column:\nthe screwdriver goes in from below", (xc + 3, 25), (131, 28))
note("BOTTOM (black)", (125.5, 16), (131, 17))
note("motherboard", (106, 14.3), (97, 24))
note("floor", (100, 0), (97, 4))
ax.annotate("", xy=(xc, 6.5), xytext=(xc, -7), arrowprops=dict(arrowstyle="->", color="#d9480f", lw=2.5))
ax.text(xc, -9.5, "screwdriver", ha="center", color="#d9480f", fontsize=11, weight="bold")
ax.set_xlim(88, 168); ax.set_ylim(-13, 87); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("Cross-section of one of the 4 closing columns (right side, front view)", fontsize=12, weight="bold")
output = Path(__file__).parent / "guide_images" / "closing_section.png"
fig.savefig(output, dpi=120, bbox_inches="tight", facecolor="white")
print(output)

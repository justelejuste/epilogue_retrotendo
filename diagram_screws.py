"""Diagram: length of the closing screws, holes to check on a bottom printed before the evening of 30/11/2026, drill guides.

Run:  python diagram_screws.py   -> guide_images/closing_screws.png
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import parameters as p

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, Patch, Polygon, Rectangle

YELLOW, BLACK, BRASS, STEEL = "#f5b800", "#4a4a4a", "#c9973a", "#b0bec5"
RED, GREEN, BLUE = "#d32f2f", "#2e7d32", "#1565c0"
COL_TOP = p.Z_SPLIT + p.LIP_H                      # top of the column of the bottom
HOLE_END = p.Z_BOSS - 1 + 14                       # bottom of the hole in the boss of the top
INSERT = 5.7
FILLED_COL = {0, 2}                                # columns 1 and 3 (numbering of parameters.py, from 0)
FILLED_STANDOFF = {1, 2, 3, 4}

fig = plt.figure(figsize=(18, 15.5))
gs = fig.add_gridspec(2, 8, height_ratios=[1.15, 1], hspace=0.16, wspace=0.25)


# ------------------------------------------------------------------ 1. lengths (section of a column, width enlarged)
def section(ax, L, title, col, text):
    e = 1.9                                                          # horizontal enlargement
    r = lambda x0, x1, z0, z1, **k: ax.add_patch(Rectangle((x0 * e, z0), (x1 - x0) * e, z1 - z0, **k))
    for s in (-1, 1):
        r(*sorted((s * 3.1, s * 5)), 30, p.Z_SCREW_HEAD, fc=BLACK, ec="black", lw=1)
        r(*sorted((s * 1.7, s * 5)), p.Z_SCREW_HEAD, COL_TOP, fc=BLACK, ec="black", lw=1)
        r(*sorted((s * 1.7, s * 5)), p.Z_BOSS + INSERT, HOLE_END, fc=YELLOW, ec="#8a6d00", lw=1)
        r(*sorted((s * 2.25, s * 5)), p.Z_BOSS, p.Z_BOSS + INSERT, fc=YELLOW, ec="#8a6d00", lw=1)
        r(*sorted((s * 1.5, s * 2.25)), p.Z_BOSS, p.Z_BOSS + INSERT, fc=BRASS, ec="#6d4c1d", lw=1, hatch="///")
    r(-5, 5, HOLE_END, 73, fc=YELLOW, ec="#8a6d00", lw=1)
    tip = min(p.Z_SCREW_HEAD + L, HOLE_END)
    dz = p.Z_SCREW_HEAD + L - tip                                    # too long: the head stays below its seat
    r(-2.75, 2.75, p.Z_SCREW_HEAD - 3 - dz, p.Z_SCREW_HEAD - dz, fc=STEEL, ec="black", lw=1.4, zorder=6)
    r(-1.5, 1.5, p.Z_SCREW_HEAD - dz, tip, fc=STEEL, ec="black", lw=1.4, zorder=6)
    for k in range(int(L / 1.2)):
        z = p.Z_SCREW_HEAD - dz + 0.8 + k * 1.2
        if z < tip - 0.2:
            ax.plot([-1.5 * e, 1.5 * e], [z, z + 0.5], color="#607d8b", lw=0.8, zorder=7)
    ax.set_title(title, fontsize=19, weight="bold", color=col, pad=8)
    ax.text(0, 27.6, text, ha="center", va="top", fontsize=13.5, weight="bold", color=col)
    ax.set_xlim(-11, 11); ax.set_ylim(21.5, 73.5)
    ax.axis("off")


for i, (L, col, text) in enumerate(((12, RED, "TOO SHORT\n1.8 mm in the insert"), (16, GREEN, "GOOD\ninsert passed through"),
                                    (20, GREEN, "GOOD\ninsert passed through"), (25, RED, "TOO LONG\nit hits the bottom"))):
    ax = fig.add_subplot(gs[0, 2 * i:2 * i + 2])
    section(ax, L, f"M3 × {L}", col, text)
    if i == 0:
        ax.text(0, 70.6, "TOP", fontsize=12.5, weight="bold", ha="center", va="center", zorder=9)
        ax.annotate("insert", (-3.7, 58), (-6.4, 65.2), fontsize=12.5, weight="bold", ha="center", va="center", zorder=9,
                    arrowprops=dict(arrowstyle="->", lw=1.6))
        ax.text(6.4, 50, "BOTTOM", fontsize=10, weight="bold", ha="center", va="center", color="white", zorder=9)
        ax.text(0, 34.5, "well", fontsize=12.5, weight="bold", ha="center", va="center")

# ------------------------------------------------------------------ 2. holes to check (bottom seen from above)
ax = fig.add_subplot(gs[1, 0:4])
ax.add_patch(FancyBboxPatch((-p.X_OUT + 4, p.Y_FRONT + 4), p.WIDTH - 8, p.DEPTH - 8, boxstyle="round,pad=4,rounding_size=4",
                            fc=BLACK, ec="black"))
ax.add_patch(Rectangle((-p.X_IN, p.Y_IN_FRONT), 2 * p.X_IN, p.Y_IN_BACK - p.Y_IN_FRONT, fc="#eceff1", ec="black"))
for i, (x, y) in enumerate(p.COLUMNS):
    s = 1 if x > 0 else -1
    ax.add_patch(Rectangle((min(s * p.COL_X_IN, s * p.X_IN), y - p.COL_W / 2), p.X_IN - p.COL_X_IN, p.COL_W, fc=BLACK, ec="black"))
    c = RED if i in FILLED_COL else GREEN
    ax.add_patch(Circle((x, y), 4.4, fc=c, ec="white", lw=1.5, zorder=5))
    ax.add_patch(Circle((x, y), 10, fc="none", ec=c, lw=3.5, zorder=5))
    ax.text(x - s * 14, y, "screw" + (": FILLED?" if i in FILLED_COL else ": open"), ha="right" if s > 0 else "left", va="center",
            fontsize=13.5, weight="bold", color=c)
for i, (uu, vv) in enumerate(p.BOARD_HOLES):
    x, y = p.board(uu, vv)
    c = RED if i in FILLED_STANDOFF else GREEN
    ax.add_patch(Circle((x, y), 5, fc="white", ec=c, lw=3.2, zorder=4))
    ax.add_patch(Circle((x, y), 2, fc=c, ec="none", zorder=5))
ax.text(0, 8, "Small circles = insert holes\nfor the motherboard", ha="center", va="center", fontsize=13.5)
ax.legend(handles=[Patch(fc=RED, label="to check: probably filled"), Patch(fc=GREEN, label="open")],
          loc="center", bbox_to_anchor=(0.5, 0.34), fontsize=13, framealpha=1)
ax.text(0, p.Y_BACK + 8, "BACK (HDMI, network sockets...)", ha="center", va="center", fontsize=13.5, weight="bold")
ax.text(0, p.Y_FRONT - 9, "FRONT", ha="center", va="center", fontsize=13.5, weight="bold")
ax.set_xlim(-131, 131); ax.set_ylim(-118, 118)
ax.set_aspect("equal"); ax.axis("off")
ax.set_title("The holes to check on the bottom", fontsize=18, weight="bold", pad=8)

# ------------------------------------------------------------------ 3. drill guides (sections)
ax = fig.add_subplot(gs[1, 4:6])
e = 1.5
r = lambda x0, x1, z0, z1, **k: ax.add_patch(Rectangle((x0 * e, z0), (x1 - x0) * e, z1 - z0, **k))
H, PLAST = p.Z_SCREW_HEAD - p.Z_BOTTOM, COL_TOP - p.Z_SCREW_HEAD     # drawing flipped: the underside of the console is at the top
for s in (-1, 1):
    r(*sorted((s * 3.1, s * 6)), PLAST, PLAST + H, fc=BLACK, ec="black")
r(-6, 6, 0, PLAST, fc=BLACK, ec="black")
r(-1.7, 1.7, 0, PLAST, fc="#ef9a9a", ec=RED, hatch="xx", lw=1)
for s in (-1, 1):
    r(*sorted((s * 1.9, s * 2.85)), PLAST + 5, PLAST + H, fc=BLUE, ec="black")
    r(*sorted((s * 1.9, s * 7.5)), PLAST + H, PLAST + H + 3, fc=BLUE, ec="black")
r(-1.75, 1.75, PLAST + 2.2, PLAST + H + 17, fc="#cfd8dc", ec="black", lw=1.2)
ax.add_patch(Polygon([(-1.75 * e, PLAST + 2.2), (1.75 * e, PLAST + 2.2), (0, PLAST + 0.4)], fc="#cfd8dc", ec="black", lw=1.2))
ax.annotate("3.5 mm\ndrill bit", (1.6 * e, PLAST + H + 11), (7.4 * e, PLAST + H + 13), fontsize=13, weight="bold", ha="center", va="center",
            arrowprops=dict(arrowstyle="->", lw=1.6))
ax.annotate("guide", (-5 * e, PLAST + H + 1.6), (-6.2 * e, PLAST + H + 10), fontsize=13, weight="bold", color=BLUE, ha="center", va="center",
            arrowprops=dict(arrowstyle="->", color=BLUE, lw=1.8))
ax.annotate("plug\n(10 mm)", (1.2 * e, 5), (9.2 * e, 5), fontsize=13, weight="bold", color=RED, ha="center", va="center",
            arrowprops=dict(arrowstyle="->", color=RED, lw=1.8))
ax.set_xlim(-14, 19); ax.set_ylim(-5, 71)
ax.axis("off")
ax.set_title("Screw hole\n(bottom upside down)", fontsize=16, weight="bold", pad=8)

ax = fig.add_subplot(gs[1, 6:8])
e = 1.0
G, RECESS, EH, HOLE = 8.0, p.STANDOFF_H - 0.6, p.STANDOFF_H, 6.2
r = lambda x0, x1, z0, z1, **k: ax.add_patch(Rectangle((x0, z0), x1 - x0, z1 - z0, **k))
r(-12, 12, -p.FLOOR, 0, fc=BLACK, ec="black")
r(-4, 4, 0, EH, fc=BLACK, ec="black")
r(-2, 2, EH - HOLE, EH, fc="#ef9a9a", ec=RED, hatch="xx", lw=1)
for s in (-1, 1):
    r(*sorted((s * 4.2, s * 7.5)), EH - RECESS, EH, fc=BLUE, ec="black")
    r(*sorted((s * 2.15, s * 7.5)), EH, EH + G, fc=BLUE, ec="black")
r(-2, 2, EH + 1.2, EH + G + 11, fc="#cfd8dc", ec="black", lw=1.2)
ax.add_patch(Polygon([(-2, EH + 1.2), (2, EH + 1.2), (0, EH + 0.2)], fc="#cfd8dc", ec="black", lw=1.2))
z_tape = EH + 0.2 + G + HOLE
r(-2.35, 2.35, z_tape, z_tape + 1.6, fc="#ff9800", ec="black", lw=1, zorder=6)
ax.annotate("tape 14 mm\nfrom the tip", (2.3, z_tape + 0.8), (8.6, z_tape + 5.0), fontsize=12.5, weight="bold", color="#e65100",
            ha="center", va="center", arrowprops=dict(arrowstyle="->", color="#e65100", lw=1.8))
ax.annotate("guide", (-6.5, EH + 5), (-9.2, EH + 11.5), fontsize=13, weight="bold", color=BLUE, ha="center", va="center",
            arrowprops=dict(arrowstyle="->", color=BLUE, lw=1.8))
ax.text(0, -p.FLOOR - 1.7, "4 mm drill bit: stop\nwhen the tape touches the guide", ha="center", va="top", fontsize=13, weight="bold")
ax.set_xlim(-13, 14); ax.set_ylim(-10.5, 28)
ax.axis("off")
ax.set_title("Insert hole\n(board standoff)", fontsize=16, weight="bold", pad=8)

fig.suptitle("Closing screws: use M3 × 16 or M3 × 20, never M3 × 25", fontsize=23, weight="bold", y=0.975)
fig.text(0.5, 0.936, "With a countersunk (cone) head, the screw goes in about 1 mm less: M3 × 20 is then the best choice.",
         fontsize=15.5, ha="center", va="center", color="#333333")
output = HERE / "guide_images" / "closing_screws.png"
fig.savefig(output, dpi=78, bbox_inches="tight", pad_inches=0.25)
print(output)

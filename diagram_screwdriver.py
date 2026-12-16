"""Diagram: driving the closing screws with a thin screwdriver, with or without a spacer (console upside down, section of a well).

Run:  python diagram_screwdriver.py   -> guide_images/screwdriver.png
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
from matplotlib.patches import Polygon, Rectangle

YELLOW, BLACK, BRASS, STEEL, TOOL = "#f5b800", "#4a4a4a", "#c9973a", "#b0bec5", "#78909c"
RED, GREEN, BLUE = "#d32f2f", "#2e7d32", "#1565c0"
LOW, SEAT = p.Z_BOTTOM, p.Z_SCREW_HEAD
COL_TOP = p.Z_SPLIT + p.LIP_H
HOLE_END = p.Z_BOSS - 1 + 14
INSERT = 5.7
R_HEAD, R_SCREW, R_HOLE = 2.75, 1.5, p.SCREW_D / 2
CONE = R_HEAD - R_HOLE                         # the countersunk head (90°) sticks out of its seat by this height
BLADE = 2.5                                    # radius of the screwdriver blade (5 mm)
K = 1.75                                       # enlarged width

fig, axes = plt.subplots(1, 3, figsize=(17, 13.4))


def panel(ax, L, sp, title, col, verdict, tool=True):
    r = lambda x0, x1, z0, z1, **k: ax.add_patch(Rectangle((x0 * K, -z1), (x1 - x0) * K, z1 - z0, **k))
    for s in (-1, 1):
        r(*sorted((s * p.HEAD_D / 2, s * 5)), LOW, SEAT, fc=BLACK, ec="black")
        r(*sorted((s * R_HOLE, s * 5)), SEAT, COL_TOP, fc=BLACK, ec="black")
        r(*sorted((s * 2.25, s * 5)), p.Z_BOSS, p.Z_BOSS + INSERT, fc=YELLOW, ec="#8a6d00")
        r(*sorted((s * R_SCREW, s * 2.25)), p.Z_BOSS, p.Z_BOSS + INSERT, fc=BRASS, ec="#6d4c1d", hatch="///")
        r(*sorted((s * R_HOLE, s * 5)), p.Z_BOSS + INSERT, HOLE_END, fc=YELLOW, ec="#8a6d00")
        if sp:
            r(*sorted((s * 1.8, s * 2.85)), SEAT - sp, SEAT, fc=BLUE, ec="black", zorder=4)
    r(-5, 5, HOLE_END, 74, fc=YELLOW, ec="#8a6d00")
    top = min(SEAT - sp - CONE, HOLE_END - L)                      # top of the head (z); too long: it hits the bottom
    h = R_HEAD - R_SCREW
    r(-R_SCREW, R_SCREW, top + h, top + L, fc=STEEL, ec="black", lw=1.3, zorder=6)
    for i in range(int((L - h) / 1.3)):
        z = top + h + 0.9 + 1.3 * i
        if z + 0.5 < top + L:
            ax.plot([-R_SCREW * K, R_SCREW * K], [-z, -z - 0.5], color="#607d8b", lw=0.8, zorder=7)
    ax.add_patch(Polygon([(-R_HEAD * K, -top), (R_HEAD * K, -top), (R_SCREW * K, -top - h), (-R_SCREW * K, -top - h)],
                         fc=STEEL, ec="black", lw=1.3, zorder=6))
    if tool:
        ax.add_patch(Polygon([(-BLADE * K, 14), (BLADE * K, 14), (BLADE * K, -top + 4.5), (0.9 * K, -top + 0.2), (-0.9 * K, -top + 0.2),
                              (-BLADE * K, -top + 4.5)], fc=TOOL, ec="black", lw=1.3, zorder=5))
        ax.add_patch(Rectangle((-4.6 * K, 14), 9.2 * K, 12, fc="#263238", ec="black", zorder=5))
        ax.text(0, 20, "SCREWDRIVER", color="white", fontsize=12, weight="bold", ha="center", va="center", zorder=6)
        ax.annotate("", (6.2 * K, -LOW), (6.2 * K, -top), arrowprops=dict(arrowstyle="<->", color=col, lw=2.6))
        ax.plot([BLADE * K, 6.5 * K], [-top, -top], color=col, lw=1.4, ls="--", zorder=8)
        ax.text(6.8 * K, -(LOW + top) / 2, f"{top - LOW:.0f} mm", fontsize=18, weight="bold", color=col, ha="left", va="center")
    else:
        gap = SEAT - (top + CONE)
        ax.annotate("", (3.55 * K, -(top + CONE)), (3.55 * K, -SEAT), arrowprops=dict(arrowstyle="<->", color=RED, lw=2.4), zorder=9)
        ax.plot([R_HOLE * K, 3.9 * K], [-(top + CONE)] * 2, color=RED, lw=1.4, ls="--", zorder=9)
        ax.text(5.4 * K, -(top + CONE + SEAT) / 2, f"{gap:.0f} mm\ngap", fontsize=15, weight="bold", color=RED, ha="left", va="center")
        ax.annotate("it hits here", (0.3 * K, -HOLE_END), (8.1 * K, -65.5), fontsize=14, weight="bold", color=RED, ha="center", va="center",
                    arrowprops=dict(arrowstyle="-|>", color=RED, lw=2.2), zorder=9)
    if sp:
        ax.annotate(f"{sp:.0f} mm\nspacer", (-2.5 * K, -(SEAT - sp / 2)), (-8.1 * K, -(SEAT - sp / 2)), fontsize=14.5, weight="bold",
                    color=BLUE, ha="center", va="center", arrowprops=dict(arrowstyle="-|>", color=BLUE, lw=2.2), zorder=9)
    ax.text(-4.05 * K, -25, "BOTTOM", rotation=90, color="white", fontsize=12, weight="bold", ha="center", va="center", zorder=9)
    ax.text(-3.35 * K, -71.2, "TOP", fontsize=12.5, weight="bold", ha="center", va="center", zorder=9)
    ax.set_title(title, fontsize=19, weight="bold", color=col, pad=10)
    ax.text(0, -77, verdict, fontsize=15.5, weight="bold", color=col, ha="center", va="top", linespacing=1.35)
    ax.set_xlim(-19, 19); ax.set_ylim(-87, 27)
    ax.axis("off")


panel(axes[0], 20, 0, "1. M3 × 20\nTHE SIMPLEST", GREEN, "Nothing to print.\nYou need a thin screwdriver.")
panel(axes[1], 30, 12, "2. M3 × 30\n+ printed spacer", BLUE, "The head is 12 mm closer.\nYou still need a thin screwdriver.")
panel(axes[2], 30, 0, "3. M3 × 30\nWITHOUT a spacer", RED, "NO: the screw hits the bottom,\nnothing is tightened.", tool=False)
fig.suptitle("Console upside down: the screwdriver shaft must be 6 mm in diameter at most", fontsize=22, weight="bold", y=0.985)
fig.text(0.5, 0.945, "The prototype's 80 mm PH1 screwdriver has a 5 mm blade: it fits the 6.2 mm well and is long enough.",
         fontsize=16, ha="center", va="center", color="#333333")
fig.tight_layout(rect=(0, 0, 1, 0.93))
output = HERE / "guide_images" / "screwdriver.png"
fig.savefig(output, dpi=80)
print(output)

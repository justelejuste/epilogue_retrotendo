"""Diagram of the merged plate: section of the roof before / after, and first layer of plate 2 read from the G-code.

Run:  python diagram_merge.py     (after python export_3mf.py --slice)  -> guide_images/top_merge.png
"""
import math
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import parameters as p

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.patches import Patch, Polygon, Rectangle

YELLOW, BLACK, RED, GREEN, BLUE = "#f5b800", "#1a1a1a", "#d32f2f", "#2e7d32", "#1565c0"
GCODE = HERE / "Export" / "sliced" / "plate_2.gcode"
OFFSET_Y = 2.0                     # offset of the P1S nozzle: bed y = G-code y + 2


def arc(x, y, nx, ny, i, j, clockwise):
    """Intermediate points of a G2 (clockwise) or G3 arc with centre (x + i, y + j)."""
    cx, cy, ray = x + i, y + j, math.hypot(i, j)
    a0, a1 = math.atan2(y - cy, x - cx), math.atan2(ny - cy, nx - cx)
    if clockwise and a1 >= a0:
        a1 -= 2 * math.pi
    if not clockwise and a1 <= a0:
        a1 += 2 * math.pi
    n = max(2, int(abs(a1 - a0) / math.radians(6)))
    return [(cx + ray * math.cos(a0 + (a1 - a0) * k / n), cy + ray * math.sin(a0 + (a1 - a0) * k / n)) for k in range(1, n)]


def first_layer():
    """Segments laid down until the end of layer 1: {"start" | "tower" | 0 (yellow) | 1 (black): [((x0, y0), (x1, y1)), ...]}."""
    seg, x, y, feat, tool, layer = {}, 0.0, 0.0, "Custom", 0, 0
    with open(GCODE, encoding="utf-8", errors="ignore") as f:
        for l in f:
            if l.startswith("; FEATURE:"):
                feat = l.split(":", 1)[1].strip()
            elif l.startswith("; layer num/total_layer_count"):
                layer = int(re.search(r": (\d+)/", l).group(1))
                if layer > 1:
                    break
            elif re.match(r"^T\d+\s*(;|$)", l):
                t = int(re.match(r"^T(\d+)", l).group(1))
                tool = t if t < 16 else tool
            elif l.startswith(("G0 ", "G1 ", "G2 ", "G3 ")):
                v = {k: float(n) for k, n in re.findall(r"([XYEIJ])(-?\d*\.?\d+)", l.split(";")[0])}
                nx, ny = v.get("X", x), v.get("Y", y)
                if v.get("E", 0) > 0 and ("X" in v or "Y" in v):
                    key = "start" if feat == "Custom" else "tower" if feat == "Prime tower" else tool
                    pts = [(x, y)]
                    if l[1] in "23" and ("I" in v or "J" in v):
                        pts += arc(x, y, nx, ny, v.get("I", 0.0), v.get("J", 0.0), l[1] == "2")
                    pts.append((nx, ny))
                    seg.setdefault(key, []).append([(px, py + OFFSET_Y) for px, py in pts])
                x, y = nx, ny
    return seg


fig, (a1, a2) = plt.subplots(1, 2, figsize=(18, 9.4), gridspec_kw={"width_ratios": [1, 1.2]})

# ------------------------------------------------------------------ 1. section of the roof (thicknesses to scale with each other, width reduced)
T, E, N = p.ROOF, p.PLATE_T, p.BLACK_DEPTH


def note(ax, text, xy, xyt, col="black", ha="left"):
    ax.annotate(text, xy, xyt, fontsize=13, color=col, ha=ha, va="center", weight="bold",
                arrowprops=dict(arrowstyle="->", color=col, lw=1.8))


def roof(y0, z0, z1, **k):
    """Two pieces of roof, on each side of the slot (y0 = bottom of the drawing)."""
    for x0, x1 in ((0, 9), (13, 17)):
        a1.add_patch(Rectangle((x0, y0 + z0), x1 - x0, z1 - z0, lw=1.6, **k))


# before: separate roof and plate, drawn with a small gap
Y0, GAP = 9.0, 0.9
roof(Y0, 0, T, fc=YELLOW, ec="#8a6d00")
roof(Y0 + GAP, T, T + E, fc=YELLOW, ec="#8a6d00")
for x0, x1 in ((6.2, 9), (13, 15.8)):
    a1.add_patch(Rectangle((x0, Y0 + GAP + T + E - N), x1 - x0, N, fc=BLACK, ec=BLACK))
for x0, x1 in ((0, 9), (13, 17)):
    a1.plot([x0, x1], [Y0 + T + GAP / 2] * 2, color=RED, lw=4, ls=(0, (2, 1)))
a1.add_patch(Rectangle((2.6, Y0 + 0.5), 1.1, T + GAP + 0.5, fc="white", ec=RED, lw=2, zorder=5))
a1.text(8.5, Y0 + T + E + GAP + 1.5, "BEFORE: 2 parts to glue", ha="center", fontsize=16, weight="bold")
note(a1, "plate (plate 3)", (16.6, Y0 + T + GAP + 0.5), (18.2, Y0 + T + GAP + 1.2), "#8a6d00")
note(a1, "glue", (16.9, Y0 + T + GAP / 2), (18.2, Y0 + T - 0.5), RED)
note(a1, "roof of the top\n(plate 2)", (16.6, Y0 + 0.7), (18.2, Y0 + 0.1), "#8a6d00")
note(a1, "centring pin (4)", (3.15, Y0 + 0.5), (3.15, Y0 - 1.3), RED, ha="center")

# now: a single part
Y1 = 0.6
roof(Y1, 0, T + E, fc=YELLOW, ec="#8a6d00")
for x0, x1 in ((6.2, 9), (13, 15.8)):
    a1.add_patch(Rectangle((x0, Y1 + T + E - N), x1 - x0, N, fc=BLACK, ec=BLACK))
a1.text(8.5, Y1 + T + E + 0.75, "NOW: a single part", ha="center", fontsize=16, weight="bold", color=GREEN)
a1.annotate("", (-0.7, Y1), (-0.7, Y1 + T + E), arrowprops=dict(arrowstyle="<->", lw=1.8))
a1.text(-1.0, Y1 + (T + E) / 2, f"{T + E:.1f} mm", rotation=90, ha="right", va="center", fontsize=13, weight="bold")
note(a1, f"black patterns\n({N:.1f} mm)", (15.3, Y1 + T + E - N / 2), (18.2, Y1 + T + E - 0.5), "black")
note(a1, "one-piece yellow,\nno glue, no pins", (16.6, Y1 + 1.0), (18.2, Y1 + 0.8), GREEN)
a1.text(11, Y1 + (T + E) / 2, "slot", ha="center", va="center", fontsize=12, rotation=90)
a1.set_xlim(-2.2, 27.5); a1.set_ylim(-0.6, 16.0)
a1.axis("off")
a1.set_title("1. The roof in cross-section", fontsize=17, weight="bold", pad=14)

# ------------------------------------------------------------------ 2. first layer of plate 2
seg = first_layer()
a2.add_patch(Rectangle((0, 0), 256, 256, fc="#e9ecef", ec="black", lw=1.5))
a2.add_patch(Rectangle((0, 0), 18, 28, fc="#ffcdd2", ec=RED, lw=1.2, hatch="//"))
for key, col, w in ((0, YELLOW, 2.1), (1, BLACK, 2.1), ("tower", BLUE, 1.2), ("start", RED, 2.5)):
    a2.add_collection(LineCollection(seg.get(key, []), colors=col, linewidths=w, capstyle="round"))
note(a2, "start purge\nline", (216, 3.5), (214, 20.5), RED, ha="center")
note(a2, "prime tower", (129, 16.5), (129, 26.8), BLUE, ha="center")
a2.text(128, -9, "FRONT of the printer", ha="center", va="center", fontsize=14, weight="bold")
a2.text(98, 144, "The visible face is on the bed:\nseen from above, the lightning bolt is mirrored.\nThat's normal.", ha="center", va="center",
        fontsize=13, bbox=dict(fc="white", ec="black", boxstyle="round,pad=0.4"))
a2.text(106, 196, "SNES slot", ha="center", va="center", fontsize=13)
a2.text(66, 97.5, "GB slot", ha="center", va="center", fontsize=12)
a2.legend(handles=[Patch(fc=YELLOW, ec="black", label="yellow (AMS 1)"), Patch(fc=BLACK, ec="black", label="black (AMS 2)"),
                   Patch(fc="#ffcdd2", ec=RED, hatch="//", label="forbidden corner")],
          loc="upper center", bbox_to_anchor=(0.5, -0.03), ncol=3, fontsize=13, frameon=False)
a2.set_xlim(-3, 259); a2.set_ylim(-14, 259)
a2.set_aspect("equal"); a2.axis("off")
a2.set_title("2. Plate 2: the 1st layer, read from the G-code", fontsize=17, weight="bold")
fig.tight_layout()
output = HERE / "guide_images" / "top_merge.png"
fig.savefig(output, dpi=80)
print(output, {k: len(v) for k, v in seg.items()})

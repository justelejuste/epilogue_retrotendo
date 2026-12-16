"""Diagrams of the possible layouts (top view + side section). Run: python layouts.py
Result: layouts/layout_A.png, _B.png, _C.png
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle

OUTPUT = Path(__file__).parent / "layouts"
OUTPUT.mkdir(exist_ok=True)
YELLOW, BLACK = "#F5B800", "#1A1A1A"


def rect(ax, x0, x1, y0, y1, **k):
    k.setdefault("lw", 1.2)
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, **k))


def txt(ax, x, y, s, **k):
    k.setdefault("ha", "center"); k.setdefault("va", "center"); k.setdefault("fontsize", 8)
    ax.text(x, y, s, **k)


def board_top(ax, uv, turned=False):
    """Draws the board and its components. uv(u, v) -> console (x, y)."""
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
    txt(ax, *c, "cooler")
    c = zone(120, 160, 7.5, 52.5, fc="#6d7780", ec="none"); txt(ax, *c, "chipset", color="w", fontsize=7)
    zone(143, 149, 85, 222, fc="#3f8a55", ec="none")
    c = zone(162, 168, 139, 191, fc="#d8c98a", ec="#665"); txt(ax, *c, "PicoPSU", fontsize=6)
    for u, v in ((9, 20), (33, 224), (165.5, 224.4), (165.7, 65), (165.4, 19.7)):
        ax.add_patch(Circle(uv(u, v), 2.5, fc="none", ec=YELLOW, lw=1.5))


def box(ax, w, d, title):
    rect(ax, -w / 2, w / 2, -d / 2, d / 2, fc="none", ec=BLACK, lw=3)
    ax.set_xlim(-w / 2 - 22, w / 2 + 22); ax.set_ylim(-d / 2 - 26, d / 2 + 22)
    ax.set_aspect("equal"); ax.axis("off"); ax.set_title(title, fontsize=10)
    txt(ax, 0, -d / 2 - 10, f"FRONT: {w} mm", fontsize=9, weight="bold")
    txt(ax, -w / 2 - 10, 0, f"{d} mm", rotation=90, fontsize=9)


def operator(ax, x0, x1, y0, y1, name, plug_x=None, plug_dir=1):
    rect(ax, x0, x1, y0, y1, fc=YELLOW, ec=BLACK, alpha=0.75, lw=1.5)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    lf = (140, 24) if name.startswith("SN") else (60, 11)
    if (x1 - x0) >= (y1 - y0):
        rect(ax, cx - lf[0] / 2, cx + lf[0] / 2, cy - lf[1] / 2, cy + lf[1] / 2, fc=BLACK, ec="none")
    else:
        rect(ax, cx - lf[1] / 2, cx + lf[1] / 2, cy - lf[0] / 2, cy + lf[0] / 2, fc=BLACK, ec="none")
    txt(ax, cx, cy, name, color="w", fontsize=7)
    if plug_x is not None:
        ya = y1 if plug_dir > 0 else y0
        rect(ax, plug_x - 6, plug_x + 6, ya, ya + plug_dir * 30, fc="#c33", ec="none", alpha=0.6)
        txt(ax, plug_x, ya + plug_dir * 15, "USB-C", fontsize=5, rotation=90, color="w")


def section(ax, d, h, blocks, title):
    """Side section: y = depth (front on the left), z = height."""
    rect(ax, -d / 2, d / 2, 6, 52, fc="none", ec=BLACK, lw=3)
    rect(ax, -d / 2, d / 2, 52, h, fc="none", ec=YELLOW, lw=3)
    for (y0, y1, z0, z1, name, col) in blocks:
        rect(ax, y0, y1, z0, z1, fc=col, ec="#333", alpha=0.85)
        txt(ax, (y0 + y1) / 2, (z0 + z1) / 2, name, fontsize=6.5)
    ax.plot([-d / 2 - 12, d / 2 + 12], [52, 52], ls="--", c="#888", lw=0.8)
    txt(ax, d / 2 + 14, 52, "split\n52", fontsize=7)
    txt(ax, -d / 2 - 14, h / 2, f"{h} mm", rotation=90, fontsize=9)
    txt(ax, -d / 2 + 4, h + 6, "front", fontsize=7, ha="left"); txt(ax, d / 2 - 4, h + 6, "back", fontsize=7, ha="right")
    ax.set_xlim(-d / 2 - 24, d / 2 + 24); ax.set_ylim(-4, h + 14)
    ax.set_aspect("equal"); ax.axis("off"); ax.set_title(title, fontsize=10)


def figure(name, title, w, d, h, uv, ops, blocks, notes, bolt_x):
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 6.2), gridspec_kw={"width_ratios": [1.25, 1]})
    box(a1, w, d, "Top view (top transparent)")
    board_top(a1, uv)
    for o in ops:
        operator(a1, *o)
    if bolt_x is not None:
        pts = [(0, 14), (7, 14), (3, 4), (9, 4), (-3, -14), (1, -1), (-5, -1)]
        a1.fill([bolt_x + x * 3.4 for x, _ in pts], [y * (d - 20) / 28 for _, y in pts], fc=BLACK, alpha=0.55)
    section(a2, d, h, blocks, "Side section")
    fig.suptitle(title, fontsize=13, weight="bold")
    fig.text(0.02, 0.02, notes, fontsize=8.5, va="bottom", family="DejaVu Sans")
    fig.subplots_adjust(left=0.02, right=0.98, top=0.9, bottom=0.2, wspace=0.05)
    fig.savefig(OUTPUT / f"layout_{name}.png", dpi=110)
    plt.close(fig)


# ---------------------------------------------------------------- A: in line, SN at the front
W, D, H = 252, 189, 116
yb = D / 2 - 2.5                                   # inner rear wall = port edge
uvA = lambda u, v: (v - 115, yb - u)
figure("A", "A: Operators in line, SN at the front and GB behind  ·  252 × 189 × 116 mm", W, D, H, uvA,
       [(-117.5, 67.5, -86.5, -16.5, "SN Operator", 28.5, 1), (-107, -17, 21.5, 56.5, "GB Operator", -39, 1)],
       [(-83, 92, 13.5, 15.1, "", "#27402f"), (-39.5, 55.5, 21, 57.1, "cooler", "#b9c4cc"),
        (-76, -70, 29, 69.1, "Pico", "#d8c98a"), (-86.5, -16.5, 74.5, 111.5, "SN", YELLOW),
        (21.5, 56.5, 79.5, 111.5, "GB", YELLOW), (-86.5, -16.5, 64, 71.5, "SSD", "#99c"), (21.5, 56.5, 64.5, 76.5, "hub", "#99c")],
       "+ Each half lies flat on the bed (252 × 189 in the 256 × 228 area), without a prime tower.\n"
       "+ Ports at the back, as in v1. 8.5 mm free on each side of the board: screw columns, as in v1.\n"
       "+ The cooler is only 25 % covered (corner of the SN): it breathes better than in v1.\n"
       "+ The front keeps the 198 × 58 panel and the power button on the right.\n"
       "- The GB is behind the SN: the SNES cartridge hides it a little from the front. The lightning bolt on top runs right of the slots.",
       82)

# ---------------------------------------------------------------- B: board turned by 90°
W, D, H = 200, 252, 116
uvB = lambda u, v: (W / 2 - 2.5 - u, v - 115)       # ports on the right side
figure("B", "B: board turned by 90°, ports on the right side  ·  200 × 252 × 116 mm", W, D, H, uvB,
       [(-96, 89, -112, -42, "SN Operator", 50, 1), (-90, 0, 40, 75, "GB Operator", -68, 1)],
       [(-115, 115, 13.5, 15.1, "", "#27402f"), (-8, 84, 21, 57.1, "cooler", "#b9c4cc"),
        (24, 76, 29, 69.1, "Pico", "#d8c98a"), (-112, -42, 74.5, 111.5, "SN", YELLOW),
        (40, 75, 79.5, 111.5, "GB", YELLOW), (-112, -42, 64, 71.5, "SSD", "#99c"), (40, 75, 64.5, 76.5, "hub", "#99c")],
       "+ Narrow console (200 mm front). Also fits on the bed (200 × 252 in the 238 × 256 area).\n"
       "- HDMI, network and USB cables come out on the right side: less tidy on a shelf. The 12 V socket too, or at the back with a longer cable.\n"
       "- Front too narrow for the 198 mm panel with the button: panel reduced to about 150 × 44.\n"
       "- Console 252 mm deep, with no margin at all on the bed in that direction (2 mm).\n"
       "- The SN covers more of the cooler.",
       None)

# ---------------------------------------------------------------- C: in line, GB at the front
W, D, H = 252, 189, 124
yb = D / 2 - 2.5
uvC = lambda u, v: (v - 115, yb - u)
figure("C", "C: Operators in line, GB at the front and SN behind  ·  252 × 189 × 124 mm", W, D, H, uvC,
       [(-107, -17, -86.5, -51.5, "GB Operator", -39, 1), (-117.5, 67.5, -12, 58, "SN Operator", 28.5, 1)],
       [(-83, 92, 13.5, 15.1, "", "#27402f"), (-39.5, 55.5, 21, 57.1, "cooler", "#b9c4cc"),
        (-76, -70, 29, 69.1, "Pico", "#d8c98a"), (-12, 58, 82.5, 119.5, "SN", YELLOW),
        (-86.5, -51.5, 87.5, 119.5, "GB", YELLOW), (-12, 58, 72, 79.5, "SSD", "#99c"), (-86.5, -51.5, 72.5, 84.5, "hub", "#99c")],
       "+ The small cartridge is at the front, the big one behind: both slots are clearly visible and easy to reach.\n"
       "+ Same box as A in width and depth, same printing advantages.\n"
       "- The SN must keep 30 mm behind it for its USB-C plug: it ends up above 70 % of the cooler.\n"
       "- For the cooler to breathe, the Operators must be raised by 8 mm: console 124 mm tall instead of 116.\n"
       "- The SSD can no longer sit under the SN without blocking the cooler: move it under the GB, with the hub next to it.",
       92)
print("OK:", [p.name for p in OUTPUT.glob("*.png")])

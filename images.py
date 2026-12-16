"""Images of the model without Blender: a small renderer (numpy z-buffer) for the documentation.

Run:  python images.py            -> guide_images/*.png (overall views and assembly steps)
Blender renders (nicer) can replace these images: same file names.
"""
import contextlib
import io
import sys
from pathlib import Path

import numpy as np
from PIL import Image

with contextlib.redirect_stdout(io.StringIO()):
    import console as c
    from components import components
    from parameters import *

OUTPUT = Path(__file__).parent / "guide_images"
OUTPUT.mkdir(exist_ok=True)
YELLOW, BLACK = (245, 184, 0), (58, 58, 62)
TINTS = {"Board": (38, 96, 62), "Cooler": (176, 186, 194), "RAM": (60, 140, 85), "PicoPSU": (214, 196, 120),
         "ATX24": (225, 220, 200), "P4": (225, 220, 200), "Chipset": (110, 120, 130), "Risers": (50, 90, 170),
         "SATA": (150, 60, 60), "SN_Operator": (232, 232, 228), "GB_Operator": (232, 232, 228), "SSD": (120, 130, 190),
         "Hub": (120, 130, 190), "Power_button": (190, 190, 195), "Jack_12V": (190, 190, 195)}
COMP = components()
_cache = {}


def mesh(name):
    """Triangles (n, 3, 3) of a part or a component."""
    if name not in _cache:
        shape = c.parts[name] if name in c.parts else COMP[name][0]
        v, t = shape.tessellate(tolerance=0.1, angular_tolerance=0.3)
        _cache[name] = np.array([(p.X, p.Y, p.Z) for p in v])[np.array(t)]
    return _cache[name]


def tint(name):
    if name in c.COLOUR:
        return YELLOW if c.COLOUR[name] == "yellow" else BLACK
    if name.startswith("Port_"):
        return (165, 170, 172)
    if name.startswith("Keystone"):
        return (235, 235, 235)
    if name.startswith("Plug"):
        return (200, 70, 60)
    return TINTS.get(name, (170, 170, 170))


def render(objects, az, el, file, size=(1500, 1050), ss=2, fit=None):
    """objects = [(triangles, colour)]. az: turn around Z from the front; el: camera elevation (degrees).
    fit = (scale in px/mm, centre (x, y, z) in mm): same framing for every frame of an animation.
    file = None: returns the image instead of saving it."""
    a, e = np.radians(az), np.radians(el)
    d = np.array([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)])       # towards the camera
    r = np.array([np.cos(a), np.sin(a), 0.0])
    u = np.cross(d, r)
    light = d + 0.55 * u - 0.45 * r
    light /= np.linalg.norm(light)
    W, H = size[0] * ss, size[1] * ss
    if fit:
        sc, centre = fit[0] * ss, np.array(fit[1])
        ox, oy = W / 2 - sc * (centre @ r), H / 2 + sc * (centre @ u)
    else:
        every = np.concatenate([t for t, _ in objects])
        px, py = every @ r, every @ u
        sc = min((W * 0.92) / (px.max() - px.min()), (H * 0.92) / (py.max() - py.min()))
        ox = W / 2 - sc * (px.max() + px.min()) / 2
        oy = H / 2 + sc * (py.max() + py.min()) / 2
    zbuf = np.full((H, W), -1e9)
    img = np.empty((H, W, 3), dtype=np.float32)
    img[:] = (247, 247, 244)
    idbuf = np.zeros((H, W), dtype=np.int32)
    nbuf = np.zeros((H, W, 3), dtype=np.float32)
    for k, (tri, col) in enumerate(objects, 1):
        X = tri @ r * sc + ox
        Y = oy - tri @ u * sc
        Z = tri @ d
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        ln = np.linalg.norm(n, axis=1)
        ok = ln > 1e-9
        n[ok] /= ln[ok, None]
        shade = 0.42 + 0.58 * np.abs(n @ light)
        col = np.array(col, dtype=np.float32)
        for i in np.nonzero(ok)[0]:
            x, y, z = X[i], Y[i], Z[i]
            x0, x1 = max(int(np.floor(x.min())), 0), min(int(np.ceil(x.max())), W - 1)
            y0, y1 = max(int(np.floor(y.min())), 0), min(int(np.ceil(y.max())), H - 1)
            if x0 > x1 or y0 > y1:
                continue
            den = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
            if abs(den) < 1e-9:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            l1 = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / den
            l2 = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / den
            l3 = 1 - l1 - l2
            zz = l1 * z[0] + l2 * z[1] + l3 * z[2]
            zone = zbuf[y0:y1 + 1, x0:x1 + 1]
            m = (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6) & (zz > zone)
            if m.any():
                zone[m] = zz[m]
                img[y0:y1 + 1, x0:x1 + 1][m] = col * shade[i]
                idbuf[y0:y1 + 1, x0:x1 + 1][m] = k
                nbuf[y0:y1 + 1, x0:x1 + 1][m] = n[i] * (1 if n[i] @ d >= 0 else -1)
    # lines: change of object, depth jump or sharp edge
    line = np.zeros((H, W), dtype=bool)
    for dy, dx in ((0, 1), (1, 0)):
        A = (slice(0, H - dy), slice(0, W - dx))
        B = (slice(dy, H), slice(dx, W))
        t = (idbuf[A] != idbuf[B]) | (np.abs(zbuf[A] - zbuf[B]) > 2.0) | ((nbuf[A] * nbuf[B]).sum(axis=2) < 0.75)
        t &= (idbuf[A] > 0) | (idbuf[B] > 0)
        line[A] |= t
    img[line] = img[line] * 0.25
    out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize(size, Image.LANCZOS)
    if file is None:
        return out
    out.save(OUTPUT / file)
    print("  ", file)


def scene(names, offset=None, flipped=False):
    """List of (triangles, colour). offset = {name or prefix: (dx, dy, dz)}; flipped: console resting on its roof."""
    objects = []
    for name in names:
        tri = mesh(name)
        for pref, v in (offset or {}).items():
            if name.startswith(pref):
                tri = tri + np.array(v)
        if flipped:
            tri = tri * np.array([1, -1, -1])
        objects.append((tri, tint(name)))
    return objects


# roof decorations: the black patterns (merged plate), or the separate two-colour plate
TOP_DECOR = [n for n in c.parts if n.startswith(("Top_", "Top_plate_"))]
TOP = ["Top"] + (TOP_DECOR if MERGED_PLATE else [])
SHELL = ["Bottom", "Top", *TOP_DECOR, "Power_ring_black", "Power_cap_yellow",
         "Power_cap_black"] + [n for n in c.parts if n.startswith("ScenePanel")]
BOARD = ["Board", "Cooler", "RAM", "PicoPSU", "ATX24", "P4", "Chipset", "Risers", "SATA"] + [n for n in COMP if n.startswith("Port_")]
LOWER_FRONT = ["Keystone_1", "Keystone_2", "Jack_12V"]
OPERATORS = ["SN_Operator", "GB_Operator"]
SUPPORTS = ["Support_SN_and_SSD", "Support_GB_and_hub", "SSD", "Hub"]
FRONT_DECOR = ["Power_ring_black", "Power_cap_yellow", "Power_cap_black"] + [n for n in c.parts if n.startswith("ScenePanel")]

if __name__ == "__main__":
    print("Images ->", OUTPUT)
    render(scene(SHELL + LOWER_FRONT[:2]), -28, 24, "view_closed.png")
    render(scene(SHELL + LOWER_FRONT), 152, 24, "view_back.png")
    render(scene(SHELL + LOWER_FRONT[:2]), -20, 68, "view_top.png")
    render(scene(["Bottom"] + BOARD + LOWER_FRONT + OPERATORS + SUPPORTS + ["Power_button"]), -28, 42, "view_without_top.png")
    render(scene(TOP, flipped=True), -28, 48, "view_top_flipped.png")
    render(scene(["Bottom"]), -28, 50, "step1.png")
    render(scene(["Bottom"] + BOARD), -28, 50, "step2.png")
    render(scene(["Bottom"] + BOARD + LOWER_FRONT + ["Plug_HOTNOW_1", "Plug_HOTNOW_2"]), -28, 50, "step3.png")
    render(scene(TOP + ["Power_button"] + FRONT_DECOR, flipped=True), -28, 48, "step4.png")
    render(scene(TOP + ["Power_button"] + OPERATORS + ["Plug_USBC_SN_R", "Plug_USBC_GB_R"], flipped=True), -28, 48, "step5.png")
    render(scene(TOP + ["Power_button"] + OPERATORS + SUPPORTS, flipped=True,
                 offset={"Support_SN": (0, 0, -30), "SSD": (0, 0, -30), "Support_GB": (0, 0, -30), "Hub": (0, 0, -30)}),
           -28, 48, "step6.png")
    render(scene(["Bottom"] + BOARD + LOWER_FRONT + TOP + OPERATORS + SUPPORTS, offset={"Top": (0, 0, 75), "SN_": (0, 0, 75),
                 "GB_": (0, 0, 75), "Support": (0, 0, 75), "SSD": (0, 0, 75), "Hub": (0, 0, 75)}), -28, 22, "step7.png")
    if not MERGED_PLATE:                                   # fitting the separate plate
        render(scene(SHELL + LOWER_FRONT[:2], offset={"Top_plate": (0, 0, 35), "ScenePanel": (0, -35, 0),
                     "Power_ring": (0, -22, 0), "Power_cap": (0, -34, 0)}), -28, 30, "step8.png")
    render(scene(["Bottom"], flipped=True), -28, 50, "bottom_from_below.png")

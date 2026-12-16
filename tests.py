"""Automated tests of the final model (after every operation). Run: python tests.py
Output: one line per check, then the summary. Exit code 1 if a check fails.
"""
import struct
import sys
from itertools import combinations
from pathlib import Path

import numpy as np
from build123d import Cylinder, Pos, Rot

import console as c
from components import components
from parameters import *

EPS = 1.0            # mm3: below this, two volumes only touch along a face
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(f"{'OK    ' if ok else 'FAIL  '} {name}{': ' + detail if detail else ''}")


def common(a, b):
    """Volume shared by two solids (0 if their bounding boxes don't overlap)."""
    ba, bb = a.bounding_box(), b.bounding_box()
    if (ba.max.X <= bb.min.X or bb.max.X <= ba.min.X or ba.max.Y <= bb.min.Y or bb.max.Y <= ba.min.Y
            or ba.max.Z <= bb.min.Z or bb.max.Z <= ba.min.Z):
        return 0.0
    try:
        return (a & b).volume
    except Exception:
        return 0.0


def tube(x, y, z0, z1, d_in, d_out):
    return c.cyl_z(x, y, z0, d_out, z1 - z0) - c.cyl_z(x, y, z0 - 1, d_in, z1 - z0 + 2)


P = c.parts
SHELL = {n: P[n] for n in ("Bottom", "Top", "Support_SN_and_SSD", "Support_GB_and_hub")}
COMP = components()
ROOF_AND_PLATE = [n for n in P if n == "Top" or n.startswith(("Top_", "Top_plate_"))]

# ------------------------------------------------------------------ 1. hardware / printed part collisions
print("\n--- 1. Collisions between the hardware and the printed parts")
for name, (vol, cat) in COMP.items():
    hits = [(pn, common(vol, p)) for pn, p in SHELL.items()]
    hits = [(pn, v) for pn, v in hits if v > EPS]
    check(f"{name} touches no part", not hits, ", ".join(f"{pn} {v:.0f} mm3" for pn, v in hits))

# ------------------------------------------------------------------ 2. hardware / hardware collisions, room for plugs
print("\n--- 2. Collisions between components, room for plugs and cables")
# only one of the two USB-C plug positions is used (depending on how the Operator sits): they don't conflict
ignore = {frozenset(("Plug_USBC_SN_L", "Plug_USBC_SN_R")), frozenset(("Plug_USBC_GB_L", "Plug_USBC_GB_R"))}
bad = []
for (na, (va, _)), (nb, (vb, _)) in combinations(COMP.items(), 2):
    if frozenset((na, nb)) in ignore:
        continue
    v = common(va, vb)
    if v > EPS:
        bad.append(f"{na} / {nb} {v:.0f} mm3")
check("no component touches another", not bad, "; ".join(bad))
plugs = [n for n, (_, cat) in COMP.items() if cat == "plug"]
check(f"{len(plugs)} plug spaces clear", not any(n in m for m in bad for n in plugs), ", ".join(plugs))

# useful vertical clearances
zc = Z_PCB_TOP
clearances = {"PicoPSU under the SN plate": c.Z_SUP_SN - (zc + PICOPSU["h"]),
              "RAM under the SSD": (c.Z_SUP_SN - SSD[2] - 0.5) - (zc + RAM["h"]),
              "cooler under the SN plate": c.Z_SUP_SN - (zc + COOLER_H),
              "cooler under the ceiling": Z_CEILING - (zc + COOLER_H),
              "risers under the hub": (c.Z_SUP_GB - HUB[2]) - (zc + RISERS["h"]),
              "chipset under the keystone sockets": (KEYSTONE["z"] - 10.4) - (zc + CHIPSET["h"]),
              "PS/2 port under the split": Z_SPLIT - (zc + REAR_PORTS["PS2"][2] + PORT_GAP)}
for name, v in clearances.items():
    check(f"clearance {name}", v >= 2.0, f"{v:.1f} mm")

# ------------------------------------------------------------------ 3. screw and insert alignment
print("\n--- 3. Screws and inserts (checked on the final geometry)")


def pair(name, x, y, screw_part, z_head, insert_part, z_insert, direction=1):
    """M3 screw along Z at (x, y). Head bearing at z_head on screw_part, insert from z_insert into insert_part.
    direction = +1: the screw goes up."""
    a, b = sorted((z_head, z_insert + direction * INSERT_DEPTH))
    shank = c.cyl_z(x, y, a + 0.05, 3.0, b - a - 0.1)
    clear = common(shank, SHELL[screw_part]) < 0.5 and common(shank, SHELL[insert_part]) < 0.5
    za, zb = sorted((z_head, z_head + direction * 1.5))
    seat = tube(x, y, za, zb, SCREW_D + 0.3, HEAD_D - 0.4)                      # material under the head
    r_seat = common(seat, SHELL[screw_part]) / seat.volume
    za, zb = sorted((z_insert + direction * 0.5, z_insert + direction * (INSERT_DEPTH - 1)))
    pocket = c.cyl_z(x, y, za, INSERT_D - 0.3, zb - za)                          # insert hole really empty
    wall = tube(x, y, za, zb, INSERT_D + 0.2, INSERT_D + 2.4)                    # 1.2 mm of material around
    r_wall = common(wall, SHELL[insert_part]) / wall.volume
    ok = clear and r_seat > 0.9 and common(pocket, SHELL[insert_part]) < 0.5 and r_wall > 0.9
    check(name, ok, f"path {'clear' if clear else 'BLOCKED'}, seat {r_seat:.0%}, material around the insert {r_wall:.0%}")


for i, (x, y) in enumerate(COLUMNS):
    pair(f"closing {i + 1} ({x:.1f}; {y:.1f})", x, y, "Bottom", Z_SCREW_HEAD, "Top", Z_BOSS)
    head = c.cyl_z(x, y, Z_BOTTOM - 0.5, HEAD_D - 0.4, Z_SCREW_HEAD - Z_BOTTOM)
    check(f"closing {i + 1}: head well open under the bottom", common(head, P["Bottom"]) < 0.5)
for i, (x, y) in enumerate(c.BOSS_SN):
    pair(f"SN plate {i + 1} ({x:.1f}; {y:.1f})", x, y, "Support_SN_and_SSD", c.Z_SUP_SN, "Top", Z_SN_BOTTOM)
for i, (x, y) in enumerate(c.BOSS_GB):
    pair(f"GB plate {i + 1} ({x:.1f}; {y:.1f})", x, y, "Support_GB_and_hub", c.Z_SUP_GB, "Top", Z_GB_BOTTOM)
for i, (u, v) in enumerate(BOARD_HOLES):                    # board: screw from above, insert in the standoff
    x, y = board(u, v)
    pocket = c.cyl_z(x, y, Z_PCB - 5.5, INSERT_D - 0.3, 5.4)
    wall = tube(x, y, Z_PCB - 4.5, Z_PCB - 0.1, INSERT_D + 0.2, 7.6)
    r = common(wall, P["Bottom"]) / wall.volume
    above = c.cyl_z(x, y, Z_PCB + 0.05, 9, 30)
    ok = common(pocket, P["Bottom"]) < 0.5 and r > 0.9 and common(above, P["Bottom"]) < 0.5
    check(f"board standoff {i + 1} (u {u}; v {v})", ok, f"material around the insert {r:.0%}, top at z {Z_PCB}")

# ------------------------------------------------------------------ 4. cut-outs on the final model
print("\n--- 4. Cut-outs checked on the final model")


def rect_cutout(name, part, x, z, w, h, y0, y1, tol=0.2):
    """The cut-out lets w x h through, but not (w + 2 tol) x (h + 2 tol)."""
    through = c.bx(x - w / 2 + 0.02, x + w / 2 - 0.02, y0, y1, z - h / 2 + 0.02, z + h / 2 - 0.02)
    big = c.bx(x - w / 2 - tol, x + w / 2 + tol, y0, y1, z - h / 2 - tol, z + h / 2 + tol)
    frame = big - through
    r = common(frame, part) / frame.volume
    check(name, common(through, part) < 0.3 and r > 0.9, f"{w} x {h} clear, edges {r:.0%} solid")


k = KEYSTONE
for i, kx in enumerate(k["x"]):
    rect_cutout(f"keystone {i + 1}: cut-out {k['w']} x {k['h']}", P["Bottom"], kx, k["z"], k["w"], k["h"],
                Y_FRONT + 0.1, Y_FRONT + k["wall"] - 0.1)
    behind = c.bx(kx - 10.5, kx + 10.5, Y_FRONT + k["wall"] + 0.05, Y_IN_FRONT, k["z"] - 10.5, k["z"] + 10.5)
    check(f"keystone {i + 1}: {k['wall']} mm wall, clip clear behind", common(behind, P["Bottom"]) < 0.5)
    check(f"keystone {i + 1}: entirely in the bottom", k["z"] + 11 < Z_SPLIT)


def round_cutout(name, part, x, z, d, y0, y1):
    through = c.cyl_y(x, (y0 + y1) / 2, z, d - 0.05, y1 - y0)
    edge = c.cyl_y(x, (y0 + y1) / 2, z, d + 0.6, y1 - y0) - c.cyl_y(x, (y0 + y1) / 2, z, d + 0.05, y1 - y0 + 2)
    r = common(edge, part) / edge.volume
    check(name, common(through, part) < 0.3 and r > 0.9, f"{d} mm clear, edge {r:.0%} solid")


round_cutout("power button: hole", P["Top"], POWER[0], POWER[1], POWER_HOLE_D, Y_FRONT + 1.6, Y_IN_FRONT - 0.1)
round_cutout("power button: ring recess", P["Top"], POWER[0], POWER[1], POWER_RING_D + 0.4, Y_FRONT, Y_FRONT + 1.45)
round_cutout("12 V barrel socket: hole", P["Bottom"], JACK["x"], JACK["z"], JACK["d"], Y_IN_BACK + 0.1, Y_BACK - 0.1)
for x in LEDS_X:
    round_cutout(f"LED x {x}", P["Bottom"], x, LED_Z, LED_D, Y_FRONT + 0.1, Y_IN_FRONT - 0.1)
for name, (v0, v1, hp) in REAR_PORTS.items():
    xa, xb = board(0, v0)[0], board(0, v1)[0]
    through = c.bx(xa - PORT_GAP + 0.02, xb + PORT_GAP - 0.02, Y_IN_BACK - 0.5, Y_BACK + 0.5,
                   Z_PCB_TOP - PORT_GAP + 0.02, Z_PCB_TOP + hp + PORT_GAP - 0.02)
    check(f"port {name}: cut-out with {PORT_GAP} mm clearance", common(through, P["Bottom"]) < 0.3,
          f"x {xa - PORT_GAP:.1f} to {xb + PORT_GAP:.1f}, z {Z_PCB_TOP - PORT_GAP:.1f} to {Z_PCB_TOP + hp + PORT_GAP:.1f}")
for name, (fx, fy, fl, fp) in c.SLOTS.items():
    through = c.bx(fx - fl / 2 + 0.02, fx + fl / 2 - 0.02, fy - fp / 2 + 0.02, fy + fp / 2 - 0.02, Z_CEILING - 0.5, Z_TOP + 0.5)
    v = sum(common(through, P[n]) for n in ROOF_AND_PLATE)
    check(f"slot {name} {fl} x {fp} open through the roof and the plate", v < 0.3)
pan = c.bx(PANEL_X[0], PANEL_X[1], Y_FRONT - 0.5, Y_FRONT + PANEL_T - 0.02, Z_SPLIT + 0.02, Z_SPLIT + PANEL_H)
check("decorative panel recess clear", common(pan, P["Top"]) < 0.5)
back = c.bx(PANEL_X[0], PANEL_X[1], Y_FRONT + PANEL_T + 0.05, Y_FRONT + PANEL_T + 1.0, Z_SPLIT + 0.1, Z_SPLIT + 3)
check("back of the recess solid down to the line (behind the panel)", common(back, P["Top"]) / back.volume > 0.95)
if "ScenePanel_yellow" in P:
    v = common(P["ScenePanel_yellow"], P["Top"]) + common(P["ScenePanel_black"], P["Top"])
    check("decorative panel: fits its recess", v < EPS, f"{v:.1f} mm3")

# ------------------------------------------------------------------ 5. the two halves and the added parts
print("\n--- 5. Fit")
v = common(P["Bottom"], P["Top"])
check("bottom and top don't intersect", v < EPS, f"{v:.2f} mm3")
lip = c.ring(LIP_T - 0.05, 1.5 + LIP_T, Z_SPLIT + 0.2, Z_SPLIT + LIP_H - 0.1)
check("rabbet lip present all around the bottom", common(lip, P["Bottom"]) / lip.volume > 0.97)
for a, b in (("Support_SN_and_SSD", "Top"), ("Support_GB_and_hub", "Top"), ("Support_SN_and_SSD", "Bottom"),
             ("Support_GB_and_hub", "Bottom"), (ROOF_AND_PLATE[1], "Top"), ("Power_ring_black", "Top"),
             ("Support_SN_and_SSD", "Support_GB_and_hub")):
    v = common(P[a], P[b])
    check(f"{a} / {b}: no collision", v < EPS, f"{v:.2f} mm3")
if MERGED_PLATE:
    # 0.6 mm slice across the former joint, without the edge or the slots: it must be entirely yellow
    def slice_(z0, z1, margin):
        t = c.rrect(-X_OUT + margin, X_OUT - margin, Y_FRONT + margin, Y_BACK - margin, OUTER_FILLET - 1, z0, z1)
        for (fx, fy, fl, fp) in c.SLOTS.values():
            t = t - c.bx(fx - fl / 2 - 0.9, fx + fl / 2 + 0.9, fy - fp / 2 - 0.9, fy + fp / 2 + 0.9, z0 - 1, z1 + 1)
        return t

    t = slice_(Z_ROOF - 0.3, Z_ROOF + 0.3, 1.0)
    r = common(t, P["Top"]) / t.volume
    check("merged plate: no void at the former joint", r > 0.99999, f"{r:.3%} solid")
    for (x, y) in PLATE_PINS:
        pin = c.cyl_z(x, y, Z_CEILING + 0.05, PIN_HOLE, ROOF + 1.0)
        r = common(pin, P["Top"]) / pin.volume
        check(f"merged plate: former pin hole ({x}; {y}) filled", r > 0.9999, f"{r:.2%}")
    t = slice_(Z_TOP - BLACK_DEPTH - 0.4, Z_TOP - 0.01, 1.0)
    vy, vb = common(t, P["Top"]), common(t, P["Top_black"])
    check("merged plate: visible face with no void between yellow and black", abs(vy + vb - t.volume) < 0.5,
          f"yellow {vy:.0f} + black {vb:.0f} = {vy + vb:.0f} mm3 out of {t.volume:.0f}")
    bb = P["Top"].bounding_box()
    check("merged plate: height of the top", abs(bb.max.Z - Z_TOP) < 1e-3 and abs(bb.min.Z - Z_SPLIT) < 1e-3,
          f"z {bb.min.Z:.1f} to {bb.max.Z:.1f}, i.e. {bb.size.Z:.1f} mm")
for (x, y) in c.PINS:
    pin = c.cyl_z(x, y, Z_CEILING + 0.1, PIN_HOLE - 0.2, ROOF + 0.8)
    check(f"plate pin ({x}; {y}): roof and plate holes aligned",
          common(pin, P["Top"]) < 0.1 and common(pin, P["Top_plate_yellow"]) < 0.1 and common(pin, P["Top_plate_black"]) < 0.1)

# ------------------------------------------------------------------ 6. P1S printable area
print("\n--- 6. Printable area (238 x 256 or 256 x 228, minus a 2 mm margin)")


def fits(dx, dy):
    return any((dx <= zx and dy <= zy) for zx, zy in P1S_ZONES)


for name, p in {**P, **c.coupons}.items():
    bb = p.bounding_box()
    d = sorted([bb.size.X, bb.size.Y, bb.size.Z], reverse=True)
    if name in ("Bottom", "Top", "Top_plate_yellow"):                # printed flat, X and Y fixed
        dx, dy = bb.size.X, bb.size.Y
    else:
        dx, dy = d[0], d[1]
    ok = fits(dx, dy) or fits(dy, dx)
    check(f"{name} fits on the bed", ok and d[2] <= 250, f"{dx:.1f} x {dy:.1f}")
check("case in 2 single-piece parts",
      len(P["Bottom"].solids()) == 1 and len(P["Top"].solids()) == 1,
      f"bottom {len(P['Bottom'].solids())} solid, top {len(P['Top'].solids())} solid")

# ------------------------------------------------------------------ 7. exported STL files
print("\n--- 7. Exported STL files")


def read_stl(path):
    data = path.read_bytes()
    n = struct.unpack("<I", data[80:84])[0]
    if len(data) != 84 + 50 * n:
        raise ValueError("STL is not binary")
    a = np.frombuffer(data, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), count=n, offset=84)
    return a["v"].astype(np.float64)


def open_edges(tri):
    pts = np.round(tri.reshape(-1, 3), 3)
    _, idx = np.unique(pts, axis=0, return_inverse=True)
    f = idx.reshape(-1, 3)
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
    _, nb = np.unique(e, axis=0, return_counts=True)
    return int((nb != 2).sum())


def crossings(tri, x, y, z0, z1):
    """Number of triangles crossed by the vertical line (x, y) between z0 and z1."""
    a, b, cc = tri[:, 0], tri[:, 1], tri[:, 2]
    d = (b[:, 1] - cc[:, 1]) * (a[:, 0] - cc[:, 0]) + (cc[:, 0] - b[:, 0]) * (a[:, 1] - cc[:, 1])
    ok = np.abs(d) > 1e-9
    d = np.where(ok, d, 1)
    l1 = ((b[:, 1] - cc[:, 1]) * (x - cc[:, 0]) + (cc[:, 0] - b[:, 0]) * (y - cc[:, 1])) / d
    l2 = ((cc[:, 1] - a[:, 1]) * (x - cc[:, 0]) + (a[:, 0] - cc[:, 0]) * (y - cc[:, 1])) / d
    l3 = 1 - l1 - l2
    inside = ok & (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
    z = l1 * a[:, 2] + l2 * b[:, 2] + l3 * cc[:, 2]
    return int((inside & (z > z0) & (z < z1)).sum())


STL = {}
for name in list(P) + list(c.coupons):
    path = c.EXPORT / f"{name}.stl"
    if not path.exists():
        check(f"{name}.stl exists", False, "run python console.py")
        continue
    tri = read_stl(path)
    STL[name] = tri
    bb = P.get(name, c.coupons.get(name)).bounding_box()
    size = tri.reshape(-1, 3).max(axis=0) - tri.reshape(-1, 3).min(axis=0)
    up_to_date = np.allclose(size, [bb.size.X, bb.size.Y, bb.size.Z], atol=0.15)
    n_open = open_edges(tri)
    check(f"{name}.stl up to date and watertight", up_to_date and n_open == 0, f"{len(tri)} triangles, {n_open} open edge(s)")

if "Bottom" in STL and "Top" in STL:
    for i, (x, y) in enumerate(COLUMNS):
        n1 = crossings(STL["Bottom"], x, y, Z_BOTTOM - 1, Z_SPLIT + LIP_H + 1)
        n2 = crossings(STL["Top"], x, y, Z_BOSS - 1, Z_BOSS + INSERT_DEPTH - 0.5)
        check(f"STL: closing screw hole {i + 1} open in the bottom and the top", n1 == 0 and n2 == 0)
    for i, (u, v) in enumerate(BOARD_HOLES):
        x, y = board(u, v)
        n = crossings(STL["Bottom"], x, y, Z_PCB - 5.5, Z_PCB + 5)
        check(f"STL: insert hole of standoff {i + 1} open", n == 0)
    for name, pts, zb in (("SN", c.BOSS_SN, Z_SN_BOTTOM), ("GB", c.BOSS_GB, Z_GB_BOTTOM)):
        for i, (x, y) in enumerate(pts):
            n = crossings(STL["Top"], x, y, zb - 1, zb + INSERT_DEPTH - 0.5)
            key = "Support_SN_and_SSD" if name == "SN" else "Support_GB_and_hub"
            n += crossings(STL[key], x, y, zb - SUPPORT_T - 1, zb + 1) if key in STL else 1
            check(f"STL: screw hole {i + 1} of the {name} plate open (plate and boss)", n == 0)

# ------------------------------------------------------------------ summary
failures = [r for r in results if not r[1]]
print(f"\n=== {len(results) - len(failures)} of {len(results)} checks passed ===")
for name, _, detail in failures:
    print("FAIL:", name, "->", detail)
sys.exit(1 if failures else 0)

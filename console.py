"""Retrotendo v2: two-part case (black bottom, yellow top) for a Bambu Lab P1S. build123d model.

Run:  python console.py          -> Export/*.stl + Export/Retrotendo_v2_assembly.step
Dimensions are in parameters.py, reference volumes of the hardware in components.py.
"""
import sys
from pathlib import Path

from build123d import (Align, Axis, Box, Compound, Cylinder, Face, Plane, Polygon, Pos, Rectangle,
                       RectangleRounded, Rot, Wire, chamfer, export_step, export_stl, extrude, offset, scale)

from parameters import *

HERE = Path(__file__).parent
EXPORT = HERE / "Export"
EXPORT.mkdir(exist_ok=True)
MIN3 = (Align.MIN, Align.MIN, Align.MIN)
BOTTOM_C = (Align.CENTER, Align.CENTER, Align.MIN)


# ------------------------------------------------------------------ tools
def bx(x0, x1, y0, y1, z0, z1):
    """Box defined by its bounds."""
    return Pos(min(x0, x1), min(y0, y1), min(z0, z1)) * Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), align=MIN3)


def union(shapes):
    shapes = list(shapes)
    return shapes[0].fuse(*shapes[1:]).clean() if len(shapes) > 1 else shapes[0]


def cyl_z(x, y, z0, d, h):
    return Pos(x, y, z0) * Cylinder(d / 2, h, align=BOTTOM_C)


def cyl_y(x, y, z, d, length):
    """Cylinder along Y, centred on y."""
    return Pos(x, y, z) * Rot(X=90) * Cylinder(d / 2, length)


def rrect(x0, x1, y0, y1, r, z0, z1):
    """Box with rounded vertical corners."""
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, z0) * extrude(RectangleRounded(x1 - x0, y1 - y0, r), amount=z1 - z0)


def profile_y(points_xz, y0, y1):
    """Extrusion along Y of a profile given in (x, z)."""
    plane = Plane(origin=(0, y0, 0), x_dir=(1, 0, 0), z_dir=(0, 1, 0))      # local y = -Z
    return extrude(plane * Polygon(*[(x, -z) for x, z in points_xz], align=None), amount=y1 - y0, dir=(0, 1, 0))


def polygon_z(points, z0, z1):
    return Pos(0, 0, z0) * extrude(Polygon(*points, align=None), amount=z1 - z0, dir=(0, 0, 1))


FRONT_PLANE = lambda x, z: Plane(origin=(x, Y_FRONT, z), x_dir=(1, 0, 0), z_dir=(0, -1, 0))   # local y = Z

# ------------------------------------------------------------------ derived positions (also used by the tests)
SN_X, SN_Y = SN_XY
GB_X, GB_Y = GB_XY
SLOTS = {"SN": (SN_X + SLOT_OFFSET["SN"][0], SN_Y + SLOT_OFFSET["SN"][1], *SLOT_SN),
         "GB": (GB_X + SLOT_OFFSET["GB"][0], GB_Y + SLOT_OFFSET["GB"][1], *SLOT_GB)}


def cradle_bounds(cx, cy, dims):
    """Bounds (x0, x1, y0, y1) of the cavity and of the outside of a cradle."""
    ix, iy = dims[0] / 2 + OP_GAP, dims[1] / 2 + OP_GAP
    cav = (cx - ix, cx + ix, cy - iy, cy + iy)
    out = (cav[0] - CRADLE_WALL, cav[1] + CRADLE_WALL, cav[2] - CRADLE_WALL, cav[3] + CRADLE_WALL)
    return cav, out


SN_CAV, SN_OUT = cradle_bounds(SN_X, SN_Y, SN)
GB_CAV, GB_OUT = cradle_bounds(GB_X, GB_Y, GB)
# bosses of the support plates: (x, y) of the centre of each insert
BOSS_SN = [(x, SN_Y + dy) for x in (SN_OUT[0] - 2.0, SN_OUT[1] + BOSS_L / 2) for dy in BOSS_SN_Y]
BOSS_GB = [(x, GB_Y + dy) for x in (GB_OUT[0] - BOSS_L / 2, GB_OUT[1] + BOSS_L / 2) for dy in BOSS_GB_Y]
# USB-C sockets: x of the two possible positions (the Operator can sit either way round)
USBC_X = {"SN": (SN_X - SN[0] / 2 + USBC["SN"]["dist"], SN_X + SN[0] / 2 - USBC["SN"]["dist"]),
          "GB": (GB_X - GB[0] / 2 + USBC["GB"]["dist"], GB_X + GB[0] / 2 - USBC["GB"]["dist"])}
USBC_Z = {"SN": Z_SN_BOTTOM + USBC["SN"]["z"], "GB": Z_GB_BOTTOM + USBC["GB"]["z"]}
SSD_Y = SN_Y
Z_SUP_SN = Z_SN_BOTTOM - SUPPORT_T        # underside of the SN support plate
Z_SUP_GB = Z_GB_BOTTOM - SUPPORT_T
PINS = [] if MERGED_PLATE else PLATE_PINS            # no pins when the plate and the top are a single part


# ------------------------------------------------------------------ raw shell
def raw_shell():
    out = rrect(-X_OUT, X_OUT, Y_FRONT, Y_BACK, OUTER_FILLET, Z_BOTTOM, Z_ROOF)
    try:                                                   # small chamfer under the console
        out = chamfer(out.edges().group_by(Axis.Z)[0], 1.0)
    except Exception:
        pass
    cav = rrect(-X_IN, X_IN, Y_IN_FRONT, Y_IN_BACK, 1.5, Z_FLOOR, Z_CEILING)
    return out - cav


def ring(margin, r, z0, z1, inset=0.0):
    """Ring following the inner wall: from the inner face (moved in by `inset`) to +margin into the wall."""
    outside = rrect(-X_IN - margin, X_IN + margin, Y_IN_FRONT - margin, Y_IN_BACK + margin, r, z0, z1)
    inside = rrect(-X_IN + inset, X_IN - inset, Y_IN_FRONT + inset, Y_IN_BACK - inset, 1.5 if not inset else 1.0,
                   z0 - 1, z1 + 1)
    return outside - inside


# ------------------------------------------------------------------ BOTTOM (black)
def make_bottom(shell):
    p = shell & bx(-500, 500, -500, 500, -10, Z_SPLIT)
    adds = [ring(LIP_T, 1.5 + LIP_T, Z_SPLIT - 0.01, Z_SPLIT + LIP_H)]                      # rabbet lip
    for (u, v) in BOARD_HOLES:                                                             # board standoffs
        x, y = board(u, v)
        adds.append(cyl_z(x, y, Z_FLOOR - 0.2, 8, STANDOFF_H + 0.2))
    for (x, y) in COLUMNS:                                                                 # closing columns
        s = 1 if x > 0 else -1
        adds.append(bx(s * COL_X_IN, s * (X_IN + 0.3), y - COL_W / 2, y + COL_W / 2,
                       Z_FLOOR - 0.2, Z_SPLIT + LIP_H))
    p = p + union(adds)

    holes = []
    for (u, v) in BOARD_HOLES:                                                             # M3 inserts of the standoffs
        x, y = board(u, v)
        holes.append(cyl_z(x, y, Z_PCB - 6.2, INSERT_D, 7))
    for (x, y) in COLUMNS:                                                                 # M3 screws from below
        holes.append(cyl_z(x, y, Z_BOTTOM - 1, HEAD_D, Z_SCREW_HEAD - Z_BOTTOM + 1))
        r = SCREW_D / 2                                                                # 1st layer of the seat: 2 straight bridges
        holes.append(cyl_z(x, y, Z_SCREW_HEAD - 0.5, HEAD_D, LAYER + 0.5)
                     & bx(x - r, x + r, y - HEAD_D, y + HEAD_D, Z_SCREW_HEAD - 1, Z_SCREW_HEAD + 1))
        holes.append(bx(x - r, x + r, y - r, y + r, Z_SCREW_HEAD - 0.5, Z_SCREW_HEAD + 2 * LAYER))     # 2nd layer: a square
        holes.append(cyl_z(x, y, Z_SCREW_HEAD - 0.5, SCREW_D, 20))                     # then the round hole
    k = KEYSTONE                                                                           # keystone sockets
    for kx in k["x"]:
        holes.append(bx(kx - k["w"] / 2, kx + k["w"] / 2, Y_FRONT - 1, Y_IN_FRONT + 1,
                        k["z"] - k["h"] / 2, k["z"] + k["h"] / 2))
        holes.append(bx(kx - 11, kx + 11, Y_FRONT + k["wall"], Y_IN_FRONT + 0.5, k["z"] - 11, k["z"] + 11))
    for x in LEDS_X:
        holes.append(cyl_y(x, Y_FRONT + FRONT_WALL / 2, LED_Z, LED_D, FRONT_WALL + 2))
    for (v0, v1, hp) in REAR_PORTS.values():                                               # one cut-out per port
        xa, xb = board(0, v0)[0], board(0, v1)[0]
        z0, z1 = Z_PCB_TOP - PORT_GAP, Z_PCB_TOP + hp + PORT_GAP
        holes.append(bx(xa - PORT_GAP, xb + PORT_GAP, Y_IN_BACK - 1, Y_BACK + 1, z0, z1))
        d = PLUG_RELIEF                                                                    # room for the moulded plug
        holes.append(bx(xa - d, xb + d, Y_BACK - PLUG_RELIEF_DEPTH, Y_BACK + 1, z0 - d + 1, z1 + d - 1))
    holes.append(cyl_y(JACK["x"], Y_BACK - WALL / 2, JACK["z"], JACK["d"], WALL + 2))     # 12 V barrel socket
    for side, ys in ((1, VENTS_LOW_RIGHT), (-1, VENTS_LOW_LEFT)):                          # low vents
        for y in ys:
            holes.append(bx(side * (X_OUT - 5), side * (X_OUT + 1), y - VENT_L / 2, y + VENT_L / 2, *VENTS_LOW_Z))
    for (x, y) in FEET:                                                                    # recesses for the feet
        holes.append(cyl_z(x, y, Z_BOTTOM - 1, 10.3, 2.0))
    return p - union(holes)


# ------------------------------------------------------------------ TOP (yellow)
def cradle(cav, out, z_low, against_front=False):
    y0 = Y_IN_FRONT - 0.3 if against_front else out[2]
    return bx(out[0], out[1], y0, out[3], z_low, Z_CEILING + 0.3) - bx(cav[0], cav[1], cav[2], cav[3], 0, 200)


def make_top(shell):
    p = shell - bx(-500, 500, -500, 500, -10, Z_SPLIT)
    adds = [cradle(SN_CAV, SN_OUT, Z_SN_BOTTOM, against_front=True), cradle(GB_CAV, GB_OUT, Z_GB_BOTTOM)]
    for (x, y) in BOSS_SN:                                                                 # SN bosses
        if x < SN_X:
            adds.append(bx(-X_IN - 0.3, SN_OUT[0] + 0.3, y - BOSS_L / 2, y + BOSS_L / 2, Z_SN_BOTTOM, Z_CEILING + 0.3))
        else:
            adds.append(bx(SN_OUT[1] - 0.3, SN_OUT[1] + BOSS_L, y - BOSS_L / 2, y + BOSS_L / 2, Z_SN_BOTTOM, Z_CEILING + 0.3))
    for (x, y) in BOSS_GB:
        adds.append(bx(x - BOSS_L / 2 - 0.3, x + BOSS_L / 2 + 0.3, y - 4, y + 4, Z_GB_BOTTOM, Z_CEILING + 0.3))
    for (x, y) in COLUMNS:                                                                 # closing bosses
        s = 1 if x > 0 else -1
        zb, zh = Z_BOSS, Z_BOSS + BOSS_H
        w = X_IN + 0.3 - COL_X_IN
        adds.append(profile_y([(s * (X_IN + 0.3), zb), (s * COL_X_IN, zb), (s * COL_X_IN, zh),
                               (s * (X_IN + 0.3), zh + w)], y - COL_W / 2, y + COL_W / 2))
    p = p + union(adds)

    holes = [ring(LIP_T + LIP_GAP, 1.5 + LIP_T + LIP_GAP, Z_SPLIT - 1, Z_BOSS, inset=0.5)]   # rabbet
    for name, (fx, fy, fl, fp) in SLOTS.items():                                           # cartridge slots
        holes.append(bx(fx - fl / 2, fx + fl / 2, fy - fp / 2, fy + fp / 2, Z_CEILING - 1, Z_ROOF + 1))
    for (x, y) in BOSS_SN:                                                                 # inserts of the support plates
        holes.append(cyl_z(x, y, Z_SN_BOTTOM - 1, INSERT_D, INSERT_DEPTH + 1))
    for (x, y) in BOSS_GB:
        holes.append(cyl_z(x, y, Z_GB_BOTTOM - 1, INSERT_D, INSERT_DEPTH + 1))
    for (x, y) in COLUMNS:                                                                 # closing inserts
        holes.append(cyl_z(x, y, Z_BOSS - 1, INSERT_D, INSERT_DEPTH + 1))
        holes.append(cyl_z(x, y, Z_BOSS - 1, SCREW_D, 14))
    nw, nh = USBC_NOTCH                                                                    # notches for the USB-C plugs
    for name, out, zb in (("SN", SN_OUT, Z_SN_BOTTOM), ("GB", GB_OUT, Z_GB_BOTTOM)):
        for x in USBC_X[name]:
            holes.append(bx(x - nw / 2, x + nw / 2, out[3] - CRADLE_WALL - 1, out[3] + 1,
                            zb - 1, zb + USBC[name]["z"] + nh / 2))
    # front: recess for the decorative panel (standing on the line), ring and hole of the power button
    holes.append(bx(PANEL_X[0] - 0.15, PANEL_X[1] + 0.15, Y_FRONT - 1, Y_FRONT + PANEL_T,
                    Z_SPLIT - 1, Z_SPLIT + PANEL_H + 0.15))
    px, pz = POWER
    holes.append(cyl_y(px, Y_FRONT, pz, POWER_RING_D + 0.4, 3.0))
    holes.append(cyl_y(px, Y_FRONT + FRONT_WALL / 2, pz, POWER_HOLE_D, FRONT_WALL + 2))
    for side, ys in ((1, VENTS_TOP_RIGHT), (-1, VENTS_TOP_LEFT)):                          # top vents
        for y in ys:
            holes.append(bx(side * (X_OUT - 5), side * (X_OUT + 1), y - VENT_L / 2, y + VENT_L / 2, *VENTS_TOP_Z))
    for x in VENTS_TOP_BACK:
        holes.append(bx(x - VENT_L / 2, x + VENT_L / 2, Y_BACK - 5, Y_BACK + 1, *VENTS_TOP_Z))
    for (x, y) in PINS:                                                                    # pins of the decorative plate
        holes.append(cyl_z(x, y, Z_CEILING - 1, PIN_HOLE, ROOF + 2))
    return p - union(holes)


# ------------------------------------------------------------------ support plates
def make_support_sn():
    """Plate screwed under the SN cradle. Underneath: 2 rails for the SSD, screwed through its side holes."""
    z1, z0 = Z_SN_BOTTOM, Z_SUP_SN
    p = bx(-X_IN + 0.7, SN_OUT[1] + BOSS_L, Y_IN_FRONT + 1.0, SN_OUT[3], z0, z1)
    for (x, y) in BOSS_SN:
        p = p - cyl_z(x, y, z0 - 1, SCREW_D, SUPPORT_T + 2)
    al, ap, ah = SSD
    h_r = ah + 0.5
    for sy in (-1, 1):
        yr = SSD_Y + sy * (ap / 2 + SSD_GAP + SSD_RAIL_T / 2)
        p = p + bx(SSD_X0, SSD_X0 + al, yr - SSD_RAIL_T / 2, yr + SSD_RAIL_T / 2, z0 - h_r, z0 + 0.01)
        z_t = z0 - ah + 3.0                    # side holes of a 2.5" drive: 3 mm above its bottom face
        if sy < 0:                             # rail on the front side: plain guide (no room for a screwdriver or a head)
            continue
        for x_c in (SSD_X0 + 12, SSD_X0 + al - 12):     # slots: the SSD fits either way round
            slot = Box(6, 10, SCREW_D) + Pos(-3, 0, 0) * Rot(X=90) * Cylinder(SCREW_D / 2, 10) \
                + Pos(3, 0, 0) * Rot(X=90) * Cylinder(SCREW_D / 2, 10)
            p = p - Pos(x_c, yr, z_t) * slot
    return p


def make_support_gb():
    """Plate screwed under the GB cradle. Underneath: 2 small rails to locate the hub (Velcro)."""
    z1, z0 = Z_GB_BOTTOM, Z_SUP_GB
    p = bx(GB_OUT[0] - BOSS_L, GB_OUT[1] + BOSS_L, GB_OUT[2], GB_OUT[3], z0, z1)
    for (x, y) in BOSS_GB:
        p = p - cyl_z(x, y, z0 - 1, SCREW_D, SUPPORT_T + 2)
    hl, hp, hh = HUB
    for sy in (-1, 1):
        yr = GB_Y + HUB_DY + sy * (hp / 2 + 0.25 + 0.75)
        p = p + bx(GB_X - hl / 2, GB_X + hl / 2, yr - 0.75, yr + 0.75, z0 - 4, z0 + 0.01)
    return p


# ------------------------------------------------------------------ decorative plate of the top (yellow + black)
def make_top_plate():
    base = rrect(-X_OUT, X_OUT, Y_FRONT, Y_BACK, OUTER_FILLET, Z_ROOF, Z_TOP)
    try:
        base = chamfer(base.edges().group_by(Axis.Z)[-1], 0.6)
    except Exception:
        pass
    for name, (fx, fy, fl, fp) in SLOTS.items():
        base = base - bx(fx - fl / 2, fx + fl / 2, fy - fp / 2, fy + fp / 2, Z_ROOF - 1, Z_TOP + 1)
        try:                                              # slight flare at the entrance
            base = base - Pos(fx, fy, Z_TOP - 0.8) * extrude(Rectangle(fl, fp), amount=0.85, taper=-45)
        except Exception:
            pass
    for (x, y) in PINS:
        base = base - cyl_z(x, y, Z_ROOF - 0.5, PIN_HOLE, 1.5)
    g = BIG_BOLT
    zb = Z_TOP - BLACK_DEPTH
    patterns = [bx(SN_X - PAD_SN[0] / 2, SN_X + PAD_SN[0] / 2, SN_Y - PAD_SN[1] / 2, SN_Y + PAD_SN[1] / 2, zb, Z_TOP + 1),
                bx(GB_X - PAD_GB[0] / 2, GB_X + PAD_GB[0] / 2, GB_Y - PAD_GB[1] / 2, GB_Y + PAD_GB[1] / 2, zb, Z_TOP + 1),
                polygon_z([(x * g["sx"] + g["x0"], y * g["sy"] + g["y0"]) for x, y in BOLT_PTS], zb, Z_TOP + 1)]
    black = base & union(patterns)
    return base - black, black


# ------------------------------------------------------------------ front decorative panel (v1: OpenCV contours)
def load_silhouette(height_mm):
    """Mask of the dark shape standing on the line of silhouette.png (v1 reference, read only)."""
    import numpy as np
    from PIL import Image
    img = np.asarray(Image.open(HERE / "silhouette.png").convert("L"), dtype=float)
    dark = img < 70
    full_rows = np.where(dark.mean(axis=1) > 0.9)[0]
    band_top = full_rows[0] if len(full_rows) else img.shape[0]
    mask = dark[:band_top]
    rr, cc = np.where(mask)
    mask = mask[rr.min():, cc.min():cc.max() + 1]
    px_per_mm = mask.shape[0] / height_mm
    k = int(round(THICKEN * px_per_mm))                        # thickens thin strokes
    if k > 0:
        m0 = np.pad(mask, k)
        thick = np.zeros_like(m0)
        for dy in range(-k, k + 1):
            for dx in range(-k, k + 1):
                if dx * dx + dy * dy <= k * k:
                    thick |= np.roll(np.roll(m0, dy, axis=0), dx, axis=1)
        mask = thick[k:-k, k:-k]
    if SCENE_GROUND_ONLY:                                      # keep only what touches the ground
        from scipy.ndimage import label
        labels, _ = label(mask, structure=np.ones((3, 3)))
        on_ground = set(np.unique(labels[-max(2, k + 1):])) - {0}
        mask = np.isin(labels, list(on_ground))
    return mask, px_per_mm


def silhouette_contours(height_mm):
    """Smooth contours (mm): [(outer, [holes])]. Bottom of the image at y = 0, centred in x."""
    import cv2
    import numpy as np
    mask, px_per_mm = load_silhouette(height_mm)
    h, w = mask.shape
    extend = int(round(1.0 * px_per_mm))
    mask = np.vstack([mask, np.repeat(mask[-1:], extend, axis=0)]).astype(np.float32)
    f = 6
    big = cv2.resize(mask, (w * f, (h + extend) * f), interpolation=cv2.INTER_LINEAR)
    big = cv2.GaussianBlur(big, (0, 0), sigmaX=f * 0.9)
    bin_ = (big > 0.5).astype(np.uint8)
    cs, hier = cv2.findContours(bin_, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    sc = 1 / (px_per_mm * f)
    tol = 0.02 / sc

    def mm(c):
        c = cv2.approxPolyDP(c, tol, True)[:, 0, :]
        return [((x + 0.5) * sc - w / px_per_mm / 2, h / px_per_mm - (y + 0.5) * sc) for x, y in c]
    result = []
    if hier is None:
        return result
    for i, c in enumerate(cs):
        if hier[0][i][3] != -1 or cv2.contourArea(c) * sc * sc < 0.05:
            continue
        holes, j = [], hier[0][i][2]
        while j != -1:
            if cv2.contourArea(cs[j]) * sc * sc >= 0.05:
                holes.append(mm(cs[j]))
            j = hier[0][j][0]
        outer = mm(c)
        if len(outer) >= 3:
            result.append((outer, [t for t in holes if len(t) >= 3]))
    return result


def make_panel():
    """One-piece panel: yellow plate + black scene 0.8 mm deep on the visible side."""
    sx = (PANEL_X[0] + PANEL_X[1]) / 2
    wire = lambda pts: Wire.make_polygon([(x, y, 0) for x, y in pts], close=True)
    shapes = [extrude(Face(wire(outer), [wire(t) for t in holes]), amount=1) for outer, holes in silhouette_contours(SILHOUETTE_H)]
    shape = union(shapes)
    t = PANEL_T
    plate = bx(PANEL_X[0] - sx, PANEL_X[1] - sx, 0, PANEL_H, -t, 0)
    depth = min(PANEL_BLACK_DEPTH, t)
    black = scale(shape, by=(1, 1, depth + 1)).moved(Pos(0, 0, -depth)) & plate
    pl = FRONT_PLANE(sx, Z_SPLIT)
    return pl * (plate - black), pl * black


# ------------------------------------------------------------------ power button, feet, test pieces
def bolt_face(scale_):
    return Polygon(*[(x * scale_, y * scale_) for x, y in BOLT_PTS], align=None)


def make_power():
    pw = FRONT_PLANE(*POWER)
    ring_ = pw * Pos(0, 0, -1.5) * Cylinder(POWER_RING_D / 2, 1.5, align=BOTTOM_C)
    ring_ = ring_ - pw * Cylinder(POWER_HOLE_D / 2 + 0.3, 10)
    disc = pw * Pos(0, 0, 3) * Cylinder(7.6, 2, align=BOTTOM_C)
    bolt = pw * Pos(0, 0, 4.4) * extrude(bolt_face(0.42), amount=1.2, dir=(0, 0, 1))
    return ring_, disc - bolt, bolt


def make_feet():
    foot = Cylinder(FOOT_D / 2, FOOT_H, align=BOTTOM_C) + Pos(0, 0, FOOT_H) * Cylinder(5.0, 0.8, align=BOTTOM_C)
    return union([Pos(i * (FOOT_D + 6), 0, 0) * foot for i in range(len(FEET))])


def make_coupons():
    """Test pieces (a few minutes each): same cut-outs as the case, to try before the big prints."""
    k = KEYSTONE
    # 1. lower front: keystone cut-out in the wall thinned to 2 mm + LED hole
    c1 = bx(0, 34, 0, FRONT_WALL, 0, 30) + bx(0, 34, 0, 12, 0, 1.2)
    c1 = c1 - bx(17 - k["w"] / 2, 17 + k["w"] / 2, -1, 9, 15 - k["h"] / 2, 15 + k["h"] / 2)
    c1 = c1 - bx(17 - 11, 17 + 11, k["wall"], 9, 15 - 11, 15 + 11)
    c1 = c1 - cyl_y(3.5, FRONT_WALL / 2, 26, LED_D, 10)
    # 2. upper front: 16.2 mm button hole with the ring recess
    c2 = bx(0, 36, 0, FRONT_WALL, 0, 34) + bx(0, 36, 0, 12, 0, 1.2)
    c2 = c2 - cyl_y(18, 0, 18, POWER_RING_D + 0.4, 3.0) - cyl_y(18, FRONT_WALL / 2, 18, POWER_HOLE_D, 10)
    # 3. rear wall: barrel socket hole + HDMI cut-out with its relief
    c3 = bx(0, 46, 0, WALL, 0, 22) + bx(0, 46, 0, 10, 0, 1.2)
    c3 = c3 - cyl_y(9, WALL / 2, 12, JACK["d"], 10)
    v0, v1, hp = REAR_PORTS["HDMI"]
    w = v1 - v0 + 2 * PORT_GAP
    c3 = c3 - bx(30 - w / 2, 30 + w / 2, -1, 5, 8, 8 + hp + 2 * PORT_GAP)
    c3 = c3 - bx(30 - w / 2 - 2.5, 30 + w / 2 + 2.5, -1, PLUG_RELIEF_DEPTH, 6, 10 + hp + 2 * PORT_GAP)
    # 4. M3 insert: standoff and boss
    c4 = bx(0, 22, 0, 11, 0, 8) - cyl_z(5.5, 5.5, 1.5, INSERT_D, 10) - cyl_z(16.5, 5.5, -1, SCREW_D, 12) \
        - cyl_z(16.5, 5.5, -1, HEAD_D, 4)
    # 5. end of the GB cradle (0.5 play per side) and end of the SN cradle
    def cradle_end(width, op_name):
        i = width / 2 + OP_GAP
        o = i + CRADLE_WALL
        b = bx(-o, o, 0, 22, 0, 12) - bx(-i, i, CRADLE_WALL, 30, 1.2, 20)
        nw, nh = USBC_NOTCH
        return b - bx(o - CRADLE_WALL - 1, o + 1, 12 - nw / 2 + 4, 12 + nw / 2 + 4, 1.2, 1.2 + USBC[op_name]["z"] + nh / 2)
    c5, c6 = cradle_end(GB[1], "GB"), cradle_end(SN[1], "SN")
    return {"Coupon_keystone": c1, "Coupon_button": c2, "Coupon_jack_HDMI": c3, "Coupon_insert": c4,
            "Coupon_cradle_GB": c5, "Coupon_cradle_SN": c6}


# ------------------------------------------------------------------ build
def build(with_panel=True):
    shell = raw_shell()
    parts = {"Bottom": make_bottom(shell), "Top": make_top(shell),
             "Support_SN_and_SSD": make_support_sn(), "Support_GB_and_hub": make_support_gb()}
    yellow, black = make_top_plate()
    if MERGED_PLATE:                                       # a single yellow part, black patterns inlaid in its visible face
        parts["Top"], parts["Top_black"] = parts["Top"].fuse(yellow).clean(), black
    else:
        parts["Top_plate_yellow"], parts["Top_plate_black"] = yellow, black
    if with_panel:
        parts["ScenePanel_yellow"], parts["ScenePanel_black"] = make_panel()
    parts["Power_ring_black"], parts["Power_cap_yellow"], parts["Power_cap_black"] = make_power()
    parts[f"Feet_x{len(FEET)}"] = make_feet()
    return parts


# parts that are not part of the assembly (laid flat at the origin)
NOT_ASSEMBLED = ("Feet_", "Coupon_")
COLOUR = {"Bottom": "black", "Top": "yellow", "Top_black": "black", "Support_SN_and_SSD": "black",
          "Support_GB_and_hub": "black", "Top_plate_yellow": "yellow", "Top_plate_black": "black",
          "ScenePanel_yellow": "yellow", "ScenePanel_black": "black", "Power_ring_black": "black",
          "Power_cap_yellow": "yellow", "Power_cap_black": "black"}

parts = build(with_panel="--no-panel" not in sys.argv)
coupons = make_coupons()
# 6. piece of rabbet, cut from the real parts (rear wall, left of the ports): the 2 must fit together
_zone = lambda z0, z1: bx(-100, -65, Y_BACK - 14, Y_BACK + 1, z0, z1)
coupons["Coupon_rabbet_bottom"] = parts["Bottom"] & _zone(Z_SPLIT - 10, Z_SPLIT + LIP_H + 1)
coupons["Coupon_rabbet_top"] = parts["Top"] & _zone(Z_SPLIT - 1, Z_SPLIT + 10)

if __name__ == "__main__":
    print(f"{'part':24s} {'X':>7s} {'Y':>7s} {'Z':>7s}  volume cm3")
    for name, p in {**parts, **coupons}.items():
        bb = p.bounding_box()
        print(f"{name:24s} {bb.size.X:7.1f} {bb.size.Y:7.1f} {bb.size.Z:7.1f}  {p.volume / 1000:8.1f}")
        export_stl(p, str(EXPORT / f"{name}.stl"), tolerance=0.02, angular_tolerance=0.15)
    assembly = Compound(children=[p for n, p in parts.items() if not n.startswith(NOT_ASSEMBLED)])
    export_step(assembly, str(EXPORT / "Retrotendo_v2_assembly.step"))
    print("\nExport done:", EXPORT)

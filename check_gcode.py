"""Compares the sliced G-code with the model in the 3MF, layer by layer: reports material laid where the model is empty
(a filled-in hole).

Usage: python check_gcode.py [project.3mf] [G-code folder]      (default: the 3MF in Export/ and Export/sliced)
Exit code 1 if a hole is filled in.
"""
import math
import re
import sys
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True
import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
args = [a for a in sys.argv[1:] if not a.startswith("-")]
PROJECT = Path(args[0]) if args else next((HERE / "Export").glob("Retrotendo_v2*_P1S.3mf"))
FOLDER = Path(args[1]) if len(args) > 1 else HERE / "Export" / "sliced"
BED, PITCH = 256.0, 256.0 * 1.2
OFFSET_Y = 2.0                 # P1S nozzle: bed y = G-code y + 2
RES = 0.1                      # mm per pixel
N = int(BED / RES)
TOL = 0.25                     # tolerance around the model (mm)
MIN_AREA = 0.6                 # mm2 laid in empty space to flag a layer
MIN_LAYERS = 3                 # a real plug lasts several layers (a single layer: bridge or overhang)


# ---------------------------------------------------------------- reading the project
def read_project():
    with zipfile.ZipFile(PROJECT) as z:
        cfg = z.read("Metadata/model_settings.config").decode("utf-8")
        model = z.read("3D/3dmodel.model").decode("utf-8")
        objs = "".join(z.read(n).decode("utf-8") for n in z.namelist() if n.startswith("3D/Objects/") and n.endswith(".model"))
    meshes = {}
    for m in re.finditer(r'<object id="(\d+)"[^>]*>\s*<mesh>(.*?)</mesh>', objs, re.S):
        v = np.array([[float(a) for a in q] for q in re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', m.group(2))])
        t = np.array([[int(a) for a in q] for q in re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', m.group(2))])
        meshes[m.group(1)] = v[t]
    objects = {}
    for m in re.finditer(r'<object id="(\d+)">(.*?)</object>', cfg, re.S):
        objects[m.group(1)] = (re.search(r'key="name" value="([^"]*)"', m.group(2)).group(1),
                               re.findall(r'<part id="(\d+)" subtype="normal_part"', m.group(2)))
    pos = {m.group(1): [float(a) for a in m.group(2).split()[9:11]]
           for m in re.finditer(r'<item objectid="(\d+)"[^>]*transform="([^"]+)"', model)}
    plates = [re.findall(r'key="object_id" value="(\d+)"', m) for m in re.findall(r"<plate>.*?</plate>", cfg, re.S)]
    cols = math.ceil(math.sqrt(len(plates)))
    out = []
    for ip, ids in enumerate(plates):
        dx, dy = -(ip % cols) * PITCH, (ip // cols) * PITCH
        out.append([(objects[o][0], [meshes[q] + np.array([pos[o][0] + dx, pos[o][1] + dy, 0.0]) for q in objects[o][1]]) for o in ids])
    return out


def mask(tri, z0):
    """Solid cross-section of the mesh at height z0 (parity row by row)."""
    m = np.zeros((N, N + 1), np.uint8)
    zt = tri[:, :, 2]
    t = tri[(zt.min(1) < z0) & (zt.max(1) > z0)]
    if not len(t):
        return m[:, :N]
    s = t[:, :, 2] - z0
    pts = []
    for i in range(3):
        j = (i + 1) % 3
        crosses = (s[:, i] < 0) != (s[:, j] < 0)
        k = np.where(crosses, s[:, i] / np.where(crosses, s[:, i] - s[:, j], 1.0), np.nan)[:, None]
        pts.append(t[:, i, :2] + (t[:, j, :2] - t[:, i, :2]) * k)
    pts = np.stack(pts, 1)                                         # (n, 3, 2): 2 valid points per triangle
    order = np.argsort(np.isnan(pts[:, :, 0]), axis=1, kind="stable")[:, :2]
    seg = np.take_along_axis(pts, order[:, :, None], axis=1)
    y0, y1 = seg[:, 0, 1] / RES - 0.5, seg[:, 1, 1] / RES - 0.5
    x0, x1 = seg[:, 0, 0] / RES - 0.5, seg[:, 1, 0] / RES - 0.5
    low, high = np.minimum(y0, y1), np.maximum(y0, y1)
    a, b = np.ceil(low).astype(int), np.ceil(high).astype(int)     # rows a <= j < b
    n = np.clip(b - a, 0, None)
    idx = np.repeat(np.arange(len(n)), n)
    j = np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n) + a[idx]
    x = x0[idx] + (j - y0[idx]) * (x1[idx] - x0[idx]) / (y1[idx] - y0[idx])
    ok = (j >= 0) & (j < N)
    np.bitwise_xor.at(m, (j[ok], np.clip(np.ceil(x[ok]).astype(int), 0, N)), 1)
    return np.bitwise_xor.accumulate(m, axis=1)[:, :N]


# ---------------------------------------------------------------- reading the G-code
def arc(x, y, nx, ny, i, j, clockwise):
    cx, cy, ray = x + i, y + j, math.hypot(i, j)
    a0, a1 = math.atan2(y - cy, x - cx), math.atan2(ny - cy, nx - cx)
    if clockwise and a1 >= a0:
        a1 -= 2 * math.pi
    if not clockwise and a1 <= a0:
        a1 += 2 * math.pi
    n = max(2, int(abs(a1 - a0) / math.radians(6)))
    return [(cx + ray * math.cos(a0 + (a1 - a0) * k / n), cy + ray * math.sin(a0 + (a1 - a0) * k / n)) for k in range(1, n)]


def layers(path):
    """Yields (height, [(width, points)]) for each layer, without the prime tower or the start purge."""
    x = y = z = 0.0
    feat, width, batch, zbatch = "", 0.42, [], None
    pattern = re.compile(r"([XYEIJ])(-?\d*\.?\d+)")
    with open(path, encoding="utf-8", errors="ignore") as f:
        for l in f:
            if l[0] == ";":
                if l.startswith("; FEATURE:"):
                    feat = l.split(":", 1)[1].strip()
                elif l.startswith("; LINE_WIDTH:"):
                    width = float(l.split(":", 1)[1])
                elif l.startswith("; Z_HEIGHT:"):
                    z = float(l.split(":", 1)[1])
                    if zbatch is not None and abs(z - zbatch) > 1e-6:
                        yield zbatch, batch
                        batch = []
                    zbatch = z
            elif l[0] == "G" and l[1] in "0123" and l[2] == " ":
                v = {k: float(n) for k, n in pattern.findall(l.split(";")[0])}
                nx, ny = v.get("X", x), v.get("Y", y)
                if zbatch is not None and v.get("E", 0) > 0 and ("X" in v or "Y" in v) and feat not in ("Prime tower", "Custom", "Skirt", "Brim"):
                    pts = [(x, y + OFFSET_Y)]
                    if l[1] in "23" and ("I" in v or "J" in v):
                        pts += [(a, b + OFFSET_Y) for a, b in arc(x, y, nx, ny, v.get("I", 0.0), v.get("J", 0.0), l[1] == "2")]
                    pts.append((nx, ny + OFFSET_Y))
                    batch.append((width, pts))
                x, y = nx, ny
    if batch:
        yield zbatch, batch


# ---------------------------------------------------------------- comparison
def check(ip, pieces, path):
    tri = [t for _, parts in pieces for t in parts]
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * round(TOL / RES) + 1,) * 2)
    defects = []                                                   # [x, y, area, z]
    prev, nb = 0.0, 0
    for z, batch in layers(path):
        zc = (z + prev) / 2
        prev, nb = z, nb + 1
        m = np.zeros((N, N), np.uint8)
        for t in tri:
            m |= mask(t, zc)
        m = cv2.dilate(m, kernel)
        g = np.zeros((N, N), np.uint8)
        for width, pts in batch:
            # the centre line of the extrusion, widened to 60 %: a slight overflow from a wall is not a plug
            q = np.round((np.array(pts) / RES - 0.5) * 16).astype(np.int32)
            cv2.polylines(g, [q], False, 1, max(1, round(0.6 * width / RES)), cv2.LINE_8, 4)
        nl, _, st, ce = cv2.connectedComponentsWithStats(g & (1 - m), connectivity=8)
        for k in range(1, nl):
            area = st[k, cv2.CC_STAT_AREA] * RES * RES
            if area >= MIN_AREA:
                defects.append([ce[k][0] * RES, ce[k][1] * RES, area, z])
    # group the defects found at the same place
    groups = []
    for d in defects:
        for gr in groups:
            if math.hypot(gr[0][0] - d[0], gr[0][1] - d[1]) < 3.0:
                gr.append(d)
                break
        else:
            groups.append([d])
    serious = []
    for gr in groups:
        zs = sorted({d[3] for d in gr})
        if len(zs) >= MIN_LAYERS:
            cx, cy = np.mean([d[0] for d in gr]), np.mean([d[1] for d in gr])
            name = min(pieces, key=lambda p: min(np.hypot(t[:, :, 0] - cx, t[:, :, 1] - cy).min() for t in p[1]))[0]
            serious.append((name, cx, cy, zs[0], zs[-1], len(zs), max(d[2] for d in gr)))
    print(f"\nPlate {ip} ({', '.join(n for n, _ in pieces)[:90]}): {nb} layers, {len(serious)} filled-in hole(s)"
          f"{'' if not groups else f', {len(groups) - len(serious)} small isolated deviation(s)'}")
    for name, cx, cy, z0, z1, n, area in sorted(serious, key=lambda g: (g[0], g[1], g[2])):
        print(f"   FILLED  {name:22s} plate X {cx:6.1f} Y {cy:6.1f}, Z {z0:5.1f} to {z1:5.1f} ({n} layers, up to {area:.1f} mm2)")
    if "--all" in sys.argv:                                        # details of small deviations (fewer than MIN_LAYERS layers)
        for gr in groups:
            zs = sorted({d[3] for d in gr})
            if len(zs) < MIN_LAYERS:
                print(f"   isolated plate X {gr[0][0]:6.1f} Y {gr[0][1]:6.1f}, Z {', '.join(f'{z:.1f}' for z in zs)}, {max(d[2] for d in gr):.1f} mm2")
    return len(serious)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    chosen = [int(a[2:]) for a in sys.argv[1:] if re.fullmatch(r"-p\d+", a)]
    print("Project:", PROJECT.name, "| G-code:", FOLDER)
    total = 0
    for ip, pieces in enumerate(read_project(), 1):
        path = FOLDER / f"plate_{ip}.gcode"
        if chosen and ip not in chosen:
            continue
        if not path.exists():
            raise SystemExit(f"{path.name} missing: slicing failed, nothing was checked")
        total += check(ip, pieces, path)
    print(f"\n=== {total} filled-in hole(s) in total ===")
    sys.exit(1 if total else 0)

"""Compare le G-code tranché au modèle du 3MF, couche par couche : signale la matière déposée là où le modèle est vide (trou bouché).

Usage : python verifie_gcode.py [projet.3mf] [dossier du G-code]      (par défaut : le 3MF de Export/ et Export/tranche)
Code de retour 1 si un trou est bouché.
"""
import math
import re
import sys
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True
import cv2
import numpy as np

ICI = Path(__file__).resolve().parent
args = [a for a in sys.argv[1:] if not a.startswith("-")]
PROJET = Path(args[0]) if args else next((ICI / "Export").glob("Retrotendo_v2*_P1S.3mf"))
DOSSIER = Path(args[1]) if len(args) > 1 else ICI / "Export" / "tranche"
LIT, PAS = 256.0, 256.0 * 1.2
DECAL_Y = 2.0                  # buse de la P1S : y du plateau = y du G-code + 2
RES = 0.1                      # mm par pixel
N = int(LIT / RES)
TOL = 0.25                     # tolérance autour du modèle (mm)
AIRE_MIN = 0.6                 # mm2 déposés dans le vide pour signaler une couche
COUCHES_MIN = 3                # un vrai bouchon dure plusieurs couches (une seule couche : pont ou débordement)


# ---------------------------------------------------------------- lecture du projet
def lis_projet():
    with zipfile.ZipFile(PROJET) as z:
        cfg = z.read("Metadata/model_settings.config").decode("utf-8")
        modele = z.read("3D/3dmodel.model").decode("utf-8")
        objs = "".join(z.read(n).decode("utf-8") for n in z.namelist() if n.startswith("3D/Objects/") and n.endswith(".model"))
    mailles = {}
    for m in re.finditer(r'<object id="(\d+)"[^>]*>\s*<mesh>(.*?)</mesh>', objs, re.S):
        v = np.array([[float(a) for a in q] for q in re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', m.group(2))])
        t = np.array([[int(a) for a in q] for q in re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', m.group(2))])
        mailles[m.group(1)] = v[t]
    objets = {}
    for m in re.finditer(r'<object id="(\d+)">(.*?)</object>', cfg, re.S):
        objets[m.group(1)] = (re.search(r'key="name" value="([^"]*)"', m.group(2)).group(1),
                              re.findall(r'<part id="(\d+)" subtype="normal_part"', m.group(2)))
    pos = {m.group(1): [float(a) for a in m.group(2).split()[9:11]]
           for m in re.finditer(r'<item objectid="(\d+)"[^>]*transform="([^"]+)"', modele)}
    plaques = [re.findall(r'key="object_id" value="(\d+)"', m) for m in re.findall(r"<plate>.*?</plate>", cfg, re.S)]
    cols = math.ceil(math.sqrt(len(plaques)))
    sortie = []
    for ip, ids in enumerate(plaques):
        dx, dy = -(ip % cols) * PAS, (ip // cols) * PAS
        sortie.append([(objets[o][0], [mailles[q] + np.array([pos[o][0] + dx, pos[o][1] + dy, 0.0]) for q in objets[o][1]]) for o in ids])
    return sortie


def masque(tri, z0):
    """Section pleine du maillage à la hauteur z0 (parité ligne par ligne)."""
    m = np.zeros((N, N + 1), np.uint8)
    zt = tri[:, :, 2]
    t = tri[(zt.min(1) < z0) & (zt.max(1) > z0)]
    if not len(t):
        return m[:, :N]
    s = t[:, :, 2] - z0
    pts = []
    for i in range(3):
        j = (i + 1) % 3
        croise = (s[:, i] < 0) != (s[:, j] < 0)
        k = np.where(croise, s[:, i] / np.where(croise, s[:, i] - s[:, j], 1.0), np.nan)[:, None]
        pts.append(t[:, i, :2] + (t[:, j, :2] - t[:, i, :2]) * k)
    pts = np.stack(pts, 1)                                         # (n, 3, 2) : 2 points valides par triangle
    ordre = np.argsort(np.isnan(pts[:, :, 0]), axis=1, kind="stable")[:, :2]
    seg = np.take_along_axis(pts, ordre[:, :, None], axis=1)
    y0, y1 = seg[:, 0, 1] / RES - 0.5, seg[:, 1, 1] / RES - 0.5
    x0, x1 = seg[:, 0, 0] / RES - 0.5, seg[:, 1, 0] / RES - 0.5
    bas, haut = np.minimum(y0, y1), np.maximum(y0, y1)
    a, b = np.ceil(bas).astype(int), np.ceil(haut).astype(int)     # lignes a <= j < b
    n = np.clip(b - a, 0, None)
    idx = np.repeat(np.arange(len(n)), n)
    j = np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n) + a[idx]
    x = x0[idx] + (j - y0[idx]) * (x1[idx] - x0[idx]) / (y1[idx] - y0[idx])
    ok = (j >= 0) & (j < N)
    np.bitwise_xor.at(m, (j[ok], np.clip(np.ceil(x[ok]).astype(int), 0, N)), 1)
    return np.bitwise_xor.accumulate(m, axis=1)[:, :N]


# ---------------------------------------------------------------- lecture du G-code
def arc(x, y, nx, ny, i, j, horaire):
    cx, cy, ray = x + i, y + j, math.hypot(i, j)
    a0, a1 = math.atan2(y - cy, x - cx), math.atan2(ny - cy, nx - cx)
    if horaire and a1 >= a0:
        a1 -= 2 * math.pi
    if not horaire and a1 <= a0:
        a1 += 2 * math.pi
    n = max(2, int(abs(a1 - a0) / math.radians(6)))
    return [(cx + ray * math.cos(a0 + (a1 - a0) * k / n), cy + ray * math.sin(a0 + (a1 - a0) * k / n)) for k in range(1, n)]


def couches(chemin):
    """Donne (hauteur, [(largeur, points)]) pour chaque couche, sans la tour de purge ni la purge de départ."""
    x = y = z = 0.0
    feat, larg, lot, zlot = "", 0.42, [], None
    motif = re.compile(r"([XYEIJ])(-?\d*\.?\d+)")
    with open(chemin, encoding="utf-8", errors="ignore") as f:
        for l in f:
            if l[0] == ";":
                if l.startswith("; FEATURE:"):
                    feat = l.split(":", 1)[1].strip()
                elif l.startswith("; LINE_WIDTH:"):
                    larg = float(l.split(":", 1)[1])
                elif l.startswith("; Z_HEIGHT:"):
                    z = float(l.split(":", 1)[1])
                    if zlot is not None and abs(z - zlot) > 1e-6:
                        yield zlot, lot
                        lot = []
                    zlot = z
            elif l[0] == "G" and l[1] in "0123" and l[2] == " ":
                v = {k: float(n) for k, n in motif.findall(l.split(";")[0])}
                nx, ny = v.get("X", x), v.get("Y", y)
                if zlot is not None and v.get("E", 0) > 0 and ("X" in v or "Y" in v) and feat not in ("Prime tower", "Custom", "Skirt", "Brim"):
                    pts = [(x, y + DECAL_Y)]
                    if l[1] in "23" and ("I" in v or "J" in v):
                        pts += [(a, b + DECAL_Y) for a, b in arc(x, y, nx, ny, v.get("I", 0.0), v.get("J", 0.0), l[1] == "2")]
                    pts.append((nx, ny + DECAL_Y))
                    lot.append((larg, pts))
                x, y = nx, ny
    if lot:
        yield zlot, lot


# ---------------------------------------------------------------- comparaison
def controle(ip, pieces, chemin):
    tri = [t for _, parts in pieces for t in parts]
    noyau = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * round(TOL / RES) + 1,) * 2)
    defauts = []                                                   # [x, y, aire, z]
    prec, nb = 0.0, 0
    for z, lot in couches(chemin):
        zc = (z + prec) / 2
        prec, nb = z, nb + 1
        m = np.zeros((N, N), np.uint8)
        for t in tri:
            m |= masque(t, zc)
        m = cv2.dilate(m, noyau)
        g = np.zeros((N, N), np.uint8)
        for larg, pts in lot:
            # l'axe de la ligne, élargi à 60 % : ce qui déborde un peu d'une paroi n'est pas un bouchon
            q = np.round((np.array(pts) / RES - 0.5) * 16).astype(np.int32)
            cv2.polylines(g, [q], False, 1, max(1, round(0.6 * larg / RES)), cv2.LINE_8, 4)
        nl, _, st, ce = cv2.connectedComponentsWithStats(g & (1 - m), connectivity=8)
        for k in range(1, nl):
            aire = st[k, cv2.CC_STAT_AREA] * RES * RES
            if aire >= AIRE_MIN:
                defauts.append([ce[k][0] * RES, ce[k][1] * RES, aire, z])
    # regroupe les défauts situés au même endroit
    groupes = []
    for d in defauts:
        for gr in groupes:
            if math.hypot(gr[0][0] - d[0], gr[0][1] - d[1]) < 3.0:
                gr.append(d)
                break
        else:
            groupes.append([d])
    graves = []
    for gr in groupes:
        zs = sorted({d[3] for d in gr})
        if len(zs) >= COUCHES_MIN:
            cx, cy = np.mean([d[0] for d in gr]), np.mean([d[1] for d in gr])
            nom = min(pieces, key=lambda p: min(np.hypot(t[:, :, 0] - cx, t[:, :, 1] - cy).min() for t in p[1]))[0]
            graves.append((nom, cx, cy, zs[0], zs[-1], len(zs), max(d[2] for d in gr)))
    print(f"\nPlateau {ip} ({', '.join(n for n, _ in pieces)[:90]}) : {nb} couches, {len(graves)} trou(s) bouché(s)"
          f"{'' if not groupes else f', {len(groupes) - len(graves)} petit(s) écart(s) isolé(s)'}")
    for nom, cx, cy, z0, z1, n, aire in sorted(graves, key=lambda g: (g[0], g[1], g[2])):
        print(f"   BOUCHÉ  {nom:22s} plateau X {cx:6.1f} Y {cy:6.1f}, Z {z0:5.1f} à {z1:5.1f} ({n} couches, jusqu'à {aire:.1f} mm2)")
    if "--tout" in sys.argv:                                       # détail des petits écarts (moins de COUCHES_MIN couches)
        for gr in groupes:
            zs = sorted({d[3] for d in gr})
            if len(zs) < COUCHES_MIN:
                print(f"   isolé   plateau X {gr[0][0]:6.1f} Y {gr[0][1]:6.1f}, Z {', '.join(f'{z:.1f}' for z in zs)}, {max(d[2] for d in gr):.1f} mm2")
    return len(graves)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    choix = [int(a[2:]) for a in sys.argv[1:] if re.fullmatch(r"-p\d+", a)]
    print("Projet :", PROJET.name, "| G-code :", DOSSIER)
    total = 0
    for ip, pieces in enumerate(lis_projet(), 1):
        chemin = DOSSIER / f"plate_{ip}.gcode"
        if choix and ip not in choix:
            continue
        if not chemin.exists():
            raise SystemExit(f"{chemin.name} absent : le tranchage a échoué, rien n'est vérifié")
        total += controle(ip, pieces, chemin)
    print(f"\n=== {total} trou(s) bouché(s) au total ===")
    sys.exit(1 if total else 0)

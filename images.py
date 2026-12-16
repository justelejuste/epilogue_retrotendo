"""Images du modèle sans Blender : petit moteur de rendu (z-buffer numpy) pour la documentation.

Lancer :  python images.py            -> plan_images/*.png (vues d'ensemble et étapes de montage)
Les rendus Blender (plus beaux) peuvent remplacer ces images : mêmes noms de fichiers.
"""
import contextlib
import io
import sys
from pathlib import Path

import numpy as np
from PIL import Image

with contextlib.redirect_stdout(io.StringIO()):
    import console as c
    from composants import composants
    from parametres import *

SORTIE = Path(__file__).parent / "plan_images"
SORTIE.mkdir(exist_ok=True)
JAUNE, NOIR = (245, 184, 0), (58, 58, 62)
TEINTES = {"Carte": (38, 96, 62), "Ventirad": (176, 186, 194), "RAM": (60, 140, 85), "PicoPSU": (214, 196, 120),
           "ATX24": (225, 220, 200), "P4": (225, 220, 200), "Chipset": (110, 120, 130), "Risers": (50, 90, 170),
           "SATA": (150, 60, 60), "SN_Operator": (232, 232, 228), "GB_Operator": (232, 232, 228), "SSD": (120, 130, 190),
           "Hub": (120, 130, 190), "Bouton_power": (190, 190, 195), "Jack_12V": (190, 190, 195)}
COMP = composants()
_cache = {}


def maillage(nom):
    """Triangles (n, 3, 3) d'une pièce ou d'un composant."""
    if nom not in _cache:
        forme = c.pieces[nom] if nom in c.pieces else COMP[nom][0]
        v, t = forme.tessellate(tolerance=0.1, angular_tolerance=0.3)
        _cache[nom] = np.array([(p.X, p.Y, p.Z) for p in v])[np.array(t)]
    return _cache[nom]


def teinte(nom):
    if nom in c.COULEUR:
        return JAUNE if c.COULEUR[nom] == "jaune" else NOIR
    if nom.startswith("Port_"):
        return (165, 170, 172)
    if nom.startswith("Keystone"):
        return (235, 235, 235)
    if nom.startswith("Fiche"):
        return (200, 70, 60)
    return TEINTES.get(nom, (170, 170, 170))


def rendu(objets, az, el, fichier, taille=(1500, 1050), sur=2):
    """objets = [(triangles, couleur)]. az : tour autour de Z depuis la façade ; el : hauteur de la caméra (degrés)."""
    a, e = np.radians(az), np.radians(el)
    d = np.array([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)])       # vers la caméra
    r = np.array([np.cos(a), np.sin(a), 0.0])
    u = np.cross(d, r)
    lum = d + 0.55 * u - 0.45 * r
    lum /= np.linalg.norm(lum)
    W, H = taille[0] * sur, taille[1] * sur
    tous = np.concatenate([t for t, _ in objets])
    px, py = tous @ r, tous @ u
    ech = min((W * 0.92) / (px.max() - px.min()), (H * 0.92) / (py.max() - py.min()))
    ox = W / 2 - ech * (px.max() + px.min()) / 2
    oy = H / 2 + ech * (py.max() + py.min()) / 2
    zbuf = np.full((H, W), -1e9)
    img = np.empty((H, W, 3), dtype=np.float32)
    img[:] = (247, 247, 244)
    idbuf = np.zeros((H, W), dtype=np.int32)
    nbuf = np.zeros((H, W, 3), dtype=np.float32)
    for k, (tri, coul) in enumerate(objets, 1):
        X = tri @ r * ech + ox
        Y = oy - tri @ u * ech
        Z = tri @ d
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        ln = np.linalg.norm(n, axis=1)
        ok = ln > 1e-9
        n[ok] /= ln[ok, None]
        ecl = 0.42 + 0.58 * np.abs(n @ lum)
        coul = np.array(coul, dtype=np.float32)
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
                img[y0:y1 + 1, x0:x1 + 1][m] = coul * ecl[i]
                idbuf[y0:y1 + 1, x0:x1 + 1][m] = k
                nbuf[y0:y1 + 1, x0:x1 + 1][m] = n[i] * (1 if n[i] @ d >= 0 else -1)
    # traits : changement d'objet, saut de profondeur ou arête vive
    trait = np.zeros((H, W), dtype=bool)
    for dy, dx in ((0, 1), (1, 0)):
        A = (slice(0, H - dy), slice(0, W - dx))
        B = (slice(dy, H), slice(dx, W))
        t = (idbuf[A] != idbuf[B]) | (np.abs(zbuf[A] - zbuf[B]) > 2.0) | ((nbuf[A] * nbuf[B]).sum(axis=2) < 0.75)
        t &= (idbuf[A] > 0) | (idbuf[B] > 0)
        trait[A] |= t
    img[trait] = img[trait] * 0.25
    out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize(taille, Image.LANCZOS)
    out.save(SORTIE / fichier)
    print("  ", fichier)


def scene(noms, decal=None, retourne=False):
    """Liste (triangles, couleur). decal = {nom ou préfixe: (dx, dy, dz)} ; retourne : console posée sur le toit."""
    objets = []
    for nom in noms:
        tri = maillage(nom)
        for pref, v in (decal or {}).items():
            if nom.startswith(pref):
                tri = tri + np.array(v)
        if retourne:
            tri = tri * np.array([1, -1, -1])
        objets.append((tri, teinte(nom)))
    return objets


# décors du toit : les motifs noirs (plaque fusionnée), ou la plaque à part en 2 couleurs
DECORS_HAUT = [n for n in c.pieces if n.startswith(("Dessus_", "Plaque_dessus_"))]
DESSUS = ["Dessus"] + (DECORS_HAUT if PLAQUE_FUSIONNEE else [])
COQUE = ["Dessous", "Dessus", *DECORS_HAUT, "Bague_power_noire", "Capuchon_power_jaune",
         "Capuchon_power_noir"] + [n for n in c.pieces if n.startswith("PanneauScene")]
CARTE = ["Carte", "Ventirad", "RAM", "PicoPSU", "ATX24", "P4", "Chipset", "Risers", "SATA"] + [n for n in COMP if n.startswith("Port_")]
FACADE_BAS = ["Keystone_1", "Keystone_2", "Jack_12V"]
HAUT = ["SN_Operator", "GB_Operator"]
SUPPORTS = ["Support_SN_et_SSD", "Support_GB_et_hub", "SSD", "Hub"]
DECORS_FACADE = ["Bague_power_noire", "Capuchon_power_jaune", "Capuchon_power_noir"] + [n for n in c.pieces if n.startswith("PanneauScene")]

if __name__ == "__main__":
    print("Images ->", SORTIE)
    rendu(scene(COQUE + FACADE_BAS[:2]), -28, 24, "vue_fermee.png")
    rendu(scene(COQUE + FACADE_BAS), 152, 24, "vue_arriere.png")
    rendu(scene(COQUE + FACADE_BAS[:2]), -20, 68, "vue_dessus.png")
    rendu(scene(["Dessous"] + CARTE + FACADE_BAS + HAUT + SUPPORTS + ["Bouton_power"]), -28, 42, "vue_sans_dessus.png")
    rendu(scene(DESSUS, retourne=True), -28, 48, "vue_dessus_retourne.png")
    rendu(scene(["Dessous"]), -28, 50, "etape1.png")
    rendu(scene(["Dessous"] + CARTE), -28, 50, "etape2.png")
    rendu(scene(["Dessous"] + CARTE + FACADE_BAS + ["Fiche_HOTNOW_1", "Fiche_HOTNOW_2"]), -28, 50, "etape3.png")
    rendu(scene(DESSUS + ["Bouton_power"] + DECORS_FACADE, retourne=True), -28, 48, "etape4.png")
    rendu(scene(DESSUS + ["Bouton_power"] + HAUT + ["Fiche_USBC_SN_D", "Fiche_USBC_GB_D"], retourne=True), -28, 48, "etape5.png")
    rendu(scene(DESSUS + ["Bouton_power"] + HAUT + SUPPORTS, retourne=True,
                decal={"Support_SN": (0, 0, -30), "SSD": (0, 0, -30), "Support_GB": (0, 0, -30), "Hub": (0, 0, -30)}),
          -28, 48, "etape6.png")
    rendu(scene(["Dessous"] + CARTE + FACADE_BAS + DESSUS + HAUT + SUPPORTS, decal={"Dessus": (0, 0, 75), "SN_": (0, 0, 75),
                "GB_": (0, 0, 75), "Support": (0, 0, 75), "SSD": (0, 0, 75), "Hub": (0, 0, 75)}), -28, 22, "etape7.png")
    if not PLAQUE_FUSIONNEE:                               # pose de la plaque à part
        rendu(scene(COQUE + FACADE_BAS[:2], decal={"Plaque_dessus": (0, 0, 35), "PanneauScene": (0, -35, 0),
                    "Bague": (0, -22, 0), "Capuchon": (0, -34, 0)}), -28, 30, "etape8.png")
    rendu(scene(["Dessous"], retourne=True), -28, 50, "dessous_vu_dessous.png")

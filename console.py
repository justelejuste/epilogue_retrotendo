"""Retrotendo v2 : coque en 2 pièces (dessous noir, dessus jaune) pour Bambu Lab P1S. Modèle build123d.

Lancer :  python console.py          -> Export/*.stl + Export/Retrotendo_v2_assemblage.step
Les cotes sont dans parametres.py, les volumes de référence du matériel dans composants.py.
"""
import sys
from pathlib import Path

from build123d import (Align, Axis, Box, Compound, Cylinder, Face, Plane, Polygon, Pos, Rectangle,
                       RectangleRounded, Rot, Wire, chamfer, export_step, export_stl, extrude, offset, scale)

from parametres import *

ICI = Path(__file__).parent
EXPORT = ICI / "Export"
EXPORT.mkdir(exist_ok=True)
MIN3 = (Align.MIN, Align.MIN, Align.MIN)
BAS_C = (Align.CENTER, Align.CENTER, Align.MIN)


# ------------------------------------------------------------------ outils
def bx(x0, x1, y0, y1, z0, z1):
    """Pavé défini par ses bornes."""
    return Pos(min(x0, x1), min(y0, y1), min(z0, z1)) * Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), align=MIN3)


def union(formes):
    formes = list(formes)
    return formes[0].fuse(*formes[1:]).clean() if len(formes) > 1 else formes[0]


def cyl_z(x, y, z0, d, h):
    return Pos(x, y, z0) * Cylinder(d / 2, h, align=BAS_C)


def cyl_y(x, y, z, d, longueur):
    """Cylindre d'axe Y, centré en y."""
    return Pos(x, y, z) * Rot(X=90) * Cylinder(d / 2, longueur)


def rrect(x0, x1, y0, y1, r, z0, z1):
    """Pavé à coins verticaux arrondis."""
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, z0) * extrude(RectangleRounded(x1 - x0, y1 - y0, r), amount=z1 - z0)


def profil_y(points_xz, y0, y1):
    """Extrusion selon Y d'un profil donné en (x, z)."""
    plan = Plane(origin=(0, y0, 0), x_dir=(1, 0, 0), z_dir=(0, 1, 0))       # y local = -Z
    return extrude(plan * Polygon(*[(x, -z) for x, z in points_xz], align=None), amount=y1 - y0, dir=(0, 1, 0))


def polygone(points, z0, z1):
    return Pos(0, 0, z0) * extrude(Polygon(*points, align=None), amount=z1 - z0, dir=(0, 0, 1))


PLAN_FACADE = lambda x, z: Plane(origin=(x, Y_AVANT, z), x_dir=(1, 0, 0), z_dir=(0, -1, 0))   # y local = Z

# ------------------------------------------------------------------ positions dérivées (utilisées aussi par les tests)
SN_X, SN_Y = SN_XY
GB_X, GB_Y = GB_XY
FENTES = {"SN": (SN_X + FENTE_DECAL["SN"][0], SN_Y + FENTE_DECAL["SN"][1], *FENTE_SN),
          "GB": (GB_X + FENTE_DECAL["GB"][0], GB_Y + FENTE_DECAL["GB"][1], *FENTE_GB)}


def berceau_bornes(cx, cy, dims):
    """Bornes (x0, x1, y0, y1) de la cavité et de l'extérieur d'un berceau."""
    ix, iy = dims[0] / 2 + JEU_OP, dims[1] / 2 + JEU_OP
    cav = (cx - ix, cx + ix, cy - iy, cy + iy)
    ext = (cav[0] - BERCEAU_PAROI, cav[1] + BERCEAU_PAROI, cav[2] - BERCEAU_PAROI, cav[3] + BERCEAU_PAROI)
    return cav, ext


SN_CAV, SN_EXT = berceau_bornes(SN_X, SN_Y, SN)
GB_CAV, GB_EXT = berceau_bornes(GB_X, GB_Y, GB)
# bossages des plaques support : (x, y) du centre de chaque insert
BOSS_SN = [(x, SN_Y + dy) for x in (SN_EXT[0] - 2.0, SN_EXT[1] + BOSS_L / 2) for dy in BOSS_SN_Y]
BOSS_GB = [(x, GB_Y + dy) for x in (GB_EXT[0] - BOSS_L / 2, GB_EXT[1] + BOSS_L / 2) for dy in BOSS_GB_Y]
# prises USB-C : x des deux positions possibles (l'Operator se pose dans un sens ou dans l'autre)
USBC_X = {"SN": (SN_X - SN[0] / 2 + USBC["SN"]["dist"], SN_X + SN[0] / 2 - USBC["SN"]["dist"]),
          "GB": (GB_X - GB[0] / 2 + USBC["GB"]["dist"], GB_X + GB[0] / 2 - USBC["GB"]["dist"])}
USBC_Z = {"SN": Z_SN_BAS + USBC["SN"]["z"], "GB": Z_GB_BAS + USBC["GB"]["z"]}
SSD_Y = SN_Y
Z_SUP_SN = Z_SN_BAS - SUPPORT_EP          # dessous de la plaque support du SN
Z_SUP_GB = Z_GB_BAS - SUPPORT_EP
PIONS = [] if PLAQUE_FUSIONNEE else PIONS_PLAQUE      # pas de pions quand la plaque et le dessus sont une seule pièce


# ------------------------------------------------------------------ coque brute
def coque_brute():
    ext = rrect(-X_EXT, X_EXT, Y_AVANT, Y_ARRIERE, CONGE_EXT, Z_BAS, Z_TOIT)
    try:                                                   # petit chanfrein sous la console
        ext = chamfer(ext.edges().group_by(Axis.Z)[0], 1.0)
    except Exception:
        pass
    cav = rrect(-X_INT, X_INT, Y_INT_AV, Y_INT_AR, 1.5, Z_SOL, Z_PLAFOND)
    return ext - cav


def anneau(marge, r, z0, z1, creux=0.0):
    """Anneau qui suit la paroi intérieure : de la face intérieure (rentrée de `creux`) à +marge dans la paroi."""
    dehors = rrect(-X_INT - marge, X_INT + marge, Y_INT_AV - marge, Y_INT_AR + marge, r, z0, z1)
    dedans = rrect(-X_INT + creux, X_INT - creux, Y_INT_AV + creux, Y_INT_AR - creux, 1.5 if not creux else 1.0,
                   z0 - 1, z1 + 1)
    return dehors - dedans


# ------------------------------------------------------------------ DESSOUS (noir)
def fais_dessous(coque):
    p = coque & bx(-500, 500, -500, 500, -10, Z_COUPE)
    ajouts = [anneau(LEVRE_EP, 1.5 + LEVRE_EP, Z_COUPE - 0.01, Z_COUPE + LEVRE_H)]          # lèvre de la feuillure
    for (u, v) in TROUS_CARTE:                                                             # entretoises de la carte
        x, y = carte(u, v)
        ajouts.append(cyl_z(x, y, Z_SOL - 0.2, 8, ENTRETOISE_H + 0.2))
    for (x, y) in COLONNES:                                                                # colonnes de fermeture
        s = 1 if x > 0 else -1
        ajouts.append(bx(s * COL_X_INT, s * (X_INT + 0.3), y - COL_LARG / 2, y + COL_LARG / 2,
                         Z_SOL - 0.2, Z_COUPE + LEVRE_H))
    p = p + union(ajouts)

    trous = []
    for (u, v) in TROUS_CARTE:                                                             # inserts M3 des entretoises
        x, y = carte(u, v)
        trous.append(cyl_z(x, y, Z_PCB - 6.2, INSERT_D, 7))
    for (x, y) in COLONNES:                                                                # vis M3 par-dessous
        trous.append(cyl_z(x, y, Z_BAS - 1, TETE_D, Z_TETE_VIS - Z_BAS + 1))
        r = VIS_D / 2                                                                  # 1re couche de l'appui : 2 ponts droits
        trous.append(cyl_z(x, y, Z_TETE_VIS - 0.5, TETE_D, COUCHE + 0.5)
                     & bx(x - r, x + r, y - TETE_D, y + TETE_D, Z_TETE_VIS - 1, Z_TETE_VIS + 1))
        trous.append(bx(x - r, x + r, y - r, y + r, Z_TETE_VIS - 0.5, Z_TETE_VIS + 2 * COUCHE))      # 2e couche : un carré
        trous.append(cyl_z(x, y, Z_TETE_VIS - 0.5, VIS_D, 20))                         # puis le trou rond
    k = KEYSTONE                                                                           # prises keystone
    for kx in k["x"]:
        trous.append(bx(kx - k["larg"] / 2, kx + k["larg"] / 2, Y_AVANT - 1, Y_INT_AV + 1,
                        k["z"] - k["haut"] / 2, k["z"] + k["haut"] / 2))
        trous.append(bx(kx - 11, kx + 11, Y_AVANT + k["paroi"], Y_INT_AV + 0.5, k["z"] - 11, k["z"] + 11))
    for x in LEDS_X:
        trous.append(cyl_y(x, Y_AVANT + PAROI_AV / 2, LED_Z, LED_D, PAROI_AV + 2))
    for (v0, v1, hp) in PORTS_ARRIERE.values():                                            # une découpe par port
        xa, xb = carte(0, v0)[0], carte(0, v1)[0]
        z0, z1 = Z_PCB_HAUT - JEU_PORT, Z_PCB_HAUT + hp + JEU_PORT
        trous.append(bx(xa - JEU_PORT, xb + JEU_PORT, Y_INT_AR - 1, Y_ARRIERE + 1, z0, z1))
        d = DEGAGEMENT_FICHE                                                               # place du surmoulage
        trous.append(bx(xa - d, xb + d, Y_ARRIERE - DEGAGEMENT_PROF, Y_ARRIERE + 1, z0 - d + 1, z1 + d - 1))
    trous.append(cyl_y(JACK["x"], Y_ARRIERE - PAROI / 2, JACK["z"], JACK["d"], PAROI + 2))  # jack 12 V
    for cote, ys in ((1, VENTS_BAS_DROITE), (-1, VENTS_BAS_GAUCHE)):                       # aérations basses
        for y in ys:
            trous.append(bx(cote * (X_EXT - 5), cote * (X_EXT + 1), y - VENT_L / 2, y + VENT_L / 2, *VENTS_BAS_Z))
    for (x, y) in PIEDS:                                                                   # logements des pieds
        trous.append(cyl_z(x, y, Z_BAS - 1, 10.3, 2.0))
    return p - union(trous)


# ------------------------------------------------------------------ DESSUS (jaune)
def berceau(cav, ext, z_bas, colle_facade=False):
    y0 = Y_INT_AV - 0.3 if colle_facade else ext[2]
    return bx(ext[0], ext[1], y0, ext[3], z_bas, Z_PLAFOND + 0.3) - bx(cav[0], cav[1], cav[2], cav[3], 0, 200)


def fais_dessus(coque):
    p = coque - bx(-500, 500, -500, 500, -10, Z_COUPE)
    ajouts = [berceau(SN_CAV, SN_EXT, Z_SN_BAS, colle_facade=True), berceau(GB_CAV, GB_EXT, Z_GB_BAS)]
    for (x, y) in BOSS_SN:                                                                 # bossages du SN
        if x < SN_X:
            ajouts.append(bx(-X_INT - 0.3, SN_EXT[0] + 0.3, y - BOSS_L / 2, y + BOSS_L / 2, Z_SN_BAS, Z_PLAFOND + 0.3))
        else:
            ajouts.append(bx(SN_EXT[1] - 0.3, SN_EXT[1] + BOSS_L, y - BOSS_L / 2, y + BOSS_L / 2, Z_SN_BAS, Z_PLAFOND + 0.3))
    for (x, y) in BOSS_GB:
        ajouts.append(bx(x - BOSS_L / 2 - 0.3, x + BOSS_L / 2 + 0.3, y - 4, y + 4, Z_GB_BAS, Z_PLAFOND + 0.3))
    for (x, y) in COLONNES:                                                                # bossages de fermeture
        s = 1 if x > 0 else -1
        zb, zh = Z_BOSSAGE, Z_BOSSAGE + BOSSAGE_H
        larg = X_INT + 0.3 - COL_X_INT
        ajouts.append(profil_y([(s * (X_INT + 0.3), zb), (s * COL_X_INT, zb), (s * COL_X_INT, zh),
                                (s * (X_INT + 0.3), zh + larg)], y - COL_LARG / 2, y + COL_LARG / 2))
    p = p + union(ajouts)

    trous = [anneau(LEVRE_EP + JEU_LEVRE, 1.5 + LEVRE_EP + JEU_LEVRE, Z_COUPE - 1, Z_BOSSAGE, creux=0.5)]   # feuillure
    for nom, (fx, fy, fl, fp) in FENTES.items():                                           # fentes des cartouches
        trous.append(bx(fx - fl / 2, fx + fl / 2, fy - fp / 2, fy + fp / 2, Z_PLAFOND - 1, Z_TOIT + 1))
    for (x, y) in BOSS_SN:                                                                 # inserts des plaques support
        trous.append(cyl_z(x, y, Z_SN_BAS - 1, INSERT_D, INSERT_PROF + 1))
    for (x, y) in BOSS_GB:
        trous.append(cyl_z(x, y, Z_GB_BAS - 1, INSERT_D, INSERT_PROF + 1))
    for (x, y) in COLONNES:                                                                # inserts de fermeture
        trous.append(cyl_z(x, y, Z_BOSSAGE - 1, INSERT_D, INSERT_PROF + 1))
        trous.append(cyl_z(x, y, Z_BOSSAGE - 1, VIS_D, 14))
    le, he = ENCOCHE_USBC                                                                  # encoches des fiches USB-C
    for nom, ext, zb in (("SN", SN_EXT, Z_SN_BAS), ("GB", GB_EXT, Z_GB_BAS)):
        for x in USBC_X[nom]:
            trous.append(bx(x - le / 2, x + le / 2, ext[3] - BERCEAU_PAROI - 1, ext[3] + 1,
                            zb - 1, zb + USBC[nom]["z"] + he / 2))
    # façade : logement du panneau décor (posé sur la ligne), bague et trou du bouton Power
    trous.append(bx(PANNEAU_X[0] - 0.15, PANNEAU_X[1] + 0.15, Y_AVANT - 1, Y_AVANT + PANNEAU_EP,
                    Z_COUPE - 1, Z_COUPE + PANNEAU_H + 0.15))
    px, pz = POWER
    trous.append(cyl_y(px, Y_AVANT, pz, POWER_BAGUE_D + 0.4, 3.0))
    trous.append(cyl_y(px, Y_AVANT + PAROI_AV / 2, pz, POWER_TROU_D, PAROI_AV + 2))
    for cote, ys in ((1, VENTS_HAUT_DROITE), (-1, VENTS_HAUT_GAUCHE)):                     # aérations hautes
        for y in ys:
            trous.append(bx(cote * (X_EXT - 5), cote * (X_EXT + 1), y - VENT_L / 2, y + VENT_L / 2, *VENTS_HAUT_Z))
    for x in VENTS_HAUT_ARRIERE:
        trous.append(bx(x - VENT_L / 2, x + VENT_L / 2, Y_ARRIERE - 5, Y_ARRIERE + 1, *VENTS_HAUT_Z))
    for (x, y) in PIONS:                                                                   # pions de la plaque décor
        trous.append(cyl_z(x, y, Z_PLAFOND - 1, PION_TROU, TOIT + 2))
    return p - union(trous)


# ------------------------------------------------------------------ plaques support
def fais_support_sn():
    """Plaque vissée sous le berceau du SN. Dessous : 2 rails pour le SSD, vissé par ses trous latéraux."""
    z1, z0 = Z_SN_BAS, Z_SUP_SN
    p = bx(-X_INT + 0.7, SN_EXT[1] + BOSS_L, Y_INT_AV + 1.0, SN_EXT[3], z0, z1)
    for (x, y) in BOSS_SN:
        p = p - cyl_z(x, y, z0 - 1, VIS_D, SUPPORT_EP + 2)
    al, ap, ah = SSD
    h_r = ah + 0.5
    for sy in (-1, 1):
        yr = SSD_Y + sy * (ap / 2 + SSD_JEU + SSD_RAIL_EP / 2)
        p = p + bx(SSD_X0, SSD_X0 + al, yr - SSD_RAIL_EP / 2, yr + SSD_RAIL_EP / 2, z0 - h_r, z0 + 0.01)
        z_t = z0 - ah + 3.0                    # trous latéraux d'un disque 2,5" : 3 mm au-dessus de sa face du bas
        if sy < 0:                             # rail côté façade : simple guide (pas la place d'un tournevis ni d'une tête)
            continue
        for x_c in (SSD_X0 + 12, SSD_X0 + al - 12):     # fentes : le SSD se monte dans les deux sens
            fente = Box(6, 10, VIS_D) + Pos(-3, 0, 0) * Rot(X=90) * Cylinder(VIS_D / 2, 10) \
                + Pos(3, 0, 0) * Rot(X=90) * Cylinder(VIS_D / 2, 10)
            p = p - Pos(x_c, yr, z_t) * fente
    return p


def fais_support_gb():
    """Plaque vissée sous le berceau du GB. Dessous : 2 petits rails pour caler le hub (velcro)."""
    z1, z0 = Z_GB_BAS, Z_SUP_GB
    p = bx(GB_EXT[0] - BOSS_L, GB_EXT[1] + BOSS_L, GB_EXT[2], GB_EXT[3], z0, z1)
    for (x, y) in BOSS_GB:
        p = p - cyl_z(x, y, z0 - 1, VIS_D, SUPPORT_EP + 2)
    hl, hp, hh = HUB
    for sy in (-1, 1):
        yr = GB_Y + HUB_DY + sy * (hp / 2 + 0.25 + 0.75)
        p = p + bx(GB_X - hl / 2, GB_X + hl / 2, yr - 0.75, yr + 0.75, z0 - 4, z0 + 0.01)
    return p


# ------------------------------------------------------------------ plaque décor du dessus (jaune + noir)
def fais_plaque_dessus():
    base = rrect(-X_EXT, X_EXT, Y_AVANT, Y_ARRIERE, CONGE_EXT, Z_TOIT, Z_HAUT)
    try:
        base = chamfer(base.edges().group_by(Axis.Z)[-1], 0.6)
    except Exception:
        pass
    for nom, (fx, fy, fl, fp) in FENTES.items():
        base = base - bx(fx - fl / 2, fx + fl / 2, fy - fp / 2, fy + fp / 2, Z_TOIT - 1, Z_HAUT + 1)
        try:                                              # léger évasement de l'entrée
            base = base - Pos(fx, fy, Z_HAUT - 0.8) * extrude(Rectangle(fl, fp), amount=0.85, taper=-45)
        except Exception:
            pass
    for (x, y) in PIONS:
        base = base - cyl_z(x, y, Z_TOIT - 0.5, PION_TROU, 1.5)
    g = GRAND_ECLAIR
    zn = Z_HAUT - NOIR_PROF
    motifs = [bx(SN_X - PLATEAU_SN[0] / 2, SN_X + PLATEAU_SN[0] / 2, SN_Y - PLATEAU_SN[1] / 2, SN_Y + PLATEAU_SN[1] / 2, zn, Z_HAUT + 1),
              bx(GB_X - PLATEAU_GB[0] / 2, GB_X + PLATEAU_GB[0] / 2, GB_Y - PLATEAU_GB[1] / 2, GB_Y + PLATEAU_GB[1] / 2, zn, Z_HAUT + 1),
              polygone([(x * g["ech_x"] + g["x0"], y * g["ech_y"] + g["y0"]) for x, y in ECLAIR_PTS], zn, Z_HAUT + 1)]
    noir = base & union(motifs)
    return base - noir, noir


# ------------------------------------------------------------------ panneau décor de la façade (v1 : contours OpenCV)
def charge_silhouette(hauteur_mm):
    """Masque de la forme sombre posée sur la ligne de silhouette.png (référence v1, en lecture seule)."""
    import numpy as np
    from PIL import Image
    img = np.asarray(Image.open(ICI / "silhouette.png").convert("L"), dtype=float)
    sombre = img < 70
    lignes_pleines = np.where(sombre.mean(axis=1) > 0.9)[0]
    haut_bande = lignes_pleines[0] if len(lignes_pleines) else img.shape[0]
    masque = sombre[:haut_bande]
    rr, cc = np.where(masque)
    masque = masque[rr.min():, cc.min():cc.max() + 1]
    px_par_mm = masque.shape[0] / hauteur_mm
    k = int(round(EPAISSIR * px_par_mm))                       # épaissit les traits fins
    if k > 0:
        m0 = np.pad(masque, k)
        epais = np.zeros_like(m0)
        for dy in range(-k, k + 1):
            for dx in range(-k, k + 1):
                if dx * dx + dy * dy <= k * k:
                    epais |= np.roll(np.roll(m0, dy, axis=0), dx, axis=1)
        masque = epais[k:-k, k:-k]
    if SCENE_SOL_SEUL:                                         # ne garde que ce qui touche le sol
        from scipy.ndimage import label
        etiq, _ = label(masque, structure=np.ones((3, 3)))
        au_sol = set(np.unique(etiq[-max(2, k + 1):])) - {0}
        masque = np.isin(etiq, list(au_sol))
    return masque, px_par_mm


def contours_silhouette(hauteur_mm):
    """Contours lisses (mm) : [(extérieur, [trous])]. Bas de l'image à y = 0, centrée en x."""
    import cv2
    import numpy as np
    masque, px_par_mm = charge_silhouette(hauteur_mm)
    h, w = masque.shape
    prolong = int(round(1.0 * px_par_mm))
    masque = np.vstack([masque, np.repeat(masque[-1:], prolong, axis=0)]).astype(np.float32)
    f = 6
    grand = cv2.resize(masque, (w * f, (h + prolong) * f), interpolation=cv2.INTER_LINEAR)
    grand = cv2.GaussianBlur(grand, (0, 0), sigmaX=f * 0.9)
    bin_ = (grand > 0.5).astype(np.uint8)
    cs, hier = cv2.findContours(bin_, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    ech = 1 / (px_par_mm * f)
    tol = 0.02 / ech

    def mm(c):
        c = cv2.approxPolyDP(c, tol, True)[:, 0, :]
        return [((x + 0.5) * ech - w / px_par_mm / 2, h / px_par_mm - (y + 0.5) * ech) for x, y in c]
    sortie = []
    if hier is None:
        return sortie
    for i, c in enumerate(cs):
        if hier[0][i][3] != -1 or cv2.contourArea(c) * ech * ech < 0.05:
            continue
        creux, j = [], hier[0][i][2]
        while j != -1:
            if cv2.contourArea(cs[j]) * ech * ech >= 0.05:
                creux.append(mm(cs[j]))
            j = hier[0][j][0]
        ext = mm(c)
        if len(ext) >= 3:
            sortie.append((ext, [t for t in creux if len(t) >= 3]))
    return sortie


def fais_panneau():
    """Panneau d'un seul tenant : plaque jaune + scène noire sur 0,8 mm côté visible."""
    sx = (PANNEAU_X[0] + PANNEAU_X[1]) / 2
    fil = lambda pts: Wire.make_polygon([(x, y, 0) for x, y in pts], close=True)
    formes = [extrude(Face(fil(ext), [fil(t) for t in creux]), amount=1) for ext, creux in contours_silhouette(SILHOUETTE_H)]
    forme = union(formes)
    ep = PANNEAU_EP
    plaque = bx(PANNEAU_X[0] - sx, PANNEAU_X[1] - sx, 0, PANNEAU_H, -ep, 0)
    prof = min(PANNEAU_PROF_NOIR, ep)
    noir = scale(forme, by=(1, 1, prof + 1)).moved(Pos(0, 0, -prof)) & plaque
    pl = PLAN_FACADE(sx, Z_COUPE)
    return pl * (plaque - noir), pl * noir


# ------------------------------------------------------------------ bouton Power, pieds, coupons
def eclair_face(echelle):
    return Polygon(*[(x * echelle, y * echelle) for x, y in ECLAIR_PTS], align=None)


def fais_power():
    pw = PLAN_FACADE(*POWER)
    bague = pw * Pos(0, 0, -1.5) * Cylinder(POWER_BAGUE_D / 2, 1.5, align=BAS_C)
    bague = bague - pw * Cylinder(POWER_TROU_D / 2 + 0.3, 10)
    disque = pw * Pos(0, 0, 3) * Cylinder(7.6, 2, align=BAS_C)
    eclair = pw * Pos(0, 0, 4.4) * extrude(eclair_face(0.42), amount=1.2, dir=(0, 0, 1))
    return bague, disque - eclair, eclair


def fais_pieds():
    pied = Cylinder(PIED_D / 2, PIED_H, align=BAS_C) + Pos(0, 0, PIED_H) * Cylinder(5.0, 0.8, align=BAS_C)
    return union([Pos(i * (PIED_D + 6), 0, 0) * pied for i in range(len(PIEDS))])


def fais_coupons():
    """Coupons de test (quelques minutes) : mêmes découpes que la coque, à essayer avant les grosses impressions."""
    k = KEYSTONE
    # 1. façade du bas : découpe keystone dans la paroi amincie à 2 mm + trou de LED
    c1 = bx(0, 34, 0, PAROI_AV, 0, 30) + bx(0, 34, 0, 12, 0, 1.2)
    c1 = c1 - bx(17 - k["larg"] / 2, 17 + k["larg"] / 2, -1, 9, 15 - k["haut"] / 2, 15 + k["haut"] / 2)
    c1 = c1 - bx(17 - 11, 17 + 11, k["paroi"], 9, 15 - 11, 15 + 11)
    c1 = c1 - cyl_y(3.5, PAROI_AV / 2, 26, LED_D, 10)
    # 2. façade du haut : trou du bouton Ø 16,2 avec le logement de la bague
    c2 = bx(0, 36, 0, PAROI_AV, 0, 34) + bx(0, 36, 0, 12, 0, 1.2)
    c2 = c2 - cyl_y(18, 0, 18, POWER_BAGUE_D + 0.4, 3.0) - cyl_y(18, PAROI_AV / 2, 18, POWER_TROU_D, 10)
    # 3. paroi arrière : trou du jack + découpe HDMI avec son dégagement
    c3 = bx(0, 46, 0, PAROI, 0, 22) + bx(0, 46, 0, 10, 0, 1.2)
    c3 = c3 - cyl_y(9, PAROI / 2, 12, JACK["d"], 10)
    v0, v1, hp = PORTS_ARRIERE["HDMI"]
    w = v1 - v0 + 2 * JEU_PORT
    c3 = c3 - bx(30 - w / 2, 30 + w / 2, -1, 5, 8, 8 + hp + 2 * JEU_PORT)
    c3 = c3 - bx(30 - w / 2 - 2.5, 30 + w / 2 + 2.5, -1, DEGAGEMENT_PROF, 6, 10 + hp + 2 * JEU_PORT)
    # 4. insert M3 : entretoise et bossage
    c4 = bx(0, 22, 0, 11, 0, 8) - cyl_z(5.5, 5.5, 1.5, INSERT_D, 10) - cyl_z(16.5, 5.5, -1, VIS_D, 12) \
        - cyl_z(16.5, 5.5, -1, TETE_D, 4)
    # 5. bout de berceau du GB (0,5 de jeu par côté) et bout de berceau du SN
    def bout(larg, nom_op):
        i = larg / 2 + JEU_OP
        o = i + BERCEAU_PAROI
        b = bx(-o, o, 0, 22, 0, 12) - bx(-i, i, BERCEAU_PAROI, 30, 1.2, 20)
        le, he = ENCOCHE_USBC
        return b - bx(o - BERCEAU_PAROI - 1, o + 1, 12 - le / 2 + 4, 12 + le / 2 + 4, 1.2, 1.2 + USBC[nom_op]["z"] + he / 2)
    c5, c6 = bout(GB[1], "GB"), bout(SN[1], "SN")
    return {"Coupon_keystone": c1, "Coupon_bouton": c2, "Coupon_jack_HDMI": c3, "Coupon_insert": c4,
            "Coupon_berceau_GB": c5, "Coupon_berceau_SN": c6}


# ------------------------------------------------------------------ construction
def construis(avec_panneau=True):
    coque = coque_brute()
    pieces = {"Dessous": fais_dessous(coque), "Dessus": fais_dessus(coque),
              "Support_SN_et_SSD": fais_support_sn(), "Support_GB_et_hub": fais_support_gb()}
    jaune, noir = fais_plaque_dessus()
    if PLAQUE_FUSIONNEE:                                   # une seule pièce jaune, motifs noirs incrustés dans sa face visible
        pieces["Dessus"], pieces["Dessus_noir"] = pieces["Dessus"].fuse(jaune).clean(), noir
    else:
        pieces["Plaque_dessus_jaune"], pieces["Plaque_dessus_noir"] = jaune, noir
    if avec_panneau:
        pieces["PanneauScene_jaune"], pieces["PanneauScene_noir"] = fais_panneau()
    pieces["Bague_power_noire"], pieces["Capuchon_power_jaune"], pieces["Capuchon_power_noir"] = fais_power()
    pieces[f"Pieds_x{len(PIEDS)}"] = fais_pieds()
    return pieces


# pièces qui ne font pas partie de l'assemblage (posées à plat à l'origine)
HORS_ASSEMBLAGE = ("Pieds_", "Coupon_")
COULEUR = {"Dessous": "noir", "Dessus": "jaune", "Dessus_noir": "noir", "Support_SN_et_SSD": "noir", "Support_GB_et_hub": "noir",
           "Plaque_dessus_jaune": "jaune", "Plaque_dessus_noir": "noir", "PanneauScene_jaune": "jaune",
           "PanneauScene_noir": "noir", "Bague_power_noire": "noir", "Capuchon_power_jaune": "jaune",
           "Capuchon_power_noir": "noir"}

pieces = construis(avec_panneau="--sans-panneau" not in sys.argv)
coupons = fais_coupons()
# 6. bout de feuillure, découpé dans les vraies pièces (paroi arrière, à gauche des ports) : les 2 doivent s'emboîter
_zone = lambda z0, z1: bx(-100, -65, Y_ARRIERE - 14, Y_ARRIERE + 1, z0, z1)
coupons["Coupon_feuillure_bas"] = pieces["Dessous"] & _zone(Z_COUPE - 10, Z_COUPE + LEVRE_H + 1)
coupons["Coupon_feuillure_haut"] = pieces["Dessus"] & _zone(Z_COUPE - 1, Z_COUPE + 10)

if __name__ == "__main__":
    print(f"{'pièce':24s} {'X':>7s} {'Y':>7s} {'Z':>7s}  volume cm3")
    for nom, p in {**pieces, **coupons}.items():
        bb = p.bounding_box()
        print(f"{nom:24s} {bb.size.X:7.1f} {bb.size.Y:7.1f} {bb.size.Z:7.1f}  {p.volume / 1000:8.1f}")
        export_stl(p, str(EXPORT / f"{nom}.stl"), tolerance=0.02, angular_tolerance=0.15)
    assemblage = Compound(children=[p for n, p in pieces.items() if not n.startswith(HORS_ASSEMBLAGE)])
    export_step(assemblage, str(EXPORT / "Retrotendo_v2_assemblage.step"))
    print("\nExport terminé :", EXPORT)

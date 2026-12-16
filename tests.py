"""Tests automatiques du modèle final (après toutes les opérations). Lancer : python tests.py
Sortie : une ligne par contrôle, puis le bilan. Code de retour 1 si un contrôle échoue.
"""
import struct
import sys
from itertools import combinations
from pathlib import Path

import numpy as np
from build123d import Cylinder, Pos, Rot

import console as c
from composants import composants
from parametres import *

EPS = 1.0            # mm3 : en dessous, deux volumes ne se touchent que par une face
resultats = []


def controle(nom, ok, detail=""):
    resultats.append((nom, bool(ok), detail))
    print(f"{'OK    ' if ok else 'ECHEC '} {nom}{' : ' + detail if detail else ''}")


def commun(a, b):
    """Volume commun à deux solides (0 si les boîtes englobantes ne se croisent pas)."""
    ba, bb = a.bounding_box(), b.bounding_box()
    if (ba.max.X <= bb.min.X or bb.max.X <= ba.min.X or ba.max.Y <= bb.min.Y or bb.max.Y <= ba.min.Y
            or ba.max.Z <= bb.min.Z or bb.max.Z <= ba.min.Z):
        return 0.0
    try:
        return (a & b).volume
    except Exception:
        return 0.0


def tube(x, y, z0, z1, d_int, d_ext):
    return c.cyl_z(x, y, z0, d_ext, z1 - z0) - c.cyl_z(x, y, z0 - 1, d_int, z1 - z0 + 2)


P = c.pieces
COQUE = {n: P[n] for n in ("Dessous", "Dessus", "Support_SN_et_SSD", "Support_GB_et_hub")}
COMP = composants()
TOIT_ET_PLAQUE = [n for n in P if n == "Dessus" or n.startswith(("Dessus_", "Plaque_dessus_"))]

# ------------------------------------------------------------------ 1. collisions matériel / pièces imprimées
print("\n--- 1. Collisions entre le matériel et les pièces imprimées")
for nom, (vol, cat) in COMP.items():
    touches = [(pn, commun(vol, p)) for pn, p in COQUE.items()]
    touches = [(pn, v) for pn, v in touches if v > EPS]
    controle(f"{nom} ne touche aucune pièce", not touches, ", ".join(f"{pn} {v:.0f} mm3" for pn, v in touches))

# ------------------------------------------------------------------ 2. collisions matériel / matériel, place des fiches
print("\n--- 2. Collisions entre composants, place des fiches et des câbles")
# une seule des deux positions de fiche USB-C sert (selon le sens de l'Operator) : elles ne se gênent pas entre elles
ignore = {frozenset(("Fiche_USBC_SN_G", "Fiche_USBC_SN_D")), frozenset(("Fiche_USBC_GB_G", "Fiche_USBC_GB_D"))}
mauvais = []
for (na, (va, _)), (nb, (vb, _)) in combinations(COMP.items(), 2):
    if frozenset((na, nb)) in ignore:
        continue
    v = commun(va, vb)
    if v > EPS:
        mauvais.append(f"{na} / {nb} {v:.0f} mm3")
controle("aucun composant n'en touche un autre", not mauvais, " ; ".join(mauvais))
fiches = [n for n, (_, cat) in COMP.items() if cat == "fiche"]
controle(f"{len(fiches)} places de fiche libres", not any(n in m for m in mauvais for n in fiches), ", ".join(fiches))

# marges verticales utiles
zc = Z_PCB_HAUT
marges = {"PicoPSU sous la plaque du SN": c.Z_SUP_SN - (zc + PICOPSU["haut"]),
          "RAM sous le SSD": (c.Z_SUP_SN - SSD[2] - 0.5) - (zc + RAM["haut"]),
          "ventirad sous la plaque du SN": c.Z_SUP_SN - (zc + VENTIRAD_HAUT),
          "ventirad sous le plafond": Z_PLAFOND - (zc + VENTIRAD_HAUT),
          "risers sous le hub": (c.Z_SUP_GB - HUB[2]) - (zc + RISERS["haut"]),
          "chipset sous les prises keystone": (KEYSTONE["z"] - 10.4) - (zc + CHIPSET["haut"]),
          "port PS/2 sous la coupe": Z_COUPE - (zc + PORTS_ARRIERE["PS2"][2] + JEU_PORT)}
for nom, v in marges.items():
    controle(f"marge {nom}", v >= 2.0, f"{v:.1f} mm")

# ------------------------------------------------------------------ 3. alignement des vis et des inserts
print("\n--- 3. Vis et inserts (contrôle sur la géométrie finale)")


def paire(nom, x, y, piece_vis, z_tete, piece_insert, z_insert, sens=1):
    """Vis M3 d'axe Z en (x, y). Tête appuyée à z_tete sur piece_vis, insert à partir de z_insert dans piece_insert.
    sens = +1 : la vis monte."""
    a, b = sorted((z_tete, z_insert + sens * INSERT_PROF))
    fut = c.cyl_z(x, y, a + 0.05, 3.0, b - a - 0.1)
    libre = commun(fut, COQUE[piece_vis]) < 0.5 and commun(fut, COQUE[piece_insert]) < 0.5
    za, zb = sorted((z_tete, z_tete + sens * 1.5))
    appui = tube(x, y, za, zb, VIS_D + 0.3, TETE_D - 0.4)                       # matière sous la tête
    r_appui = commun(appui, COQUE[piece_vis]) / appui.volume
    za, zb = sorted((z_insert + sens * 0.5, z_insert + sens * (INSERT_PROF - 1)))
    logement = c.cyl_z(x, y, za, INSERT_D - 0.3, zb - za)                        # trou de l'insert bien vide
    paroi = tube(x, y, za, zb, INSERT_D + 0.2, INSERT_D + 2.4)                   # 1,2 mm de matière autour
    r_paroi = commun(paroi, COQUE[piece_insert]) / paroi.volume
    ok = libre and r_appui > 0.9 and commun(logement, COQUE[piece_insert]) < 0.5 and r_paroi > 0.9
    controle(nom, ok, f"passage {'libre' if libre else 'BOUCHÉ'}, appui {r_appui:.0%}, matière autour de l'insert {r_paroi:.0%}")


for i, (x, y) in enumerate(COLONNES):
    paire(f"fermeture {i + 1} ({x:.1f} ; {y:.1f})", x, y, "Dessous", Z_TETE_VIS, "Dessus", Z_BOSSAGE)
    tete = c.cyl_z(x, y, Z_BAS - 0.5, TETE_D - 0.4, Z_TETE_VIS - Z_BAS)
    controle(f"fermeture {i + 1} : puits de la tête ouvert sous le dessous", commun(tete, P["Dessous"]) < 0.5)
for i, (x, y) in enumerate(c.BOSS_SN):
    paire(f"plaque SN {i + 1} ({x:.1f} ; {y:.1f})", x, y, "Support_SN_et_SSD", c.Z_SUP_SN, "Dessus", Z_SN_BAS)
for i, (x, y) in enumerate(c.BOSS_GB):
    paire(f"plaque GB {i + 1} ({x:.1f} ; {y:.1f})", x, y, "Support_GB_et_hub", c.Z_SUP_GB, "Dessus", Z_GB_BAS)
for i, (u, v) in enumerate(TROUS_CARTE):                    # carte : vis par le dessus, insert dans l'entretoise
    x, y = carte(u, v)
    logement = c.cyl_z(x, y, Z_PCB - 5.5, INSERT_D - 0.3, 5.4)
    paroi = tube(x, y, Z_PCB - 4.5, Z_PCB - 0.1, INSERT_D + 0.2, 7.6)
    r = commun(paroi, P["Dessous"]) / paroi.volume
    au_dessus = c.cyl_z(x, y, Z_PCB + 0.05, 9, 30)
    ok = commun(logement, P["Dessous"]) < 0.5 and r > 0.9 and commun(au_dessus, P["Dessous"]) < 0.5
    controle(f"entretoise carte {i + 1} (u {u} ; v {v})", ok, f"matière autour de l'insert {r:.0%}, sommet à z {Z_PCB}")

# ------------------------------------------------------------------ 4. découpes sur le modèle final
print("\n--- 4. Découpes vérifiées sur le modèle final")


def decoupe_rect(nom, piece, x, z, larg, haut, y0, y1, tol=0.2):
    """La découpe laisse passer larg x haut, mais pas (larg + 2 tol) x (haut + 2 tol)."""
    passe = c.bx(x - larg / 2 + 0.02, x + larg / 2 - 0.02, y0, y1, z - haut / 2 + 0.02, z + haut / 2 - 0.02)
    gros = c.bx(x - larg / 2 - tol, x + larg / 2 + tol, y0, y1, z - haut / 2 - tol, z + haut / 2 + tol)
    cadre = gros - passe
    r = commun(cadre, piece) / cadre.volume
    controle(nom, commun(passe, piece) < 0.3 and r > 0.9, f"{larg} x {haut} libre, bords pleins à {r:.0%}")


k = KEYSTONE
for i, kx in enumerate(k["x"]):
    decoupe_rect(f"keystone {i + 1} : découpe {k['larg']} x {k['haut']}", P["Dessous"], kx, k["z"], k["larg"], k["haut"],
                 Y_AVANT + 0.1, Y_AVANT + k["paroi"] - 0.1)
    derriere = c.bx(kx - 10.5, kx + 10.5, Y_AVANT + k["paroi"] + 0.05, Y_INT_AV, k["z"] - 10.5, k["z"] + 10.5)
    controle(f"keystone {i + 1} : paroi de {k['paroi']} mm, clip libre derrière", commun(derriere, P["Dessous"]) < 0.5)
    controle(f"keystone {i + 1} : entièrement dans le dessous", k["z"] + 11 < Z_COUPE)


def decoupe_ronde(nom, piece, x, z, d, y0, y1):
    passe = c.cyl_y(x, (y0 + y1) / 2, z, d - 0.05, y1 - y0)
    bord = c.cyl_y(x, (y0 + y1) / 2, z, d + 0.6, y1 - y0) - c.cyl_y(x, (y0 + y1) / 2, z, d + 0.05, y1 - y0 + 2)
    r = commun(bord, piece) / bord.volume
    controle(nom, commun(passe, piece) < 0.3 and r > 0.9, f"Ø {d} libre, bord plein à {r:.0%}")


decoupe_ronde("bouton Power : trou", P["Dessus"], POWER[0], POWER[1], POWER_TROU_D, Y_AVANT + 1.6, Y_INT_AV - 0.1)
decoupe_ronde("bouton Power : logement de la bague", P["Dessus"], POWER[0], POWER[1], POWER_BAGUE_D + 0.4, Y_AVANT, Y_AVANT + 1.45)
decoupe_ronde("jack 12 V : trou", P["Dessous"], JACK["x"], JACK["z"], JACK["d"], Y_INT_AR + 0.1, Y_ARRIERE - 0.1)
for x in LEDS_X:
    decoupe_ronde(f"LED x {x}", P["Dessous"], x, LED_Z, LED_D, Y_AVANT + 0.1, Y_INT_AV - 0.1)
for nom, (v0, v1, hp) in PORTS_ARRIERE.items():
    xa, xb = carte(0, v0)[0], carte(0, v1)[0]
    passe = c.bx(xa - JEU_PORT + 0.02, xb + JEU_PORT - 0.02, Y_INT_AR - 0.5, Y_ARRIERE + 0.5,
                 Z_PCB_HAUT - JEU_PORT + 0.02, Z_PCB_HAUT + hp + JEU_PORT - 0.02)
    controle(f"port {nom} : découpe avec {JEU_PORT} mm de jeu", commun(passe, P["Dessous"]) < 0.3,
             f"x {xa - JEU_PORT:.1f} à {xb + JEU_PORT:.1f}, z {Z_PCB_HAUT - JEU_PORT:.1f} à {Z_PCB_HAUT + hp + JEU_PORT:.1f}")
for nom, (fx, fy, fl, fp) in c.FENTES.items():
    passe = c.bx(fx - fl / 2 + 0.02, fx + fl / 2 - 0.02, fy - fp / 2 + 0.02, fy + fp / 2 - 0.02, Z_PLAFOND - 0.5, Z_HAUT + 0.5)
    v = sum(commun(passe, P[n]) for n in TOIT_ET_PLAQUE)
    controle(f"fente {nom} {fl} x {fp} ouverte dans le toit et la plaque", v < 0.3)
pan = c.bx(PANNEAU_X[0], PANNEAU_X[1], Y_AVANT - 0.5, Y_AVANT + PANNEAU_EP - 0.02, Z_COUPE + 0.02, Z_COUPE + PANNEAU_H)
controle("logement du panneau décor libre", commun(pan, P["Dessus"]) < 0.5)
fond = c.bx(PANNEAU_X[0], PANNEAU_X[1], Y_AVANT + PANNEAU_EP + 0.05, Y_AVANT + PANNEAU_EP + 1.0, Z_COUPE + 0.1, Z_COUPE + 3)
controle("fond du logement plein jusqu'à la ligne (derrière le panneau)", commun(fond, P["Dessus"]) / fond.volume > 0.95)
if "PanneauScene_jaune" in P:
    v = commun(P["PanneauScene_jaune"], P["Dessus"]) + commun(P["PanneauScene_noir"], P["Dessus"])
    controle("panneau décor : entre dans son logement", v < EPS, f"{v:.1f} mm3")

# ------------------------------------------------------------------ 5. les deux moitiés et les pièces rapportées
print("\n--- 5. Emboîtement")
v = commun(P["Dessous"], P["Dessus"])
controle("dessous et dessus ne se pénètrent pas", v < EPS, f"{v:.2f} mm3")
levre = c.anneau(LEVRE_EP - 0.05, 1.5 + LEVRE_EP, Z_COUPE + 0.2, Z_COUPE + LEVRE_H - 0.1)
controle("lèvre de la feuillure présente sur tout le tour du dessous", commun(levre, P["Dessous"]) / levre.volume > 0.97)
for a, b in (("Support_SN_et_SSD", "Dessus"), ("Support_GB_et_hub", "Dessus"), ("Support_SN_et_SSD", "Dessous"),
             ("Support_GB_et_hub", "Dessous"), (TOIT_ET_PLAQUE[1], "Dessus"), ("Bague_power_noire", "Dessus"),
             ("Support_SN_et_SSD", "Support_GB_et_hub")):
    v = commun(P[a], P[b])
    controle(f"{a} / {b} : pas de collision", v < EPS, f"{v:.2f} mm3")
if PLAQUE_FUSIONNEE:
    # tranche de 0,6 mm à cheval sur l'ancien joint, sans le bord ni les fentes : elle doit être entièrement jaune
    def tranche(z0, z1, marge):
        t = c.rrect(-X_EXT + marge, X_EXT - marge, Y_AVANT + marge, Y_ARRIERE - marge, CONGE_EXT - 1, z0, z1)
        for (fx, fy, fl, fp) in c.FENTES.values():
            t = t - c.bx(fx - fl / 2 - 0.9, fx + fl / 2 + 0.9, fy - fp / 2 - 0.9, fy + fp / 2 + 0.9, z0 - 1, z1 + 1)
        return t

    t = tranche(Z_TOIT - 0.3, Z_TOIT + 0.3, 1.0)
    r = commun(t, P["Dessus"]) / t.volume
    controle("plaque fusionnée : aucun vide à l'ancien joint", r > 0.99999, f"plein à {r:.3%}")
    for (x, y) in PIONS_PLAQUE:
        pion = c.cyl_z(x, y, Z_PLAFOND + 0.05, PION_TROU, TOIT + 1.0)
        r = commun(pion, P["Dessus"]) / pion.volume
        controle(f"plaque fusionnée : ancien trou de pion ({x} ; {y}) plein", r > 0.9999, f"{r:.2%}")
    t = tranche(Z_HAUT - NOIR_PROF - 0.4, Z_HAUT - 0.01, 1.0)
    vj, vn = commun(t, P["Dessus"]), commun(t, P["Dessus_noir"])
    controle("plaque fusionnée : face visible sans vide entre le jaune et le noir", abs(vj + vn - t.volume) < 0.5,
             f"jaune {vj:.0f} + noir {vn:.0f} = {vj + vn:.0f} mm3 sur {t.volume:.0f}")
    bb = P["Dessus"].bounding_box()
    controle("plaque fusionnée : hauteur du dessus", abs(bb.max.Z - Z_HAUT) < 1e-3 and abs(bb.min.Z - Z_COUPE) < 1e-3,
             f"z {bb.min.Z:.1f} à {bb.max.Z:.1f}, soit {bb.size.Z:.1f} mm")
for (x, y) in c.PIONS:
    pion = c.cyl_z(x, y, Z_PLAFOND + 0.1, PION_TROU - 0.2, TOIT + 0.8)
    controle(f"pion de plaque ({x} ; {y}) : trous alignés toit / plaque",
             commun(pion, P["Dessus"]) < 0.1 and commun(pion, P["Plaque_dessus_jaune"]) < 0.1 and commun(pion, P["Plaque_dessus_noir"]) < 0.1)

# ------------------------------------------------------------------ 6. zone imprimable de la P1S
print("\n--- 6. Zone imprimable (238 x 256 ou 256 x 228, moins 2 mm de marge)")


def tient(dx, dy):
    return any((dx <= zx and dy <= zy) for zx, zy in ZONES_P1S)


for nom, p in {**P, **c.coupons}.items():
    bb = p.bounding_box()
    d = sorted([bb.size.X, bb.size.Y, bb.size.Z], reverse=True)
    if nom in ("Dessous", "Dessus", "Plaque_dessus_jaune"):          # imprimées à plat, X et Y imposés
        dx, dy = bb.size.X, bb.size.Y
    else:
        dx, dy = d[0], d[1]
    ok = tient(dx, dy) or tient(dy, dx)
    controle(f"{nom} tient sur le plateau", ok and d[2] <= 250, f"{dx:.1f} x {dy:.1f}")
controle("coque en 2 pièces d'un seul tenant",
         len(P["Dessous"].solids()) == 1 and len(P["Dessus"].solids()) == 1,
         f"dessous {len(P['Dessous'].solids())} solide, dessus {len(P['Dessus'].solids())} solide")

# ------------------------------------------------------------------ 7. fichiers STL exportés
print("\n--- 7. Fichiers STL exportés")


def lis_stl(chemin):
    data = chemin.read_bytes()
    n = struct.unpack("<I", data[80:84])[0]
    if len(data) != 84 + 50 * n:
        raise ValueError("STL non binaire")
    a = np.frombuffer(data, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), count=n, offset=84)
    return a["v"].astype(np.float64)


def etanche(tri):
    pts = np.round(tri.reshape(-1, 3), 3)
    _, idx = np.unique(pts, axis=0, return_inverse=True)
    f = idx.reshape(-1, 3)
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
    _, nb = np.unique(e, axis=0, return_counts=True)
    return int((nb != 2).sum())


def traversees(tri, x, y, z0, z1):
    """Nombre de triangles traversés par la droite verticale (x, y) entre z0 et z1."""
    a, b, cc = tri[:, 0], tri[:, 1], tri[:, 2]
    d = (b[:, 1] - cc[:, 1]) * (a[:, 0] - cc[:, 0]) + (cc[:, 0] - b[:, 0]) * (a[:, 1] - cc[:, 1])
    ok = np.abs(d) > 1e-9
    d = np.where(ok, d, 1)
    l1 = ((b[:, 1] - cc[:, 1]) * (x - cc[:, 0]) + (cc[:, 0] - b[:, 0]) * (y - cc[:, 1])) / d
    l2 = ((cc[:, 1] - a[:, 1]) * (x - cc[:, 0]) + (a[:, 0] - cc[:, 0]) * (y - cc[:, 1])) / d
    l3 = 1 - l1 - l2
    dedans = ok & (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
    z = l1 * a[:, 2] + l2 * b[:, 2] + l3 * cc[:, 2]
    return int((dedans & (z > z0) & (z < z1)).sum())


STL = {}
for nom in list(P) + list(c.coupons):
    chemin = c.EXPORT / f"{nom}.stl"
    if not chemin.exists():
        controle(f"{nom}.stl existe", False, "lancer python console.py")
        continue
    tri = lis_stl(chemin)
    STL[nom] = tri
    bb = P.get(nom, c.coupons.get(nom)).bounding_box()
    taille = tri.reshape(-1, 3).max(axis=0) - tri.reshape(-1, 3).min(axis=0)
    a_jour = np.allclose(taille, [bb.size.X, bb.size.Y, bb.size.Z], atol=0.15)
    ouverts = etanche(tri)
    controle(f"{nom}.stl à jour et étanche", a_jour and ouverts == 0, f"{len(tri)} triangles, {ouverts} arête(s) ouverte(s)")

if "Dessous" in STL and "Dessus" in STL:
    for i, (x, y) in enumerate(COLONNES):
        n1 = traversees(STL["Dessous"], x, y, Z_BAS - 1, Z_COUPE + LEVRE_H + 1)
        n2 = traversees(STL["Dessus"], x, y, Z_BOSSAGE - 1, Z_BOSSAGE + INSERT_PROF - 0.5)
        controle(f"STL : trou de vis de fermeture {i + 1} percé dans le dessous et le dessus", n1 == 0 and n2 == 0)
    for i, (u, v) in enumerate(TROUS_CARTE):
        x, y = carte(u, v)
        n = traversees(STL["Dessous"], x, y, Z_PCB - 5.5, Z_PCB + 5)
        controle(f"STL : trou d'insert de l'entretoise {i + 1} percé", n == 0)
    for nom, pts, zb in (("SN", c.BOSS_SN, Z_SN_BAS), ("GB", c.BOSS_GB, Z_GB_BAS)):
        for i, (x, y) in enumerate(pts):
            n = traversees(STL["Dessus"], x, y, zb - 1, zb + INSERT_PROF - 0.5)
            cle = "Support_SN_et_SSD" if nom == "SN" else "Support_GB_et_hub"
            n += traversees(STL[cle], x, y, zb - SUPPORT_EP - 1, zb + 1) if cle in STL else 1
            controle(f"STL : trou de vis {i + 1} de la plaque {nom} percé (plaque et bossage)", n == 0)

# ------------------------------------------------------------------ bilan
echecs = [r for r in resultats if not r[1]]
print(f"\n=== {len(resultats) - len(echecs)} contrôles réussis sur {len(resultats)} ===")
for nom, _, detail in echecs:
    print("ECHEC :", nom, "->", detail)
sys.exit(1 if echecs else 0)

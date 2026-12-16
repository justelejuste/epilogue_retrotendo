"""Volumes de référence du matériel (carte, Operators, SSD, fiches, câbles...) aux cotes de parametres.py.

Chaque entrée : nom -> (volume, catégorie). Catégories :
  "materiel" : un objet réel (carte, ventirad, Operator, prise...)
  "fiche"    : la place qu'il faut garder libre pour une fiche et le départ de son câble
"""
from build123d import Cylinder, Pos, Rot

import console as c
from parametres import *


def boite_uv(u0, u1, v0, v1, z0, z1):
    (xa, ya), (xb, yb) = carte(u0, v0), carte(u1, v1)
    return c.bx(xa, xb, ya, yb, z0, z1)


def autour(d, z0, z1):
    (u, v), (du, dv) = d["uv"], d["taille"]
    return boite_uv(u - du / 2, u + du / 2, v - dv / 2, v + dv / 2, z0, z1)


def composants():
    zc = Z_PCB_HAUT
    m, f = "materiel", "fiche"
    d = {"Carte": (boite_uv(0, CARTE_P, 0, CARTE_L, Z_PCB, zc), m)}
    for nom, (v0, v1, hp) in PORTS_ARRIERE.items():
        d[f"Port_{nom}"] = (boite_uv(0, PORTS_PROF[nom], v0, v1, zc, zc + hp), m)
    (u, v), (du, dv) = VENTIRAD_UV, VENTIRAD
    d["Ventirad"] = (boite_uv(u - du / 2, u + du / 2, v - dv / 2, v + dv / 2, zc + 3, zc + VENTIRAD_HAUT), m)
    d["Chipset"] = (autour(CHIPSET, zc, zc + CHIPSET["haut"]), m)
    d["ATX24"] = (autour(ATX24, zc, zc + ATX24["haut"]), m)
    d["PicoPSU"] = (autour(PICOPSU, zc + ATX24["haut"], zc + PICOPSU["haut"]), m)
    d["P4"] = (autour(P4, zc, zc + P4["haut"]), m)
    d["RAM"] = (boite_uv(*RAM["u"], *RAM["v"], zc, zc + RAM["haut"]), m)
    d["Risers"] = (boite_uv(*RISERS["u"], *RISERS["v"], zc, zc + RISERS["haut"]), m)
    d["SATA"] = (boite_uv(*SATA["u"], *SATA["v"], zc, zc + SATA["haut"]), m)
    # Operators (posés contre le plafond, portés par les plaques support)
    d["SN_Operator"] = (c.bx(c.SN_X - SN[0] / 2, c.SN_X + SN[0] / 2, c.SN_Y - SN[1] / 2, c.SN_Y + SN[1] / 2,
                             Z_SN_BAS, Z_OP_HAUT), m)
    d["GB_Operator"] = (c.bx(c.GB_X - GB[0] / 2, c.GB_X + GB[0] / 2, c.GB_Y - GB[1] / 2, c.GB_Y + GB[1] / 2,
                             Z_GB_BAS, Z_OP_HAUT), m)
    lf, hf = FICHE_USBC
    for nom, y_dos in (("SN", c.SN_Y + SN[1] / 2), ("GB", c.GB_Y + GB[1] / 2)):
        for i, x in enumerate(c.USBC_X[nom]):
            z = c.USBC_Z[nom]
            d[f"Fiche_USBC_{nom}_{'GD'[i]}"] = (c.bx(x - lf / 2, x + lf / 2, y_dos, y_dos + PLACE_FICHE_USBC + PLACE_COUDE,
                                                      z - hf / 2, z + hf / 2), f)
    # SSD sous la plaque du SN, connecteur à droite, et la place des deux fiches SATA
    al, ap, ah = SSD
    z_ssd = c.Z_SUP_SN - ah - 0.25
    d["SSD"] = (c.bx(SSD_X0, SSD_X0 + al, c.SSD_Y - ap / 2, c.SSD_Y + ap / 2, z_ssd, z_ssd + ah), m)
    d["Fiches_SATA"] = (c.bx(SSD_X0 + al, SSD_X0 + al + 30, c.SSD_Y - ap / 2 + 4, c.SSD_Y - ap / 2 + 50, z_ssd, z_ssd + ah), f)
    hl, hp_, hh = HUB
    d["Hub"] = (c.bx(c.GB_X - hl / 2, c.GB_X + hl / 2, c.GB_Y + HUB_DY - hp_ / 2, c.GB_Y + HUB_DY + hp_ / 2,
                     c.Z_SUP_GB - hh, c.Z_SUP_GB), m)
    # prises keystone (partie qui traverse la découpe : 14,3 x 19,2) et fiche du câble HOTNOW derrière
    k = KEYSTONE
    kl, kp, _ = k["corps"]
    fl, fh, fp = FICHE_HOTNOW
    for i, kx in enumerate(k["x"]):
        y0 = Y_AVANT - k["depasse"]
        d[f"Keystone_{i + 1}"] = (c.bx(kx - kl / 2, kx + kl / 2, y0, y0 + kp, k["z"] - 9.6, k["z"] + 9.6), m)
        d[f"Fiche_HOTNOW_{i + 1}"] = (c.bx(kx - fl / 2, kx + fl / 2, y0 + kp, y0 + kp + fp, k["z"] - fh / 2, k["z"] + fh / 2), f)
    # bouton Power : corps dans le trou, écrou et bornes derrière la façade
    px, pz = POWER
    de, lg = POWER_CORPS
    d["Bouton_power"] = (c.cyl_y(px, Y_AVANT + PAROI_AV / 2, pz, 16.0, PAROI_AV)
                         + c.cyl_y(px, Y_INT_AV + lg / 2, pz, de, lg), m)
    # jack 12 V : filetage dans la paroi, corps et départ du câble à l'intérieur
    dj, lj = JACK["corps"]
    d["Jack_12V"] = (c.cyl_y(JACK["x"], Y_ARRIERE - PAROI / 2, JACK["z"], 8.0, PAROI)
                     + c.cyl_y(JACK["x"], Y_INT_AR - lj / 2, JACK["z"], dj, lj), m)
    return d


if __name__ == "__main__":
    # export pour les rendus (Blender) : un STL par composant + scene.json (pièces, couleurs, positions)
    import json
    from build123d import export_stl
    dossier = c.EXPORT / "composants"
    dossier.mkdir(exist_ok=True)
    scene = {"unite": "mm", "repere": "X largeur, Y profondeur (facade a Y negatif), Z hauteur, sol a Z = 0",
             "pieces": [], "composants": [], "pieds": [list(p) for p in PIEDS], "z_coupe": Z_COUPE,
             "dimensions": [LARGEUR, PROFONDEUR, Z_HAUT]}
    for nom in c.pieces:
        if nom.startswith("Pieds_"):
            continue
        scene["pieces"].append({"nom": nom, "fichier": f"{nom}.stl", "couleur": c.COULEUR[nom],
                                "moitie": "dessus" if nom in ("Dessus", "Dessus_noir", "Support_SN_et_SSD", "Support_GB_et_hub", "Plaque_dessus_jaune",
                                                              "Plaque_dessus_noir", "PanneauScene_jaune", "PanneauScene_noir",
                                                              "Bague_power_noire", "Capuchon_power_jaune", "Capuchon_power_noir") else "dessous"})
    for nom, (v, cat) in composants().items():
        export_stl(v, str(dossier / f"{nom}.stl"), tolerance=0.05, angular_tolerance=0.2)
        haut = nom in ("SN_Operator", "GB_Operator", "SSD", "Hub", "Bouton_power", "Fiches_SATA") or nom.startswith("Fiche_USBC")
        scene["composants"].append({"nom": nom, "fichier": f"composants/{nom}.stl", "categorie": cat,
                                    "moitie": "dessus" if haut else "dessous"})
    (c.EXPORT / "scene.json").write_text(json.dumps(scene, indent=1, ensure_ascii=False), encoding="utf-8")
    for nom, (v, cat) in composants().items():
        bb = v.bounding_box()
        print(f"{nom:20s} {cat:9s} x {bb.min.X:7.1f} {bb.max.X:7.1f}  y {bb.min.Y:7.1f} {bb.max.Y:7.1f}  z {bb.min.Z:6.1f} {bb.max.Z:6.1f}")

"""Projet Bambu Studio (.3mf) multi-plateaux, en PETG : toutes les pièces orientées pour l'impression.

Lancer :  python export_3mf.py            -> Export/Retrotendo_v2_corrige_P1S.3mf
          python export_3mf.py --tranche  -> tranche aussi le projet en ligne de commande (durée et grammes par plateau),
                                             puis vérifie dans le G-code qu'aucun trou n'est bouché (verifie_gcode.py)
Filaments (AMS) : 1 = jaune, 2 = noir.
"""
import contextlib
import io
import json
import os
import math
import re
import subprocess
import sys
import uuid
import zipfile
from collections import Counter
from datetime import date
from pathlib import Path

with contextlib.redirect_stdout(io.StringIO()):
    from console import pieces, coupons, EXPORT
    from parametres import LIT, PALETTE, PLAQUE_FUSIONNEE

from build123d import Compound, Pos, Rot

TOUT = {**pieces, **coupons}
PAS = LIT * 1.2                   # espacement des plateaux dans Bambu Studio
ECART = 8.0                       # espace entre pièces
LARG_MAX = 236.0
TOUR_L = 60.0                     # tour de purge large, donc peu profonde


# ---------------------------------------------------------------- orientation d'impression
def rotation(nom):
    if nom == "Dessus":
        return Rot(X=180)                      # à l'envers : toit (ou face visible de la plaque fusionnée) CONTRE le plateau
    if nom.startswith("Plaque_dessus"):
        return Rot(X=180)                      # face visible CONTRE le plateau (demande du 27/11/2026)
    if nom.startswith("PanneauScene"):
        return Rot(X=90)                       # face visible CONTRE le plateau : contours nets
    if nom.startswith(("Bague", "Capuchon")):
        return Rot(X=-90)                      # face visible vers le haut
    if nom.startswith(("Support_", "Coupon_feuillure_haut")):
        return Rot(X=180)                      # rails vers le haut
    return Rot()                               # dessous, pieds, coupons


REGLAGES_OBJET = {
    "PanneauScene": {"elefant_foot_compensation": "0", "initial_layer_line_width": "0.42", "wall_generator": "arachne",
                     "min_feature_size": "10%", "min_bead_width": "50%", "detect_thin_wall": "1"},
}
if PLAQUE_FUSIONNEE:                           # 1,6 mm pleins côté visible, comme la plaque à part : le remplissage ne se
    REGLAGES_OBJET["Dessus"] = {"bottom_shell_layers": "8"}          # devine pas à travers le jaune
GROUPES = {"Plaque_dessus": "Plaque_dessus_", "PanneauScene": "PanneauScene_", "Capuchon": "Capuchon_power_"}


def entree(nom, fil):
    """Objet du plan -> [(nom de partie, filament, forme)]. Un groupe = un objet à plusieurs couleurs."""
    if nom == "Dessus" and PLAQUE_FUSIONNEE:
        return [("Dessus", fil, TOUT["Dessus"]), ("Dessus_noir", PALETTE["noir"][0], TOUT["Dessus_noir"])]
    if nom in GROUPES:
        pref = GROUPES[nom]
        return [(n, PALETTE[n[len(pref):]][0], TOUT[n]) for n in TOUT if n.startswith(pref)]
    return [(nom, fil, TOUT[nom])]


def oriente(nom, parties):
    r = rotation(nom)
    parties = [(pn, f, r * p) for pn, f, p in parties]
    bb = Compound(children=[p for _, _, p in parties]).bounding_box()
    t = Pos(-bb.center().X, -bb.center().Y, -bb.min.Z)
    return [(pn, f, t * p) for pn, f, p in parties]


# ---------------------------------------------------------------- plateaux (nom sans / \ : * ? " < > |)
if PLAQUE_FUSIONNEE:
    HAUT = [("Dessus et plaque en une pièce (JAUNE et NOIR, face visible contre le plateau)", [("Dessus", 1)])]
else:
    HAUT = [("Dessus (JAUNE, toit contre le plateau)", [("Dessus", 1)]),
            ("Plaque du dessus (jaune et noir, face visible contre le plateau)", [("Plaque_dessus", 0)])]
PLATEAUX = [
    ("Dessous (NOIR)", [("Dessous", 2)]),
    *HAUT,
    ("Supports, pieds et bague (NOIR)",
     [("Support_SN_et_SSD", 2), ("Support_GB_et_hub", 2), ("Pieds_x4", 2), ("Bague_power_noire", 2)]),
    ("Décors bicolores (panneau face visible contre le plateau, capuchon)", [("PanneauScene", 0), ("Capuchon", 0)]),
    ("Coupons de test (NOIR)", [(n, 2) for n in coupons]),
]
PLATEAUX = [(f"{i} - {t}", [(n, f) for n, f in l if n in GROUPES and any(k.startswith(GROUPES[n]) for k in TOUT) or n in TOUT])
            for i, (t, l) in enumerate(PLATEAUX, 1)]
# tour de purge : (x, y) du coin avant gauche, pour les plateaux à 2 couleurs. Devant la grande pièce, elle tient entre la ligne
# de purge de départ (y de 2,6 à 4) et la pièce (y = 34), à droite du coin interdit de 18 x 28.
TOURS_OBJETS = {"Dessus": (100.0, 12.0), "Plaque_dessus": (100.0, 12.0),
                "PanneauScene": (100.0, 190.0)}                  # derrière le panneau
TOURS = {i: TOURS_OBJETS[n] for i, (_, l) in enumerate(PLATEAUX, 1) for n, _ in l if n in TOURS_OBJETS}
places_noms = {pn for _, lst in PLATEAUX for n, f in lst for pn, _, _ in entree(n, f)}
if set(TOUT) - places_noms:
    raise SystemExit(f"Pièces non placées : {sorted(set(TOUT) - places_noms)}")
for titre, _ in PLATEAUX:
    if re.search(r'[/\\:*?"<>|]', titre):
        raise SystemExit(f"Nom de plateau interdit : {titre}")


def range_plateau(objets):
    """Rangement en lignes, centré sur le plateau. objets = [(nom, filament, parties)]."""
    lignes, ligne, larg = [], [], 0
    for nom, fil, p in objets:
        bb = Compound(children=[q for _, _, q in p]).bounding_box()
        w, h = bb.size.X, bb.size.Y
        if ligne and larg + ECART + w > LARG_MAX:
            lignes.append(ligne); ligne, larg = [], 0
        ligne.append((nom, fil, p, w, h)); larg += (ECART if larg else 0) + w
    lignes.append(ligne)
    hauteur = sum(max(o[4] for o in l) for l in lignes) + ECART * (len(lignes) - 1)
    if hauteur > 226:
        raise SystemExit(f"Plateau trop chargé ({hauteur:.0f} mm)")
    sortie, y = [], hauteur / 2
    for l in lignes:
        h = max(o[4] for o in l)
        largeur = sum(o[3] for o in l) + ECART * (len(l) - 1)
        x = -largeur / 2
        for nom, fil, p, w, hh in l:
            sortie.append((nom, fil, p, x + w / 2, y - h / 2))
            x += w + ECART
        y -= h + ECART
    return sortie


# ---------------------------------------------------------------- écriture du 3MF
def soude(nom, forme):
    """Maillage dont les triangles voisins partagent leurs sommets. Sans cela, Bambu Studio peut mal refermer le contour
    d'un trou rond et le remplir : 2 trous de fermeture et 4 trous d'inserts du dessous étaient bouchés (30/11/2026)."""
    sommets, triangles = forme.tessellate(tolerance=0.03, angular_tolerance=0.2)
    places, points, indice = {}, [], []
    for s in sommets:
        c = (round(s.X, 4) + 0.0, round(s.Y, 4) + 0.0, round(s.Z, 4) + 0.0)
        if c not in places:
            places[c] = len(points)
            points.append(c)
        indice.append(places[c])
    tris = [(indice[a], indice[b], indice[k]) for a, b, k in triangles]
    tris = [t for t in tris if len(set(t)) == 3]
    aretes = Counter((t[i], t[(i + 1) % 3]) for t in tris for i in range(3))
    if any(aretes[(b, a)] != n for (a, b), n in list(aretes.items())):
        raise SystemExit(f"Maillage ouvert ou mal orienté : {nom}")
    return points, tris


NS = ('xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
      'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
      'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p"')
OBJ_PATH = "/3D/Objects/console.model"

maillages, ressources, items, reglages, plaques, resume = [], [], [], [], [], []
colonnes = math.ceil(math.sqrt(len(PLATEAUX)))
nid = 1
for ip, (titre, liste) in enumerate(PLATEAUX):
    cx = LIT / 2 + (ip % colonnes) * PAS
    cy = LIT / 2 - (ip // colonnes) * PAS
    places = range_plateau([(n, f, oriente(n, entree(n, f))) for n, f in liste])
    boites = [Compound(children=[q for _, _, q in p]).bounding_box() for _, _, p, _, _ in places]
    # coin avant gauche interdit (18 x 28) : tout le plateau est reculé derrière la bande de 28 mm (+ 6 de marge)
    y_min = LIT / 2 + min(dy - b.size.Y / 2 for (_, _, _, _, dy), b in zip(places, boites))
    y_max = LIT / 2 + max(dy + b.size.Y / 2 for (_, _, _, _, dy), b in zip(places, boites))
    recul = max(0.0, min(34 - y_min, LIT - 3 - y_max))
    if any(n == "PanneauScene" for n, _ in liste):          # décors : devant, la tour de purge derrière
        recul = 34 - y_min
    places = [(n, f, p, dx, dy + recul) for n, f, p, dx, dy in places]
    x_min = LIT / 2 + min(dx - b.size.X / 2 for (_, _, _, dx, _), b in zip(places, boites))
    x_max = LIT / 2 + max(dx + b.size.X / 2 for (_, _, _, dx, _), b in zip(places, boites))
    if x_min < 2 or x_max > LIT - 2 or y_min + recul < 30 or y_max + recul > LIT - 2:
        raise SystemExit(f"Plateau {ip + 1} : pièces hors de la zone imprimable")
    instances = []
    for nom, fil, parties, dx, dy in places:
        composants_, parts_cfg = [], []
        for pn, pf, p in parties:
            sommets, triangles = soude(pn, p)
            mesh_id = nid
            nid += 1
            v = "\n".join(f'     <vertex x="{a:.4f}" y="{b:.4f}" z="{k:.4f}"/>' for a, b, k in sommets)
            t = "\n".join(f'     <triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in triangles)
            maillages.append(f'  <object id="{mesh_id}" p:UUID="{uuid.uuid4()}" type="model">\n   <mesh>\n'
                             f'    <vertices>\n{v}\n    </vertices>\n    <triangles>\n{t}\n    </triangles>\n'
                             '   </mesh>\n  </object>')
            composants_.append(f'    <component p:path="{OBJ_PATH}" objectid="{mesh_id}" p:UUID="{uuid.uuid4()}" '
                               'transform="1 0 0 0 1 0 0 0 1 0 0 0"/>')
            parts_cfg.append(f'    <part id="{mesh_id}" subtype="normal_part">\n      <metadata key="name" value="{pn}"/>\n'
                             '      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
                             f'      <metadata key="extruder" value="{pf}"/>\n    </part>')
        obj_id = nid
        nid += 1
        fil_obj = parties[0][1]
        ressources.append(f'  <object id="{obj_id}" p:UUID="{uuid.uuid4()}" type="model">\n   <components>\n'
                          + "\n".join(composants_) + "\n   </components>\n  </object>")
        items.append(f'  <item objectid="{obj_id}" p:UUID="{uuid.uuid4()}" '
                     f'transform="1 0 0 0 1 0 0 0 1 {cx + dx:.4f} {cy + dy:.4f} 0" printable="1"/>')
        extra = "".join(f'    <metadata key="{k}" value="{v}"/>\n' for k, v in REGLAGES_OBJET.get(nom, {}).items())
        reglages.append(f'  <object id="{obj_id}">\n    <metadata key="name" value="{nom}"/>\n'
                        f'    <metadata key="extruder" value="{fil_obj}"/>\n' + extra + "\n".join(parts_cfg)
                        + "\n  </object>")
        instances.append(f'    <model_instance>\n      <metadata key="object_id" value="{obj_id}"/>\n'
                         f'      <metadata key="instance_id" value="0"/>\n'
                         f'      <metadata key="identify_id" value="{1000 + obj_id}"/>\n    </model_instance>')
        bb = Compound(children=[q for _, _, q in parties]).bounding_box()
        resume.append((ip + 1, nom + (f" ({len(parties)} couleurs)" if len(parties) > 1 else ""), fil_obj,
                       bb.size.X, bb.size.Y, bb.size.Z))
    plaques.append(f'  <plate>\n    <metadata key="plater_id" value="{ip + 1}"/>\n'
                   f'    <metadata key="plater_name" value="{titre}"/>\n    <metadata key="locked" value="false"/>\n'
                   + "\n".join(instances) + "\n  </plate>")

entete = '<?xml version="1.0" encoding="UTF-8"?>\n'
modele_objets = (entete + f'<model unit="millimeter" xml:lang="en-US" {NS}>\n'
                 ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n <resources>\n'
                 + "\n".join(maillages) + "\n </resources>\n <build/>\n</model>\n")
modele = (entete + f'<model unit="millimeter" xml:lang="en-US" {NS}>\n'
          ' <metadata name="Application">BambuStudio-02.03.01.51</metadata>\n'
          ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
          ' <metadata name="Title">Retrotendo v2</metadata>\n'
          f' <metadata name="CreationDate">{date.today()}</metadata>\n'
          ' <resources>\n' + "\n".join(ressources) + '\n </resources>\n'
          f' <build p:UUID="{uuid.uuid4()}">\n' + "\n".join(items) + "\n </build>\n</model>\n")
config = entete + "<config>\n" + "\n".join(reglages) + "\n" + "\n".join(plaques) + "\n</config>\n"
types = (entete + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
         ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
         ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
         ' <Default Extension="png" ContentType="image/png"/>\n'
         ' <Default Extension="gcode" ContentType="text/x.gcode"/>\n</Types>\n')
rels = (entete + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        ' <Relationship Target="/3D/3dmodel.model" Id="rel-1" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n')
rels_modele = (entete + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
               f' <Relationship Target="{OBJ_PATH}" Id="rel-1" '
               'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n')

# ---------------------------------------------------------------- réglages du projet (P1S, buse 0,4) en PETG
# réglages d'un projet Bambu Studio P1S (buse 0,4), adaptés au PETG ci-dessous
SOURCE_REGLAGES = EXPORT.parent / "reglages" / "project_settings_P1S.config"
# dossier d'installation de Bambu Studio : variable d'environnement BAMBU_STUDIO pour le changer
BAMBU_DIR = Path(os.environ.get("BAMBU_STUDIO", r"C:\Program Files\Bambu Studio"))
COULEURS = {1: "#F5B800", 2: "#1A1A1A"}
rp = json.loads(SOURCE_REGLAGES.read_text(encoding="utf-8"))
PROFIL_PETG = "Bambu PETG Basic @BBL X1C"
DOSSIER_FIL = BAMBU_DIR / "resources" / "profiles" / "BBL" / "filament"


def profil_filament(nom):
    d = json.loads((DOSSIER_FIL / f"{nom}.json").read_text(encoding="utf-8"))
    if d.get("inherits"):
        base = profil_filament(d["inherits"])
        base.update(d)
        return base
    return d


petg = profil_filament(PROFIL_PETG)
n_fil = len(rp["filament_colour"])
for k, v in petg.items():                                   # PETG partout, y compris l'héritage et l'identifiant
    ancien = rp.get(k)
    if not isinstance(v, list) or not isinstance(ancien, list) or not v or len(ancien) % n_fil:
        continue
    par_fil = len(ancien) // n_fil
    vals = (v * par_fil)[:par_fil] if len(v) != par_fil else v
    rp[k] = vals * n_fil
rp["filament_settings_id"] = [PROFIL_PETG] * n_fil
rp["filament_ids"] = [petg["filament_id"]] * n_fil          # GFG00
rp["default_filament_profile"] = [PROFIL_PETG]
groupe = list(rp.get("inherits_group", []))
if len(groupe) >= n_fil + 1:
    groupe[1:n_fil + 1] = [PROFIL_PETG] * n_fil
rp["inherits_group"] = [PROFIL_PETG if "PLA" in g else g for g in groupe]
couleurs = list(rp["filament_colour"])
for i, col in COULEURS.items():
    couleurs[i - 1] = col
rp["filament_colour"] = couleurs
rp["sparse_infill_density"] = "15%"
# --- réglages d'impression adaptés au PETG (le profil de départ est le « 0.20mm Standard », pensé pour le PLA)
rp["wall_loops"] = "3"                                      # parois de 2,5 mm pleines : solide autour des inserts et de la feuillure
rp["sparse_infill_pattern"] = "gyroid"                      # la grille se recroise : la buse accroche les bourrelets de PETG
rp["outer_wall_speed"] = ["120"] * len(rp["outer_wall_speed"])   # paroi visible plus lente : brillance régulière
rp["thick_bridges"] = "1"                                   # ponts épais : dessus des fentes, des ports, des keystones
rp["brim_type"] = "no_brim"                                 # le PETG accroche fort au PEI texturé, et les grandes pièces n'ont pas la place
rp["enable_support"] = "0"                                  # toutes les pièces s'impriment sans supports
rp["curr_bed_type"] = "Textured PEI Plate"
rp["prime_tower_width"] = str(TOUR_L)
rp["prime_tower_brim_width"] = "2"
PURGES = {1: {2: 450}, 2: {1: 750}}                         # mm3 : le noir déteint sur le jaune s'il est mal purgé
rp["flush_volumes_matrix"] = [str(0 if i == j else PURGES.get(i, {}).get(j, 500))
                              for i in range(1, n_fil + 1) for j in range(1, n_fil + 1)]
rp["flush_multiplier"] = ["1.0"]
rp["reduce_crossing_wall"] = "1"                            # le PETG suinte
rp["retraction_length"] = ["1.0"] * len(rp["retraction_length"])
rp["filament_retraction_length"] = ["1.0"] * len(rp.get("filament_retraction_length", ["1.0"] * n_fil))
# première couche : plateau plus chaud et dépose lente, pour bien écraser le PETG jusqu'au fond du plateau
for _k, _v in (("textured_plate_temp_initial_layer", "80"), ("initial_layer_speed", "30"), ("initial_layer_infill_speed", "30")):
    print(f"  {_k} : {rp[_k]} -> {_v}")
    rp[_k] = [_v] * len(rp[_k]) if isinstance(rp[_k], list) else _v
rp["filament_minimal_purge_on_wipe_tower"] = ["30"] * len(rp["filament_minimal_purge_on_wipe_tower"])
rp["wipe_tower_x"] = [f"{TOURS.get(i + 1, (165.0, 220.0))[0]:.1f}" for i in range(len(PLATEAUX))]
rp["wipe_tower_y"] = [f"{TOURS.get(i + 1, (165.0, 220.0))[1]:.1f}" for i in range(len(PLATEAUX))]
for nom, regl in REGLAGES_OBJET.items():
    for k in regl:
        if k not in rp:
            raise SystemExit(f"réglage inconnu du projet Bambu : {k}")
pla = [k for k, v in rp.items() if "PLA" in json.dumps(v) and "gcode" not in k and k != "filament_notes"]
if pla:
    print("ATTENTION : réglages qui parlent encore de PLA :", pla)

gcode_couches = entete + "<custom_gcodes_per_layer>\n</custom_gcodes_per_layer>\n"
SORTIE = EXPORT / ("Retrotendo_v2_corrige_P1S.3mf" if PLAQUE_FUSIONNEE else "Retrotendo_v2_P1S.3mf")
with zipfile.ZipFile(SORTIE, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("Metadata/custom_gcode_per_layer.xml", gcode_couches)
    z.writestr("Metadata/project_settings.config", json.dumps(rp, indent=4, ensure_ascii=False))
    z.writestr("[Content_Types].xml", types)
    z.writestr("_rels/.rels", rels)
    z.writestr("3D/3dmodel.model", modele)
    z.writestr("3D/_rels/3dmodel.model.rels", rels_modele)
    z.writestr(OBJ_PATH.lstrip("/"), modele_objets)
    z.writestr("Metadata/model_settings.config", config)

print(f"{'plateau':>7s}  {'pièce':30s} {'fil':>3s} {'X':>6s} {'Y':>6s} {'Z':>6s}")
for r in resume:
    print(f"{r[0]:>7d}  {r[1]:30s} {r[2]:>3d} {r[3]:6.1f} {r[4]:6.1f} {r[5]:6.1f}")
print(f"\n{len(PLATEAUX)} plateaux -> {SORTIE}")

# ---------------------------------------------------------------- tranchage en ligne de commande
if "--tranche" in sys.argv:
    BAMBU = str(BAMBU_DIR / "bambu-studio.exe")
    dossier = EXPORT / "tranche"
    dossier.mkdir(exist_ok=True)
    for f in dossier.glob("*"):
        if f.is_file():
            f.unlink()
    subprocess.run([BAMBU, "--slice", "0", "--outputdir", str(dossier), str(SORTIE)], check=False)
    res = dossier / "result.json"
    if not res.exists():
        raise SystemExit("Pas de result.json : le tranchage a échoué")
    r = json.loads(res.read_text(encoding="utf-8"))
    print("return_code :", r.get("return_code"), "| error_string :", r.get("error_string"))
    total_s, total_g, lignes = 0, 0.0, []
    for i, (titre, _) in enumerate(PLATEAUX, 1):
        g = dossier / f"plate_{i}.gcode"
        if not g.exists():
            lignes.append(f"| {i} | {titre} | NON TRANCHÉ | |")
            continue
        tete = g.read_text(encoding="utf-8", errors="ignore")[:20000]
        m = re.search(r"total estimated time: ([^\n;]+)", tete)
        duree = m.group(1).strip() if m else "?"
        sec = sum(int(n) * {"d": 86400, "h": 3600, "m": 60, "s": 1}[u] for n, u in re.findall(r"(\d+)([dhms])", duree))
        m = re.search(r"total filament weight \[g\] : ([^\n]+)", tete)
        gr = sum(float(x) for x in m.group(1).split(",")) if m else 0.0
        total_s += sec; total_g += gr
        lignes.append(f"| {i} | {titre} | {duree} | {gr:.0f} g |")
    lignes.append(f"| | **Total** | **{total_s // 3600} h {total_s % 3600 // 60:02d}** | **{total_g:.0f} g** |")
    tableau = "| Plateau | Pièces | Durée | Filament |\n|---|---|---|---|\n" + "\n".join(lignes)
    (EXPORT / "tranchage.md").write_text(tableau + "\n", encoding="utf-8")
    print(tableau, flush=True)
    # dernier contrôle, sur ce que l'imprimante va vraiment déposer
    if subprocess.run([sys.executable, "-B", str(EXPORT.parent / "verifie_gcode.py"), str(SORTIE), str(dossier)]).returncode:
        raise SystemExit("Des trous sont bouchés dans le G-code : ne pas imprimer ce fichier")

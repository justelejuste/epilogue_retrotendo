"""Décor de la façade sans la plaque jaune : seulement Pikachu et l'herbe, en noir, sur un plateau.

Lancer :  python decor_seul.py   -> Export/Decor_net_P1S.3mf, tranché et contrôlé, et plan_images/decor_net.png
Le dessin vient de decor_formes.py (courbes refaites pour une buse de 0,4 mm).
Les éléments gardent leur place dans la scène. Face visible CONTRE le plateau, donc scène inversée haut-bas vue de dessus.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import uuid
import zipfile
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import decor_formes
import parametres as p

import numpy as np
from build123d import Box, Compound, Face, Pos, Rot, Wire, export_stl, extrude

EP = p.PANNEAU_EP                                   # 1,6 mm : à fleur dans le creux de la façade
CX = (p.PANNEAU_X[0] + p.PANNEAU_X[1]) / 2


def prepare():
    """Scène extrudée sur EP, retournée haut-bas : la face visible est en bas, sur le plateau. X = 0 au milieu du creux, Y = 0 au sol."""
    fil = lambda q: Wire.make_polygon([(x, y, 0) for x, y in q], close=True)
    coupe = Pos(0, 50, 0) * Box(400, 100, 10)                    # coupe droite au sol
    return [Rot(X=180) * (extrude(Face(fil(ext), [fil(t) for t in trous]), amount=-EP, dir=(0, 0, 1)) & coupe) for ext, trous in decor_formes.formes()]


morceaux = sorted((s for q in prepare() for s in q.solids()), key=lambda s: s.bounding_box().min.X)
forme = Compound(children=morceaux)
b = forme.bounding_box()
assert abs(b.size.Z - EP) < 1e-3 and abs(b.min.Z) < 1e-3
if not all(m.is_valid for m in morceaux):
    raise SystemExit("Forme invalide")
export_stl(forme, str(ICI / "Export" / "Decor_net.stl"), tolerance=0.01, angular_tolerance=0.1)


def soude(q):
    sommets, triangles = q.tessellate(tolerance=0.01, angular_tolerance=0.1)
    places, pts, indice = {}, [], []
    for s in sommets:
        k = (round(s.X, 4) + 0.0, round(s.Y, 4) + 0.0, round(s.Z, 4) + 0.0)
        if k not in places:
            places[k] = len(pts)
            pts.append(k)
        indice.append(places[k])
    tris = [t for t in ((indice[i], indice[j], indice[k]) for i, j, k in triangles) if len(set(t)) == 3]
    ar = Counter((t[i], t[(i + 1) % 3]) for t in tris for i in range(3))
    if any(ar[(j, i)] != n for (i, j), n in list(ar.items())):
        raise SystemExit("Maillage ouvert")
    return pts, tris


pts, tris = soude(forme)
X, Y = 128.0, 128.0 - (b.min.Y + b.max.Y) / 2
assert 20 < X + b.min.X and X + b.max.X < 254 and 30 < Y + b.min.Y and Y + b.max.Y < 254

# ---------------------------------------------------------------- 3MF (filament 2 = noir)
E, OBJ, u = '<?xml version="1.0" encoding="UTF-8"?>\n', "/3D/Objects/decor.model", uuid.uuid4
NS = ('xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
      'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p"')
REL, TYPE = "http://schemas.openxmlformats.org/package/2006/relationships", "http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"
with zipfile.ZipFile(next((ICI / "Export").glob("Retrotendo_v2*_P1S.3mf"))) as src:
    rp = json.loads(src.read("Metadata/project_settings.config"))
for k in ("wipe_tower_x", "wipe_tower_y"):
    rp[k] = rp[k][:1]
# choisis en mesurant le G-code : pas de compensation du pied d'éléphant (elle rétrécit les grandes formes mais pas les brins),
# et des passages progressifs de 2 lignes à 1 vers la pointe des brins (sinon des pointes se détachent)
FINS = {"elefant_foot_compensation": "0", "initial_layer_line_width": "0.42", "wall_generator": "arachne", "detect_thin_wall": "1",
        "min_feature_size": "10%", "min_bead_width": "60%", "wall_transition_length": "40", "wall_transition_angle": "25",
        "infill_wall_overlap": "40%", "bottom_surface_pattern": "monotonicline"}       # face visible sans petits vides
# contours tracés lentement et sans à-coups (profil d'origine : 120 mm/s et 5000 mm/s2)
LENT = {"outer_wall_speed": "30", "inner_wall_speed": "50", "internal_solid_infill_speed": "80", "top_surface_speed": "60",
        "gap_infill_speed": "30", "initial_layer_speed": "20", "initial_layer_infill_speed": "30",
        "outer_wall_acceleration": "1000", "inner_wall_acceleration": "1500", "top_surface_acceleration": "1500"}
ESSAI = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)       # pour comparer : python decor_seul.py wall_generator=classic
for k, val in ESSAI.items():
    (LENT if k in LENT else FINS)[k] = val
for k, val in LENT.items():
    if k not in rp:
        raise SystemExit(f"réglage inconnu : {k}")
    rp[k] = [val] * len(rp[k]) if isinstance(rp[k], list) else val
v = "\n".join(f'<vertex x="{i:.4f}" y="{j:.4f}" z="{k:.4f}"/>' for i, j, k in pts)
t = "\n".join(f'<triangle v1="{i}" v2="{j}" v3="{k}"/>' for i, j, k in tris)
md = lambda **k: "".join(f'<metadata key="{a}" value="{x}"/>' for a, x in k.items())
fichiers = {
    "Metadata/project_settings.config": json.dumps(rp, indent=4, ensure_ascii=False),
    "[Content_Types].xml": E + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>',
    "_rels/.rels": E + f'<Relationships xmlns="{REL}"><Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="{TYPE}"/></Relationships>',
    "3D/3dmodel.model": E + f'<model unit="millimeter" xml:lang="en-US" {NS}>\n<metadata name="Application">BambuStudio-02.03.01.51</metadata>\n'
        f'<metadata name="BambuStudio:3mfVersion">1</metadata>\n<resources>\n<object id="2" p:UUID="{u()}" type="model"><components>'
        f'<component p:path="{OBJ}" objectid="1" p:UUID="{u()}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/></components></object>\n</resources>\n'
        f'<build p:UUID="{u()}">\n<item objectid="2" p:UUID="{u()}" transform="1 0 0 0 1 0 0 0 1 {X:.4f} {Y:.4f} 0" printable="1"/>\n</build>\n</model>',
    "3D/_rels/3dmodel.model.rels": E + f'<Relationships xmlns="{REL}"><Relationship Target="{OBJ}" Id="rel-1" Type="{TYPE}"/></Relationships>',
    OBJ.lstrip("/"): E + f'<model unit="millimeter" xml:lang="en-US" {NS}>\n<metadata name="BambuStudio:3mfVersion">1</metadata>\n<resources>\n'
        f'<object id="1" p:UUID="{u()}" type="model">\n<mesh>\n<vertices>\n{v}\n</vertices>\n<triangles>\n{t}\n</triangles>\n</mesh>\n</object>\n'
        '</resources>\n<build/>\n</model>',
    "Metadata/model_settings.config": E + f'<config>\n<object id="2">{md(name="Decor_net", extruder="2", **FINS)}\n'
        f'<part id="1" subtype="normal_part">{md(name="Decor_net", matrix="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1", extruder="2")}</part>\n</object>\n'
        f'<plate>{md(plater_id="1", plater_name="Decor net (NOIR, face visible contre le plateau)", locked="false")}'
        f'<model_instance>{md(object_id="2", instance_id="0", identify_id="1002")}</model_instance></plate>\n</config>\n',
}
SORTIE = ICI / "Export" / "Decor_net_P1S.3mf"
with zipfile.ZipFile(SORTIE, "w", zipfile.ZIP_DEFLATED) as z:
    for nom, texte in fichiers.items():
        z.writestr(nom, texte)
print(f"{len(morceaux)} éléments, {b.size.X:.0f} x {b.size.Y:.1f} x {b.size.Z:.1f} mm -> {SORTIE.name}", flush=True)

# ---------------------------------------------------------------- tranchage, contrôle, et chaque élément est-il bien déposé ?
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run([os.path.join(os.environ.get("BAMBU_STUDIO", r"C:\Program Files\Bambu Studio"), "bambu-studio.exe"), "--slice", "0", "--outputdir", tmp, str(SORTIE)],
                   check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    r = json.loads((Path(tmp) / "result.json").read_text(encoding="utf-8"))
    if r["return_code"]:
        raise SystemExit(f"Tranchage : {r['error_string']}")
    g = (Path(tmp) / "plate_1.gcode").read_text(encoding="utf-8", errors="ignore")[:20000]
    print("tranchage :", r["error_string"], "|", re.search(r"total estimated time: ([^\n;]+)", g).group(1).strip(), "|",
          re.search(r"total filament weight \[g\] : ([^\n]+)", g).group(1), "g | avertissement :",
          r["sliced_plates"][0].get("warning_message") or "aucun", flush=True)
    if subprocess.run([sys.executable, "-B", str(ICI / "verifie_gcode.py"), str(SORTIE), tmp]).returncode:
        raise SystemExit("Contrôle du G-code : erreur")
    sys.argv = ["", str(SORTIE), tmp]
    import cv2
    import verifie_gcode as vg
    tri = vg.lis_projet()[0][0][1][0]
    modele = vg.masque(tri, EP / 2)
    nb, etiq = cv2.connectedComponents(modele, connectivity=8)
    pire, couches, lot1 = np.full(nb, 1.0), 0, None
    for z, lot in vg.couches(Path(tmp) / "plate_1.gcode"):
        d = np.zeros_like(modele)
        for larg, q in lot:
            cv2.polylines(d, [np.round((np.array(q) / vg.RES - 0.5) * 16).astype(np.int32)], False, 1, max(1, round(larg / vg.RES)), cv2.LINE_8, 4)
        couches += 1
        lot1 = lot if lot1 is None else lot1
        for k in range(1, nb):
            pire[k] = min(pire[k], d[etiq == k].mean())
print(f"{couches} couches ; {nb - 1} éléments distincts dans la section ; part déposée, pire couche : {pire[1:].min():.0%} (moyenne {pire[1:].mean():.0%})")
if pire[1:].min() < 0.7:
    raise SystemExit("Un élément est mal déposé")

# ---------------------------------------------------------------- aperçu : 1re couche réelle, et résultat vu de face
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

FIN = 0.03                                          # mm par pixel
ox, oy = X + p.PANNEAU_X[0] - CX, Y + b.min.Y - 5
zone = np.zeros((int((b.size.Y + 10) / FIN), int((p.PANNEAU_X[1] - p.PANNEAU_X[0]) / FIN)), np.uint8)
for larg, q in lot1:
    q = (np.array(q) - (ox, oy)) / FIN - 0.5
    cv2.polylines(zone, [np.round(q * 16).astype(np.int32)], False, 1, max(1, round(larg / FIN)), cv2.LINE_8, 4)
fig, (a1, a2) = plt.subplots(2, 1, figsize=(22, 10))
for ax, im, titre, fond in ((a1, zone, "Sur le plateau, vu de dessus (1re couche du G-code)", (0.91, 0.92, 0.94)),
                            (a2, None, "Une fois collé, vu de face", (0.96, 0.72, 0.0))):
    if im is None:
        im = zone[::-1] if (b.max.Y <= 0.01) else zone
    rgb = np.where(im[..., None] > 0, np.array([0.1, 0.1, 0.1]), np.array(fond))
    ax.imshow(rgb, origin="lower", interpolation="antialiased", interpolation_stage="rgba")
    ax.set_title(titre, fontsize=17, weight="bold")
    ax.axis("off")
fig.tight_layout()
fig.savefig(ICI / "plan_images" / "decor_net.png", dpi=100)
print(f"boîte : x {b.min.X:.1f}..{b.max.X:.1f}, y {b.min.Y:.1f}..{b.max.Y:.1f}")

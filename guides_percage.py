"""Guides pour rouvrir bien droit les trous bouchés d'un dessous déjà imprimé (avant la correction du 30/11/2026).

Lancer :  python guides_percage.py [--tranche]   -> Export/Guides_percage_P1S.3mf
  - Guide_puits : se glisse par-dessous dans un puits de vis et centre un foret de 3,5 mm
  - Guide_entretoise : se pose sur une entretoise de la carte et centre un foret de 4 mm
"""
import json
import os
import re
import subprocess
import sys
import uuid
import zipfile
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import parametres as p

from build123d import Align, Cylinder, Pos, export_stl

BAS = (Align.CENTER, Align.CENTER, Align.MIN)
cyl = lambda z, d, h: Pos(0, 0, z) * Cylinder(d / 2, h, align=BAS)

# ---------------------------------------------------------------- les guides, dans leur position d'impression
PUITS_PROF = p.Z_TETE_VIS - p.Z_BAS                     # 39 mm
G1_COLLERETTE, G1_TIGE = 3.0, PUITS_PROF - 5.0          # 5 mm libres au fond du puits, pour les copeaux
guide_puits = cyl(0, 15, G1_COLLERETTE) + cyl(0, p.TETE_D - 0.5, G1_COLLERETTE + G1_TIGE) - cyl(-1, 3.8, 60)
ENTRETOISE_D, G2_CREUX, G2_GUIDE = 8.0, p.ENTRETOISE_H - 0.6, 8.0
guide_entretoise = cyl(0, 15, G2_GUIDE + G2_CREUX) - cyl(-1, 4.3, 40) - cyl(G2_GUIDE, ENTRETOISE_D + 0.4, 20)
PIECES = [("Guide_puits", guide_puits, 116.0), ("Guide_entretoise", guide_entretoise, 140.0)]

FOND_TROU = p.Z_PCB - 6.2                               # fond du trou d'insert d'une entretoise
print(f"puits : {PUITS_PROF:.0f} mm de profondeur, {p.Z_COUPE + p.LEVRE_H - p.Z_TETE_VIS:.0f} mm de plastique à traverser")
print(f"foret de 3,5 mm : au moins {G1_COLLERETTE + PUITS_PROF + p.Z_COUPE + p.LEVRE_H - p.Z_TETE_VIS:.0f} mm hors du mandrin")
print(f"entretoise : trou de {p.Z_PCB - FOND_TROU:.1f} mm, il reste {FOND_TROU - p.Z_BAS:.1f} mm de fond ; "
      f"foret de 4 mm : repère à {G2_GUIDE + p.Z_PCB - FOND_TROU:.1f} mm de la pointe")


def soude(nom, forme):
    """Maillage à sommets partagés (voir export_3mf.py)."""
    sommets, triangles = forme.tessellate(tolerance=0.02, angular_tolerance=0.15)
    places, points, indice = {}, [], []
    for s in sommets:
        c = (round(s.X, 4) + 0.0, round(s.Y, 4) + 0.0, round(s.Z, 4) + 0.0)
        if c not in places:
            places[c] = len(points)
            points.append(c)
        indice.append(places[c])
    tris = [t for t in ((indice[a], indice[b], indice[k]) for a, b, k in triangles) if len(set(t)) == 3]
    aretes = Counter((t[i], t[(i + 1) % 3]) for t in tris for i in range(3))
    if any(aretes[(b, a)] != n for (a, b), n in list(aretes.items())):
        raise SystemExit(f"Maillage ouvert : {nom}")
    return points, tris


# ---------------------------------------------------------------- 3MF : un plateau, en noir (filament 2), réglages du projet v2
E, OBJ = '<?xml version="1.0" encoding="UTF-8"?>\n', "/3D/Objects/guides.model"
NS = ('xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
      'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
      'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p"')
u = uuid.uuid4
mailles, ressources, items, regl, inst = "", "", "", "", ""
for i, (nom, forme, x) in enumerate(PIECES):
    if len(forme.solids()) != 1:
        raise SystemExit(f"{nom} : {len(forme.solids())} solides")
    export_stl(forme, str(ICI / "Export" / f"{nom}.stl"), tolerance=0.02, angular_tolerance=0.15)
    m, o = 2 * i + 1, 2 * i + 2
    pts, tris = soude(nom, forme)
    v = "\n".join(f'     <vertex x="{a:.4f}" y="{b:.4f}" z="{k:.4f}"/>' for a, b, k in pts)
    t = "\n".join(f'     <triangle v1="{a}" v2="{b}" v3="{k}"/>' for a, b, k in tris)
    mailles += f'  <object id="{m}" p:UUID="{u()}" type="model">\n   <mesh>\n    <vertices>\n{v}\n    </vertices>\n    <triangles>\n{t}\n    </triangles>\n   </mesh>\n  </object>\n'
    ressources += f'  <object id="{o}" p:UUID="{u()}" type="model">\n   <components>\n    <component p:path="{OBJ}" objectid="{m}" p:UUID="{u()}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n   </components>\n  </object>\n'
    items += f'  <item objectid="{o}" p:UUID="{u()}" transform="1 0 0 0 1 0 0 0 1 {x:.4f} 128 0" printable="1"/>\n'
    regl += (f'  <object id="{o}">\n    <metadata key="name" value="{nom}"/>\n    <metadata key="extruder" value="2"/>\n'
             f'    <part id="{m}" subtype="normal_part">\n      <metadata key="name" value="{nom}"/>\n'
             '      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n      <metadata key="extruder" value="2"/>\n    </part>\n  </object>\n')
    inst += (f'    <model_instance>\n      <metadata key="object_id" value="{o}"/>\n      <metadata key="instance_id" value="0"/>\n'
             f'      <metadata key="identify_id" value="{1000 + o}"/>\n    </model_instance>\n')
with zipfile.ZipFile(next((ICI / "Export").glob("Retrotendo_v2*_P1S.3mf"))) as src:
    rp = json.loads(src.read("Metadata/project_settings.config"))
for k in ("wipe_tower_x", "wipe_tower_y"):
    rp[k] = rp[k][:1]
REL = "http://schemas.openxmlformats.org/package/2006/relationships"
TYPE = "http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"
fichiers = {
    "Metadata/project_settings.config": json.dumps(rp, indent=4, ensure_ascii=False),
    "[Content_Types].xml": E + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n</Types>\n',
    "_rels/.rels": E + f'<Relationships xmlns="{REL}">\n <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="{TYPE}"/>\n</Relationships>\n',
    "3D/3dmodel.model": E + f'<model unit="millimeter" xml:lang="en-US" {NS}>\n <metadata name="Application">BambuStudio-02.03.01.51</metadata>\n'
        f' <metadata name="BambuStudio:3mfVersion">1</metadata>\n <metadata name="Title">Retrotendo v2 - guides de perçage</metadata>\n'
        f' <resources>\n{ressources} </resources>\n <build p:UUID="{u()}">\n{items} </build>\n</model>\n',
    "3D/_rels/3dmodel.model.rels": E + f'<Relationships xmlns="{REL}">\n <Relationship Target="{OBJ}" Id="rel-1" Type="{TYPE}"/>\n</Relationships>\n',
    OBJ.lstrip("/"): E + f'<model unit="millimeter" xml:lang="en-US" {NS}>\n <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
        f' <resources>\n{mailles} </resources>\n <build/>\n</model>\n',
    "Metadata/model_settings.config": E + f'<config>\n{regl}  <plate>\n    <metadata key="plater_id" value="1"/>\n'
        '    <metadata key="plater_name" value="Guides de perçage (NOIR)"/>\n    <metadata key="locked" value="false"/>\n'
        f'{inst}  </plate>\n</config>\n',
}
SORTIE = ICI / "Export" / "Guides_percage_P1S.3mf"
with zipfile.ZipFile(SORTIE, "w", zipfile.ZIP_DEFLATED) as z:
    for nom, texte in fichiers.items():
        z.writestr(nom, texte)
for nom, forme, _ in PIECES:
    b = forme.bounding_box().size
    print(f"{nom:18s} {b.X:.1f} x {b.Y:.1f} x {b.Z:.1f} mm")
print(SORTIE.name)

if "--tranche" in sys.argv:
    dossier = ICI / "Export" / "tranche_guides"
    dossier.mkdir(exist_ok=True)
    subprocess.run([os.path.join(os.environ.get("BAMBU_STUDIO", r"C:\Program Files\Bambu Studio"), "bambu-studio.exe"), "--slice", "0", "--outputdir", str(dossier), str(SORTIE)],
                   check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    r = json.loads((dossier / "result.json").read_text(encoding="utf-8"))
    g = (dossier / "plate_1.gcode").read_text(encoding="utf-8", errors="ignore")[:20000]
    print("tranchage :", r["return_code"], r["error_string"], "|", re.search(r"total estimated time: ([^\n;]+)", g).group(1).strip(), "|",
          re.search(r"total filament weight \[g\] : ([^\n]+)", g).group(1), "g | avertissement :",
          r["sliced_plates"][0].get("warning_message") or "aucun", flush=True)
    sys.exit(subprocess.run([sys.executable, "-B", str(ICI / "verifie_gcode.py"), str(SORTIE), str(dossier)]).returncode)

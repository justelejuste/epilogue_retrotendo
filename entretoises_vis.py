"""Entretoises pour fermer la console avec des vis M3 plus longues que 20 mm : la tête est près de l'ouverture du puits.

Lancer :  python entretoises_vis.py [--tranche]   -> Export/Entretoises_vis_P1S.3mf (un plateau par longueur de vis)
L'entretoise est un tube : on le glisse dans le puits, sous la console, et la tête de la vis s'appuie dessus.
"""
import json
import os
import math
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

from build123d import Align, Cylinder

# ---------------------------------------------------------------- cotes
LONGUEURS = (30, 25, 35, 40, 45, 50)          # vis M3 ; les plateaux 1 et 2 sont les longueurs vendues chez Leroy Merlin
Z_POINTE = 63.0                               # hauteur de la pointe : au-dessus de l'insert, sous le fond du trou du dessus
INSERT_L = 5.7
D_EXT, D_INT = p.TETE_D - 0.5, 3.6            # tube de 5,7 mm dans le puits de 6,2 ; la vis M3 passe librement
NB = 5                                        # 4 + 1 de rechange
FOND = p.Z_BOSSAGE - 1 + 14
longueur = lambda L: L - (Z_POINTE - p.Z_TETE_VIS)

if not p.Z_BOSSAGE + INSERT_L + 1 <= Z_POINTE <= FOND - 3:
    raise SystemExit(f"pointe à z {Z_POINTE} : insert jusqu'à {p.Z_BOSSAGE + INSERT_L:.1f}, fond du trou à {FOND:.1f}")


def entretoise(L):
    bas = (Align.CENTER, Align.CENTER, Align.MIN)
    h = longueur(L)
    return Cylinder(D_EXT / 2, h, align=bas) - Cylinder(D_INT / 2, 3 * h)


def soude(nom, forme):
    """Maillage à sommets partagés (voir export_3mf.py)."""
    sommets, triangles = forme.tessellate(tolerance=0.01, angular_tolerance=0.1)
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


# ---------------------------------------------------------------- plateaux : 5 tubes debout, en ligne (noir, filament 2)
LIT, PAS = 256.0, 256.0 * 1.2
PLATEAUX = [(f"Vis M3 x {L} - entretoises de {longueur(L):.0f} mm (NOIR)", f"Entretoise_{longueur(L):.0f}mm", entretoise(L)) for L in LONGUEURS]
E, OBJ = '<?xml version="1.0" encoding="UTF-8"?>\n', "/3D/Objects/entretoises.model"
NS = ('xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
      'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
      'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p"')
u, cols, nid = uuid.uuid4, math.ceil(math.sqrt(len(PLATEAUX))), 1
mailles = ressources = items = regl = plaques = ""
for ip, (titre, nom, forme) in enumerate(PLATEAUX):
    if re.search(r'[/\\:*?"<>|]', titre):
        raise SystemExit(f"Nom de plateau interdit : {titre}")
    pts, tris = soude(nom, forme)
    v = "\n".join(f'     <vertex x="{a:.4f}" y="{b:.4f}" z="{k:.4f}"/>' for a, b, k in pts)
    t = "\n".join(f'     <triangle v1="{a}" v2="{b}" v3="{k}"/>' for a, b, k in tris)
    inst = ""
    for i in range(NB):
        m, o = nid, nid + 1
        nid += 2
        x, y = LIT / 2 + (i - (NB - 1) / 2) * 12 + (ip % cols) * PAS, LIT / 2 - (ip // cols) * PAS
        mailles += (f'  <object id="{m}" p:UUID="{u()}" type="model">\n   <mesh>\n    <vertices>\n{v}\n    </vertices>\n'
                    f'    <triangles>\n{t}\n    </triangles>\n   </mesh>\n  </object>\n')
        ressources += (f'  <object id="{o}" p:UUID="{u()}" type="model">\n   <components>\n    <component p:path="{OBJ}" objectid="{m}" '
                       f'p:UUID="{u()}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n   </components>\n  </object>\n')
        items += f'  <item objectid="{o}" p:UUID="{u()}" transform="1 0 0 0 1 0 0 0 1 {x:.4f} {y:.4f} 0" printable="1"/>\n'
        regl += (f'  <object id="{o}">\n    <metadata key="name" value="{nom}"/>\n    <metadata key="extruder" value="2"/>\n'
                 f'    <part id="{m}" subtype="normal_part">\n      <metadata key="name" value="{nom}"/>\n'
                 '      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n      <metadata key="extruder" value="2"/>\n    </part>\n  </object>\n')
        inst += (f'    <model_instance>\n      <metadata key="object_id" value="{o}"/>\n      <metadata key="instance_id" value="0"/>\n'
                 f'      <metadata key="identify_id" value="{1000 + o}"/>\n    </model_instance>\n')
    plaques += (f'  <plate>\n    <metadata key="plater_id" value="{ip + 1}"/>\n    <metadata key="plater_name" value="{titre}"/>\n'
                f'    <metadata key="locked" value="false"/>\n{inst}  </plate>\n')

with zipfile.ZipFile(next((ICI / "Export").glob("Retrotendo_v2*_P1S.3mf"))) as src:
    rp = json.loads(src.read("Metadata/project_settings.config"))
for k in ("wipe_tower_x", "wipe_tower_y"):
    rp[k] = (rp[k] * 2)[:len(PLATEAUX)]
# tubes fins et hauts : une bordure les tient au plateau, et ils s'impriment lentement
for k, val in (("brim_type", "outer_only"), ("brim_width", "4"), ("brim_object_gap", "0.1")):
    if k not in rp:
        raise SystemExit(f"réglage inconnu : {k}")
    rp[k] = val

REL = "http://schemas.openxmlformats.org/package/2006/relationships"
TYPE = "http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"
fichiers = {
    "Metadata/project_settings.config": json.dumps(rp, indent=4, ensure_ascii=False),
    "[Content_Types].xml": E + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n</Types>\n',
    "_rels/.rels": E + f'<Relationships xmlns="{REL}">\n <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="{TYPE}"/>\n</Relationships>\n',
    "3D/3dmodel.model": E + f'<model unit="millimeter" xml:lang="en-US" {NS}>\n <metadata name="Application">BambuStudio-02.03.01.51</metadata>\n'
        ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n <metadata name="Title">Retrotendo v2 - entretoises pour vis longues</metadata>\n'
        f' <resources>\n{ressources} </resources>\n <build p:UUID="{u()}">\n{items} </build>\n</model>\n',
    "3D/_rels/3dmodel.model.rels": E + f'<Relationships xmlns="{REL}">\n <Relationship Target="{OBJ}" Id="rel-1" Type="{TYPE}"/>\n</Relationships>\n',
    OBJ.lstrip("/"): E + f'<model unit="millimeter" xml:lang="en-US" {NS}>\n <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
        f' <resources>\n{mailles} </resources>\n <build/>\n</model>\n',
    "Metadata/model_settings.config": E + f"<config>\n{regl}{plaques}</config>\n",
}
SORTIE = ICI / "Export" / "Entretoises_vis_P1S.3mf"

if __name__ == "__main__":
    with zipfile.ZipFile(SORTIE, "w", zipfile.ZIP_DEFLATED) as z:
        for nom, texte in fichiers.items():
            z.writestr(nom, texte)
    print(f"tube de {D_EXT:.1f} mm (trou de {D_INT:.1f}) dans un puits de {p.TETE_D} mm ; pointe de la vis à z {Z_POINTE:.1f}")
    for L in LONGUEURS:
        prof = p.Z_TETE_VIS - longueur(L) - p.Z_BAS
        print(f"M3 x {L} : entretoise de {longueur(L):4.0f} mm, tête appuyée à {prof:4.0f} mm de l'ouverture")
    print(SORTIE.name)
    if "--tranche" in sys.argv:
        dossier = ICI / "Export" / "tranche_entretoises"
        dossier.mkdir(exist_ok=True)
        subprocess.run([os.path.join(os.environ.get("BAMBU_STUDIO", r"C:\Program Files\Bambu Studio"), "bambu-studio.exe"), "--slice", "0", "--outputdir", str(dossier), str(SORTIE)],
                       check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        r = json.loads((dossier / "result.json").read_text(encoding="utf-8"))
        print("tranchage :", r["return_code"], r["error_string"])
        for pl in r.get("sliced_plates", []):
            g = (dossier / f"plate_{pl['id']}.gcode").read_text(encoding="utf-8", errors="ignore")[:20000]
            print(f"   plateau {pl['id']} ({PLATEAUX[pl['id'] - 1][0]}) :", re.search(r"total estimated time: ([^\n;]+)", g).group(1).strip(), ",",
                  re.search(r"total filament weight \[g\] : ([^\n]+)", g).group(1), "g, avertissement :", pl.get("warning_message") or "aucun")
        sys.stdout.flush()
        sys.exit(subprocess.run([sys.executable, "-B", str(ICI / "verifie_gcode.py"), str(SORTIE), str(dossier)]).returncode)

"""Spacers to close the console with M3 screws longer than 20 mm: the head then sits near the opening of the well.

Run:  python screw_spacers.py [--slice]   -> Export/Screw_spacers_P1S.3mf (one plate per screw length)
The spacer is a tube: slide it into the well, under the console, and the screw head bears on it.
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
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import parameters as p

from build123d import Align, Cylinder

# ---------------------------------------------------------------- dimensions
LENGTHS = (30, 25, 35, 40, 45, 50)            # M3 screws; plates 1 and 2 are the lengths sold by the prototype's local DIY store
Z_TIP = 63.0                                  # height of the tip: above the insert, below the bottom of the hole in the top
INSERT_L = 5.7
D_OUT, D_IN = p.HEAD_D - 0.5, 3.6             # 5.7 mm tube in the 6.2 mm well; the M3 screw passes freely
COUNT = 5                                     # 4 + 1 spare
HOLE_END = p.Z_BOSS - 1 + 14
length = lambda L: L - (Z_TIP - p.Z_SCREW_HEAD)

if not p.Z_BOSS + INSERT_L + 1 <= Z_TIP <= HOLE_END - 3:
    raise SystemExit(f"tip at z {Z_TIP}: insert up to {p.Z_BOSS + INSERT_L:.1f}, bottom of the hole at {HOLE_END:.1f}")


def spacer(L):
    bottom = (Align.CENTER, Align.CENTER, Align.MIN)
    h = length(L)
    return Cylinder(D_OUT / 2, h, align=bottom) - Cylinder(D_IN / 2, 3 * h)


def weld(name, shape):
    """Mesh with shared vertices (see export_3mf.py)."""
    vertices, triangles = shape.tessellate(tolerance=0.01, angular_tolerance=0.1)
    index_of, points, index = {}, [], []
    for s in vertices:
        c = (round(s.X, 4) + 0.0, round(s.Y, 4) + 0.0, round(s.Z, 4) + 0.0)
        if c not in index_of:
            index_of[c] = len(points)
            points.append(c)
        index.append(index_of[c])
    tris = [t for t in ((index[a], index[b], index[k]) for a, b, k in triangles) if len(set(t)) == 3]
    edges = Counter((t[i], t[(i + 1) % 3]) for t in tris for i in range(3))
    if any(edges[(b, a)] != n for (a, b), n in list(edges.items())):
        raise SystemExit(f"Open mesh: {name}")
    return points, tris


# ---------------------------------------------------------------- plates: 5 standing tubes, in a row (black, filament 2)
BED, PITCH = 256.0, 256.0 * 1.2
PLATES = [(f"M3 x {L} screws - {length(L):.0f} mm spacers (BLACK)", f"Spacer_{length(L):.0f}mm", spacer(L)) for L in LENGTHS]
E, OBJ = '<?xml version="1.0" encoding="UTF-8"?>\n', "/3D/Objects/spacers.model"
NS = ('xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
      'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
      'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p"')
u, cols, nid = uuid.uuid4, math.ceil(math.sqrt(len(PLATES))), 1
meshes = resources = items = sett = plates = ""
for ip, (title, name, shape) in enumerate(PLATES):
    if re.search(r'[/\\:*?"<>|]', title):
        raise SystemExit(f"Forbidden plate name: {title}")
    pts, tris = weld(name, shape)
    v = "\n".join(f'     <vertex x="{a:.4f}" y="{b:.4f}" z="{k:.4f}"/>' for a, b, k in pts)
    t = "\n".join(f'     <triangle v1="{a}" v2="{b}" v3="{k}"/>' for a, b, k in tris)
    inst = ""
    for i in range(COUNT):
        m, o = nid, nid + 1
        nid += 2
        x, y = BED / 2 + (i - (COUNT - 1) / 2) * 12 + (ip % cols) * PITCH, BED / 2 - (ip // cols) * PITCH
        meshes += (f'  <object id="{m}" p:UUID="{u()}" type="model">\n   <mesh>\n    <vertices>\n{v}\n    </vertices>\n'
                   f'    <triangles>\n{t}\n    </triangles>\n   </mesh>\n  </object>\n')
        resources += (f'  <object id="{o}" p:UUID="{u()}" type="model">\n   <components>\n    <component p:path="{OBJ}" objectid="{m}" '
                      f'p:UUID="{u()}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n   </components>\n  </object>\n')
        items += f'  <item objectid="{o}" p:UUID="{u()}" transform="1 0 0 0 1 0 0 0 1 {x:.4f} {y:.4f} 0" printable="1"/>\n'
        sett += (f'  <object id="{o}">\n    <metadata key="name" value="{name}"/>\n    <metadata key="extruder" value="2"/>\n'
                 f'    <part id="{m}" subtype="normal_part">\n      <metadata key="name" value="{name}"/>\n'
                 '      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n      <metadata key="extruder" value="2"/>\n    </part>\n  </object>\n')
        inst += (f'    <model_instance>\n      <metadata key="object_id" value="{o}"/>\n      <metadata key="instance_id" value="0"/>\n'
                 f'      <metadata key="identify_id" value="{1000 + o}"/>\n    </model_instance>\n')
    plates += (f'  <plate>\n    <metadata key="plater_id" value="{ip + 1}"/>\n    <metadata key="plater_name" value="{title}"/>\n'
               f'    <metadata key="locked" value="false"/>\n{inst}  </plate>\n')

with zipfile.ZipFile(next((HERE / "Export").glob("Retrotendo_v2*_P1S.3mf"))) as src:
    rp = json.loads(src.read("Metadata/project_settings.config"))
for k in ("wipe_tower_x", "wipe_tower_y"):
    rp[k] = (rp[k] * 2)[:len(PLATES)]
# thin, tall tubes: a brim holds them on the bed, and they print slowly
for k, val in (("brim_type", "outer_only"), ("brim_width", "4"), ("brim_object_gap", "0.1")):
    if k not in rp:
        raise SystemExit(f"unknown setting: {k}")
    rp[k] = val

REL = "http://schemas.openxmlformats.org/package/2006/relationships"
TYPE = "http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"
files = {
    "Metadata/project_settings.config": json.dumps(rp, indent=4, ensure_ascii=False),
    "[Content_Types].xml": E + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n</Types>\n',
    "_rels/.rels": E + f'<Relationships xmlns="{REL}">\n <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="{TYPE}"/>\n</Relationships>\n',
    "3D/3dmodel.model": E + f'<model unit="millimeter" xml:lang="en-US" {NS}>\n <metadata name="Application">BambuStudio-02.03.01.51</metadata>\n'
        ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n <metadata name="Title">Retrotendo v2 - spacers for long screws</metadata>\n'
        f' <resources>\n{resources} </resources>\n <build p:UUID="{u()}">\n{items} </build>\n</model>\n',
    "3D/_rels/3dmodel.model.rels": E + f'<Relationships xmlns="{REL}">\n <Relationship Target="{OBJ}" Id="rel-1" Type="{TYPE}"/>\n</Relationships>\n',
    OBJ.lstrip("/"): E + f'<model unit="millimeter" xml:lang="en-US" {NS}>\n <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
        f' <resources>\n{meshes} </resources>\n <build/>\n</model>\n',
    "Metadata/model_settings.config": E + f"<config>\n{sett}{plates}</config>\n",
}
OUTPUT = HERE / "Export" / "Screw_spacers_P1S.3mf"

if __name__ == "__main__":
    with zipfile.ZipFile(OUTPUT, "w", zipfile.ZIP_DEFLATED) as z:
        for name, text in files.items():
            z.writestr(name, text)
    print(f"{D_OUT:.1f} mm tube ({D_IN:.1f} mm hole) in a {p.HEAD_D} mm well; screw tip at z {Z_TIP:.1f}")
    for L in LENGTHS:
        depth = p.Z_SCREW_HEAD - length(L) - p.Z_BOTTOM
        print(f"M3 x {L}: {length(L):4.0f} mm spacer, head bearing {depth:4.0f} mm from the opening")
    print(OUTPUT.name)
    if "--slice" in sys.argv:
        folder = HERE / "Export" / "sliced_spacers"
        folder.mkdir(exist_ok=True)
        subprocess.run([os.path.join(os.environ.get("BAMBU_STUDIO", r"C:\Program Files\Bambu Studio"), "bambu-studio.exe"),
                        "--slice", "0", "--outputdir", str(folder), str(OUTPUT)],
                       check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        r = json.loads((folder / "result.json").read_text(encoding="utf-8"))
        print("slicing:", r["return_code"], r["error_string"])
        for pl in r.get("sliced_plates", []):
            g = (folder / f"plate_{pl['id']}.gcode").read_text(encoding="utf-8", errors="ignore")[:20000]
            print(f"   plate {pl['id']} ({PLATES[pl['id'] - 1][0]}):", re.search(r"total estimated time: ([^\n;]+)", g).group(1).strip(), ",",
                  re.search(r"total filament weight \[g\] : ([^\n]+)", g).group(1), "g, warning:", pl.get("warning_message") or "none")
        sys.stdout.flush()
        sys.exit(subprocess.run([sys.executable, "-B", str(HERE / "check_gcode.py"), str(OUTPUT), str(folder)]).returncode)

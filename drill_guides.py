"""Guides to reopen, straight, the filled-in holes of a bottom that was already printed (before the fix of 30/11/2026).

Run:  python drill_guides.py [--slice]   -> Export/Drill_guides_P1S.3mf
  - Guide_well: slides from below into a screw well and centres a 3.5 mm drill bit
  - Guide_standoff: sits on a board standoff and centres a 4 mm drill bit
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
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import parameters as p

from build123d import Align, Cylinder, Pos, export_stl

BOTTOM_C = (Align.CENTER, Align.CENTER, Align.MIN)
cyl = lambda z, d, h: Pos(0, 0, z) * Cylinder(d / 2, h, align=BOTTOM_C)

# ---------------------------------------------------------------- the guides, in their print position
WELL_DEPTH = p.Z_SCREW_HEAD - p.Z_BOTTOM                # 39 mm
G1_COLLAR, G1_SHAFT = 3.0, WELL_DEPTH - 5.0             # 5 mm left free at the bottom of the well, for the chips
guide_well = cyl(0, 15, G1_COLLAR) + cyl(0, p.HEAD_D - 0.5, G1_COLLAR + G1_SHAFT) - cyl(-1, 3.8, 60)
STANDOFF_D, G2_RECESS, G2_GUIDE = 8.0, p.STANDOFF_H - 0.6, 8.0
guide_standoff = cyl(0, 15, G2_GUIDE + G2_RECESS) - cyl(-1, 4.3, 40) - cyl(G2_GUIDE, STANDOFF_D + 0.4, 20)
PIECES = [("Guide_well", guide_well, 116.0), ("Guide_standoff", guide_standoff, 140.0)]

HOLE_BOTTOM = p.Z_PCB - 6.2                             # bottom of the insert hole of a standoff
print(f"well: {WELL_DEPTH:.0f} mm deep, {p.Z_SPLIT + p.LIP_H - p.Z_SCREW_HEAD:.0f} mm of plastic to drill through")
print(f"3.5 mm drill bit: at least {G1_COLLAR + WELL_DEPTH + p.Z_SPLIT + p.LIP_H - p.Z_SCREW_HEAD:.0f} mm out of the chuck")
print(f"standoff: {p.Z_PCB - HOLE_BOTTOM:.1f} mm hole, {HOLE_BOTTOM - p.Z_BOTTOM:.1f} mm of floor left; "
      f"4 mm drill bit: mark at {G2_GUIDE + p.Z_PCB - HOLE_BOTTOM:.1f} mm from the tip")


def weld(name, shape):
    """Mesh with shared vertices (see export_3mf.py)."""
    vertices, triangles = shape.tessellate(tolerance=0.02, angular_tolerance=0.15)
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


# ---------------------------------------------------------------- 3MF: one plate, in black (filament 2), v2 project settings
E, OBJ = '<?xml version="1.0" encoding="UTF-8"?>\n', "/3D/Objects/guides.model"
NS = ('xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
      'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
      'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p"')
u = uuid.uuid4
meshes, resources, items, sett, inst = "", "", "", "", ""
for i, (name, shape, x) in enumerate(PIECES):
    if len(shape.solids()) != 1:
        raise SystemExit(f"{name}: {len(shape.solids())} solids")
    export_stl(shape, str(HERE / "Export" / f"{name}.stl"), tolerance=0.02, angular_tolerance=0.15)
    m, o = 2 * i + 1, 2 * i + 2
    pts, tris = weld(name, shape)
    v = "\n".join(f'     <vertex x="{a:.4f}" y="{b:.4f}" z="{k:.4f}"/>' for a, b, k in pts)
    t = "\n".join(f'     <triangle v1="{a}" v2="{b}" v3="{k}"/>' for a, b, k in tris)
    meshes += f'  <object id="{m}" p:UUID="{u()}" type="model">\n   <mesh>\n    <vertices>\n{v}\n    </vertices>\n    <triangles>\n{t}\n    </triangles>\n   </mesh>\n  </object>\n'
    resources += f'  <object id="{o}" p:UUID="{u()}" type="model">\n   <components>\n    <component p:path="{OBJ}" objectid="{m}" p:UUID="{u()}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n   </components>\n  </object>\n'
    items += f'  <item objectid="{o}" p:UUID="{u()}" transform="1 0 0 0 1 0 0 0 1 {x:.4f} 128 0" printable="1"/>\n'
    sett += (f'  <object id="{o}">\n    <metadata key="name" value="{name}"/>\n    <metadata key="extruder" value="2"/>\n'
             f'    <part id="{m}" subtype="normal_part">\n      <metadata key="name" value="{name}"/>\n'
             '      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n      <metadata key="extruder" value="2"/>\n    </part>\n  </object>\n')
    inst += (f'    <model_instance>\n      <metadata key="object_id" value="{o}"/>\n      <metadata key="instance_id" value="0"/>\n'
             f'      <metadata key="identify_id" value="{1000 + o}"/>\n    </model_instance>\n')
with zipfile.ZipFile(next((HERE / "Export").glob("Retrotendo_v2*_P1S.3mf"))) as src:
    rp = json.loads(src.read("Metadata/project_settings.config"))
for k in ("wipe_tower_x", "wipe_tower_y"):
    rp[k] = rp[k][:1]
REL = "http://schemas.openxmlformats.org/package/2006/relationships"
TYPE = "http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"
files = {
    "Metadata/project_settings.config": json.dumps(rp, indent=4, ensure_ascii=False),
    "[Content_Types].xml": E + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n</Types>\n',
    "_rels/.rels": E + f'<Relationships xmlns="{REL}">\n <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="{TYPE}"/>\n</Relationships>\n',
    "3D/3dmodel.model": E + f'<model unit="millimeter" xml:lang="en-US" {NS}>\n <metadata name="Application">BambuStudio-02.03.01.51</metadata>\n'
        f' <metadata name="BambuStudio:3mfVersion">1</metadata>\n <metadata name="Title">Retrotendo v2 - drill guides</metadata>\n'
        f' <resources>\n{resources} </resources>\n <build p:UUID="{u()}">\n{items} </build>\n</model>\n',
    "3D/_rels/3dmodel.model.rels": E + f'<Relationships xmlns="{REL}">\n <Relationship Target="{OBJ}" Id="rel-1" Type="{TYPE}"/>\n</Relationships>\n',
    OBJ.lstrip("/"): E + f'<model unit="millimeter" xml:lang="en-US" {NS}>\n <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
        f' <resources>\n{meshes} </resources>\n <build/>\n</model>\n',
    "Metadata/model_settings.config": E + f'<config>\n{sett}  <plate>\n    <metadata key="plater_id" value="1"/>\n'
        '    <metadata key="plater_name" value="Drill guides (BLACK)"/>\n    <metadata key="locked" value="false"/>\n'
        f'{inst}  </plate>\n</config>\n',
}
OUTPUT = HERE / "Export" / "Drill_guides_P1S.3mf"
with zipfile.ZipFile(OUTPUT, "w", zipfile.ZIP_DEFLATED) as z:
    for name, text in files.items():
        z.writestr(name, text)
for name, shape, _ in PIECES:
    b = shape.bounding_box().size
    print(f"{name:18s} {b.X:.1f} x {b.Y:.1f} x {b.Z:.1f} mm")
print(OUTPUT.name)

if "--slice" in sys.argv:
    folder = HERE / "Export" / "sliced_guides"
    folder.mkdir(exist_ok=True)
    subprocess.run([os.path.join(os.environ.get("BAMBU_STUDIO", r"C:\Program Files\Bambu Studio"), "bambu-studio.exe"),
                    "--slice", "0", "--outputdir", str(folder), str(OUTPUT)],
                   check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    r = json.loads((folder / "result.json").read_text(encoding="utf-8"))
    g = (folder / "plate_1.gcode").read_text(encoding="utf-8", errors="ignore")[:20000]
    print("slicing:", r["return_code"], r["error_string"], "|", re.search(r"total estimated time: ([^\n;]+)", g).group(1).strip(), "|",
          re.search(r"total filament weight \[g\] : ([^\n]+)", g).group(1), "g | warning:",
          r["sliced_plates"][0].get("warning_message") or "none", flush=True)
    sys.exit(subprocess.run([sys.executable, "-B", str(HERE / "check_gcode.py"), str(OUTPUT), str(folder)]).returncode)

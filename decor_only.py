"""Front decoration without the yellow plate: only Pikachu and the grass, in black, on one plate.

Run:  python decor_only.py   -> Export/Decor_clean_P1S.3mf, sliced and checked, and guide_images/decor_clean.png
The drawing comes from decor_shapes.py (curves redone for a 0.4 mm nozzle).
The elements keep their place in the scene. Visible face ON the bed, so the scene is upside down seen from above.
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
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import decor_shapes
import parameters as p

import numpy as np
from build123d import Box, Compound, Face, Pos, Rot, Wire, export_stl, extrude

T = p.PANEL_T                                       # 1.6 mm: flush in the recess of the front
CX = (p.PANEL_X[0] + p.PANEL_X[1]) / 2


def prepare():
    """Scene extruded over T, flipped upside down: the visible face is at the bottom, on the bed. X = 0 in the middle of the
    recess, Y = 0 at the ground."""
    wire = lambda q: Wire.make_polygon([(x, y, 0) for x, y in q], close=True)
    cut = Pos(0, 50, 0) * Box(400, 100, 10)                      # straight cut at the ground
    return [Rot(X=180) * (extrude(Face(wire(outer), [wire(t) for t in holes]), amount=-T, dir=(0, 0, 1)) & cut)
            for outer, holes in decor_shapes.shapes()]


pieces = sorted((s for q in prepare() for s in q.solids()), key=lambda s: s.bounding_box().min.X)
shape = Compound(children=pieces)
b = shape.bounding_box()
assert abs(b.size.Z - T) < 1e-3 and abs(b.min.Z) < 1e-3
if not all(m.is_valid for m in pieces):
    raise SystemExit("Invalid shape")
export_stl(shape, str(HERE / "Export" / "Decor_clean.stl"), tolerance=0.01, angular_tolerance=0.1)


def weld(q):
    vertices, triangles = q.tessellate(tolerance=0.01, angular_tolerance=0.1)
    index_of, pts, index = {}, [], []
    for s in vertices:
        k = (round(s.X, 4) + 0.0, round(s.Y, 4) + 0.0, round(s.Z, 4) + 0.0)
        if k not in index_of:
            index_of[k] = len(pts)
            pts.append(k)
        index.append(index_of[k])
    tris = [t for t in ((index[i], index[j], index[k]) for i, j, k in triangles) if len(set(t)) == 3]
    ed = Counter((t[i], t[(i + 1) % 3]) for t in tris for i in range(3))
    if any(ed[(j, i)] != n for (i, j), n in list(ed.items())):
        raise SystemExit("Open mesh")
    return pts, tris


pts, tris = weld(shape)
X, Y = 128.0, 128.0 - (b.min.Y + b.max.Y) / 2
assert 20 < X + b.min.X and X + b.max.X < 254 and 30 < Y + b.min.Y and Y + b.max.Y < 254

# ---------------------------------------------------------------- 3MF (filament 2 = black)
E, OBJ, u = '<?xml version="1.0" encoding="UTF-8"?>\n', "/3D/Objects/decor.model", uuid.uuid4
NS = ('xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
      'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p"')
REL, TYPE = "http://schemas.openxmlformats.org/package/2006/relationships", "http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"
with zipfile.ZipFile(next((HERE / "Export").glob("Retrotendo_v2*_P1S.3mf"))) as src:
    rp = json.loads(src.read("Metadata/project_settings.config"))
for k in ("wipe_tower_x", "wipe_tower_y"):
    rp[k] = rp[k][:1]
# chosen by measuring the G-code: no elephant foot compensation (it shrinks the big shapes but not the blades),
# and gradual transitions from 2 lines to 1 towards the blade tips (otherwise some tips come loose)
FINE = {"elefant_foot_compensation": "0", "initial_layer_line_width": "0.42", "wall_generator": "arachne", "detect_thin_wall": "1",
        "min_feature_size": "10%", "min_bead_width": "60%", "wall_transition_length": "40", "wall_transition_angle": "25",
        "infill_wall_overlap": "40%", "bottom_surface_pattern": "monotonicline"}      # visible face without small voids
# outlines traced slowly and smoothly (original profile: 120 mm/s and 5000 mm/s2)
SLOW = {"outer_wall_speed": "30", "inner_wall_speed": "50", "internal_solid_infill_speed": "80", "top_surface_speed": "60",
        "gap_infill_speed": "30", "initial_layer_speed": "20", "initial_layer_infill_speed": "30",
        "outer_wall_acceleration": "1000", "inner_wall_acceleration": "1500", "top_surface_acceleration": "1500"}
TRIAL = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)      # to compare: python decor_only.py wall_generator=classic
for k, val in TRIAL.items():
    (SLOW if k in SLOW else FINE)[k] = val
for k, val in SLOW.items():
    if k not in rp:
        raise SystemExit(f"unknown setting: {k}")
    rp[k] = [val] * len(rp[k]) if isinstance(rp[k], list) else val
v = "\n".join(f'<vertex x="{i:.4f}" y="{j:.4f}" z="{k:.4f}"/>' for i, j, k in pts)
t = "\n".join(f'<triangle v1="{i}" v2="{j}" v3="{k}"/>' for i, j, k in tris)
md = lambda **k: "".join(f'<metadata key="{a}" value="{x}"/>' for a, x in k.items())
files = {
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
    "Metadata/model_settings.config": E + f'<config>\n<object id="2">{md(name="Decor_clean", extruder="2", **FINE)}\n'
        f'<part id="1" subtype="normal_part">{md(name="Decor_clean", matrix="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1", extruder="2")}</part>\n</object>\n'
        f'<plate>{md(plater_id="1", plater_name="Clean decoration (BLACK, visible face on the bed)", locked="false")}'
        f'<model_instance>{md(object_id="2", instance_id="0", identify_id="1002")}</model_instance></plate>\n</config>\n',
}
OUTPUT = HERE / "Export" / "Decor_clean_P1S.3mf"
with zipfile.ZipFile(OUTPUT, "w", zipfile.ZIP_DEFLATED) as z:
    for name, text in files.items():
        z.writestr(name, text)
print(f"{len(pieces)} elements, {b.size.X:.0f} x {b.size.Y:.1f} x {b.size.Z:.1f} mm -> {OUTPUT.name}", flush=True)

# ---------------------------------------------------------------- slicing, check, and is every element laid down properly?
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run([os.path.join(os.environ.get("BAMBU_STUDIO", r"C:\Program Files\Bambu Studio"), "bambu-studio.exe"),
                    "--slice", "0", "--outputdir", tmp, str(OUTPUT)],
                   check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    r = json.loads((Path(tmp) / "result.json").read_text(encoding="utf-8"))
    if r["return_code"]:
        raise SystemExit(f"Slicing: {r['error_string']}")
    g = (Path(tmp) / "plate_1.gcode").read_text(encoding="utf-8", errors="ignore")[:20000]
    print("slicing:", r["error_string"], "|", re.search(r"total estimated time: ([^\n;]+)", g).group(1).strip(), "|",
          re.search(r"total filament weight \[g\] : ([^\n]+)", g).group(1), "g | warning:",
          r["sliced_plates"][0].get("warning_message") or "none", flush=True)
    if subprocess.run([sys.executable, "-B", str(HERE / "check_gcode.py"), str(OUTPUT), tmp]).returncode:
        raise SystemExit("G-code check: error")
    sys.argv = ["", str(OUTPUT), tmp]
    import cv2
    import check_gcode as cg
    tri = cg.read_project()[0][0][1][0]
    model = cg.mask(tri, T / 2)
    nb, labels = cv2.connectedComponents(model, connectivity=8)
    worst, n_layers, batch1 = np.full(nb, 1.0), 0, None
    for z, batch in cg.layers(Path(tmp) / "plate_1.gcode"):
        d = np.zeros_like(model)
        for w, q in batch:
            cv2.polylines(d, [np.round((np.array(q) / cg.RES - 0.5) * 16).astype(np.int32)], False, 1, max(1, round(w / cg.RES)), cv2.LINE_8, 4)
        n_layers += 1
        batch1 = batch if batch1 is None else batch1
        for k in range(1, nb):
            worst[k] = min(worst[k], d[labels == k].mean())
print(f"{n_layers} layers; {nb - 1} separate elements in the section; share laid down, worst layer: {worst[1:].min():.0%} "
      f"(average {worst[1:].mean():.0%})")
if worst[1:].min() < 0.7:
    raise SystemExit("An element is badly laid down")

# ---------------------------------------------------------------- preview: real 1st layer, and the result seen from the front
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

FINE_RES = 0.03                                     # mm per pixel
ox, oy = X + p.PANEL_X[0] - CX, Y + b.min.Y - 5
zone = np.zeros((int((b.size.Y + 10) / FINE_RES), int((p.PANEL_X[1] - p.PANEL_X[0]) / FINE_RES)), np.uint8)
for w, q in batch1:
    q = (np.array(q) - (ox, oy)) / FINE_RES - 0.5
    cv2.polylines(zone, [np.round(q * 16).astype(np.int32)], False, 1, max(1, round(w / FINE_RES)), cv2.LINE_8, 4)
fig, (a1, a2) = plt.subplots(2, 1, figsize=(22, 10))
for ax, im, title, bg in ((a1, zone, "On the bed, seen from above (1st layer of the G-code)", (0.91, 0.92, 0.94)),
                          (a2, None, "Once glued, seen from the front", (0.96, 0.72, 0.0))):
    if im is None:
        im = zone[::-1] if (b.max.Y <= 0.01) else zone
    rgb = np.where(im[..., None] > 0, np.array([0.1, 0.1, 0.1]), np.array(bg))
    ax.imshow(rgb, origin="lower", interpolation="antialiased", interpolation_stage="rgba")
    ax.set_title(title, fontsize=17, weight="bold")
    ax.axis("off")
fig.tight_layout()
fig.savefig(HERE / "guide_images" / "decor_clean.png", dpi=100)
print(f"box: x {b.min.X:.1f}..{b.max.X:.1f}, y {b.min.Y:.1f}..{b.max.Y:.1f}")

"""Multi-plate Bambu Studio project (.3mf), in PETG: every part oriented for printing.

Run:  python export_3mf.py           -> Export/Retrotendo_v2_fixed_P1S.3mf
      python export_3mf.py --slice   -> also slices the project from the command line (time and grams per plate),
                                        then checks in the G-code that no hole is filled in (check_gcode.py)
Filaments (AMS): 1 = yellow, 2 = black.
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
    from console import parts, coupons, EXPORT
    from parameters import BED, PALETTE, MERGED_PLATE

from build123d import Compound, Pos, Rot

ALL = {**parts, **coupons}
PITCH = BED * 1.2                 # spacing of the plates in Bambu Studio
GAP = 8.0                         # space between parts
MAX_W = 236.0
TOWER_W = 60.0                    # wide prime tower, so not very deep


# ---------------------------------------------------------------- print orientation
def rotation(name):
    if name == "Top":
        return Rot(X=180)                      # upside down: roof (or visible face of the merged plate) ON the bed
    if name.startswith("Top_plate"):
        return Rot(X=180)                      # visible face ON the bed (request of 27/11/2026)
    if name.startswith("ScenePanel"):
        return Rot(X=90)                       # visible face ON the bed: sharp outlines
    if name.startswith(("Power_ring", "Power_cap")):
        return Rot(X=-90)                      # visible face up
    if name.startswith(("Support_", "Coupon_rabbet_top")):
        return Rot(X=180)                      # rails up
    return Rot()                               # bottom, feet, test pieces


OBJECT_SETTINGS = {
    "ScenePanel": {"elefant_foot_compensation": "0", "initial_layer_line_width": "0.42", "wall_generator": "arachne",
                   "min_feature_size": "10%", "min_bead_width": "50%", "detect_thin_wall": "1"},
}
if MERGED_PLATE:                               # 1.6 mm solid on the visible side, like the separate plate: the infill
    OBJECT_SETTINGS["Top"] = {"bottom_shell_layers": "8"}            # doesn't show through the yellow
GROUPS = {"Top_plate": "Top_plate_", "ScenePanel": "ScenePanel_", "Power_cap": "Power_cap_"}


def entry(name, fil):
    """Plate object -> [(part name, filament, shape)]. A group = one object with several colours."""
    if name == "Top" and MERGED_PLATE:
        return [("Top", fil, ALL["Top"]), ("Top_black", PALETTE["black"][0], ALL["Top_black"])]
    if name in GROUPS:
        pref = GROUPS[name]
        return [(n, PALETTE[n[len(pref):]][0], ALL[n]) for n in ALL if n.startswith(pref)]
    return [(name, fil, ALL[name])]


def orient(name, pieces):
    r = rotation(name)
    pieces = [(pn, f, r * p) for pn, f, p in pieces]
    bb = Compound(children=[p for _, _, p in pieces]).bounding_box()
    t = Pos(-bb.center().X, -bb.center().Y, -bb.min.Z)
    return [(pn, f, t * p) for pn, f, p in pieces]


# ---------------------------------------------------------------- plates (names without / \ : * ? " < > |)
if MERGED_PLATE:
    TOP = [("Top and plate in one piece (YELLOW and BLACK, visible face on the bed)", [("Top", 1)])]
else:
    TOP = [("Top (YELLOW, roof on the bed)", [("Top", 1)]),
           ("Top plate (yellow and black, visible face on the bed)", [("Top_plate", 0)])]
PLATES = [
    ("Bottom (BLACK)", [("Bottom", 2)]),
    *TOP,
    ("Supports, feet and ring (BLACK)",
     [("Support_SN_and_SSD", 2), ("Support_GB_and_hub", 2), ("Feet_x4", 2), ("Power_ring_black", 2)]),
    ("Two-colour decorations (panel visible face on the bed, cap)", [("ScenePanel", 0), ("Power_cap", 0)]),
    ("Test pieces (BLACK)", [(n, 2) for n in coupons]),
]
PLATES = [(f"{i} - {t}", [(n, f) for n, f in l if n in GROUPS and any(k.startswith(GROUPS[n]) for k in ALL) or n in ALL])
          for i, (t, l) in enumerate(PLATES, 1)]
# prime tower: (x, y) of the front left corner, for two-colour plates. In front of the big part, it fits between the
# start purge line (y from 2.6 to 4) and the part (y = 34), right of the 18 x 28 forbidden corner.
TOWER_POS = {"Top": (100.0, 12.0), "Top_plate": (100.0, 12.0),
             "ScenePanel": (100.0, 190.0)}                     # behind the panel
TOWERS = {i: TOWER_POS[n] for i, (_, l) in enumerate(PLATES, 1) for n, _ in l if n in TOWER_POS}
placed_names = {pn for _, lst in PLATES for n, f in lst for pn, _, _ in entry(n, f)}
if set(ALL) - placed_names:
    raise SystemExit(f"Parts not placed: {sorted(set(ALL) - placed_names)}")
for title, _ in PLATES:
    if re.search(r'[/\\:*?"<>|]', title):
        raise SystemExit(f"Forbidden plate name: {title}")


def arrange_plate(objects):
    """Arrangement in rows, centred on the plate. objects = [(name, filament, pieces)]."""
    rows, row, w_row = [], [], 0
    for name, fil, p in objects:
        bb = Compound(children=[q for _, _, q in p]).bounding_box()
        w, h = bb.size.X, bb.size.Y
        if row and w_row + GAP + w > MAX_W:
            rows.append(row); row, w_row = [], 0
        row.append((name, fil, p, w, h)); w_row += (GAP if w_row else 0) + w
    rows.append(row)
    height = sum(max(o[4] for o in l) for l in rows) + GAP * (len(rows) - 1)
    if height > 226:
        raise SystemExit(f"Plate too full ({height:.0f} mm)")
    out, y = [], height / 2
    for l in rows:
        h = max(o[4] for o in l)
        width = sum(o[3] for o in l) + GAP * (len(l) - 1)
        x = -width / 2
        for name, fil, p, w, hh in l:
            out.append((name, fil, p, x + w / 2, y - h / 2))
            x += w + GAP
        y -= h + GAP
    return out


# ---------------------------------------------------------------- writing the 3MF
def weld(name, shape):
    """Mesh whose neighbouring triangles share their vertices. Without this, Bambu Studio may close the outline of a
    round hole badly and fill it: 2 closing holes and 4 insert holes of the bottom were filled in (30/11/2026)."""
    vertices, triangles = shape.tessellate(tolerance=0.03, angular_tolerance=0.2)
    index_of, points, index = {}, [], []
    for s in vertices:
        c = (round(s.X, 4) + 0.0, round(s.Y, 4) + 0.0, round(s.Z, 4) + 0.0)
        if c not in index_of:
            index_of[c] = len(points)
            points.append(c)
        index.append(index_of[c])
    tris = [(index[a], index[b], index[k]) for a, b, k in triangles]
    tris = [t for t in tris if len(set(t)) == 3]
    edges = Counter((t[i], t[(i + 1) % 3]) for t in tris for i in range(3))
    if any(edges[(b, a)] != n for (a, b), n in list(edges.items())):
        raise SystemExit(f"Open or badly oriented mesh: {name}")
    return points, tris


NS = ('xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
      'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
      'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p"')
OBJ_PATH = "/3D/Objects/console.model"

meshes, resources, items, settings, plates, summary = [], [], [], [], [], []
columns = math.ceil(math.sqrt(len(PLATES)))
nid = 1
for ip, (title, lst) in enumerate(PLATES):
    cx = BED / 2 + (ip % columns) * PITCH
    cy = BED / 2 - (ip // columns) * PITCH
    placed = arrange_plate([(n, f, orient(n, entry(n, f))) for n, f in lst])
    boxes = [Compound(children=[q for _, _, q in p]).bounding_box() for _, _, p, _, _ in placed]
    # front left corner forbidden (18 x 28): the whole plate is moved back behind the 28 mm band (+ 6 margin)
    y_min = BED / 2 + min(dy - b.size.Y / 2 for (_, _, _, _, dy), b in zip(placed, boxes))
    y_max = BED / 2 + max(dy + b.size.Y / 2 for (_, _, _, _, dy), b in zip(placed, boxes))
    shift = max(0.0, min(34 - y_min, BED - 3 - y_max))
    if any(n == "ScenePanel" for n, _ in lst):              # decorations: in front, the prime tower behind
        shift = 34 - y_min
    placed = [(n, f, p, dx, dy + shift) for n, f, p, dx, dy in placed]
    x_min = BED / 2 + min(dx - b.size.X / 2 for (_, _, _, dx, _), b in zip(placed, boxes))
    x_max = BED / 2 + max(dx + b.size.X / 2 for (_, _, _, dx, _), b in zip(placed, boxes))
    if x_min < 2 or x_max > BED - 2 or y_min + shift < 30 or y_max + shift > BED - 2:
        raise SystemExit(f"Plate {ip + 1}: parts outside the printable area")
    instances = []
    for name, fil, pieces, dx, dy in placed:
        components_, parts_cfg = [], []
        for pn, pf, p in pieces:
            vertices, triangles = weld(pn, p)
            mesh_id = nid
            nid += 1
            v = "\n".join(f'     <vertex x="{a:.4f}" y="{b:.4f}" z="{k:.4f}"/>' for a, b, k in vertices)
            t = "\n".join(f'     <triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in triangles)
            meshes.append(f'  <object id="{mesh_id}" p:UUID="{uuid.uuid4()}" type="model">\n   <mesh>\n'
                          f'    <vertices>\n{v}\n    </vertices>\n    <triangles>\n{t}\n    </triangles>\n'
                          '   </mesh>\n  </object>')
            components_.append(f'    <component p:path="{OBJ_PATH}" objectid="{mesh_id}" p:UUID="{uuid.uuid4()}" '
                               'transform="1 0 0 0 1 0 0 0 1 0 0 0"/>')
            parts_cfg.append(f'    <part id="{mesh_id}" subtype="normal_part">\n      <metadata key="name" value="{pn}"/>\n'
                             '      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
                             f'      <metadata key="extruder" value="{pf}"/>\n    </part>')
        obj_id = nid
        nid += 1
        fil_obj = pieces[0][1]
        resources.append(f'  <object id="{obj_id}" p:UUID="{uuid.uuid4()}" type="model">\n   <components>\n'
                         + "\n".join(components_) + "\n   </components>\n  </object>")
        items.append(f'  <item objectid="{obj_id}" p:UUID="{uuid.uuid4()}" '
                     f'transform="1 0 0 0 1 0 0 0 1 {cx + dx:.4f} {cy + dy:.4f} 0" printable="1"/>')
        extra = "".join(f'    <metadata key="{k}" value="{v}"/>\n' for k, v in OBJECT_SETTINGS.get(name, {}).items())
        settings.append(f'  <object id="{obj_id}">\n    <metadata key="name" value="{name}"/>\n'
                        f'    <metadata key="extruder" value="{fil_obj}"/>\n' + extra + "\n".join(parts_cfg)
                        + "\n  </object>")
        instances.append(f'    <model_instance>\n      <metadata key="object_id" value="{obj_id}"/>\n'
                         f'      <metadata key="instance_id" value="0"/>\n'
                         f'      <metadata key="identify_id" value="{1000 + obj_id}"/>\n    </model_instance>')
        bb = Compound(children=[q for _, _, q in pieces]).bounding_box()
        summary.append((ip + 1, name + (f" ({len(pieces)} colours)" if len(pieces) > 1 else ""), fil_obj,
                        bb.size.X, bb.size.Y, bb.size.Z))
    plates.append(f'  <plate>\n    <metadata key="plater_id" value="{ip + 1}"/>\n'
                  f'    <metadata key="plater_name" value="{title}"/>\n    <metadata key="locked" value="false"/>\n'
                  + "\n".join(instances) + "\n  </plate>")

header = '<?xml version="1.0" encoding="UTF-8"?>\n'
model_objects = (header + f'<model unit="millimeter" xml:lang="en-US" {NS}>\n'
                 ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n <resources>\n'
                 + "\n".join(meshes) + "\n </resources>\n <build/>\n</model>\n")
model = (header + f'<model unit="millimeter" xml:lang="en-US" {NS}>\n'
         ' <metadata name="Application">BambuStudio-02.03.01.51</metadata>\n'
         ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
         ' <metadata name="Title">Retrotendo v2</metadata>\n'
         f' <metadata name="CreationDate">{date.today()}</metadata>\n'
         ' <resources>\n' + "\n".join(resources) + '\n </resources>\n'
         f' <build p:UUID="{uuid.uuid4()}">\n' + "\n".join(items) + "\n </build>\n</model>\n")
config = header + "<config>\n" + "\n".join(settings) + "\n" + "\n".join(plates) + "\n</config>\n"
types = (header + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
         ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
         ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
         ' <Default Extension="png" ContentType="image/png"/>\n'
         ' <Default Extension="gcode" ContentType="text/x.gcode"/>\n</Types>\n')
rels = (header + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        ' <Relationship Target="/3D/3dmodel.model" Id="rel-1" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n')
model_rels = (header + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
              f' <Relationship Target="{OBJ_PATH}" Id="rel-1" '
              'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n')

# ---------------------------------------------------------------- project settings (P1S, 0.4 nozzle) in PETG
# settings of a Bambu Studio P1S project (0.4 nozzle), adapted to PETG below
SETTINGS_SOURCE = EXPORT.parent / "settings" / "project_settings_P1S.config"
# Bambu Studio install folder: set the BAMBU_STUDIO environment variable to change it
BAMBU_DIR = Path(os.environ.get("BAMBU_STUDIO", r"C:\Program Files\Bambu Studio"))
COLOURS = {1: "#F5B800", 2: "#1A1A1A"}
rp = json.loads(SETTINGS_SOURCE.read_text(encoding="utf-8"))
PETG_PROFILE = "Bambu PETG Basic @BBL X1C"
FILAMENT_DIR = BAMBU_DIR / "resources" / "profiles" / "BBL" / "filament"


def filament_profile(name):
    d = json.loads((FILAMENT_DIR / f"{name}.json").read_text(encoding="utf-8"))
    if d.get("inherits"):
        base = filament_profile(d["inherits"])
        base.update(d)
        return base
    return d


petg = filament_profile(PETG_PROFILE)
n_fil = len(rp["filament_colour"])
for k, v in petg.items():                                   # PETG everywhere, including inheritance and the id
    old = rp.get(k)
    if not isinstance(v, list) or not isinstance(old, list) or not v or len(old) % n_fil:
        continue
    per_fil = len(old) // n_fil
    vals = (v * per_fil)[:per_fil] if len(v) != per_fil else v
    rp[k] = vals * n_fil
rp["filament_settings_id"] = [PETG_PROFILE] * n_fil
rp["filament_ids"] = [petg["filament_id"]] * n_fil          # GFG00
rp["default_filament_profile"] = [PETG_PROFILE]
group = list(rp.get("inherits_group", []))
if len(group) >= n_fil + 1:
    group[1:n_fil + 1] = [PETG_PROFILE] * n_fil
rp["inherits_group"] = [PETG_PROFILE if "PLA" in g else g for g in group]
colours = list(rp["filament_colour"])
for i, col in COLOURS.items():
    colours[i - 1] = col
rp["filament_colour"] = colours
rp["sparse_infill_density"] = "15%"
# --- print settings adapted to PETG (the starting profile is "0.20mm Standard", designed for PLA)
rp["wall_loops"] = "3"                                      # 2.5 mm walls solid: strong around the inserts and the rabbet
rp["sparse_infill_pattern"] = "gyroid"                      # the grid crosses itself: the nozzle catches PETG blobs
rp["outer_wall_speed"] = ["120"] * len(rp["outer_wall_speed"])   # slower visible wall: even gloss
rp["thick_bridges"] = "1"                                   # thick bridges: above slots, ports, keystones
rp["brim_type"] = "no_brim"                                 # PETG sticks hard to textured PEI, and the big parts have no room
rp["enable_support"] = "0"                                  # every part prints without supports
rp["curr_bed_type"] = "Textured PEI Plate"
rp["prime_tower_width"] = str(TOWER_W)
rp["prime_tower_brim_width"] = "2"
FLUSH = {1: {2: 450}, 2: {1: 750}}                          # mm3: black bleeds into yellow if badly flushed
rp["flush_volumes_matrix"] = [str(0 if i == j else FLUSH.get(i, {}).get(j, 500))
                              for i in range(1, n_fil + 1) for j in range(1, n_fil + 1)]
rp["flush_multiplier"] = ["1.0"]
rp["reduce_crossing_wall"] = "1"                            # PETG oozes
rp["retraction_length"] = ["1.0"] * len(rp["retraction_length"])
rp["filament_retraction_length"] = ["1.0"] * len(rp.get("filament_retraction_length", ["1.0"] * n_fil))
# first layer: hotter bed and slow laying, to squash the PETG well right down to the bed
for _k, _v in (("textured_plate_temp_initial_layer", "80"), ("initial_layer_speed", "30"), ("initial_layer_infill_speed", "30")):
    print(f"  {_k}: {rp[_k]} -> {_v}")
    rp[_k] = [_v] * len(rp[_k]) if isinstance(rp[_k], list) else _v
rp["filament_minimal_purge_on_wipe_tower"] = ["30"] * len(rp["filament_minimal_purge_on_wipe_tower"])
rp["wipe_tower_x"] = [f"{TOWERS.get(i + 1, (165.0, 220.0))[0]:.1f}" for i in range(len(PLATES))]
rp["wipe_tower_y"] = [f"{TOWERS.get(i + 1, (165.0, 220.0))[1]:.1f}" for i in range(len(PLATES))]
for name, s in OBJECT_SETTINGS.items():
    for k in s:
        if k not in rp:
            raise SystemExit(f"setting unknown to the Bambu project: {k}")
pla = [k for k, v in rp.items() if "PLA" in json.dumps(v) and "gcode" not in k and k != "filament_notes"]
if pla:
    print("WARNING: settings that still mention PLA:", pla)

layer_gcodes = header + "<custom_gcodes_per_layer>\n</custom_gcodes_per_layer>\n"
OUTPUT = EXPORT / ("Retrotendo_v2_fixed_P1S.3mf" if MERGED_PLATE else "Retrotendo_v2_P1S.3mf")
with zipfile.ZipFile(OUTPUT, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("Metadata/custom_gcode_per_layer.xml", layer_gcodes)
    z.writestr("Metadata/project_settings.config", json.dumps(rp, indent=4, ensure_ascii=False))
    z.writestr("[Content_Types].xml", types)
    z.writestr("_rels/.rels", rels)
    z.writestr("3D/3dmodel.model", model)
    z.writestr("3D/_rels/3dmodel.model.rels", model_rels)
    z.writestr(OBJ_PATH.lstrip("/"), model_objects)
    z.writestr("Metadata/model_settings.config", config)

print(f"{'plate':>7s}  {'part':30s} {'fil':>3s} {'X':>6s} {'Y':>6s} {'Z':>6s}")
for r in summary:
    print(f"{r[0]:>7d}  {r[1]:30s} {r[2]:>3d} {r[3]:6.1f} {r[4]:6.1f} {r[5]:6.1f}")
print(f"\n{len(PLATES)} plates -> {OUTPUT}")

# ---------------------------------------------------------------- command-line slicing
if "--slice" in sys.argv:
    BAMBU = str(BAMBU_DIR / "bambu-studio.exe")
    folder = EXPORT / "sliced"
    folder.mkdir(exist_ok=True)
    for f in folder.glob("*"):
        if f.is_file():
            f.unlink()
    subprocess.run([BAMBU, "--slice", "0", "--outputdir", str(folder), str(OUTPUT)], check=False)
    res = folder / "result.json"
    if not res.exists():
        raise SystemExit("No result.json: slicing failed")
    r = json.loads(res.read_text(encoding="utf-8"))
    print("return_code:", r.get("return_code"), "| error_string:", r.get("error_string"))
    total_s, total_g, rows = 0, 0.0, []
    for i, (title, _) in enumerate(PLATES, 1):
        g = folder / f"plate_{i}.gcode"
        if not g.exists():
            rows.append(f"| {i} | {title} | NOT SLICED | |")
            continue
        head = g.read_text(encoding="utf-8", errors="ignore")[:20000]
        m = re.search(r"total estimated time: ([^\n;]+)", head)
        duration = m.group(1).strip() if m else "?"
        sec = sum(int(n) * {"d": 86400, "h": 3600, "m": 60, "s": 1}[u] for n, u in re.findall(r"(\d+)([dhms])", duration))
        m = re.search(r"total filament weight \[g\] : ([^\n]+)", head)
        gr = sum(float(x) for x in m.group(1).split(",")) if m else 0.0
        total_s += sec; total_g += gr
        rows.append(f"| {i} | {title} | {duration} | {gr:.0f} g |")
    rows.append(f"| | **Total** | **{total_s // 3600} h {total_s % 3600 // 60:02d}** | **{total_g:.0f} g** |")
    table = "| Plate | Parts | Time | Filament |\n|---|---|---|---|\n" + "\n".join(rows)
    (EXPORT / "slicing.md").write_text(table + "\n", encoding="utf-8")
    print(table, flush=True)
    # last check, on what the printer will really lay down
    if subprocess.run([sys.executable, "-B", str(EXPORT.parent / "check_gcode.py"), str(OUTPUT), str(folder)]).returncode:
        raise SystemExit("Holes are filled in the G-code: do not print this file")

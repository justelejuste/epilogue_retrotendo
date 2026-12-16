"""Reference volumes of the hardware (board, Operators, SSD, plugs, cables...) at the dimensions of parameters.py.

Each entry: name -> (volume, category). Categories:
  "hardware" : a real object (board, cooler, Operator, socket...)
  "plug"     : the room to keep clear for a plug and the start of its cable
"""
from build123d import Cylinder, Pos, Rot

import console as c
from parameters import *


def box_uv(u0, u1, v0, v1, z0, z1):
    (xa, ya), (xb, yb) = board(u0, v0), board(u1, v1)
    return c.bx(xa, xb, ya, yb, z0, z1)


def around(d, z0, z1):
    (u, v), (du, dv) = d["uv"], d["size"]
    return box_uv(u - du / 2, u + du / 2, v - dv / 2, v + dv / 2, z0, z1)


def components():
    zc = Z_PCB_TOP
    m, f = "hardware", "plug"
    d = {"Board": (box_uv(0, BOARD_D, 0, BOARD_W, Z_PCB, zc), m)}
    for name, (v0, v1, hp) in REAR_PORTS.items():
        d[f"Port_{name}"] = (box_uv(0, PORT_DEPTH[name], v0, v1, zc, zc + hp), m)
    (u, v), (du, dv) = COOLER_UV, COOLER
    d["Cooler"] = (box_uv(u - du / 2, u + du / 2, v - dv / 2, v + dv / 2, zc + 3, zc + COOLER_H), m)
    d["Chipset"] = (around(CHIPSET, zc, zc + CHIPSET["h"]), m)
    d["ATX24"] = (around(ATX24, zc, zc + ATX24["h"]), m)
    d["PicoPSU"] = (around(PICOPSU, zc + ATX24["h"], zc + PICOPSU["h"]), m)
    d["P4"] = (around(P4, zc, zc + P4["h"]), m)
    d["RAM"] = (box_uv(*RAM["u"], *RAM["v"], zc, zc + RAM["h"]), m)
    d["Risers"] = (box_uv(*RISERS["u"], *RISERS["v"], zc, zc + RISERS["h"]), m)
    d["SATA"] = (box_uv(*SATA["u"], *SATA["v"], zc, zc + SATA["h"]), m)
    # Operators (against the ceiling, carried by the support plates)
    d["SN_Operator"] = (c.bx(c.SN_X - SN[0] / 2, c.SN_X + SN[0] / 2, c.SN_Y - SN[1] / 2, c.SN_Y + SN[1] / 2,
                             Z_SN_BOTTOM, Z_OP_TOP), m)
    d["GB_Operator"] = (c.bx(c.GB_X - GB[0] / 2, c.GB_X + GB[0] / 2, c.GB_Y - GB[1] / 2, c.GB_Y + GB[1] / 2,
                             Z_GB_BOTTOM, Z_OP_TOP), m)
    lf, hf = USBC_PLUG
    for name, y_back in (("SN", c.SN_Y + SN[1] / 2), ("GB", c.GB_Y + GB[1] / 2)):
        for i, x in enumerate(c.USBC_X[name]):
            z = c.USBC_Z[name]
            d[f"Plug_USBC_{name}_{'LR'[i]}"] = (c.bx(x - lf / 2, x + lf / 2, y_back, y_back + USBC_PLUG_ROOM + BEND_ROOM,
                                                     z - hf / 2, z + hf / 2), f)
    # SSD under the SN plate, connector on the right, and the room for the two SATA plugs
    al, ap, ah = SSD
    z_ssd = c.Z_SUP_SN - ah - 0.25
    d["SSD"] = (c.bx(SSD_X0, SSD_X0 + al, c.SSD_Y - ap / 2, c.SSD_Y + ap / 2, z_ssd, z_ssd + ah), m)
    d["Plugs_SATA"] = (c.bx(SSD_X0 + al, SSD_X0 + al + 30, c.SSD_Y - ap / 2 + 4, c.SSD_Y - ap / 2 + 50, z_ssd, z_ssd + ah), f)
    hl, hp_, hh = HUB
    d["Hub"] = (c.bx(c.GB_X - hl / 2, c.GB_X + hl / 2, c.GB_Y + HUB_DY - hp_ / 2, c.GB_Y + HUB_DY + hp_ / 2,
                     c.Z_SUP_GB - hh, c.Z_SUP_GB), m)
    # keystone sockets (the part going through the cut-out: 14.3 x 19.2) and the HOTNOW cable plug behind
    k = KEYSTONE
    kl, kp, _ = k["body"]
    fl, fh, fp = HOTNOW_PLUG
    for i, kx in enumerate(k["x"]):
        y0 = Y_FRONT - k["protrusion"]
        d[f"Keystone_{i + 1}"] = (c.bx(kx - kl / 2, kx + kl / 2, y0, y0 + kp, k["z"] - 9.6, k["z"] + 9.6), m)
        d[f"Plug_HOTNOW_{i + 1}"] = (c.bx(kx - fl / 2, kx + fl / 2, y0 + kp, y0 + kp + fp, k["z"] - fh / 2, k["z"] + fh / 2), f)
    # power button: body in the hole, nut and terminals behind the front
    px, pz = POWER
    de, lg = POWER_BODY
    d["Power_button"] = (c.cyl_y(px, Y_FRONT + FRONT_WALL / 2, pz, 16.0, FRONT_WALL)
                         + c.cyl_y(px, Y_IN_FRONT + lg / 2, pz, de, lg), m)
    # 12 V barrel socket: thread in the wall, body and cable exit inside
    dj, lj = JACK["body"]
    d["Jack_12V"] = (c.cyl_y(JACK["x"], Y_BACK - WALL / 2, JACK["z"], 8.0, WALL)
                     + c.cyl_y(JACK["x"], Y_IN_BACK - lj / 2, JACK["z"], dj, lj), m)
    return d


TOP_HALF_PARTS = ("Top", "Top_black", "Support_SN_and_SSD", "Support_GB_and_hub", "Top_plate_yellow", "Top_plate_black",
                  "ScenePanel_yellow", "ScenePanel_black", "Power_ring_black", "Power_cap_yellow", "Power_cap_black")

if __name__ == "__main__":
    # export for renders (Blender): one STL per component + scene.json (parts, colours, positions)
    import json
    from build123d import export_stl
    folder = c.EXPORT / "components"
    folder.mkdir(exist_ok=True)
    scene = {"unit": "mm", "axes": "X width, Y depth (front at negative Y), Z height, floor at Z = 0",
             "parts": [], "components": [], "feet": [list(p) for p in FEET], "z_split": Z_SPLIT,
             "dimensions": [WIDTH, DEPTH, Z_TOP]}
    for name in c.parts:
        if name.startswith("Feet_"):
            continue
        scene["parts"].append({"name": name, "file": f"{name}.stl", "colour": c.COLOUR[name],
                               "half": "top" if name in TOP_HALF_PARTS else "bottom"})
    for name, (v, cat) in components().items():
        export_stl(v, str(folder / f"{name}.stl"), tolerance=0.05, angular_tolerance=0.2)
        high = name in ("SN_Operator", "GB_Operator", "SSD", "Hub", "Power_button", "Plugs_SATA") or name.startswith("Plug_USBC")
        scene["components"].append({"name": name, "file": f"components/{name}.stl", "category": cat,
                                    "half": "top" if high else "bottom"})
    (c.EXPORT / "scene.json").write_text(json.dumps(scene, indent=1, ensure_ascii=False), encoding="utf-8")
    for name, (v, cat) in components().items():
        bb = v.bounding_box()
        print(f"{name:20s} {cat:9s} x {bb.min.X:7.1f} {bb.max.X:7.1f}  y {bb.min.Y:7.1f} {bb.max.Y:7.1f}  z {bb.min.Z:6.1f} {bb.max.Z:6.1f}")

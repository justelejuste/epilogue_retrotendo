# Retrotendo v2: Blender renders

> Paste this into a coding-assistant session **that has the Blender MCP**, on the machine holding this repository. All dimensions are in mm.

## 1. Your task

The case of my retro console **Retrotendo v2** is already modelled, tested and exported. Only the **Blender renders** are missing.
You change **neither the geometry nor the scripts**: you import the STL files, set up materials, lighting and cameras, and render the images.

**Work only in** the repository folder (the one holding this file).
- You **read**: `Export\*.stl`, `Export\components\*.stl`, `Export\scene.json`, `parameters.py`, `README.md`, `assembly_guide.html`.
- You **write** only: `Retrotendo_v2.blend`, the `Renders\` folder, the `blender_renders.py` script, and the images of `guide_images\` listed in section 5.
- Touch nothing else, and nothing outside the repository.

Use the Blender version the MCP drives. If the Blender MCP doesn't respond, say so and stop: don't try to work around it.

## 2. What the model contains

The console measures **252 × 205 × 116 mm**. Axes: X = width, Y = depth (the **front is at Y = -102.5**, the back at Y = +102.5), Z = height, **floor at Z = 0**.
The STL files are in mm: import them with a 0.001 scale (or set the scene to mm). **Each part is already in its assembled position**: move nothing, except for exploded views.

`Export\scene.json` gives the full list: for each part its file, its colour (`yellow` or `black`) and its half (`top` or `bottom`); for each component its file and its half.

### Printed parts (`Export\`)
| File | Colour | Role |
|---|---|---|
| `Bottom.stl` | black | lower half, from the floor (Z 6) to the yellow/black line (Z 52) |
| `Top.stl` + `Top_black.stl` | yellow + black | upper half, from Z 52 to Z 116, as a single part. The black patterns are inlaid in the last 0.8 mm of the roof: frames around the 2 slots, big lightning bolt |
| `ScenePanel_yellow.stl` + `ScenePanel_black.stl` | yellow + black | "Pikachu and the grass" panel recessed flush in the front, standing on the line |
| `Power_ring_black.stl` | black | 30 mm ring around the button, on the right of the front |
| `Power_cap_yellow.stl` + `Power_cap_black.stl` | yellow + black | button cap with its lightning bolt |
| `Support_SN_and_SSD.stl`, `Support_GB_and_hub.stl` | black | plates screwed under the Operator cradles (inside) |
| `Feet_x4.stl` | black | **exception**: 4 feet laid flat at the origin. Separate them and place them at the 4 `feet` positions of `scene.json`, from Z 0 to Z 6 (the small stud pointing up, into the floor) |

Ignore the `Coupon_*.stl` files: they are test pieces.

### Hardware, as simple volumes (`Export\components\`)
Motherboard, ports, cooler, RAM, PicoPSU, SN Operator, GB Operator, SSD, hub, keystone sockets, button, barrel socket.
The `Plug_*.stl` and `Plugs_*.stl` files are **areas to keep clear** for the cables: don't show them in the renders.

## 3. Materials

- **Yellow PETG**: `#F5B800`, slightly glossy (roughness around 0.35), like a printed part. A light relief of 0.2 mm horizontal layers on the vertical walls is a plus, without overdoing it.
- **Black PETG**: `#1A1A1A`, same finish. Keep it readable: it must not become a flat black shape with no relief.
- **Roof of the top**: printed visible face down on the textured PEI plate, so with a fine grain and a slight sparkle, like the front panel.
- **Components**: simple, matte colours. Dark green board, aluminium grey cooler, green RAM, off-white Operators, bluish grey SSD and hub, white keystone sockets, grey metal for the button and the barrel socket.

## 4. Lighting and framing

- Cycles render, light neutral studio background (floor + curved backdrop), soft shadows. Three lights: key light above left of the camera, fill on the right, back light.
- Perspective camera, 70 to 85 mm focal length, to avoid distortion. The console fills about 75 % of the image.
- Images at **1920 × 1280**, PNG. Enough samples and denoising for a clean image.

## 5. The images to produce

### In `Renders\`
| File | Content |
|---|---|
| `console_closed_front.png` | Closed console, 3/4 front left view, slightly from above: we see the front (panel, button, keystone sockets, yellow/black line) and the top (2 slots, lightning bolt) |
| `console_closed_back.png` | Closed console, 3/4 rear: ports, barrel socket, vents |
| `console_closed_face.png` | Front view, almost at the console's height |
| `console_without_top.png` | **Without the top**: the bottom with the board and all the lower hardware. The Operators, the SSD, the hub and the 2 support plates stay shown in place, as if floating: the stacking must be clear |
| `console_exploded.png` | Vertical exploded view: bottom + lower hardware, then support plates + SSD + hub, then Operators, then top. Panel, ring and cap moved forward |

"Without the top" means: hide every part whose half is `top` **except** the 2 support plates, and keep the components of both halves (except the `Plug_*` / `Plugs_*`).

### In `guide_images\` (replace the current images, same names)
The assembly guide `assembly_guide.html` already uses these names. Keep the same content as today, but nicer. Look at the existing images before redoing them.

| File | Content |
|---|---|
| `view_closed.png`, `view_without_top.png`, `view_top_flipped.png` | used by `README.md`: closed console, without the top, top alone upside down (resting on its roof, the 2 cradles visible) |
| `step1.png` | the bottom on its own |
| `step2.png` | the bottom with the board and its components |
| `step3.png` | + the 2 keystone sockets and the barrel socket |
| `step4.png` | the top upside down, with the button, the ring, the cap and the panel |
| `step5.png` | the top upside down with the 2 Operators in their cradles |
| `step6.png` | same, with the 2 support plates, the SSD and the hub held 30 mm above their place |
| `step7.png` | the top and what it carries, 75 mm above the fitted bottom |

"Upside down" = rotated 180° around the X axis, so resting on the roof.

## 6. Method

1. Read `Export\scene.json` and `README.md`.
2. Write **a single script** `blender_renders.py` that rebuilds the whole scene from the STL files (import, "bottom", "top", "hardware" collections, materials, lights, cameras) and renders each image. I must be able to run it again after the STL files change.
3. Save the scene as `Retrotendo_v2.blend`.
4. **Look at each rendered image** before calling it good. Check:
   - the front is at the front (panel and button visible), the ports at the back;
   - black is at the bottom and yellow at the top, the line at 52 mm;
   - the 4 feet touch the floor, no part floats or is duplicated;
   - no `Plug_*` or `Coupon_*` appears;
   - nothing is cut off by the frame.
5. If an STL is missing or looks wrong, don't fix it: report it.

## 7. Rules

- Answer simply.
- Don't change any existing file outside those listed in section 1.
- At the end, give me the list of images produced, and tell me what you couldn't check.

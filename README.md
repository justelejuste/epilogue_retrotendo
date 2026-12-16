# Retrotendo V2

A 3D-printed retro living-room console: a mini-PC (BTC B250C motherboard, Celeron G3900) and two cartridge readers, the **Epilogue SN Operator** (Super Nintendo) and **GB Operator** (Game Boy), in a yellow and black case measuring **252 × 205 × 116 mm**.

The case is fully parametric: every dimension lives in a single Python file, and scripts rebuild the parts, check them, prepare the print project and draw the diagrams.

![The console turning](guide_images/console_spin.gif)

> *[Version française](README.fr.md)*

## Contents

- [At a glance](#at-a-glance)
- [What's in the repository](#whats-in-the-repository)
- [Parts list](#parts-list)
- [Printing](#printing)
- [Assembly](#assembly)
- [Wiring](#wiring)
- [Software](#software)
- [Changing dimensions](#changing-dimensions)
- [The scripts](#the-scripts)
- [Dimensions still to measure](#dimensions-still-to-measure)
- [How the case is built](#how-the-case-is-built)
- [Things to watch](#things-to-watch)

## At a glance

| | |
|---|---|
| Size | 252 × 205 × 116 mm |
| Case | 2 parts: the black **bottom** and the yellow **top**, with its black patterns printed into the roof |
| Printing | Bambu Lab P1S with AMS, PETG, 0.4 mm nozzle, no supports |
| Time and filament | 5 plates, 22 h 59, 740 g (411 g yellow, 330 g black) |
| Assembly | Screwed: 17 M3 inserts, 19 M3 screws. Only the front decorations and the feet are glued |
| Checks | 153 automated tests on the model, plus a hole check in the G-code |

## What's in the repository

```
├── README.md                        this file
├── README.fr.md                     French version
├── parameters.py                    ALL dimensions, in mm (this is the file to edit)
├── console.py                       the 3D model: builds the parts, exports STL and STEP
├── components.py                    simplified volumes of the hardware (board, Operators, SSD, sockets…)
├── tests.py                         153 checks on the final model
├── export_3mf.py                    5-plate Bambu Studio project, optional slicing
├── check_gcode.py                   compares the G-code with the model and reports filled-in holes
├── images.py                        images for the guide (rendered without Blender)
├── spin_gif.py                      turntable GIF of the console for this README
├── diagram_*.py                     diagrams for the guide
├── decor_shapes.py                  front decoration redrawn as curves
├── decor_only.py                    variant: the black decoration alone, on its own plate
├── drill_guides.py                  drill guides to reopen holes (bottom printed before 30/11/2026)
├── screw_spacers.py                 spacers for longer closing screws
├── layouts.py                       the 3 internal layouts compared at the start
├── silhouette.png                   original drawing of the front decoration
├── assembly_guide.html              step-by-step assembly guide with the wiring diagram
├── measurements.html                form listing the dimensions to measure on your hardware
├── PROMPT_blender.md                instructions for Blender renders from the STL files
├── requirements.txt                 Python libraries
├── software/                        console software: Playback, boot animation, jingle (see Software)
├── settings/
│   └── project_settings_P1S.config  base Bambu Studio settings (P1S, 0.4 mm nozzle)
├── Export/
│   ├── Retrotendo_v2_fixed_P1S.3mf  THE PROJECT TO PRINT (5 plates)
│   ├── Retrotendo_v2_assembly.step  the full assembly, for CAD software
│   ├── *.stl                        one part per file, in its assembled position
│   ├── Drill_guides_P1S.3mf         extra parts: drill guides,
│   ├── Screw_spacers_P1S.3mf        screw spacers
│   ├── Decor_clean_P1S.3mf          and the clean front decoration
│   ├── components/*.stl             the hardware as simple volumes (for renders)
│   ├── scene.json                   parts, colours and halves (for renders)
│   └── slicing.md                   time and filament per plate
├── guide_images/                    images for the guide
└── layouts/                         images of the 3 layouts studied
```

GitHub doesn't display `.html` files: download the repository (**Code**, then **Download ZIP**) and open them in your browser.

## Parts list

Everything you need apart from the printer. The references are the ones used for the prototype. If you use something else, measure it and enter its dimensions in `parameters.py` (see [Changing dimensions](#changing-dimensions)).

### Electronics

| Item | Qty | Prototype reference | Notes |
|---|---|---|---|
| Motherboard | 1 | BTC B250C V1.2 | 230 × 175 mm. Its 5 mounting holes and rear ports are measured in `parameters.py` |
| CPU | 1 | Intel Celeron G3900 (LGA1151 socket) | |
| CPU cooler | 1 | Thermalright AXP90-X36 | 95 × 95 mm, at most 42 mm above the board |
| Memory | 1 | DDR4, 8 GB | |
| Internal power supply | 1 | PicoPSU 160 W, with its 4+4-pin cable and SATA plug | Plugs into the 24-pin connector |
| Power brick | 1 | LEICKE 12 V 10 A, barrel plug | |
| 12 V barrel socket | 1 | The one supplied with the PicoPSU | 8.2 mm hole in the rear wall |
| SSD | 1 | Transcend SSD370S, 2.5 inch | 100 × 69.85 × 7 mm |
| Super Nintendo cartridge reader | 1 | Epilogue SN Operator, with its USB-C cable | 185 × 70 × 37 mm |
| Game Boy cartridge reader | 1 | Epilogue GB Operator, with its USB-C cable | 90 × 35 × 32 mm |
| USB hub | 1 | USB 2.0 or better, at least 4 ports | Designed for 85 × 28 × 12 mm at most. See [Things to watch](#things-to-watch) about its power |
| Front USB sockets | 2 | USB 3.0 female-female keystone jacks | Standard 14.9 × 19.4 mm keystone cut-out |
| Power button | 1 | 16 mm push button, with nut | |
| LEDs | 3 | 3 mm LEDs with leads | Optional. To skip the holes, set `LEDS_X = ()` |

### Cables and adapters

| Item | Qty | Notes |
|---|---|---|
| USB-A male-male cable, 30 cm (HOTNOW) | 2 | Connects each keystone socket to the hub |
| Internal USB 2.0 adapter: 9-pin header to female USB-A | 1 | Connects the hub to the board's `F_USB2` header |
| SATA data cable, 20 to 30 cm | 1 | An angled plug on the SSD side helps |
| 2-wire cable for the button | 1 | The prototype reuses the one from the board's original small button |

### Screws and fasteners

| Item | Qty | Where |
|---|---|---|
| M3 heat-set inserts, 4.5 mm outer diameter, 5 to 6 mm long | 17 | 5 under the board, 4 for closing, 8 for the Operator supports |
| M3 × 5 screws | 2 | SSD (often supplied with the drive) |
| M3 × 6 screws | 5 | Motherboard |
| M3 × 8 screws | 8 | Operator supports |
| M3 × 16 or M3 × 20 screws | 4 | Closing, from below. Never longer than 23 mm, head diameter 6 mm at most. For a longer screw, from 25 to 50 mm, print the spacer from `Export/Screw_spacers_P1S.3mf` |
| Self-adhesive Velcro | 1 strip | Holds the hub |

### Consumables

| Item | Quantity | Notes |
|---|---|---|
| Yellow PETG | 411 g, so one 1 kg spool | Prototype: Bambu PETG Basic |
| Black PETG | 330 g, so one 1 kg spool | Allow some extra for failed test pieces and reprints |
| 5-minute epoxy | 1 tube | Front panel, button ring and button cap |
| Thin double-sided tape or epoxy | a little | Feet |

### Tools

| Tool | For |
|---|---|
| Soldering iron with a conical tip, set to 230–240 °C | Setting the inserts |
| PH1 Phillips screwdriver with a shaft of 6 mm diameter at most, at least 45 mm long | The closing screws sit at the bottom of 6.2 mm wells, 38 mm deep |
| Regular Phillips screwdriver | The other screws |
| Calipers | Measuring your hardware |
| 3.5 mm and 4 mm drill bits | Only to reopen holes with the drill guides |
| Round file, craft knife | Adjusting a hole if a test piece is too tight |

### For the first boot

An HDMI screen, a USB keyboard and mouse, and a USB stick to install Debian 13 on the SSD (see [Software](#software)).

## Printing

### 1. Test pieces first

Print **plate 5** (1 h 10, 23 g). It holds 8 small pieces of the case with the critical cut-outs. Try each one with your actual hardware:

| Test piece | What to check |
|---|---|
| Keystone | The socket goes in from the front and its clip locks behind the 2 mm wall. A 3 mm LED fits its hole |
| Button | The button fits, its nut tightens, the black ring sits in its recess |
| Jack and HDMI | The barrel socket fits its hole. The HDMI plug goes all the way in |
| Insert | The insert sets with the iron and holds. An M3 screw head fits its counterbore |
| Rabbet, 2 pieces | The two pieces fit together without forcing and without play: this is the joint between the two case halves |
| GB and SN cradles | Each Operator goes in without forcing or wobbling. The USB-C plug passes through the notch |

If a test piece doesn't fit, fix the dimension in `parameters.py` and regenerate the files before printing the big parts.

### 2. The 5 plates

Open `Export/Retrotendo_v2_fixed_P1S.3mf` in Bambu Studio and click **Sync AMS**: filament 1 = yellow, filament 2 = black.

| Plate | Parts | Colours | Time | Filament |
|---|---|---|---|---|
| 1 | Bottom | black | 7 h 31 | 235 g |
| 2 | Top, printed upside down, visible face on the bed | yellow and black | 11 h 12 | 394 g |
| 3 | Operator supports, 4 feet, button ring | black | 1 h 55 | 59 g |
| 4 | Front decorative panel, button cap | yellow and black | 1 h 12 | 29 g |
| 5 | Test pieces | black | 1 h 10 | 23 g |
| | **Total** | | **22 h 59** | **740 g** |

Times are Bambu Studio's estimates for a P1S with the project as is.

- The top and bottom measure 252 × 205 mm: they fit on the 256 × 256 mm bed, behind the corner reserved for purging.
- On plate 2, black is used only in the first 4 layers (the slot frames and the big lightning bolt, 0.8 mm deep). The rest is yellow.
- Without an AMS, plates 2 and 4 need manual filament changes during the first layers. Plates 1, 3 and 5 are single-colour.
- Other printers: the STL files in `Export/` are in their assembled position. Orient them yourself: the top rests on its roof, the front panel on its visible face.

### PETG settings in the project

The project starts from the P1S "0.20mm Standard" profile and the **Bambu PETG Basic** filament (255 °C, bed at 70 °C). Changed settings:

| Setting | Value | Why |
|---|---|---|
| Walls | 3 | The 2.5 mm walls are solid, strong around the inserts and the rabbet |
| Infill | gyroid, 15 % | The grid pattern crosses itself and the nozzle catches PETG blobs |
| Outer wall speed | 120 mm/s | More even gloss on visible faces |
| Thick bridges | on | Above vents, ports and keystone sockets |
| Brim | none | PETG sticks hard to textured PEI, and the big parts have no room for one |
| Retraction | 1 mm | |
| Avoid crossing walls | on | PETG oozes |
| Flushing | yellow to black 450 mm³, black to yellow 750 mm³ | Black bleeds into yellow |
| Bottom solid layers, top part | 8, i.e. 1.6 mm | The infill doesn't show through the yellow face |
| Supports | none | Every part is designed to print without them |

Textured PEI plate, no glue. Dry the filament and calibrate its flow before the big parts.

## Assembly

The full guide, with one image per step, is **[assembly_guide.html](assembly_guide.html)**. In short:

| | Step | What to do |
|---|---|---|
| ![](guide_images/step1.png) | **1. Prepare the bottom** | Set 5 inserts in the board standoffs with the iron. Glue the 4 feet. Leave the 4 small holes near the edges clear: they are the wells for the closing screws |
| ![](guide_images/step2.png) | **2. Fit the motherboard** | First mount the cooler, memory and PicoPSU. Engage the ports in their rear cut-outs, lay the board down and fix it with 5 M3 × 6 screws |
| ![](guide_images/step3.png) | **3. Lower front and rear** | Push the 2 keystone sockets in from the front, clip down. Plug a HOTNOW cable behind each one. Fit the 12 V barrel socket. Connect the 4-pin CPU cable, and the LEDs if you use them |
| ![](guide_images/step4.png) | **4. Prepare the top**, upside down on the table | Set 12 inserts: 4 for closing, 4 around each cradle. Glue the front panel and the ring. Fit the button and glue its cap |
| ![](guide_images/step5.png) | **5. Fit the Operators** | Cartridge slot against the roof, USB-C socket towards the back. Plug the USB-C cables through the cradle notches |
| ![](guide_images/step6.png) | **6. Supports, SSD and hub** | Screw the SSD between the rails of the large support (2 M3 × 5 screws), stick the hub on the small one with Velcro. Screw each support under its cradle (4 M3 × 8 screws each). Plug the USB-C cables into the hub |
| ![](guide_images/step7.png) | **7. Wire up and close** | With the top standing on its edge, connect everything that runs between the two halves, leaving 15 cm of slack. Fold the top down, turn the console over and tighten the 4 closing screws at the bottom of the wells |

The two halves are centred by a **rabbet**: a 1.2 × 3 mm lip runs around the bottom and fits inside the top. Four screws pass through columns in the bottom and tighten into inserts in the top. The case isn't glued, so it can be opened again.

![Cross-section of a closing column](guide_images/closing_section.png)

![Closing screws and screwdriver](guide_images/screwdriver.png)

## Wiring

| Connection | Cable |
|---|---|
| 12 V brick → barrel socket → PicoPSU on the 24-pin connector | Supplied with the PicoPSU |
| PicoPSU → 4-pin CPU connector | PicoPSU 4+4 cable |
| PicoPSU → SSD | PicoPSU SATA power plug |
| SSD → motherboard | SATA data cable |
| SN Operator and GB Operator → hub | Their USB-C cables |
| 2 keystone sockets → hub | 2 HOTNOW cables |
| Hub → board `F_USB2` header | 9-pin to USB-A adapter |
| Button → `PWR_SW` | 2 wires |
| LEDs → `PLED` and `HDLED` | Optional |

The wiring diagram is at the end of [assembly_guide.html](assembly_guide.html). On the BTC B250C, take care to use the right header, the right way round, for the USB adapter. The 5 wires go on the row of 5 pins, with the **red** wire at the end opposite the missing pin. Plugged the other way, the board's +5 V reaches the yellow wire, which can destroy the hub or the USB port.

![Connecting to F_USB2](guide_images/F_USB2_wiring.png)

## Software

The console runs **Debian 13 (GNOME)** and boots straight into **Epilogue Playback**, full screen, with its own boot animation and jingle. Everything is in [`software/`](software/).

![Boot animation](guide_images/boot_animation.gif)

### What happens at power-on

1. Motherboard logo, then GRUB stays invisible: its background is already the first frame of the animation.
2. Plymouth plays the animation at 2560 × 1440: Pikachu runs through the scene of the front panel, stops, and RETROTENDO is written above him. The end loops until the system is ready.
3. A small service plays the 8-bit jingle as soon as the HDMI sound is ready, and starts the animation at that very moment, so picture and sound stay in sync.
4. GDM logs the user in automatically into a GNOME Kiosk session. Its first action shows the title frame, so no grey screen appears while Playback loads.
5. Playback opens full screen. If it is closed, it starts again.

### Installing

1. Install Debian 13 with the GNOME desktop on the SSD, with a normal user account (for example `retrotendo`).
2. Download the Linux version (Flatpak) of Playback from [Epilogue's site](https://www.epilogue.co/support/getting-started/linux-setup) and put the `.flatpak` file in `software/playback/`.
3. Copy the `software` folder to the console (USB stick), plug in both Operators, and, from the user's account:
   ```
   sudo sh install_all.sh
   ```
4. Reboot.

`install_all.sh` runs the scripts below in order. Each one can also be run on its own, and run again safely.

| Script | What it does | Undo |
|---|---|---|
| `playback/install_playback.sh` | Installs Playback (Flatpak), USB rules for the Operators (`/etc/udev/rules.d/99-epilogue.rules`) and the `dialout` group, a GNOME Kiosk session whose only program is Playback (`~/.local/bin/gnome-kiosk-script`), and automatic login in GDM | `sudo sh install_playback.sh --remove` |
| `boot/install_boot.sh` | Plymouth theme `retrotendo` (41 frames + script), `quiet splash`, initramfs | `sudo sh uninstall_boot.sh` |
| `boot/quiet_grub.sh` | Hidden GRUB menu (hold Shift or press Esc to show it), first frame as background, graphics mode kept, `i915.fastboot` | restore `/etc/default/grub.before-quiet-grub`, then `sudo update-grub` |
| `sound/install_jingle.sh` | `retrotendo-jingle` systemd service: finds the connected HDMI output, plays the jingle, signals Plymouth. `DEVICE=plughw:0,3` forces an output (see `aplay -l`) | `sudo systemctl disable retrotendo-jingle` |
| `kiosk/install_kiosk.sh` | Run **without sudo**. Transition screen (`retrotendo-screen.py`), Playback full screen (`window-config.ini`), useless desktop programs no longer start | `sh install_kiosk.sh --remove` |

Good to know:

- The USB IDs of the GB Operator come from Epilogue's guide. Those of the SN Operator are read with `lsusb` while the script runs: plug it in first, or run `install_playback.sh` again later.
- Black screen or text instead of the animation: `echo i915 | sudo tee -a /etc/initramfs-tools/modules`, then `sudo update-initramfs -u`.
- To reach the desktop again, for maintenance: `sudo sh install_playback.sh --remove`, then reboot. Or press Ctrl+Alt+F3 for a text console.
- The animation is made for a 2560 × 1440 screen. On another screen Plymouth scales it to fill the screen. To make it at another resolution, change `W2, H2` in `make_frames.py` and the size in `kiosk/window-config.ini` and `retrotendo-screen.py`.

### Remaking the animation, the jingle and the video

| Script | Produces |
|---|---|
| `generate/make_frames.py` | From `boot_source.gif`: each frame traced as curves (`vectorize.py`, Potrace), redrawn sharp in 4K (`frames_4k/`) and at 2560 × 1440 (`boot/retrotendo/`), the RETROTENDO title in pixel art, the Plymouth script, and `kiosk/background.png`. About 2 minutes. Needs `pip install potracer` |
| `generate/make_jingle.py` | `sound/retrotendo_jingle.wav`: original 8-bit jingle (square and triangle waves, noise), 4.1 s, timed on the animation |
| `generate/encode_video.py` | `generate/Retrotendo_boot_4K.mp4`: the 4K frames and the jingle in one video, 30 frames/s. Run with `blender -b --factory-startup -P encode_video.py` (Blender does the encoding, no ffmpeg needed) |

The source GIF was made with an image generator, then cleaned up and redrawn by these scripts.

## Changing dimensions

### The principle

All geometry depends on **`parameters.py`**. Never edit the STL files by hand: change a dimension, then regenerate.

- Dimensions are in **mm**.
- Axes: **X** is the width (left to right, seen from the front), **Y** the depth (the front is on the negative Y side), **Z** the height. The origin is at the centre of the console, at floor level, under the feet.
- Each value states its source in a comment: `[measured]` measured on the actual hardware, `[official]` from the manufacturer's data sheet, `[estimated]` estimated and to be confirmed (the letter refers to `measurements.html`), `[choice]` a design decision.
- Positions on the motherboard use board coordinates `(u, v)`: `u` runs from the rear-port edge towards the front, `v` along that edge. The `board(u, v)` function converts them to console coordinates.

### Setting up the environment

1. Install Python 3.12 or later (tested with Python 3.14.3 on Windows 11).
2. Install the libraries:
   ```
   pip install -r requirements.txt
   ```
3. To build and slice the print project, install **Bambu Studio** (tested with version 02.03.01.51). The scripts look for it in `C:\Program Files\Bambu Studio`. If it's elsewhere, put its folder in the `BAMBU_STUDIO` environment variable:
   ```
   set BAMBU_STUDIO=D:\Software\Bambu Studio
   ```
   Automatic slicing has only been tested on Windows.

### Regenerating after a change

```
python console.py             # STL parts and STEP assembly in Export/ (about 1 minute)
python tests.py               # the 153 checks: they must all pass
python export_3mf.py          # Bambu Studio project Export/Retrotendo_v2_fixed_P1S.3mf
python export_3mf.py --slice  # same, then slicing, times and grams, and the hole check in the G-code
python components.py          # hardware volumes and Export/scene.json
python images.py              # guide images in guide_images/
```

If a test fails, it says which one and why, for example a collision between the cooler and the SN support. Don't start printing until `tests.py` reports `153 of 153 checks passed`.

### The most common changes

| I want to… | In `parameters.py` |
|---|---|
| Adjust how tightly the two halves fit | `LIP_GAP` (0.2 mm), `LIP_T`, `LIP_H` |
| Adjust the Operators' play in their cradles | `OP_GAP` (0.5 mm per side), `OP_GAP_Z` |
| Fix the insert holes | `INSERT_D` (4.0 mm), `INSERT_DEPTH` |
| Use other Operators or shift the slots | `SN`, `GB`, `SLOT_SN`, `SLOT_GB`, `SLOT_OFFSET`, `USBC` |
| Use another hub | `HUB` (length, width, height), `HUB_DY` |
| Use another SSD | `SSD`, `SSD_X0` |
| Use another motherboard | `BOARD_W`, `BOARD_D`, `BOARD_HOLES`, `REAR_PORTS`, `PORT_DEPTH`, and component heights: `COOLER_H`, `PICOPSU`, `RAM`, `CHIPSET`… |
| Move the button, barrel socket or USB sockets | `POWER`, `POWER_HOLE_D`, `JACK`, `KEYSTONE` |
| Remove the LEDs | `LEDS_X = ()` |
| Make the console bigger | `WIDTH`, `DEPTH`, `Z_TOP`. Then check it still fits the bed: `tests.py` checks this against `P1S_ZONES` |
| Change the height of the yellow/black line | `Z_SPLIT` (52 mm) |
| Change the roof decoration | `PAD_SN`, `PAD_GB`, `BOLT_PTS`, `BIG_BOLT` |
| Change the front decoration | Replace `silhouette.png`: dark shapes standing on a black band at the bottom of the image. Scene height: `SILHOUETTE_H` |
| Go back to a separate roof plate, glued on | `MERGED_PLATE = False`. It is centred with 4 bits of filament (`PLATE_PINS`) |
| Change the colours | `PALETTE`, and the AMS filament order |

### Measuring your hardware

Open **`measurements.html`** in a browser. For each dimension to measure, the form shows a diagram and where to put the calipers. Dimensions marked ★ can change the case.

## The scripts

| Script | Produces | Notes |
|---|---|---|
| `parameters.py` | | The dimensions. Imported by every other script |
| `console.py` | `Export/*.stl`, `Export/Retrotendo_v2_assembly.step` | The model, written with build123d. `--no-panel` skips the front panel, which is slower to compute |
| `components.py` | `Export/components/*.stl`, `Export/scene.json` | The hardware as simple volumes. The `Plug_*` volumes are the space to keep clear for cable plugs |
| `tests.py` | report on screen | Collisions, screw and insert clearance, cut-outs, rabbet, fit on the bed, STL files up to date and watertight |
| `export_3mf.py` | `Export/Retrotendo_v2_fixed_P1S.3mf` | Orients the parts and applies the PETG settings. With `--slice`: slices with Bambu Studio, then runs `check_gcode.py` |
| `check_gcode.py` | report on screen | Rebuilds each G-code layer and compares it with the model. Exit code 1 if a hole is filled in |
| `images.py` | `guide_images/*.png` | Overall views and assembly steps, rendered without Blender |
| `spin_gif.py` | `guide_images/console_spin.gif` | The console turning on itself, rendered with the same renderer (about 3 minutes) |
| `diagram_closing.py`, `diagram_screws.py`, `diagram_screwdriver.py`, `diagram_merge.py` | `guide_images/*.png` | Diagrams for the guide. Run `diagram_merge.py` after slicing |
| `decor_shapes.py`, `decor_only.py` | `Export/Decor_clean.stl`, `Export/Decor_clean_P1S.3mf` | The front decoration redrawn as curves suited to a 0.4 mm nozzle, printed alone in black |
| `drill_guides.py` | `Export/Drill_guides_P1S.3mf` | Guides to reopen, straight, the holes of a bottom printed from files dated before 30/11/2026 |
| `screw_spacers.py` | `Export/Screw_spacers_P1S.3mf` | One spacer per screw length, from 25 to 50 mm |
| `layouts.py` | `layouts/*.png` | The 3 layouts compared at the start. Layout A was chosen: SN at the front, GB behind, both above the board |

Photorealistic renders aren't included. `PROMPT_blender.md` describes how to make them in Blender from the STL files and `Export/scene.json`.

## Dimensions still to measure

These values come from a first version or an estimate. They worked on the prototype, but check them on your hardware with `measurements.html`.

| Letter | Dimension | Value used | If it's wrong |
|---|---|---|---|
| B | PicoPSU height | 54 mm above the board | It sits under the SN with 2.6 mm to spare. If taller, the top must be raised |
| C, R | 12 V barrel socket | 8.2 mm hole, 40 mm above the floor, between the USB 2.0 and HDMI ports | A tall component there would block the socket body |
| D | USB hub | 85 × 28 × 12 mm | The rails of the GB support would no longer be the right width |
| E, F | Internal USB and front-panel headers | Positions not recorded | No effect on the case, useful for cable lengths |
| I | Top of the cooler | 42 mm | 14.6 mm clearance under the SN support |
| J, K | Operator slots | Centred, 140 × 24 mm and 60 × 11 mm | Offset slot: `SLOT_OFFSET` |
| L | 16 mm button | 16.2 mm hole, 30 mm of depth behind the front | Little risk, there is room |
| Q | Components under the front USB sockets | 7 mm chipset | 5.5 mm clearance |
| N | M3 inserts | 4.0 mm hole, 7 mm deep | Check with the test piece |

## How the case is built

![The console without its top](guide_images/view_without_top.png)

- **Two halves split along the yellow/black line**, 52 mm above the floor. The bottom is black. The top is yellow, with its black patterns printed into the first 4 layers of the roof.
- **The bottom** holds the motherboard on 5 standoffs 5 mm tall, the rear ports (one cut-out per port with 1 mm clearance, plus room for the moulded plugs), the 12 V barrel socket, the 2 keystone sockets and the 3 LEDs.
- **The top** holds the two Operators in cradles under the roof. Each one goes in from below, then a screwed support holds it in place. The SSD sits under the SN support, the hub under the GB support.
- **The Operators' USB-C plugs** point to the back. Each cradle has two notches, since the Operator can sit either way round. 40 mm stay clear behind each socket for the plug and the cable bend.
- **The vents** are vertical slots on the sides and at the back.

![The top, upside down](guide_images/view_top_flipped.png)

Three layouts were compared before choosing this one (`layouts/`). Compared with the first version, the console shrank from 306 × 214 to 252 × 205 mm by placing the two Operators one behind the other.

## Things to watch

- **Hub power.** The internal USB 2.0 header supplies 500 mA per port. An unpowered hub shares this between the 2 Operators and the 2 front sockets. That's enough for the Operators, but tight with a gamepad or a power-hungry USB stick on top. Two fixes: a hub powered from the PicoPSU's Molex plug, or a 2-port adapter to separate the Operators from the front sockets.
- **Barrel socket direction.** Depending on the model, it mounts from the inside or from the outside. Check which side its flange is on before fitting it.
- **Closing screws.** 23 mm at most: a longer screw bottoms out in the insert without tightening. Beyond that, use the spacers.
- **Bottom printed before 30/11/2026.** The older projects `Retrotendo_v2_P1S.3mf` and `Retrotendo_v2_fusion_P1S.3mf` let Bambu Studio fill in some screw holes. The current project fixes this, and `check_gcode.py` checks for it. To save an old part, reopen its holes with `Export/Drill_guides_P1S.3mf`.

![Holes to check on an old bottom](guide_images/closing_screws.png)

## Trademarks

A personal project with no connection to Nintendo, The Pokémon Company or Epilogue. SN Operator and GB Operator are Epilogue products. Super Nintendo and Game Boy are Nintendo trademarks. The front decoration silhouette is inspired by a Pokémon character: it is fan art, so replace it with your own (`silhouette.png`) if you distribute or sell the console. The same goes for the boot animation (`software/generate/boot_source.gif`).

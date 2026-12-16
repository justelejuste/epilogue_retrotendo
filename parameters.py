"""Retrotendo v2: every dimension (mm). Two-part case, layout A (SN at the front, GB behind).

Axes: X = width (left -> right, seen from the front), Y = depth (front -> back), Z = height.
Origin at the centre of the console, at floor level (under the feet).

Each value states its source: [measured] on the actual hardware, [official] manufacturer data sheet,
[estimated] value from v1 to be confirmed with measurements.html (letter in brackets), [choice] design decision.
"""

# ------------------------------------------------------------------ printer: Bambu Lab P1S
BED = 256.0
# usable areas, 2 mm margin deducted: the front left corner (18 x 28) is off limits
P1S_ZONES = [(236.0, 254.0), (254.0, 226.0)]      # (X, Y): 238 x 256 or 256 x 228, minus 2 mm

# ------------------------------------------------------------------ envelope [choice]
WIDTH = 252.0              # X: board 230 + 2 x 8.5 clearance (screw columns) + 2 walls of 2.5
DEPTH = 205.0              # Y
X_OUT = WIDTH / 2
Y_FRONT = -DEPTH / 2
Y_BACK = DEPTH / 2
FOOT_H = 6.0
Z_BOTTOM = FOOT_H          # underside of the case
FLOOR = 2.5                # floor thickness
Z_FLOOR = Z_BOTTOM + FLOOR
WALL = 2.5                 # side and rear walls
FRONT_WALL = 4.5           # front: thick enough for the recessed panel (1.6) and the rabbet
ROOF = 2.4                 # roof of the top (under the decorative plate)
PLATE_T = 1.6              # decorative plate (yellow and black) on the roof
MERGED_PLATE = True        # [choice of 30/11/2026] the plate and the "Top" are a single part (4 mm roof);
                           # False = separate plate, glued on the roof with 4 pins, as before
Z_TOP = 116.0              # top of the console, plate included
Z_ROOF = Z_TOP - PLATE_T             # top of the roof, under the decorative plate
Z_CEILING = Z_ROOF - ROOF            # inner ceiling
Z_SPLIT = 52.0             # split between bottom and top = yellow / black line
OUTER_FILLET = 4.0         # rounding of the 4 vertical edges
X_IN = X_OUT - WALL                  # inner half-width (123.5)
Y_IN_FRONT = Y_FRONT + FRONT_WALL    # inner face of the front wall (-98)
Y_IN_BACK = Y_BACK - WALL            # inner face of the rear wall (100)

# rabbet: lip of the bottom that fits inside the top
LIP_T = 1.2
LIP_H = 3.0
LIP_GAP = 0.2              # PETG: a little more play than v1 (check with the rabbet test piece)

# ------------------------------------------------------------------ motherboard BTC B250C V1.2
BOARD_W = 230.0            # along the port edge (X) [measured]
BOARD_D = 175.0            # [measured]
PCB_T = 1.6
STANDOFF_H = 5.0           # [choice] as in v1 (3 mm of components under the board)
Z_PCB = Z_FLOOR + STANDOFF_H
Z_PCB_TOP = Z_PCB + PCB_T
Y_IO_EDGE = Y_IN_BACK      # port edge against the rear wall
BOARD_HOLES = [(9, 20), (33, 224), (165.5, 224.4), (165.7, 65), (165.4, 19.7)]   # (u, v) [measured]
# rear ports: v start, v end, height above the board [measured]
REAR_PORTS = {"RJ45": (91.45, 108.55, 14), "USB3": (112.25, 125.75, 15), "USB2": (132.25, 145.75, 15),
              "HDMI": (190.8, 206.2, 6), "PS2": (211.85, 226.15, 28.2)}
PORT_DEPTH = {"RJ45": 21, "USB3": 18, "USB2": 18, "HDMI": 12, "PS2": 13}    # depth of the blocks [estimated]
PORT_GAP = 1.0             # clearance around each port
PLUG_RELIEF = 3.0          # outer counterbore around each port, for moulded plugs
PLUG_RELIEF_DEPTH = 1.5
COOLER_UV = (84, 153)      # centre of the CPU [measured]
COOLER = (95, 95)          # footprint (u, v) [official, rounded]
COOLER_H = 42.0            # top above the board [estimated] (I1)
CHIPSET = dict(uv=(140, 30), size=(40, 45), h=7)                     # [estimated]
ATX24 = dict(uv=(165, 165), size=(10, 52), h=14)                     # [estimated]
PICOPSU = dict(uv=(165, 165), size=(6, 52), h=54)                    # top above the board [estimated] (B1)
P4 = dict(uv=(19, 197.5), size=(12, 13), h=12)                       # [estimated]
RAM = dict(u=(142.5, 157.5), v=(82, 222), h=34)                      # 2 slots, axis of the 1st at u 145.8 [estimated] (H)
RISERS = dict(u=(2, 108), v=(0, 18), h=16)                           # [estimated]
SATA = dict(u=(160, 172), v=(95, 133), h=8)                          # [estimated] (G)


def board(u, v):
    """Board coordinates (u, v) -> console coordinates (x, y)."""
    return (v - BOARD_W / 2, Y_IO_EDGE - u)


# ------------------------------------------------------------------ Epilogue Operators [official]
SN = (185.0, 70.0, 37.0)
GB = (90.0, 35.0, 32.0)
OP_GAP = 0.5               # play per side in the cradle [measured: perfect for the GB in v1]
OP_GAP_Z = 0.3             # play under the ceiling
CRADLE_WALL = 2.5
SUPPORT_T = 3.0            # support plates screwed under the cradles
Z_OP_TOP = Z_CEILING - OP_GAP_Z
SN_XY = (-22.0, Y_IN_FRONT + 3.0 + OP_GAP + SN[1] / 2)    # SN cradle against the front wall
USBC_PLUG_ROOM = 30.0      # length of a straight USB-C plug with its boot [estimated]
BEND_ROOM = 10.0           # extra, to bend the cable
_SN_BACK = SN_XY[1] + SN[1] / 2 + OP_GAP + CRADLE_WALL     # back of the SN cradle
GB_XY = (-62.0, _SN_BACK + USBC_PLUG_ROOM + BEND_ROOM + CRADLE_WALL + OP_GAP + GB[1] / 2)
Z_SN_BOTTOM = Z_OP_TOP - SN[2]
Z_GB_BOTTOM = Z_OP_TOP - GB[2]
# USB-C socket: on the large rear face, at the bottom. dist = distance from one end (both ends are kept clear) [official]
USBC = {"SN": dict(dist=39.0, z=6.5), "GB": dict(dist=22.0, z=6.3)}
USBC_PLUG = (12.0, 7.0)    # cross-section of the plug with its boot
USBC_NOTCH = (14.0, 9.0)
# cartridge slots in the roof and the plate (centred on the Operator) [estimated] (J, K)
SLOT_SN = (140.0, 24.0)
SLOT_GB = (60.0, 11.0)
SLOT_OFFSET = {"SN": (0.0, 0.0), "GB": (0.0, 0.0)}         # offset of the slot centre (x, y)

# ------------------------------------------------------------------ storage and USB
SSD = (100.0, 69.85, 7.0)          # Transcend SSD370S [official]
SSD_X0 = -114.0                    # left edge of the SSD; SATA connector on the right
SSD_RAIL_T = 2.5
SSD_GAP = 0.3
HUB = (85.0, 28.0, 12.0)           # [estimated] (D)
HUB_DY = 0.0
KEYSTONE = dict(x=(-76.0, -50.0), z=38.0, w=14.9, h=19.4, wall=2.0,       # standard cut-out [measured]
                body=(14.3, 34.9, 20.8), protrusion=1.5)                  # socket [measured]
HOTNOW_PLUG = (16.0, 8.0, 40.0)    # moulding + cable exit behind the socket [estimated] (M)

# ------------------------------------------------------------------ front
BLACK_LINE_Z = Z_SPLIT
PANEL_X = (-119.0, 79.0)           # recessed decorative panel: 198 x 58 x 1.6
PANEL_H = 58.0
PANEL_T = 1.6
PANEL_BLACK_DEPTH = 0.8
SILHOUETTE_H = 54.0                # height of the scene
THICKEN = 0.3                      # thickening of thin strokes
SCENE_GROUND_ONLY = True           # keep only the shapes standing on the ground
POWER = (102.0, 81.0)              # x, z: in the yellow part
POWER_HOLE_D = 16.2                # 16 mm button [estimated] (L)
POWER_RING_D = 30.0
POWER_BODY = (22.0, 30.0)          # nut diameter, length behind the front [estimated] (L1, L2)
LEDS_X = (94.0, 102.0, 110.0)      # 3 x 3 mm LEDs under the button; set () to skip the holes
LED_Z = 42.0
LED_D = 3.2

# ------------------------------------------------------------------ rear
JACK = dict(x=53.0, z=40.0, d=8.2, body=(12.0, 22.0))    # between the USB 2.0 and HDMI ports [estimated] (C, R)

# ------------------------------------------------------------------ screws
INSERT_D = 4.0             # hole for an M3 heat-set insert (4.5 outer diameter) [estimated] (N)
INSERT_DEPTH = 7.0
SCREW_D = 3.4              # clearance hole for an M3 screw
HEAD_D = 6.2               # counterbore for an M3 screw head
LAYER = 0.2                # layer height: the head seat prints without support (2 straight bridges, a square, the hole)
# 4 closing columns in the 8.5 mm left free on each side of the board: (x, y)
X_COL = X_IN - 3.6
COLUMNS = [(-X_COL, -8.0), (-X_COL, 80.0), (X_COL, -85.0), (X_COL, 80.0)]
COL_W = 10.0               # along Y
COL_X_IN = BOARD_W / 2 + 0.7                  # face of the column on the board side
Z_SCREW_HEAD = 45.0        # head seat: M3 x 16 screw (10 of plastic + insert)
Z_BOSS = Z_SPLIT + LIP_H + 0.2                # underside of the bosses of the top
BOSS_H = 11.0
# support plates: 4 M3 x 8 screws each, in bosses at both ends of the cradles
BOSS_SN_Y = (-26.0, 27.0)  # relative to the centre of the SN
BOSS_GB_Y = (-12.0, 12.0)
BOSS_L = 9.0

# ------------------------------------------------------------------ vents (4 mm vertical slots)
VENT_L = 4.0
VENTS_TOP_Z = (62.0, 102.0)
VENTS_LOW_Z = (22.0, 44.0)
VENTS_TOP_RIGHT = [-60 + 12 * i for i in range(11)]
VENTS_TOP_LEFT = [6 + 12 * i for i in range(6)]
VENTS_TOP_BACK = [4 + 12 * i for i in range(9)]
VENTS_LOW_RIGHT = [-60 + 12 * i for i in range(11)]
VENTS_LOW_LEFT = [-60, -48, -36, -24] + [6 + 12 * i for i in range(6)]

# ------------------------------------------------------------------ top: decorative plate (merged or not: MERGED_PLATE)
PAD_SN = (160.0, 40.0)             # black pad around the SNES slot
PAD_GB = (71.0, 27.0)
BOLT_PTS = [(0, 14), (7, 14), (3, 4), (9, 4), (-3, -14), (1, -1), (-5, -1)]
BIG_BOLT = dict(x0=80.0, y0=0.0, sx=3.2, sy=6.6)
BLACK_DEPTH = 0.8                  # depth of the black from the visible face
PLATE_PINS = [(105.0, -90.0), (105.0, 90.0), (-110.0, 90.0), (-110.0, -5.0)]   # 1.75 filament pins (separate plate only)
PIN_HOLE = 2.0
FEET = [(-100.0, -78.0), (100.0, -78.0), (-100.0, 78.0), (100.0, 78.0)]
FOOT_D = 22.0

# ------------------------------------------------------------------ filaments (AMS)
PALETTE = {"yellow": (1, (245, 184, 0)), "black": (2, (26, 26, 26))}

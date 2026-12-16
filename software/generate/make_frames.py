"""Retrotendo boot animation: the source GIF redrawn in 4K (for the video) and as a Plymouth boot theme.

Run:  python make_frames.py
Output: frames_4k/0000.png ...               3840 x 2160 frames (for the video, see encode_video.py)
        ../boot/retrotendo/boot-N.png        the same at 2560 x 1440 (native resolution of the screen: no scaling at boot)
        ../boot/retrotendo/retrotendo.script / .plymouth
        ../kiosk/background.png              the last frame (the title), shown while Playback loads

Each frame is redrawn, not just enlarged: the "ink" of each pixel is measured (0 = yellow, 1 = black), traced
as curves with Potrace (vectorize.py), rendered sharp at the target size, then recoloured with exactly the
yellow and black of the GIF. Same drawing, same rhythm (10 frames/s), clean edges in 4K.
Then RETROTENDO is written in pixel art above Pikachu, one letter per frame, once he stops.
"""
import shutil
from pathlib import Path

import numpy as np
from PIL import Image

from vectorize import clean

HERE = Path(__file__).parent
GIF = HERE / "boot_source.gif"
OUT_4K = HERE / "frames_4k"
THEME = HERE.parent / "boot" / "retrotendo"
BACKGROUND = HERE.parent / "kiosk" / "background.png"
W4, H4 = 3840, 2160
W2, H2 = 2560, 1440          # native resolution of the console's screen

gif = Image.open(GIF)
N = gif.n_frames
FRAME_MS = gif.info.get("duration", 100)
frames = []
for i in range(N):
    gif.seek(i)
    frames.append(np.asarray(gif.convert("RGB"), float))
# the 1st frame of the GIF is a leftover (Pikachu sitting still, gone at once): dropped
FIRST = 1
frames = frames[FIRST:]
N = len(frames)

# reference colours: the sky (top of the frame) and the ground (bottom of the frame)
stack = np.stack(frames)
YELLOW = np.median(stack[:, 5:40, :, :].reshape(-1, 3), axis=0)
BLACK = np.median(stack[:, -40:-5, :, :].reshape(-1, 3), axis=0)
print("yellow", YELLOW.round(), "black", BLACK.round(), f"{N} frames, {FRAME_MS} ms each")


def lum(a):
    return a @ np.array([0.299, 0.587, 0.114])


LY, LB = lum(YELLOW), lum(BLACK)
HORIZON = int(np.argmax((lum(stack[-1]) < 100).mean(1) > 0.95))      # ground line in the GIF


def redraw(a, w, h):
    """frame redrawn as vectors (Potrace) then rendered sharp at the requested size"""
    ink = np.clip((LY - lum(a)) / (LY - LB), 0, 1)
    # beige dust left by the generator (neither yellow nor black: blue close to red, medium brightness)
    r, bl = a[..., 0], a[..., 2]
    beige = (bl > 0.5 * r) & (lum(a) > 45) & (lum(a) < 215)
    yy = np.arange(a.shape[0])[:, None]
    ink[beige & (yy >= HORIZON - 25)] = 1.0     # near the ground: merged into the grass and the feet
    ink[beige & (yy < HORIZON - 25)] = 0.0      # higher up: erased (sky)
    ink[HORIZON + 2:] = 1.0                     # ground evenly black
    e = clean(ink, w, h)
    rgb = YELLOW * (1 - e[..., None]) + BLACK * e[..., None]
    return Image.fromarray(rgb.round().astype(np.uint8), "RGB")


# ------------------------------------------------------------------ RETROTENDO title in pixel art
GLYPHS = {
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
}
NAME = "RETROTENDO"
CELL_GIF = 5.0                     # size of one title "pixel", in GIF pixels (640 x 360)
CENTRE_GIF = (305, 78)             # above the sitting Pikachu (centre of the title, GIF coordinates)
TITLE_START = 18 - FIRST           # GIF frame where he stops: the letters appear one per frame
SHADOW = np.array([176, 112, 0], float)


def title_grid(n_letters):
    """-> array of cells (7 x width), 1 = visible letter"""
    width = len(NAME) * 6 - 1
    g = np.zeros((7, width), bool)
    for i, ch in enumerate(NAME[:n_letters]):
        for y, row in enumerate(GLYPHS[ch]):
            for x, v in enumerate(row):
                if v == "1":
                    g[y, i * 6 + x] = True
    return g


def add_title(img, n_letters):
    """draws the title (black letters, orange shadow, yellow outline that sets it apart from the leaves), sharp pixels"""
    if n_letters <= 0:
        return img
    w, h = img.size
    s = w / 640
    c = CELL_GIF * s
    g = title_grid(n_letters)
    gh, gw = g.shape
    x0 = CENTRE_GIF[0] * s - gw * c / 2
    y0 = CENTRE_GIF[1] * s - gh * c / 2
    pad = 2
    G = np.zeros((gh + 2 * pad, gw + 2 * pad), bool); G[pad:pad + gh, pad:pad + gw] = g
    shadow = np.zeros_like(G); shadow[1:, 1:] = G[:-1, :-1]
    outline = np.zeros_like(G)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            outline |= np.roll(np.roll(G | shadow, dy, 0), dx, 1)
    a = np.asarray(img, float).copy()
    for mask, colour in ((outline, YELLOW), (shadow & ~G, SHADOW), (G, BLACK)):
        for (cy, cx) in zip(*np.nonzero(mask)):
            X0 = int(round(x0 + (cx - pad) * c)); X1 = int(round(x0 + (cx - pad + 1) * c))
            Y0 = int(round(y0 + (cy - pad) * c)); Y1 = int(round(y0 + (cy - pad + 1) * c))
            a[max(Y0, 0):Y1, max(X0, 0):X1] = colour
    return Image.fromarray(a.astype(np.uint8), "RGB")


def letters(i):
    """number of visible letters at frame i of the animation"""
    return 0 if i < TITLE_START else min(len(NAME), i - TITLE_START + 1)


# final sequence: the animation (title being written), then the end of the GIF replayed with the full title (loop)
LOOP_FROM = 18 - FIRST  # Pikachu sitting, leaves flying
SEQ = [(i, letters(i)) for i in range(N)] + [(i, len(NAME)) for i in range(LOOP_FROM, N)]

OUT_4K.mkdir(exist_ok=True)
THEME.mkdir(parents=True, exist_ok=True)
for f in list(OUT_4K.glob("*.png")) + list(THEME.glob("boot-*.png")):
    f.unlink()
cache = {}
for k, (i, nl) in enumerate(SEQ):
    if i not in cache:
        cache[i] = (redraw(frames[i], W4, H4), redraw(frames[i], W2, H2))
    add_title(cache[i][0], nl).save(OUT_4K / f"{k:04d}.png", optimize=True)
    add_title(cache[i][1], nl).save(THEME / f"boot-{k}.png", optimize=True)
N_ANIM = N                                # frames played once
N = len(SEQ)                              # frames of the theme (the last ones = loop with the full title)
shutil.copyfile(THEME / f"boot-{N - 1}.png", BACKGROUND)

# ------------------------------------------------------------------ Plymouth theme
LOOP_START = N_ANIM
TICKS = round(FRAME_MS / 20)         # Plymouth refreshes every 20 ms
MAX_WAIT_TICKS = 5 * 50              # without a signal from the jingle, the animation starts anyway after 5 s
c = BLACK / 255
script = f"""# Retrotendo - Plymouth theme, generated by make_frames.py: do not edit by hand.
# Plays the animation once ({N} frames, {FRAME_MS} ms each), then loops over frames {LOOP_START} to {N - 1}.

COUNT = {N};
LOOP_START = {LOOP_START};
TICKS = {TICKS};

Window.SetBackgroundTopColor({c[0]:.3f}, {c[1]:.3f}, {c[2]:.3f});
Window.SetBackgroundBottomColor({c[0]:.3f}, {c[1]:.3f}, {c[2]:.3f});

screen_w = Window.GetWidth();
screen_h = Window.GetHeight();
ref = Image("boot-0.png");
scale = Math.Max(screen_w / ref.GetWidth(), screen_h / ref.GetHeight());
img_w = Math.Int(ref.GetWidth() * scale + 0.5);
img_h = Math.Int(ref.GetHeight() * scale + 0.5);

# Only the 1st frame is loaded straight away: the screen shows at once (no black screen while the {N} PNG
# files are decoded). The others load one by one while the meadow waits for the jingle.
fun load(i) {{
  im = Image("boot-" + i + ".png");
  if (img_w != im.GetWidth()) im = im.Scale(img_w, img_h);
  global.view[i] = im;
}}
load(0);
global.loaded = 1;
fun load_next() {{
  if (global.loaded < COUNT) {{
    load(global.loaded);
    global.loaded++;
  }}
}}

anim = Sprite(global.view[0]);
anim.SetX(Window.GetX() + Math.Int((screen_w - img_w) / 2));
anim.SetY(Window.GetY() + Math.Int((screen_h - img_h) / 2));
anim.SetZ(0);

global.n = 0;
global.tick = 0;

# Sync with the jingle: the animation stays on the empty meadow until the sound service sends
# "plymouth update --status=retrotendo-go" when the jingle starts (or after MAX_WAIT).
MAX_WAIT = {MAX_WAIT_TICKS};
global.started = 0;
global.waited = 0;
fun status(text) {{
  if (text == "retrotendo-go") global.started = 1;
}}
Plymouth.SetUpdateStatusFunction(status);

fun refresh() {{
  load_next();
  if (!global.started) {{
    global.waited++;
    if (global.waited < MAX_WAIT) return;
    global.started = 1;
  }}
  global.tick++;
  if (global.tick < TICKS) return;
  global.tick = 0;
  k = global.n;
  if (k >= COUNT) k = LOOP_START + (k - COUNT) - Math.Int((k - COUNT) / (COUNT - LOOP_START)) * (COUNT - LOOP_START);
  while (global.loaded <= k) load_next();      # frame not ready yet: load it now
  anim.SetImage(global.view[k]);
  global.n = global.n + 1;
}}
Plymouth.SetRefreshFunction(refresh);

# ---------------------------------------------------------------- messages and password (encrypted disk)
message = Sprite(); message.SetZ(60);
fun show_message(text) {{
  img = Image.Text(text, 0.96, 0.75, 0.0);
  message.SetImage(img);
  message.SetX(Window.GetX() + Math.Int((screen_w - img.GetWidth()) / 2));
  message.SetY(Window.GetY() + screen_h - 50);
}}
Plymouth.SetMessageFunction(show_message);

prompt = Sprite(); bullets = Sprite(); prompt.SetZ(60); bullets.SetZ(60);
fun show_password(prompt_text, bullet_count) {{
  tp = Image.Text(prompt_text, 1, 1, 1);
  prompt.SetImage(tp);
  prompt.SetX(Window.GetX() + Math.Int((screen_w - tp.GetWidth()) / 2));
  prompt.SetY(Window.GetY() + Math.Int(screen_h * 0.9));
  stars = "";
  for (i = 0; i < bullet_count; i++) stars = stars + "*";
  tb = Image.Text(stars + " ", 0.96, 0.75, 0.0);
  bullets.SetImage(tb);
  bullets.SetX(Window.GetX() + Math.Int((screen_w - tb.GetWidth()) / 2));
  bullets.SetY(Window.GetY() + Math.Int(screen_h * 0.9) + 28);
  prompt.SetOpacity(1); bullets.SetOpacity(1);
}}
Plymouth.SetDisplayPasswordFunction(show_password);
fun show_normal() {{ prompt.SetOpacity(0); bullets.SetOpacity(0); }}
Plymouth.SetDisplayNormalFunction(show_normal);
"""
(THEME / "retrotendo.script").write_text(script, encoding="utf-8", newline="\n")
(THEME / "retrotendo.plymouth").write_text("""[Plymouth Theme]
Name=Retrotendo
Description=Retrotendo console boot: Pikachu runs through the scene of the front panel.
ModuleName=script

[script]
ImageDir=/usr/share/plymouth/themes/retrotendo
ScriptFile=/usr/share/plymouth/themes/retrotendo/retrotendo.script
""", encoding="utf-8", newline="\n")
print(f"{N} 4K frames -> {OUT_4K} ; 1440p theme -> {THEME} ; background -> {BACKGROUND}")

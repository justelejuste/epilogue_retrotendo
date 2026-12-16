"""Turntable GIF of the closed console, for the README.

Run:  python spin_gif.py          -> guide_images/console_spin.gif (about 2 minutes)
"""
import time

import numpy as np

import images as im

FRAMES = 36                  # one frame every 10 degrees
SIZE = (640, 440)
ELEVATION = 22               # degrees above the horizon
FILE = im.OUTPUT / "console_spin.gif"


def main():
    objects = im.scene(im.SHELL + im.LOWER_FRONT)
    every = np.concatenate([t for t, _ in objects])
    centre = (every.min(axis=0) + every.max(axis=0)) / 2
    # one scale for every angle: the widest projection of the whole turn fills 90 % of the frame
    e = np.radians(ELEVATION)
    wmax = hmax = 0.0
    for az in np.linspace(0, 360, FRAMES, endpoint=False):
        a = np.radians(az)
        d = np.array([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)])
        r = np.array([np.cos(a), np.sin(a), 0.0])
        u = np.cross(d, r)
        px, py = (every - centre) @ r, (every - centre) @ u
        wmax = max(wmax, 2 * np.abs(px).max())
        hmax = max(hmax, 2 * np.abs(py).max())
    scale = min(SIZE[0] * 0.9 / wmax, SIZE[1] * 0.9 / hmax)
    frames = []
    t0 = time.time()
    for k, az in enumerate(np.linspace(-28, 332, FRAMES, endpoint=False)):
        frames.append(im.render(objects, az, ELEVATION, None, size=SIZE, ss=2, fit=(scale, centre)))
        print(f"\r  frame {k + 1}/{FRAMES}  ({time.time() - t0:.0f} s)", end="")
    print()
    pal = frames[0].quantize(colors=128, method=2)          # one shared palette: no flicker
    frames = [f.quantize(palette=pal, dither=0) for f in frames]
    frames[0].save(FILE, save_all=True, append_images=frames[1:], duration=90, loop=0, optimize=True)
    print("  ", FILE.name, f"{FILE.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()

"""Vectorises the frames of the GIF with Potrace (potracer package): each frame becomes clean curves,
then rendered at any size (4K) with sharp corners and straight lines.

trace(ink)  -> list of outlines (lists of points in GIF coordinates, flattened Bezier curves)
render(outlines, w, h, ss=2) -> mask 0..1 at size w x h (anti-aliased by supersampling)
"""
import numpy as np
import potrace
from PIL import Image, ImageDraw

UP = 2                # the trace is made on the frame enlarged x2 (sub-pixel accuracy)


def _bezier(p0, c1, c2, p1, n=10):
    t = np.linspace(0, 1, n + 1)[1:, None]
    p0, c1, c2, p1 = map(np.asarray, (p0, c1, c2, p1))
    return ((1 - t) ** 3) * p0 + 3 * ((1 - t) ** 2) * t * c1 + 3 * (1 - t) * t * t * c2 + t ** 3 * p1


def trace(ink, threshold=0.5):
    """ink: h x w array (0 = yellow, 1 = black) at the size of the GIF"""
    h, w = ink.shape
    im = Image.fromarray((ink * 255).astype(np.uint8), "L").resize((w * UP, h * UP), Image.LANCZOS)
    MARGIN = 4                                         # empty margin: shapes touching the edge get closed
    mask = np.pad(np.asarray(im) > threshold * 255, MARGIN)
    path = potrace.Bitmap(mask).trace(turdsize=4, turnpolicy=potrace.POTRACE_TURNPOLICY_MINORITY,
                                      alphamax=0.9, opticurve=True, opttolerance=0.2)
    outlines = []
    for curve in path:
        pts = [np.array([curve.start_point.x, curve.start_point.y])]
        for seg in curve.segments:
            if seg.is_corner:
                pts.append(np.array([seg.c.x, seg.c.y]))
                pts.append(np.array([seg.end_point.x, seg.end_point.y]))
            else:
                pts.extend(_bezier(pts[-1], (seg.c1.x, seg.c1.y), (seg.c2.x, seg.c2.y),
                                   (seg.end_point.x, seg.end_point.y)))
        outlines.append((np.array(pts) - MARGIN) / UP)
    return outlines


def render(outlines, w, h, src_w=640, ss=2):
    """even-odd fill (holes stay holes), supersampled ss times"""
    k = w / src_w * ss
    W, H = w * ss, h * ss
    acc = np.zeros((H, W), bool)
    for c in outlines:
        p = c * k
        x0, y0 = np.floor(p.min(0)).astype(int) - 1
        x1, y1 = np.ceil(p.max(0)).astype(int) + 2
        x0, y0 = max(x0, 0), max(y0, 0)
        x1, y1 = min(x1, W), min(y1, H)
        if x1 <= x0 or y1 <= y0:
            continue
        im = Image.new("1", (x1 - x0, y1 - y0), 0)
        ImageDraw.Draw(im).polygon([tuple(q) for q in (p - [x0, y0])], fill=1)
        acc[y0:y1, x0:x1] ^= np.asarray(im, bool)
    m = Image.fromarray((acc * 255).astype(np.uint8), "L").resize((w, h), Image.BOX)
    return np.asarray(m, float) / 255


def clean(ink, w, h):
    """clean w x h frame (0 = yellow, 1 = black): trace then render; flips it back if the frame border was traced"""
    m = render(trace(ink), w, h, src_w=ink.shape[1])
    ref = np.asarray(Image.fromarray((ink * 255).astype(np.uint8), "L").resize((w, h), Image.BILINEAR), float) / 255
    if np.mean(np.abs(m - ref)) > np.mean(np.abs((1 - m) - ref)):
        m = 1 - m
    return m

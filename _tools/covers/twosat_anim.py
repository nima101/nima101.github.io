#!/usr/bin/env python3
"""Animated cover for "Solving 2-SAT": the implication graph from the post
(static/img/twosat/sccs.png) springs into place and wobbles before settling,
like the vis.js physics layout in the post's JSFiddle.

Every node is pulled to its place by an under-damped spring and edges are
springs too, so the graph overshoots and wobbles together. The red boxes
(strongly connected components) follow their nodes.

Writes static/img/covers/twosat.mp4 (the animation) and
static/img/covers/twosat.jpg (the settled graph, the still cover).
Requires Pillow and ffmpeg.  Usage (from the repo root):
  python3 _tools/covers/twosat_anim.py
"""
import math
import os
import random
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT_MP4 = os.path.join(ROOT, "static/img/covers/twosat.mp4")
OUT_JPG = os.path.join(ROOT, "static/img/covers/twosat.jpg")

W, H, SS, FPS = 960, 600, 3, 30
MOVE_S, HOLD_S = 3.6, 2.4

NODE_FILL = (151, 194, 252)     # vis.js default node colours
NODE_LINE = (43, 124, 233)
EDGE = (60, 130, 230)
SCC = (214, 40, 40)
LABEL = (40, 40, 40)
R = 26                          # node radius

# final layout, traced from sccs.png and fitted to the 960x600 cover
_SRC = {"z": (65, 65), "~y": (248, 230), "~x": (468, 210),
        "x": (240, 468), "y": (475, 452), "~z": (697, 560)}
_k = 450 / 495                    # z..~z spans 495 px vertically in sccs.png
_cx, _cy = (65 + 697) / 2, (65 + 560) / 2
TARGET = {n: (W / 2 + (x - _cx) * _k, H / 2 + (y - _cy) * _k) for n, (x, y) in _SRC.items()}

EDGES = [("~y", "z"), ("~y", "~x"), ("~x", "~y"), ("x", "~y"), ("y", "~x"),
         ("x", "y"), ("y", "x"), ("~z", "y")]
SCCS = [["z"], ["~y", "~x"], ["x", "y"], ["~z"]]

FONT = None
for f in ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Helvetica.ttc",
          "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
    if os.path.exists(f):
        FONT = ImageFont.truetype(f, int(27 * SS))
        break


# ---- physics -----------------------------------------------------------------

def simulate():
    """Positions per frame: the graph starts shrunk in the middle and springs out."""
    rnd = random.Random(5)
    cx, cy = W / 2, H / 2
    # start at half size, a little jumbled, so it pops outward and wobbles
    pos = {n: [cx + (x - cx) * 0.55 + rnd.uniform(-25, 25), cy + (y - cy) * 0.55 + rnd.uniform(-25, 25)]
           for n, (x, y) in TARGET.items()}
    vel = {n: [rnd.uniform(-60, 60), rnd.uniform(-60, 60)] for n in TARGET}
    rest = {(a, b): math.dist(TARGET[a], TARGET[b]) for a, b in EDGES}
    k_anchor, k_edge, damping = 24.0, 8.0, 4.0
    dt, sub = 1 / FPS, 8
    frames = []
    for _ in range(int(MOVE_S * FPS)):
        for _ in range(sub):
            h = dt / sub
            force = {n: [k_anchor * (TARGET[n][0] - p[0]) - damping * vel[n][0],
                         k_anchor * (TARGET[n][1] - p[1]) - damping * vel[n][1]]
                     for n, p in pos.items()}
            for a, b in EDGES:
                (ax, ay), (bx, by) = pos[a], pos[b]
                d = math.hypot(bx - ax, by - ay) or 1e-6
                f = k_edge * (d - rest[(a, b)]) / d
                force[a][0] += f * (bx - ax); force[a][1] += f * (by - ay)
                force[b][0] -= f * (bx - ax); force[b][1] -= f * (by - ay)
            for n in pos:
                vel[n][0] += force[n][0] * h; vel[n][1] += force[n][1] * h
                pos[n][0] += vel[n][0] * h;   pos[n][1] += vel[n][1] * h
        frames.append({n: tuple(p) for n, p in pos.items()})
    # ease the last few frames exactly onto the target so the hold is still
    tail = 12
    for i in range(tail):
        t = (i + 1) / tail
        f = frames[-tail + i]
        frames[-tail + i] = {n: (f[n][0] + (TARGET[n][0] - f[n][0]) * t,
                                 f[n][1] + (TARGET[n][1] - f[n][1]) * t) for n in f}
    frames += [dict(TARGET)] * int(HOLD_S * FPS)
    return frames


# ---- drawing -----------------------------------------------------------------

def s(v):
    return v * SS


def bezier(a, c, b, t):
    return ((1 - t) ** 2 * a[0] + 2 * (1 - t) * t * c[0] + t * t * b[0],
            (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * c[1] + t * t * b[1])


def draw_edge(d, a, b, curved):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1e-6
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    bow = 0.2 * L if curved else 0.0
    c = (mid[0] - dy / L * bow, mid[1] + dx / L * bow)       # bow to the right of a->b
    pts = [bezier(a, c, b, i / 40) for i in range(41)]
    # trim at the node circles
    pts = [p for p in pts if math.dist(p, a) >= R and math.dist(p, b) >= R + 2]
    if len(pts) < 2:
        return
    tip = pts[-1]
    back = pts[-4] if len(pts) >= 4 else pts[0]
    ux, uy = tip[0] - back[0], tip[1] - back[1]
    ul = math.hypot(ux, uy) or 1e-6
    ux, uy = ux / ul, uy / ul
    head, hw = 22, 9
    shaft_end = [p for p in pts if math.dist(p, tip) >= head * 0.7] or pts[:1]
    d.line([(s(x), s(y)) for x, y in shaft_end + [ (tip[0] - ux * head * 0.7, tip[1] - uy * head * 0.7) ]],
           fill=EDGE, width=int(s(2.2)), joint="curve")
    d.polygon([(s(tip[0]), s(tip[1])),
               (s(tip[0] - ux * head - uy * hw), s(tip[1] - uy * head + ux * hw)),
               (s(tip[0] - ux * head + uy * hw), s(tip[1] - uy * head - ux * hw))], fill=EDGE)


def render(pos):
    im = Image.new("RGB", (W * SS, H * SS), "white")
    d = ImageDraw.Draw(im)
    for group in SCCS:                       # red boxes around each SCC
        xs = [pos[n][0] for n in group]; ys = [pos[n][1] for n in group]
        pad_x, pad_y = R + 20, R + 14
        d.rounded_rectangle([s(min(xs) - pad_x), s(min(ys) - pad_y), s(max(xs) + pad_x), s(max(ys) + pad_y)],
                            radius=s(16), outline=SCC, width=int(s(3.2)))
    pairs = {(a, b) for a, b in EDGES}
    for a, b in EDGES:
        draw_edge(d, pos[a], pos[b], (b, a) in pairs)
    for n, (x, y) in pos.items():
        d.ellipse([s(x - R), s(y - R), s(x + R), s(y + R)], fill=NODE_FILL, outline=NODE_LINE, width=int(s(2)))
        d.text((s(x), s(y)), n, fill=LABEL, font=FONT, anchor="mm")
    return im.resize((W, H), Image.LANCZOS)


def main():
    frames = simulate()
    with tempfile.TemporaryDirectory() as tmp:
        for i, pos in enumerate(frames):
            render(pos).save(f"{tmp}/f{i:04d}.png")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(FPS),
                        "-i", f"{tmp}/f%04d.png", "-vf", "format=yuv420p",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "28", "-an",
                        "-movflags", "+faststart", OUT_MP4], check=True)
        Image.open(f"{tmp}/f{len(frames) - 1:04d}.png").save(OUT_JPG, quality=90)
    print(f"  {os.path.relpath(OUT_MP4, ROOT)}  ({len(frames)} frames)")
    print(f"  {os.path.relpath(OUT_JPG, ROOT)}")


if __name__ == "__main__":
    main()

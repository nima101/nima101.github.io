#!/usr/bin/env python3
"""Animated cover for the Sierpinski post: the post's last JSFiddle
(jsfiddle.net/nima101/uxgp2nca), rendered as a video.

Each frame plays the chaos game with weight w: jump from the current point
towards a random corner, keeping a fraction w of the old position.  w slides
from ~1 down to 0.5 on the fiddle's logistic schedule, and the scattered
cloud settles into the Sierpinski triangle.

Requires numpy, Pillow and ffmpeg.  Usage (from the repo root):
  python3 _tools/covers/sierpinski_anim.py
"""
import math
import os
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_MP4 = os.path.join(ROOT, "static/img/covers/sierpinski.mp4")
OUT_JPG = os.path.join(ROOT, "static/img/covers/sierpinski.jpg")

W, H, FPS = 960, 600, 30
DOT = np.array([40, 70, 215], dtype=float)   # site blue, a little deeper
EDGE = (205, 210, 220)                         # light triangle outline
POINTS = 40000                                 # per frame, as in the fiddle
CHAINS = 400                                   # run in parallel; same distribution
STEP = 0.005                                   # the fiddle's x += 0.005
HOLD = 30                                      # frames on the finished triangle
SETTLED = 0.5005                               # stop moving once w is this close to 1/2
WARMUP = 20                                    # steps before plotting a chain

TOP, BOTTOM = 30, 570
SIDE = (BOTTOM - TOP) * 2 / math.sqrt(3)
CORNERS = np.array([[W / 2, TOP], [W / 2 - SIDE / 2, BOTTOM], [W / 2 + SIDE / 2, BOTTOM]])


def weight(x):
    return 0.5 + 0.5 / (1 + math.exp(20 * x - 5))


def schedule():
    ws, x = [], 0.0
    while True:
        x += STEP
        w = weight(x)
        ws.append(w)
        if w < SETTLED:  # the fiddle resets at 0.50001; nothing visible moves past here
            return ws


def sample_in_triangle(n, rng):
    a, b = rng.random(n), rng.random(n)
    flip = a + b > 1
    a[flip], b[flip] = 1 - a[flip], 1 - b[flip]
    p0, p1, p2 = CORNERS
    return p0 + np.outer(a, p1 - p0) + np.outer(b, p2 - p0)


def frame(points):
    """Paint the points as 1-px dots over a faint outline."""
    img = Image.new("RGB", (W, H), "white")
    ImageDraw.Draw(img).polygon([tuple(c) for c in CORNERS], outline=EDGE)
    xy = np.floor(points).astype(int)
    ok = (xy[:, 0] >= 0) & (xy[:, 0] < W) & (xy[:, 1] >= 0) & (xy[:, 1] < H)
    hits = np.zeros((H, W))
    np.add.at(hits, (xy[ok, 1], xy[ok, 0]), 1)
    ink = np.clip(hits, 0, 1)[..., None]   # one hit is a full dot, as on canvas
    px = np.asarray(img, dtype=float) * (1 - ink) + DOT * ink
    return Image.fromarray(px.astype(np.uint8))


def main():
    # The same start points and corner picks in every frame, so each dot
    # moves smoothly as w changes (the fiddle re-rolls them and flickers).
    rng = np.random.default_rng(7)
    start = sample_in_triangle(CHAINS, rng)
    steps = POINTS // CHAINS
    picks = CORNERS[rng.integers(0, 3, (steps + WARMUP, CHAINS))]
    with tempfile.TemporaryDirectory() as tmp:
        n = 0
        for w in schedule():
            state = start
            pts = np.empty((steps, CHAINS, 2))
            for k in range(steps + WARMUP):
                if k >= WARMUP:
                    pts[k - WARMUP] = state
                state = w * state + (1 - w) * picks[k]
            frame(pts.reshape(-1, 2)).save(f"{tmp}/f{n:04d}.png")
            n += 1
        for _ in range(HOLD):
            os.link(f"{tmp}/f{n - 1:04d}.png", f"{tmp}/f{n:04d}.png")
            n += 1
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(FPS),
                        "-i", f"{tmp}/f%04d.png",
                        # 640 wide keeps the shimmering dots affordable
                        "-vf", "scale=640:400:flags=area,format=yuv420p",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "30", "-an",
                        "-movflags", "+faststart", OUT_MP4], check=True)
        Image.open(f"{tmp}/f{n - 1:04d}.png").save(OUT_JPG, quality=90)
    print(f"  {os.path.relpath(OUT_MP4, ROOT)}  ({n} frames, {n / FPS:.1f} s)")
    print(f"  {os.path.relpath(OUT_JPG, ROOT)}")


if __name__ == "__main__":
    main()

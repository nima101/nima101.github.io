#!/usr/bin/env python3
"""Animated cover for "Static Site, Persistent State": a pointer checking and
unchecking boxes in the shared grid, like a visitor clicking around.

Draws the same grid as checkboxes() in generate_svgs.py (same seed, so frame 0
matches the still), then moves a pointer between boxes and toggles them. Every
box is toggled an even number of times, so the loop ends where it started.

Writes static/img/covers/persistent_state.mp4.
Requires Pillow and ffmpeg.  Usage (from the repo root):
  python3 _tools/covers/checkboxes_anim.py
"""
import math
import os
import random
import subprocess
import tempfile

from PIL import Image, ImageDraw

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "static/img/covers/persistent_state.mp4")

W, H = 1200, 750            # design units (same as generate_svgs.py)
OW, OH = 960, 600           # output size
SS = 2                      # supersampling
K = OW / W * SS             # design unit -> supersampled pixel
FPS = 30

GREEN = (47, 158, 88)
MUTED = (201, 196, 182)
FRAME = (226, 221, 208)
RIPPLE = (31, 91, 255)

N, CELL = 10, 58
OX, OY = (W - N * CELL) / 2, (H - N * CELL) / 2


def initial_state():
    rnd = random.Random(42)          # same draws as checkboxes() in generate_svgs.py
    return [[rnd.random() < 0.38 for _ in range(N)] for _ in range(N)]


def box_xy(r, c):
    return OX + c * CELL + 9, OY + r * CELL + 9          # top-left of the 40x40 box


def s(v):
    return v * K


def draw_box(d, x, y, on, scale=1.0):
    cx, cy = x + 20, y + 20
    half = 20 * scale
    if on:
        d.rounded_rectangle([s(cx - half), s(cy - half), s(cx + half), s(cy + half)],
                            radius=s(8 * scale), fill=GREEN)
        pts = [(x + 10, y + 21), (x + 17, y + 28), (x + 31, y + 13)]
        pts = [(s(cx + (px - cx) * scale), s(cy + (py - cy) * scale)) for px, py in pts]
        d.line(pts, fill="white", width=int(s(5 * scale)), joint="curve")
        for px, py in (pts[0], pts[-1]):                  # round caps
            rr = s(2.5 * scale)
            d.ellipse([px - rr, py - rr, px + rr, py + rr], fill="white")
    else:
        h2 = 18.5 * scale
        d.rounded_rectangle([s(cx - h2), s(cy - h2), s(cx + h2), s(cy + h2)],
                            radius=s(7 * scale), fill="white", outline=MUTED, width=int(s(3)))


def draw_pointer(d, x, y, pressed):
    """A classic arrow pointer with its tip at (x, y)."""
    k = 0.9 if pressed else 1.0
    shape = [(0, 0), (0, 25), (6, 19.5), (10.5, 29), (15, 27), (10.5, 18), (18, 18)]
    pts = [(s(x + px * k * 1.25), s(y + py * k * 1.25)) for px, py in shape]
    shadow = [(px + s(1.5), py + s(2)) for px, py in pts]
    d.polygon(shadow, fill=(0, 0, 0, 40))
    d.polygon(pts, fill="white", outline=(20, 20, 20), width=int(s(1.6)))


def ease(t):
    return t * t * (3 - 2 * t)


def plan(state):
    """Clicks: 6 boxes spread over the grid, each toggled, then toggled back."""
    rnd = random.Random(7)
    cells = [(1, 2), (6, 7), (3, 5), (8, 1), (2, 8), (5, 3)]
    back = cells[:]
    rnd.shuffle(back)
    clicks = cells + back
    # the pointer aims a little off-centre, like a person would
    return [(r, c, rnd.uniform(-9, 9), rnd.uniform(-9, 9)) for r, c in clicks]


def frames():
    state = initial_state()
    clicks = plan(state)
    rnd = random.Random(3)
    home = (OX + N * CELL - 40, OY + N * CELL + 6)          # rest position, bottom right
    pos = home
    # timeline of (kind, data, length in frames)
    steps = []
    for r, c, jx, jy in clicks:
        x, y = box_xy(r, c)
        target = (x + 20 + jx, y + 20 + jy)
        steps.append(("move", (pos, target, rnd.uniform(-0.25, 0.25)), rnd.randint(13, 19)))
        steps.append(("wait", None, rnd.randint(2, 5)))
        steps.append(("click", (r, c), 9))
        steps.append(("wait", None, rnd.randint(3, 8)))
        pos = target
    steps.append(("move", (pos, home, 0.15), 20))
    steps.append(("wait", None, 18))

    popping = {}        # (r, c) -> frames since toggled
    pressed = 0
    for kind, data, n in steps:
        for i in range(n):
            if kind == "move":
                a, b, bend = data
                t = ease((i + 1) / n)
                mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
                dx, dy = b[0] - a[0], b[1] - a[1]
                ctrl = (mx - dy * bend, my + dx * bend)        # slight arc
                pos = ((1 - t) ** 2 * a[0] + 2 * (1 - t) * t * ctrl[0] + t * t * b[0],
                       (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * ctrl[1] + t * t * b[1])
            if kind == "click" and i == 2:
                r, c = data
                state[r][c] = not state[r][c]
                popping[(r, c)] = 0
            pressed = kind == "click" and i < 5
            yield render(state, popping, pos, pressed, data if kind == "click" else None, i)
            for key in list(popping):
                popping[key] += 1
                if popping[key] > 8:
                    del popping[key]


def render(state, popping, pos, pressed, clicked, i):
    im = Image.new("RGB", (OW * SS, OH * SS), "white")
    d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle([s(OX - 30), s(OY - 30), s(OX + N * CELL + 30), s(OY + N * CELL + 30)],
                        radius=s(22), fill="white", outline=FRAME, width=int(s(2)))
    for r in range(N):
        for c in range(N):
            x, y = box_xy(r, c)
            scale = 1.0
            if (r, c) in popping:                      # quick squash-and-pop on toggle
                f = popping[(r, c)]
                scale = 1 - 0.18 * math.sin(math.pi * min(f, 8) / 8) * (1 if f < 4 else 0.4)
            draw_box(d, x, y, state[r][c], scale)
    if clicked is not None and i >= 1:              # ripple where the click landed
        t = (i - 1) / 8
        rr = 10 + 26 * t
        alpha = int(150 * (1 - t))
        d.ellipse([s(pos[0] - rr), s(pos[1] - rr), s(pos[0] + rr), s(pos[1] + rr)],
                  outline=RIPPLE + (alpha,), width=int(s(3)))
    draw_pointer(d, pos[0], pos[1], pressed)
    return im.resize((OW, OH), Image.LANCZOS)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        n = 0
        for n, im in enumerate(frames()):
            im.save(f"{tmp}/f{n:04d}.png")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(FPS),
                        "-i", f"{tmp}/f%04d.png", "-vf", "format=yuv420p",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "28", "-an",
                        "-movflags", "+faststart", OUT], check=True)
        print(f"  {os.path.relpath(OUT, ROOT)}  ({n + 1} frames, {(n + 1) / FPS:.1f}s)")


if __name__ == "__main__":
    main()

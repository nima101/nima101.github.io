#!/usr/bin/env python3
"""Animated cover for the mirrors-and-laser puzzle: S fires at T in one
direction after another, bouncing off the mirrored walls, and every shot is
caught by one of the 16 point blockers, so T is never hit.

A ray that reaches T is a straight line from S to a mirror image of T in the
unfolded plane.  Its midpoint, folded back into the room, is one of 16 points
(4 x-values times 4 y-values); a blocker there stops every such ray.

Requires Pillow and ffmpeg.  Usage (from the repo root):
  python3 _tools/covers/mirrors_anim.py
"""
import math
import os
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_MP4 = os.path.join(ROOT, "static/img/covers/mirrors-laser-puzzle.mp4")
OUT_JPG = os.path.join(ROOT, "static/img/covers/mirrors-laser-puzzle.jpg")

W, H, SS, FPS = 960, 600, 3, 30
INK = (24, 32, 28)
BLUE = (31, 91, 255)
ROOM = (246, 248, 253)
HATCH = (185, 195, 214)
SIZE = 560
OX, OY = (W - SIZE) / 2, (H - SIZE) / 2

S = (0.24, 0.28)          # shooter, unit-room coordinates (y up), as in the post
T = (0.70, 0.66)          # target

SPEED = 1.5               # room widths per second
SHOT_GAP = 0.25           # seconds between a block and the next shot
FLASH = 0.45

FONT = ImageFont.load_default()
for f in ("/System/Library/Fonts/Supplemental/Arial Bold Italic.ttf",
          "/usr/share/fonts/truetype/dejavu/DejaVuSans-BoldOblique.ttf"):
    if os.path.exists(f):
        FONT = ImageFont.truetype(f, int(SIZE / 13 * SS))
        break


def fold(v):
    v = v % 2.0
    return 2.0 - v if v > 1.0 else v


def blockers():
    xs = sorted({(S[0] + T[0]) / 2, 1 - (S[0] + T[0]) / 2, abs(S[0] - T[0]) / 2, 1 - abs(S[0] - T[0]) / 2})
    ys = sorted({(S[1] + T[1]) / 2, 1 - (S[1] + T[1]) / 2, abs(S[1] - T[1]) / 2, 1 - abs(S[1] - T[1]) / 2})
    return [(x, y) for x in xs for y in ys]


BLOCKERS = blockers()


def image_of_t(a, b, fx, fy):
    return (fx * T[0] + 2 * a, fy * T[1] + 2 * b)


# shots, in firing order: aimed at different mirror images of T, so they leave S
# in many directions and bounce a different number of times
SHOTS = [image_of_t(*k) for k in [(0, 0, 1, 1), (0, 0, -1, 1), (0, 0, 1, -1), (0, 1, 1, -1), (0, -1, -1, 1),
                                   (1, 0, -1, 1), (-1, 1, 1, -1), (1, -1, -1, 1), (0, 1, -1, -1), (1, 0, 1, -1)]]


def first_block(img):
    """Fraction along S->img where the ray first passes over a blocker."""
    dx, dy = img[0] - S[0], img[1] - S[1]
    L = math.hypot(dx, dy)
    best = 0.5
    for bx, by in BLOCKERS:
        # all unfolded copies of the blocker near the line
        for a in range(-3, 4):
            for b in range(-3, 4):
                for px in (bx + 2 * a, -bx + 2 * a):
                    for py in (by + 2 * b, -by + 2 * b):
                        t = ((px - S[0]) * dx + (py - S[1]) * dy) / (L * L)
                        if 1e-6 < t < best:
                            d = abs((px - S[0]) * dy - (py - S[1]) * dx) / L
                            if d < 1e-7:
                                best = t
    return best


def path(img, stop):
    """Folded polyline from S toward img, up to fraction stop."""
    dx, dy = img[0] - S[0], img[1] - S[1]
    ts = {0.0, stop}
    for k in range(-5, 7):
        for a, d in ((S[0], dx), (S[1], dy)):
            if d:
                t = (k - a) / d
                if 0 < t < stop:
                    ts.add(t)
    return [(fold(S[0] + t * dx), fold(S[1] + t * dy)) for t in sorted(ts)]


def P(p):
    return ((OX + p[0] * SIZE) * SS, (OY + (1 - p[1]) * SIZE) * SS)


def mix(a, b, u):
    return tuple(int(round(x + (y - x) * u)) for x, y in zip(a, b))


def schedule():
    shots, t = [], 0.4
    for img in SHOTS:
        stop = first_block(img)
        L = math.hypot(img[0] - S[0], img[1] - S[1]) * stop
        travel = L / SPEED
        shots.append(dict(img=img, stop=stop, t0=t, t1=t + travel,
                          hit=path(img, stop)[-1]))
        t += travel + SHOT_GAP
    return shots, t + 0.6


def frame(t, shots):
    img = Image.new("RGB", (W * SS, H * SS), "white")
    d = ImageDraw.Draw(img)
    s = SS
    # mirrored walls: hatching outside, pale room inside
    n, hl = 26, SIZE / 40
    for i in range(n + 1):
        a = SIZE * i / n
        for x1, y1, dx, dy in ((OX + a, OY, -hl, -hl), (OX + a, OY + SIZE, -hl, hl),
                               (OX, OY + a, -hl, hl), (OX + SIZE, OY + a, hl, hl)):
            d.line([(x1 * s, y1 * s), ((x1 + dx * .7) * s, (y1 + dy * .7) * s)], fill=HATCH, width=int(1.9 * s))
    d.rectangle([OX * s, OY * s, (OX + SIZE) * s, (OY + SIZE) * s], fill=ROOM, outline=INK, width=int(5 * s))

    lw = SIZE / 150
    # beams
    for sh in shots:
        if t < sh["t0"]:
            continue
        fade = 1.0
        if t > sh["t1"] + FLASH:
            fade = max(0.0, 1 - (t - sh["t1"] - FLASH) / 0.7)
        if fade <= 0:
            continue
        u = min(1.0, (t - sh["t0"]) / (sh["t1"] - sh["t0"]))
        pts = [P(p) for p in path(sh["img"], sh["stop"] * u)]
        glow, core = mix(ROOM, BLUE, 0.16 * fade), mix(ROOM, BLUE, fade)
        d.line(pts, fill=glow, width=int(lw * 4 * s), joint="curve")
        d.line(pts, fill=core, width=int(lw * s), joint="curve")
        for x, y in pts[1:-1]:      # bounce points on the mirrors
            r = lw * 1.5 * s
            d.ellipse([x - r, y - r, x + r, y + r], fill="white", outline=core, width=int(lw * .8 * s))
        if u < 1:                    # bright head
            x, y = pts[-1]
            r = lw * 2.2 * s
            d.ellipse([x - r, y - r, x + r, y + r], fill=BLUE)

    # blockers; the one that just caught a shot flashes
    b = SIZE / 30 * s
    for p in BLOCKERS:
        x, y = P(p)
        flash = 0.0
        for sh in shots:
            if math.dist(sh["hit"], p) < 1e-6 and sh["t1"] <= t < sh["t1"] + FLASH:
                flash = 1 - (t - sh["t1"]) / FLASH
                rr = b * (0.7 + 1.6 * (1 - flash))
                d.ellipse([x - rr, y - rr, x + rr, y + rr], outline=mix(ROOM, BLUE, flash), width=int(2 * s))
        h = b / 2 * (1 + 0.35 * flash)
        d.polygon([(x, y - h), (x + h, y), (x, y + h), (x - h, y)], fill=INK)

    # shooter and target (T pulses gently: safe)
    r = SIZE / 46 * s
    x, y = P(S)
    d.ellipse([x - r, y - r, x + r, y + r], fill=INK)
    x, y = P(T)
    pulse = 0.5 + 0.5 * math.sin(t * 2 * math.pi / 1.6)
    for k, o in ((3.2, .10 + .06 * pulse), (2.2, .22 + .08 * pulse)):
        rr = r * k
        d.ellipse([x - rr, y - rr, x + rr, y + rr], outline=mix(ROOM, BLUE, o), width=int(lw * .9 * s))
    d.ellipse([x - r, y - r, x + r, y + r], fill=BLUE)
    d.text((x + r * 2.6, y - r * 2.2), "T", font=FONT, fill=BLUE, anchor="ls")
    x, y = P(S)
    d.text((x - r * 1.8, y - r * 0.6), "S", font=FONT, fill=INK, anchor="rm")
    return img.resize((W, H), Image.LANCZOS)


def main():
    shots, total = schedule()
    n = int(round(total * FPS))
    with tempfile.TemporaryDirectory() as tmp:
        for k in range(n):
            frame(k / FPS, shots).save(f"{tmp}/f{k:04d}.png")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(FPS),
                        "-i", f"{tmp}/f%04d.png", "-vf", "format=yuv420p",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "28", "-an",
                        "-movflags", "+faststart", OUT_MP4], check=True)
    # the still: the third shot, just caught by its blocker
    frame(shots[2]["t1"] + 0.05, shots).save(OUT_JPG, quality=90)
    print(f"  {os.path.relpath(OUT_MP4, ROOT)}  ({n} frames, {total:.1f} s)")
    print(f"  {os.path.relpath(OUT_JPG, ROOT)}")


if __name__ == "__main__":
    main()

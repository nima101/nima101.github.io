#!/usr/bin/env python3
"""Animated cover for the Fibonacci post: a sunflower growing seed by seed.
Seed n sits at angle n x golden angle and radius ~ sqrt(n); the spiral arms
that appear come in Fibonacci counts.  Once grown, one of the 21 arms and
then one of the 34 arms light up, while the sequence is counted out below.

Same drawing as the still cover in generate_svgs.py (fibonacci()).
Requires Pillow and ffmpeg.  Usage (from the repo root):
  python3 _tools/covers/fibo_anim.py
"""
import math
import os
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_MP4 = os.path.join(ROOT, "static/img/covers/fibo.mp4")
OUT_JPG = os.path.join(ROOT, "static/img/covers/fibo.jpg")

W, H, SS, FPS = 960, 600, 3, 30
INK = (24, 32, 28)
BLUE = (31, 91, 255)
PALE = (157, 181, 255)
WHITE = (255, 255, 255)

N_SEEDS = 720
GOLDEN = math.pi * (3 - math.sqrt(5))
CX, CY, RMAX = W / 2, H / 2 - 18, H / 2 - 70
ARM21 = [n for n in range(1, N_SEEDS) if n % 21 == 8]
ARM34 = [n for n in range(1, N_SEEDS) if n % 34 == 13]
SEQ = [1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89]

# timeline, seconds
GROW, ARM_A, ARM_B, HOLD, FADE = 4.2, 1.3, 1.3, 1.6, 0.6
TOTAL = GROW + ARM_A + ARM_B + HOLD + FADE

FONTS = {}


def font(size):
    if size not in FONTS:
        FONTS[size] = ImageFont.load_default()
        for f in ("/System/Library/Fonts/Menlo.ttc", "/System/Library/Fonts/Monaco.ttf",
                  "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"):
            if os.path.exists(f):
                FONTS[size] = ImageFont.truetype(f, int(size * SS))
                break
    return FONTS[size]


def mix(a, b, u):
    return tuple(int(round(x + (y - x) * u)) for x, y in zip(a, b))


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def seed(n):
    r, a = RMAX / math.sqrt(N_SEEDS) * math.sqrt(n), n * GOLDEN
    return CX + r * math.cos(a), CY + r * math.sin(a)


def frame(t):
    img = Image.new("RGB", (W * SS, H * SS), WHITE)
    d = ImageDraw.Draw(img)
    s = SS
    out = ease((t - (TOTAL - FADE)) / FADE)          # everything fades before the loop
    grown = N_SEEDS * ease(t / GROW) ** 1.2           # seeds so far (fractional)
    a21 = ease((t - GROW) / ARM_A)
    a34 = ease((t - GROW - ARM_A) / ARM_B)

    def arm_line(arm, col, u):
        k = max(0, int(round(len(arm) * u)))
        pts = [seed(n) for n in arm[:k]]
        if len(pts) > 1:
            d.line([(x * s, y * s) for x, y in pts], fill=mix(WHITE, col, 0.25 * (1 - out)),
                   width=int(3 * s), joint="curve")

    arm_line(ARM21, BLUE, a21)
    arm_line(ARM34, INK, a34)

    lit21 = set(ARM21[:int(round(len(ARM21) * a21))])
    lit34 = set(ARM34[:int(round(len(ARM34) * a34))])
    for n in range(1, N_SEEDS):
        appear = min(1.0, max(0.0, grown - n) / 6)    # each seed pops in over ~6 seeds
        if appear <= 0:
            break
        x, y = seed(n)
        size = (2.5 + 7 * math.sqrt(n / N_SEEDS)) * (0.4 + 0.6 * appear)
        if n in lit21:
            col = BLUE
        elif n in lit34:
            col = INK
        else:
            col = mix(WHITE, PALE, (.35 + .4 * n / N_SEEDS) * appear)
        col = mix(col, WHITE, out)
        d.ellipse([(x - size) * s, (y - size) * s, (x + size) * s, (y + size) * s], fill=col)

    # the sequence, one term at a time while the flower grows
    terms = min(len(SEQ), int(len(SEQ) * t / GROW) + 1)
    txt = "  ".join(str(v) for v in SEQ[:terms]) + (" …" if terms == len(SEQ) else "")
    d.text((60 * s, (H - 52) * s), txt, font=font(22), fill=mix(WHITE, INK, .55 * (1 - out)), anchor="ls")
    # "21 arms · 34 arms", right-aligned; each part fades in with its arm
    f = font(22)
    parts = [("21 arms", BLUE, a21), (" · ", BLUE, a34), ("34 arms", INK, a34)]
    x = (W - 60) * s - sum(d.textlength(p, font=f) for p, _, _ in parts)
    for p, col, u in parts:
        if u > 0:
            d.text((x, (H - 52) * s), p, font=f, fill=mix(WHITE, col, u * (1 - out)), anchor="ls")
        x += d.textlength(p, font=f)
    return img.resize((W, H), Image.LANCZOS)


def main():
    n = int(round(TOTAL * FPS))
    with tempfile.TemporaryDirectory() as tmp:
        for k in range(n):
            frame(k / FPS).save(f"{tmp}/f{k:04d}.png")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(FPS),
                        "-i", f"{tmp}/f%04d.png", "-vf", "format=yuv420p",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "28", "-an",
                        "-movflags", "+faststart", OUT_MP4], check=True)
    frame(GROW + ARM_A + ARM_B + HOLD / 2).save(OUT_JPG, quality=90)   # fully grown, both arms lit
    print(f"  {os.path.relpath(OUT_MP4, ROOT)}  ({n} frames, {TOTAL:.1f} s)")
    print(f"  {os.path.relpath(OUT_JPG, ROOT)}")


if __name__ == "__main__":
    main()

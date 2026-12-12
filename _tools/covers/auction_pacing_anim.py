#!/usr/bin/env python3
"""Animated cover for the auction & pacing post: the Lagrangian, with the
auction part (the inner min over x) highlighted first, then the pacing part
(the outer max over lambda and the budget term), on a loop.

The equation is auction_pacing_eq.png, rendered by MathJax from
auction_pacing_eq.html at 3x (screenshot it with headless Chrome and crop to
the equation).  Its parts' horizontal extents, in that page's CSS px, are
below.  Requires Pillow and ffmpeg.  Usage (from the repo root):
  python3 _tools/covers/auction_pacing_anim.py
"""
import math
import os
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT_MP4 = os.path.join(ROOT, "static/img/covers/auction_pacing.mp4")
OUT_JPG = os.path.join(ROOT, "static/img/covers/auction_pacing.jpg")

W, H, SS, FPS = 960, 600, 2, 30
WHITE = (255, 255, 255)
INK = (20, 20, 20)
DIM = (178, 178, 178)
BLUE = (31, 91, 255)
GREEN = (47, 158, 88)

# MathJax page geometry (CSS px): the equation box and each part's x-extent
EQ = (40, 40, 1382, 231)
PACE1, AUCTION, PACE2 = (42, 160), (191, 1047), (1088, 1377)
EQ_W = 820                          # equation width on the cover, px

# timeline, seconds
T_A, T_B, T_OFF, T_LOOP = 0.5, 3.6, 6.9, 7.8
COLOUR_IN, BOX_IN = 0.9, 1.1

FONT = ImageFont.load_default()
for f in ("/System/Library/Fonts/Supplemental/Arial Bold.ttf",
          "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
    if os.path.exists(f):
        FONT = ImageFont.truetype(f, int(26 * SS))
        break


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def mix(a, b, u):
    return tuple(int(round(x + (y - x) * u)) for x, y in zip(a, b))


def rounded_rect_points(x0, y0, x1, y1, r, steps=12):
    """Perimeter of a rounded rectangle, clockwise from the top-left corner's end."""
    pts = []
    corners = [(x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)]
    for cx, cy, a0 in corners:
        for k in range(steps + 1):
            a = math.radians(a0 + 90 * k / steps)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    pts.append(pts[0])
    return pts


def partial(pts, u):
    """The first fraction u of a polyline, by length."""
    if u <= 0:
        return []
    seg = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
    goal, out = sum(seg) * min(u, 1.0), [pts[0]]
    for (a, b), L in zip(zip(pts, pts[1:]), seg):
        if goal <= L:
            f = goal / L if L else 0
            out.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
            return out
        out.append(b)
        goal -= L
    return out


class Scene:
    def __init__(self):
        eq = Image.open(os.path.join(HERE, "auction_pacing_eq.png")).convert("L")
        k = EQ_W * SS / eq.width
        self.k_css = EQ_W / (EQ[2] - EQ[0])                    # cover px per CSS px
        self.eq_w, self.eq_h = int(eq.width * k), int(eq.height * k)
        self.ink = eq.resize((self.eq_w, self.eq_h), Image.LANCZOS)
        self.x0 = (W - EQ_W) / 2
        self.y0 = H / 2 - self.eq_h / SS / 2 + 30              # room above for the labels
        # masks for each part, from its x-extent
        self.masks = {}
        for name, (a, b) in (("pace1", PACE1), ("auction", AUCTION), ("pace2", PACE2)):
            m = Image.new("L", self.ink.size, 0)
            xa, xb = (a - EQ[0] - 4) * self.k_css * SS, (b - EQ[0] + 4) * self.k_css * SS
            ImageDraw.Draw(m).rectangle([xa, 0, xb, self.eq_h], fill=255)
            self.masks[name] = m

    def css_x(self, x):
        return self.x0 + (x - EQ[0]) * self.k_css

    def frame(self, t):
        t %= T_LOOP
        img = Image.new("RGB", (W * SS, H * SS), WHITE)
        d = ImageDraw.Draw(img)
        s = SS
        off = ease((t - T_OFF) / (T_LOOP - T_OFF))             # fade back to neutral
        a_col = ease((t - T_A) / COLOUR_IN) * (1 - ease((t - T_B) / COLOUR_IN) * 0.75) * (1 - off)
        a_box = ease((t - T_A - 0.3) / BOX_IN) if t < T_OFF else 1.0
        b_col = ease((t - T_B) / COLOUR_IN) * (1 - off)
        b_box = ease((t - T_B - 0.3) / BOX_IN) if t < T_OFF else 1.0

        # equation, each part in its own colour
        inv = Image.eval(self.ink, lambda v: 255 - v)
        colours = {"pace1": mix(DIM, GREEN, b_col), "pace2": mix(DIM, GREEN, b_col),
                   "auction": mix(mix(DIM, INK, b_col * 0.6), BLUE, a_col)}
        for name, col in colours.items():
            layer = Image.new("RGB", self.ink.size, col)
            alpha = Image.composite(inv, Image.new("L", inv.size, 0), self.masks[name])
            img.paste(layer, (int(self.x0 * s), int(self.y0 * s)), alpha)

        ey0, ey1 = self.y0, self.y0 + self.eq_h / s
        boxes = [  # (colour, drawn fraction, opacity, rect, label)
            (BLUE, a_box, (1 - 0.55 * b_col) * (1 - off),
             (self.css_x(AUCTION[0]) - 14, ey0 - 14, self.css_x(AUCTION[1]) + 12, ey1 + 10), "Auction"),
            (GREEN, b_box, 1 - off, (self.x0 - 26, ey0 - 84, self.x0 + EQ_W + 26, ey1 + 34), "Pacing"),
        ]
        for col, u, o, (x0, y0, x1, y1), label in boxes:
            if u <= 0 or o <= 0:
                continue
            pts = partial(rounded_rect_points(x0, y0, x1, y1, 16), u)
            if len(pts) > 1:
                d.line([(x * s, y * s) for x, y in pts], fill=mix(WHITE, col, o),
                       width=int(3.2 * s), joint="curve")
            d.text(((x0 + x1) / 2 * s, (y0 - 12) * s), label, font=FONT,
                   fill=mix(WHITE, col, o * ease((u - 0.4) / 0.6)), anchor="ms")
        return img.resize((W, H), Image.LANCZOS)


def main():
    sc = Scene()
    n = int(round(T_LOOP * FPS))
    with tempfile.TemporaryDirectory() as tmp:
        for k in range(n):
            sc.frame(k / FPS).save(f"{tmp}/f{k:04d}.png")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(FPS),
                        "-i", f"{tmp}/f%04d.png", "-vf", "format=yuv420p",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "26", "-an",
                        "-movflags", "+faststart", OUT_MP4], check=True)
    sc.frame(T_OFF - 0.3).save(OUT_JPG, quality=92)      # both parts highlighted
    print(f"  {os.path.relpath(OUT_MP4, ROOT)}  ({n} frames, {T_LOOP:.1f} s)")
    print(f"  {os.path.relpath(OUT_JPG, ROOT)}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Draw "hello" with 600 rotating vectors (the Complex Fourier Visualization post).

A Python port of the Julia code in _posts/2020-10-31-fourier_vis.md:
  - the drawn points become a parametric curve f(t), t in [0, 1]
  - c_n = integral of f(t) e^(-n 2 pi i t) dt, by numerical integration
  - each frame chains the vectors c_n e^(n 2 pi i t), sorted by |n|, tip to tail

Changes from the original:
  - equal aspect ratio: one scale for x and y (the old GIF squashed y by a third)
  - the curve is parametrized by arc length, so the pen moves at an even speed
  - the path is closed with a straight segment back to the start, so f(t) has no
    jump (an open path makes the series ring and draw a stray chord); the
    animation stops before that closing segment
  - more frames, and the trace follows the Fourier sum between frames

Writes:
  static/img/fourier/hello_600.gif      the image in the post
  static/img/covers/fourier_vis.mp4     the hover/hero animation
  static/img/covers/fourier_vis.jpg     the cover still (finished word)

Requires numpy, Pillow and ffmpeg.  Usage (from the repo root):
  python3 _tools/fourier/hello.py
"""
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))

N_VECTORS = 600
FRAMES = 210          # frames while the word is drawn
HOLD = 12             # extra frames (0.4 s) showing the finished word
SS = 3                # supersampling for anti-aliasing

TRACE = (226, 104, 64)
ARROW = (46, 160, 67)
GRID = (236, 238, 242)
AXIS = (196, 200, 208)
ORBIT = (176, 182, 193)  # circles traced by the arrow tips


# ---- input curve -------------------------------------------------------------

CUSP = (16, 17)    # the sharp turn at the bottom of the "h": kept sharp


def taubin(z, pinned, iterations=4, lam=0.5, mu=-0.53):
    """Smooth out tracing noise without shrinking the shape (Taubin smoothing)."""
    z = z.copy()
    for _ in range(iterations):
        for f in (lam, mu):
            lap = np.zeros_like(z)
            lap[1:-1] = (z[:-2] + z[2:]) / 2 - z[1:-1]
            lap[list(pinned)] = 0
            z = z + f * lap
    return z


def chaikin(z, rounds):
    """Round off the corners of a polyline (Chaikin corner cutting), keeping its ends."""
    for _ in range(rounds):
        a, b = z[:-1], z[1:]
        cut = np.empty(2 * len(a), complex)
        cut[0::2] = 0.75 * a + 0.25 * b
        cut[1::2] = 0.25 * a + 0.75 * b
        z = np.concatenate([[z[0]], cut, [z[-1]]])
    return z


def load_points():
    pts = np.loadtxt(os.path.join(HERE, "hello_points.txt"))
    z = pts[:, 0] + 1j * pts[:, 1]
    z = taubin(z, pinned={0, len(z) - 1, *CUSP})
    z = chaikin(z, 3)
    return np.concatenate([z, [z[0]]])          # close the loop


def param_curve(points):
    """f(t): walks the polyline at constant speed (by arc length)."""
    seg = np.abs(np.diff(points))
    s = np.concatenate([[0], np.cumsum(seg)]) / seg.sum()

    def f(t):
        t = np.asarray(t, float)
        k = np.clip(np.searchsorted(s, t, side="right") - 1, 0, len(seg) - 1)
        u = (t - s[k]) / (s[k + 1] - s[k])
        return points[k] + (points[k + 1] - points[k]) * u
    f.end = s[-2]          # where the closing segment starts
    return f


# ---- Fourier coefficients ----------------------------------------------------

def coefficients(f, ns, dt=1e-5):
    """c_n = sum f(t) e^(-n 2 pi i t) dt, like the post's c_n()."""
    t = np.arange(0, 1, dt)
    ft = f(t) * dt
    return np.array([np.sum(ft * np.exp(-n * 2j * np.pi * t)) for n in ns])


# ---- drawing -----------------------------------------------------------------

class Canvas:
    def __init__(self, w, h, bounds, pad):
        self.w, self.h = w, h
        x0, x1, y0, y1 = bounds
        self.k = min((w - 2 * pad) / (x1 - x0), (h - 2 * pad) / (y1 - y0))
        self.cx, self.cy = (x0 + x1) / 2, (y0 + y1) / 2

    def px(self, z):
        z = np.asarray(z)
        x = (z.real - self.cx) * self.k + self.w / 2
        y = (self.cy - z.imag) * self.k + self.h / 2
        return x * SS, y * SS


def render(canvas, trace, chain, trace_w, grid_step=50):
    W, H = canvas.w * SS, canvas.h * SS
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)

    # light grid, darker axes through the origin
    span_x = canvas.w / 2 / canvas.k
    span_y = canvas.h / 2 / canvas.k
    for g in np.arange(np.floor((canvas.cx - span_x) / grid_step) * grid_step,
                       canvas.cx + span_x + grid_step, grid_step):
        x, _ = canvas.px(complex(g, 0))
        d.line([(x, 0), (x, H)], fill=AXIS if g == 0 else GRID, width=SS)
    for g in np.arange(np.floor((canvas.cy - span_y) / grid_step) * grid_step,
                       canvas.cy + span_y + grid_step, grid_step):
        _, y = canvas.px(complex(0, g))
        d.line([(0, y), (W, y)], fill=AXIS if g == 0 else GRID, width=SS)

    # each arrow's tip travels on a circle around its tail (tiny ones skipped)
    unit = canvas.w / 660 * SS              # 1 px of the post GIF, at this size
    seg = np.abs(np.diff(chain)) * canvas.k * SS
    cx, cy = canvas.px(chain)
    for i in np.nonzero(seg >= 3 * unit)[0]:
        r = seg[i]
        d.ellipse([cx[i] - r, cy[i] - r, cx[i] + r, cy[i] + r], outline=ORBIT,
                  width=max(1, int(round(1.4 * unit))))

    # the drawn curve so far
    if len(trace) > 1:
        x, y = canvas.px(trace)
        d.line(list(zip(x, y)), fill=TRACE, width=int(round(trace_w * SS)), joint="curve")

    # the vectors, tip to tail; longer vectors get thicker shafts and bigger
    # filled arrowheads. Drawn smallest first, so the big ones stay on top.
    x, y = canvas.px(chain)
    unit = canvas.w / 660 * SS              # 1 px of the post GIF, at this size
    for i in reversed(range(len(chain) - 1)):
        ax, ay, bx, by = x[i], y[i], x[i + 1], y[i + 1]
        L = np.hypot(bx - ax, by - ay)
        if L < 0.6 * SS:
            continue
        Lu = L / unit                        # length in GIF pixels
        width = np.clip(1.2 + 0.032 * Lu, 1.2, 4.8) * unit
        head = min(0.38 * L, np.clip(5.5 + 0.13 * Lu, 5.5, 21) * unit)
        ux, uy = (bx - ax) / L, (by - ay) / L
        # shaft stops at the base of the head so the tip stays sharp
        sx, sy = bx - ux * head * 0.8, by - uy * head * 0.8
        d.line([(ax, ay), (sx, sy)], fill=ARROW, width=max(1, int(round(width))))
        hw = head * 0.42
        d.polygon([(bx, by),
                   (bx - ux * head - uy * hw, by - uy * head + ux * hw),
                   (bx - ux * head + uy * hw, by - uy * head - ux * hw)], fill=ARROW)
    return im.resize((canvas.w, canvas.h), Image.LANCZOS)


# ---- main --------------------------------------------------------------------

def main():
    f = param_curve(load_points())
    half = N_VECTORS // 2
    ns = np.array(sorted(range(-half, N_VECTORS - half), key=lambda n: (abs(n), n)))
    print(f"computing {len(ns)} coefficients...", file=sys.stderr)
    c = coefficients(f, ns)
    # c_0 is the shape's centre and never rotates: drop it, so the shape is
    # centred on the origin and the first (rotating) arrow starts there
    c[ns == 0] = 0

    def chain_at(t):
        terms = c * np.exp(ns * 2j * np.pi * t)
        return np.concatenate([[0], np.cumsum(terms)])

    # the Fourier sum, finely sampled, for the trace
    fine = 4000
    tf = np.arange(fine) / fine
    zf = np.exp(np.outer(tf, ns) * 2j * np.pi) @ c

    ts = np.linspace(0, f.end, FRAMES)
    chains = [chain_at(t) for t in ts]
    allz = np.concatenate([zf, *[ch[:40] for ch in chains]])   # big vectors set the extent
    X, Y = np.abs(allz.real).max(), np.abs(allz.imag).max()
    bounds = (-X, X, -Y, Y)                                     # origin in the middle

    def frames(w, h, pad, trace_w):
        cv = Canvas(w, h, bounds, pad)
        for i in range(FRAMES + HOLD):
            t = ts[min(i, FRAMES - 1)]
            upto = int(np.searchsorted(tf, t, side="right"))
            yield render(cv, np.append(zf[:upto], chain_at(t)[-1]), chain_at(t), trace_w)

    with tempfile.TemporaryDirectory() as tmp:
        # post GIF: 3:2
        for i, im in enumerate(frames(660, 440, 22, trace_w=2.4)):
            im.save(f"{tmp}/p{i:04d}.png")
        gif = os.path.join(ROOT, "static/img/fourier/hello_600.gif")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", "30",
                        "-i", f"{tmp}/p%04d.png", "-filter_complex",
                        "fps=20,split[a][b];[a]palettegen=max_colors=16:stats_mode=full[p];"
                        "[b][p]paletteuse=dither=none:diff_mode=rectangle", "-loop", "0", gif], check=True)
        print("  " + os.path.relpath(gif, ROOT))

        # cover: 960x600 (16:10), same frames laid out for the card
        # shown small on the home page, so the word is drawn bolder
        for i, im in enumerate(frames(960, 600, 40, trace_w=5.5)):
            im.save(f"{tmp}/c{i:04d}.png")
        mp4 = os.path.join(ROOT, "static/img/covers/fourier_vis.mp4")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", "30",
                        "-i", f"{tmp}/c%04d.png", "-vf", "format=yuv420p",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "28", "-an",
                        "-movflags", "+faststart", mp4], check=True)
        print("  " + os.path.relpath(mp4, ROOT))
        jpg = os.path.join(ROOT, "static/img/covers/fourier_vis.jpg")
        last = FRAMES + HOLD - 1
        Image.open(f"{tmp}/c{last:04d}.png").save(jpg, quality=88)
        print("  " + os.path.relpath(jpg, ROOT))


if __name__ == "__main__":
    main()

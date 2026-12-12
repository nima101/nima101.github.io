#!/usr/bin/env python3
"""Animated cover for the tetration post: an endless-feeling zoom into the
tetration fractal.  Every frame is computed fresh at its own scale (nothing
is upscaled), so detail keeps appearing all the way down.

A point c is coloured by how many steps of  z -> c^z  (z0 = c) it takes for
|z| to pass 1e4, as in the post's Julia code; points that never escape are
white, like the cover.  The zoom target was found by repeatedly zooming 4x
into the latest-escaping pixel near the centre, so it sits on fine
structure at every scale from 1 down to ~1e-6.

Requires numpy, Pillow and ffmpeg.  Usage (from the repo root):
  python3 _tools/covers/tetration_zoom.py        # ~5 min on 14 cores
"""
import os
import subprocess
import tempfile
from multiprocessing import Pool

import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_MP4 = os.path.join(ROOT, "static/img/covers/tetration_fractal.mp4")
OUT_JPG = os.path.join(ROOT, "static/img/covers/tetration_fractal.jpg")

W, H, SS, FPS = 640, 400, 3, 24       # 640 wide: fractal detail is costly to encode
SECONDS = 16
FADE = 20                                   # frames blending the end back into the start
MAX_ITERS, ESCAPE = 200, 1e4
START = (-0.16, 1.556, 0.3)                 # centre and half-width of the first view
TARGET = (-0.16955504065017873, 1.5597928821601996)
ZOOM = 3e5                                  # total magnification over the clip

# Plots.jl's default gradient (inferno), as in the post's images
ANCHORS = np.array([(0, 0, 4), (31, 12, 72), (85, 15, 109), (136, 34, 106), (186, 54, 85),
                    (227, 89, 51), (249, 140, 10), (249, 201, 50), (252, 255, 164)], float)


def inferno(t):
    x = np.clip(t, 0, 1) * (len(ANCHORS) - 1)
    i = np.minimum(x.astype(int), len(ANCHORS) - 2)
    f = (x - i)[..., None]
    return ANCHORS[i] * (1 - f) + ANCHORS[i + 1] * f


def view(k, frames):
    """Exponential zoom; the centre glides from START onto TARGET."""
    s = (1 / ZOOM) ** (k / (frames - 1))
    cx = TARGET[0] + (START[0] - TARGET[0]) * s
    cy = TARGET[1] + (START[1] - TARGET[1]) * s
    return cx, cy, START[2] * s


def escape_counts(cx, cy, r, w, h):
    ys = np.linspace(cy + r * h / w, cy - r * h / w, h)
    xs = np.linspace(cx - r, cx + r, w)
    c = (xs[None, :] + 1j * ys[:, None]).ravel()
    logc, z = np.log(c), c.copy()
    out = np.full(c.shape, MAX_ITERS + 1.0)
    idx = np.arange(c.size)
    with np.errstate(all="ignore"):
        for it in range(1, MAX_ITERS + 1):
            esc = ~(np.abs(z[idx]) <= ESCAPE)
            out[idx[esc]] = it
            idx = idx[~esc]
            if not idx.size:
                break
            z[idx] = np.exp(z[idx] * logc[idx])       # c ** z
    return out.reshape(h, w)


def colour_range(n):
    esc = n <= MAX_ITERS
    if esc.sum() < 50:
        return np.nan, np.nan
    return tuple(np.log(np.percentile(n[esc], [2, 99.5])))


def survey(args):
    k, frames = args
    return colour_range(escape_counts(*view(k, frames), 240, 150))


def render(args, w=W, h=H):
    k, frames, lo, hi, path = args
    n = escape_counts(*view(k, frames), w * SS, h * SS)
    t = 1 - np.clip((np.log(n) - lo) / max(hi - lo, 1e-6), 0, 1)
    rgb = inferno(0.15 + 0.85 * t)
    rgb[n > MAX_ITERS] = 255
    img = rgb.reshape(h, SS, w, SS, 3).mean(axis=(1, 3))   # supersampled
    Image.fromarray(img.astype(np.uint8)).save(path)


def smooth(v, width=15):
    v = np.array(v, float)
    ok = ~np.isnan(v)
    v = np.interp(np.arange(len(v)), np.nonzero(ok)[0], v[ok])
    pad = np.pad(v, width, mode="edge")
    return np.convolve(pad, np.ones(2 * width + 1) / (2 * width + 1), "valid")


def main():
    frames = SECONDS * FPS
    with Pool() as pool:
        # cheap low-res pass: per-frame colour range, smoothed so colours don't flicker
        rng = pool.map(survey, [(k, frames) for k in range(frames)])
        lo, hi = smooth([a for a, _ in rng]), smooth([b for _, b in rng])
        with tempfile.TemporaryDirectory() as tmp:
            jobs = [(k, frames, lo[k], hi[k], f"{tmp}/z{k:04d}.png") for k in range(frames)]
            pool.map(render, jobs, chunksize=4)
            # cross-fade the deepest frames into the opening ones, so the loop has no jump
            for i in range(FADE):
                a = np.asarray(Image.open(f"{tmp}/z{frames - FADE + i:04d}.png"), float)
                b = np.asarray(Image.open(f"{tmp}/z{i:04d}.png"), float)
                u = (i + 1) / (FADE + 1)
                Image.fromarray((a * (1 - u) + b * u).astype(np.uint8)).save(
                    f"{tmp}/z{frames - FADE + i:04d}.png")
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(FPS),
                            "-start_number", str(FADE), "-i", f"{tmp}/z%04d.png",
                            "-vf", "format=yuv420p", "-c:v", "libx264", "-preset", "slow",
                            "-crf", "35", "-an", "-movflags", "+faststart", OUT_MP4], check=True)
            # the still (first frame of the loop) at full cover size
            render((FADE, frames, lo[FADE], hi[FADE], f"{tmp}/still.png"), 960, 600)
            Image.open(f"{tmp}/still.png").convert("RGB").save(OUT_JPG, quality=90)
    print(f"  {os.path.relpath(OUT_MP4, ROOT)}  ({frames - FADE} frames)")
    print(f"  {os.path.relpath(OUT_JPG, ROOT)}")


if __name__ == "__main__":
    main()

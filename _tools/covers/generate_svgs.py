#!/usr/bin/env python3
"""Generate SVG cover art for posts that have no natural hero image.

Usage: python3 _tools/covers/generate_svgs.py <out_dir>
Each cover is 1200x750 (16:10). Stdlib only.
"""
import math
import random
import sys
from pathlib import Path

W, H = 1200, 750
BG = "#ffffff"
INK = "#1c2b24"
GREEN = "#2f9e58"
DARK = "#0b4d3a"
TEAL = "#3f9fb0"
ORANGE = "#e87527"
MUTED = "#c9c4b6"
MONO = "ui-monospace, Menlo, Consolas, monospace"
SANS = "Inter, Helvetica, Arial, sans-serif"


def svg(body, bg=BG, w=W, h=H):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}"><rect width="{w}" height="{h}" fill="{bg}"/>'
        f"{body}</svg>\n"
    )


def sieve():
    n, cols = 120, 12
    rows = n // cols
    cell = 56
    ox, oy = (W - cols * cell) / 2, (H - rows * cell) / 2
    primes = [True] * (n + 1)
    primes[0] = primes[1] = False
    for i in range(2, int(n ** 0.5) + 1):
        if primes[i]:
            for j in range(i * i, n + 1, i):
                primes[j] = False
    out = []
    for k in range(1, n + 1):
        r, c = divmod(k - 1, cols)
        x, y = ox + c * cell, oy + r * cell
        if primes[k]:
            out.append(f'<rect x="{x+3}" y="{y+3}" width="{cell-6}" height="{cell-6}" rx="8" fill="{GREEN}"/>')
            col = "#fff"
        else:
            out.append(f'<rect x="{x+3}" y="{y+3}" width="{cell-6}" height="{cell-6}" rx="8" fill="#ebe7dc"/>')
            col = "#a8a293"
        out.append(f'<text x="{x+cell/2}" y="{y+cell/2+7}" font-family="{MONO}" font-size="20" '
                   f'text-anchor="middle" fill="{col}">{k}</text>')
    return svg("".join(out))


def suffix_array():
    s = "banana$"
    suf = sorted(range(len(s)), key=lambda i: s[i:])
    out = []
    fs, lh = 54, 82
    ox, oy = 330, (H - lh * len(s)) / 2 + 58
    out.append(f'<text x="{ox-120}" y="{oy-70}" font-family="{SANS}" font-size="22" fill="#8a8574" '
               f'letter-spacing="3">SA</text>')
    out.append(f'<text x="{ox}" y="{oy-70}" font-family="{SANS}" font-size="22" fill="#8a8574" '
               f'letter-spacing="3">SORTED SUFFIXES</text>')
    prev = ""
    for r, i in enumerate(suf):
        t = s[i:]
        lcp = 0
        while lcp < min(len(t), len(prev)) and t[lcp] == prev[lcp]:
            lcp += 1
        y = oy + r * lh
        out.append(f'<text x="{ox-120}" y="{y}" font-family="{MONO}" font-size="{fs}" fill="{ORANGE}">{i}</text>')
        cw = fs * 0.6
        if lcp:
            out.append(f'<rect x="{ox-6}" y="{y-fs+8}" width="{lcp*cw+12}" height="{fs+10}" rx="10" fill="#d8efe0"/>')
        for j, ch in enumerate(t):
            col = DARK if j < lcp else INK
            out.append(f'<text x="{ox + j*cw}" y="{y}" font-family="{MONO}" font-size="{fs}" fill="{col}">{ch}</text>')
        prev = t
    return svg("".join(out))


def io_multiplexing():
    rnd = random.Random(7)
    out = []
    cx, cy = 900, H / 2
    n = 18
    ready = set(rnd.sample(range(n), 5))
    for k in range(n):
        y = 60 + k * (H - 120) / (n - 1)
        x = 150
        hot = k in ready
        col = ORANGE if hot else MUTED
        out.append(f'<path d="M{x+90},{y} C{x+380},{y} {cx-260},{cy} {cx-110},{cy}" stroke="{col}" '
                   f'stroke-width="{3 if hot else 2}" fill="none" opacity="{1 if hot else .7}"/>')
        out.append(f'<rect x="{x}" y="{y-14}" width="90" height="28" rx="6" fill="{"#fde6d4" if hot else "#ebe7dc"}" '
                   f'stroke="{col}" stroke-width="2"/>')
        out.append(f'<text x="{x+45}" y="{y+6}" font-family="{MONO}" font-size="16" text-anchor="middle" '
                   f'fill="{INK}">fd {3 + k * 7}</text>')
    out.append(f'<circle cx="{cx}" cy="{cy}" r="120" fill="{DARK}"/>')
    out.append(f'<circle cx="{cx}" cy="{cy}" r="96" fill="none" stroke="{GREEN}" stroke-width="6" '
               f'stroke-dasharray="40 14"/>')
    out.append(f'<text x="{cx}" y="{cy-4}" font-family="{MONO}" font-size="30" text-anchor="middle" fill="#fff">kevent()</text>')
    out.append(f'<text x="{cx}" y="{cy+30}" font-family="{SANS}" font-size="18" text-anchor="middle" fill="#bfe3cc">event loop</text>')
    return svg("".join(out))


def mahonian():
    # Ridgeline of Mahonian distributions: permutations of n with k inversions.
    rows = {1: [1]}
    for n in range(2, 19):
        prev = rows[n - 1]
        m = n * (n - 1) // 2
        cur = [sum(prev[k - i] for i in range(n) if 0 <= k - i < len(prev)) for k in range(m + 1)]
        rows[n] = cur
    ns = list(range(4, 19))
    amp = 150
    gap = (H - 100 - amp) / (len(ns) - 1)
    out = []
    for idx, n in enumerate(ns):
        dist = rows[n]
        mx = max(dist)
        base = 50 + amp + idx * gap
        m = len(dist) - 1
        half = 80 + (W - 160) * (n / 18) / 2
        pts = []
        for k, v in enumerate(dist):
            x = W / 2 - half + 2 * half * k / m
            y = base - amp * v / mx
            pts.append(f"{x:.1f},{y:.1f}")
        t = idx / (len(ns) - 1)
        col = GREEN if t < .5 else DARK
        d = f"M{W/2-half:.1f},{base:.1f} L" + " L".join(pts) + f" L{W/2+half:.1f},{base:.1f} Z"
        out.append(f'<path d="{d}" fill="{BG}" stroke="none"/>')
        out.append(f'<path d="M{" L".join(pts)}" fill="none" stroke="{col}" stroke-width="3"/>')
    return svg("".join(out))


def fibonacci():
    """Sunflower (phyllotaxis): seed n at angle n * golden angle, radius ~ sqrt(n).
    The arms you see come in Fibonacci counts; one 21-arm and one 34-arm are highlighted."""
    n_seeds = 720
    golden = math.pi * (3 - math.sqrt(5))
    cx, cy, rmax = W / 2, H / 2 - 18, H / 2 - 70
    c = rmax / math.sqrt(n_seeds)
    arm21 = {n for n in range(n_seeds) if n % 21 == 8}
    arm34 = {n for n in range(n_seeds) if n % 34 == 13}
    out = []
    pts = {}
    for n in range(1, n_seeds):
        r, t = c * math.sqrt(n), n * golden
        x, y = cx + r * math.cos(t), cy + r * math.sin(t)
        pts[n] = (x, y)
    for arm, col in ((arm21, "#1f5bff"), (arm34, INK)):
        seq = [pts[n] for n in sorted(arm) if n in pts]
        d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in seq)
        out.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-opacity=".25" stroke-width="3" stroke-linejoin="round"/>')
    for n, (x, y) in pts.items():
        size = 2.5 + 7 * math.sqrt(n / n_seeds)
        if n in arm21:
            fill, op = "#1f5bff", 1
        elif n in arm34:
            fill, op = INK, 1
        else:
            fill, op = "#9db5ff", .35 + .4 * (n / n_seeds)
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{size:.1f}" fill="{fill}" fill-opacity="{op:.2f}"/>')
    # the sequence along the bottom-left, quietly
    seq = "1  1  2  3  5  8  13  21  34  55  89 …"
    out.append(f'<text x="60" y="{H-52}" font-family="{MONO}" font-size="22" fill="{INK}" opacity=".55">{seq}</text>')
    out.append(f'<text x="{W-60}" y="{H-52}" font-family="{MONO}" font-size="22" text-anchor="end" fill="#1f5bff">21 arms · <tspan fill="{INK}">34 arms</tspan></text>')
    return svg("".join(out))


def knapsack():
    rnd = random.Random(3)
    albums = [(GREEN, 2), ("#f2c94c", 5), (TEAL, 4), (ORANGE, 5)]
    out = []
    bw, gap = 56, 10
    total = sum(n for _, n in albums)
    width = total * bw + (total - 1) * gap + (len(albums) - 1) * 40
    x = (W - width) / 2
    base = 470
    for col, n in albums:
        gx = x
        for _ in range(n):
            h = rnd.randint(90, 300)
            out.append(f'<rect x="{x:.1f}" y="{base-h}" width="{bw}" height="{h}" rx="8" fill="{col}"/>')
            x += bw + gap
        gw = x - gap - gx
        out.append(f'<path d="M{gx},{base+26} v14 h{gw} v-14" stroke="{INK}" stroke-opacity=".45" stroke-width="3" fill="none"/>')
        out.append(f'<text x="{gx+gw/2}" y="{base+80}" font-family="{SANS}" font-size="22" text-anchor="middle" fill="#6b6657">album</text>')
        x += 40 - gap + gap
    # budget line
    out.append(f'<line x1="120" x2="{W-120}" y1="160" y2="160" stroke="{DARK}" stroke-width="4" stroke-dasharray="14 10"/>')
    out.append(f'<text x="{W-120}" y="140" font-family="{MONO}" font-size="26" text-anchor="end" fill="{DARK}">budget B</text>')
    return svg("".join(out))


def checkboxes():
    rnd = random.Random(42)
    n, cell = 10, 58
    ox, oy = (W - n * cell) / 2, (H - n * cell) / 2
    out = [f'<rect x="{ox-30}" y="{oy-30}" width="{n*cell+60}" height="{n*cell+60}" rx="22" fill="#fff" '
           f'stroke="#e2ddd0" stroke-width="2"/>']
    for r in range(n):
        for c in range(n):
            x, y = ox + c * cell + 9, oy + r * cell + 9
            on = rnd.random() < 0.38
            if on:
                out.append(f'<rect x="{x}" y="{y}" width="40" height="40" rx="8" fill="{GREEN}"/>')
                out.append(f'<path d="M{x+10},{y+21} l7,7 l14,-15" stroke="#fff" stroke-width="5" fill="none" '
                           f'stroke-linecap="round" stroke-linejoin="round"/>')
            else:
                out.append(f'<rect x="{x+1.5}" y="{y+1.5}" width="37" height="37" rx="7" fill="#fff" stroke="{MUTED}" stroke-width="3"/>')
    return svg("".join(out))


def spring_pendulum():
    # Trace of an elastic pendulum (Lagrangian EOM, RK4), the system simulated in the post.
    g, k, L0 = 9.81, 40.0, 1.0
    def f(st):
        r, th, vr, vth = st
        ar = r * vth * vth + g * math.cos(th) - k * (r - L0)
        ath = (-g * math.sin(th) - 2 * vr * vth) / r
        return (vr, vth, ar, ath)
    st, dt, pts = (1.3, 1.25, 0.0, 0.0), 0.002, []
    for i in range(16000):
        a = f(st)
        b = f(tuple(x + dt / 2 * d for x, d in zip(st, a)))
        c = f(tuple(x + dt / 2 * d for x, d in zip(st, b)))
        e = f(tuple(x + dt * d for x, d in zip(st, c)))
        st = tuple(x + dt / 6 * (p + 2 * q + 2 * r_ + w) for x, p, q, r_, w in zip(st, a, b, c, e))
        if i % 4 == 0:
            pts.append((st[0] * math.sin(st[1]), st[0] * math.cos(st[1])))
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    sc = min((W - 160) / (max(xs) - min(xs)), (H - 200) / (max(ys) - 0))
    px, py = W / 2, 70
    out = []
    n = len(pts)
    seg = 40
    for j in range(0, n - 1, seg):
        chunk = pts[j:j + seg + 1]
        t = j / n
        col = TEAL if t < .5 else GREEN
        d = "M" + " L".join(f"{px + x*sc:.1f},{py + y*sc:.1f}" for x, y in chunk)
        out.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="1.6" opacity="{0.25 + 0.65*t:.2f}"/>')
    bx, by = px + pts[-1][0] * sc, py + pts[-1][1] * sc
    # spring as zigzag
    dx, dy = bx - px, by - py
    ln = math.hypot(dx, dy); ux, uy = dx / ln, dy / ln; nx, ny = -uy, ux
    zz = [f"{px:.1f},{py:.1f}"]
    for i in range(1, 24):
        t = i / 24; o = 12 * (1 if i % 2 else -1)
        zz.append(f"{px + dx*t + nx*o:.1f},{py + dy*t + ny*o:.1f}")
    zz.append(f"{bx:.1f},{by:.1f}")
    out.append(f'<polyline points="{" ".join(zz)}" fill="none" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>')
    out.append(f'<circle cx="{px}" cy="{py}" r="8" fill="{INK}"/>')
    out.append(f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="22" fill="{ORANGE}"/>')
    return svg("".join(out))


# --- Mirrors and laser ------------------------------------------------------
BLUE = "#1f5bff"
LASER_S = (0.24, 0.28)   # shooter, in unit-room coordinates (y up)
LASER_T = (0.70, 0.66)   # target


def _fold(v):
    v = v % 2.0
    return 2.0 - v if v > 1.0 else v


def _laser_path(img, stop=1.0):
    """Points of the folded path from S toward an image of T (unfolded straight line)."""
    sx, sy = LASER_S
    dx, dy = img[0] - sx, img[1] - sy
    ts = {0.0, stop}
    for k in range(-4, 6):
        for a, d in ((sx, dx), (sy, dy)):
            if d:
                t = (k - a) / d
                if 0 < t < stop:
                    ts.add(t)
    return [(_fold(sx + t * dx), _fold(sy + t * dy)) for t in sorted(ts)]


def mirror_room(ox, oy, size):
    """Square mirrored room with a few laser paths from S to T, one stopped by a blocker."""
    P = lambda p: (ox + p[0] * size, oy + (1 - p[1]) * size)
    out = []
    # mirror hatching: short 45-degree ticks just outside each wall
    n, hl = 26, size / 40
    c = f'stroke="#b9c3d6" stroke-width="{size/300:.2f}" stroke-linecap="round"'
    for i in range(n + 1):
        a = size * i / n
        for x1, y1, dx, dy in ((ox + a, oy, -hl, -hl), (ox + a, oy + size, -hl, hl),
                               (ox, oy + a, -hl, hl), (ox + size, oy + a, hl, hl)):
            out.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x1+dx*.7:.1f}" y2="{y1+dy*.7:.1f}" {c}/>')
    out.append(f'<rect x="{ox}" y="{oy}" width="{size}" height="{size}" fill="#f6f8fd" stroke="{INK}" stroke-width="{size/110:.1f}"/>')

    tx, ty = LASER_T
    sw = size / 150

    def laser(pts, op, dashed=False):
        d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        if not dashed:
            out.append(f'<path d="{d}" fill="none" stroke="{BLUE}" stroke-opacity="{op*.16:.2f}" stroke-width="{sw*4:.1f}" stroke-linejoin="round" stroke-linecap="round"/>')
        dash = f' stroke-dasharray="{sw*2.5:.1f} {sw*2.5:.1f}"' if dashed else ""
        out.append(f'<path d="{d}" fill="none" stroke="{BLUE}" stroke-opacity="{op}" stroke-width="{sw:.1f}" stroke-linejoin="round" stroke-linecap="round"{dash}/>')
        for x, y in pts[1:-1]:
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{sw*1.5:.1f}" fill="#fff" stroke="{BLUE}" stroke-opacity="{op}" stroke-width="{sw*.8:.1f}"/>')

    # paths that reach T, each aimed at a mirror image of T
    for img, op in (((-tx, ty), .45), ((tx, 2 - ty), .7), ((2 - tx, -ty), 1.0)):
        laser([P(p) for p in _laser_path(img)], op)
    # the direct shot, stopped by a blocker at its midpoint
    sx_, sy_ = LASER_S
    mid = P(((sx_ + tx) / 2, (sy_ + ty) / 2))
    laser([P(LASER_S), mid], 1.0)
    laser([mid, P(LASER_T)], .35, dashed=True)
    bx, by = mid
    b = size / 30
    out.append(f'<rect x="{bx-b/2:.1f}" y="{by-b/2:.1f}" width="{b:.1f}" height="{b:.1f}" rx="{b/6:.1f}" fill="{INK}" transform="rotate(45 {bx:.1f} {by:.1f})"/>')
    # shooter and target
    (sx, sy), (tx_, ty_) = P(LASER_S), P(LASER_T)
    r = size / 46
    out.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{r:.1f}" fill="{INK}"/>')
    for k, o in ((3.2, .12), (2.2, .25)):
        out.append(f'<circle cx="{tx_:.1f}" cy="{ty_:.1f}" r="{r*k:.1f}" fill="none" stroke="{BLUE}" stroke-opacity="{o}" stroke-width="{sw*.9:.1f}"/>')
    out.append(f'<circle cx="{tx_:.1f}" cy="{ty_:.1f}" r="{r:.1f}" fill="{BLUE}"/>')
    fs = size / 13
    out.append(f'<text x="{sx - r*1.6:.1f}" y="{sy + fs*1.15:.1f}" font-family="{SANS}" font-size="{fs:.0f}" font-style="italic" font-weight="600" fill="{INK}">S</text>')
    out.append(f'<text x="{tx_ + r*2.6:.1f}" y="{ty_ - r*2.2:.1f}" font-family="{SANS}" font-size="{fs:.0f}" font-style="italic" font-weight="600" fill="{BLUE}">T</text>')
    return "".join(out)


def mirrors():
    size = 560
    return svg(mirror_room((W - size) / 2, (H - size) / 2, size))


def mirrors_post():
    """Square version used inside the post itself."""
    size, pad = 640, 80
    return svg(mirror_room(pad, pad, size), w=size + 2 * pad, h=size + 2 * pad)


COVERS = {
    "find-prime-numbers": sieve,
    "suffix-arrays": suffix_array,
    "io_multiplexing": io_multiplexing,
    "mahonian": mahonian,
    # fibo: now _tools/covers/fibo_anim.py (animated; same drawing)
    "01-Knapsack-groups": knapsack,
    "persistent_state": checkboxes,
    "physics_sim": spring_pendulum,
    # mirrors-laser-puzzle: now _tools/covers/mirrors_anim.py (animated)
}

# Images used inside posts, written as SVG straight into the repo (path relative to repo root).
POST_IMAGES = {
    "static/img/laser-puzzle/mirrors.svg": mirrors_post,
}

if __name__ == "__main__":
    out_dir = Path(sys.argv[1])
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, fn in COVERS.items():
        (out_dir / f"{name}.svg").write_text(fn())
        print("wrote", out_dir / f"{name}.svg")
    root = Path(__file__).resolve().parents[2]
    for rel, fn in POST_IMAGES.items():
        (root / rel).write_text(fn())
        print("wrote", rel)

#!/usr/bin/env python3
"""Animated cover for the kqueue streaming-server post: an abstract chat
server.  Clients sit on a ring around the server, each on its own open
connection.  In turn, one client sends a message; it travels to the server,
the server's event loop wakes, and the message fans out to every other client.

Requires Pillow and ffmpeg.  Usage (from the repo root):
  python3 _tools/covers/chat_anim.py
"""
import math
import os
import subprocess
import tempfile

from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_MP4 = os.path.join(ROOT, "static/img/covers/kqueue_server.mp4")
OUT_JPG = os.path.join(ROOT, "static/img/covers/kqueue_server.jpg")

W, H, SS, FPS = 960, 600, 3, 30
INK = (15, 15, 15)
WIRE = (222, 224, 230)
ACCENT = (31, 91, 255)
TINT = (226, 234, 255)
PAPER = (255, 255, 255)

CX, CY = W / 2, H / 2
N_CLIENTS = 6
RING_X, RING_Y = 345, 215
CLIENTS = [(CX + RING_X * math.cos(a), CY + RING_Y * math.sin(a))
           for a in (math.pi * (-0.5 + 2 * i / N_CLIENTS + 1 / N_CLIENTS) for i in range(N_CLIENTS))]
SENDERS = [0, 3, 1, 4, 2, 5]          # who talks, in order; the loop repeats
CLIENT_R, SERVER = 34, 62

# one round, in seconds
T_SEND, T_UP, T_WAKE, T_DOWN, T_RECV, T_ROUND = 0.0, 0.35, 0.95, 1.15, 1.85, 2.3


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def mix(a, b, u):
    return tuple(int(round(x + (y - x) * u)) for x, y in zip(a, b))


def lerp(p, q, u):
    return (p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u)


def towards(p, q, d):
    """The point d px from p along the line to q."""
    L = math.dist(p, q)
    return lerp(p, q, d / L)


class Pen:
    def __init__(self, d):
        self.d = d

    def circle(self, c, r, fill=None, outline=None, width=0):
        s = SS
        self.d.ellipse([(c[0] - r) * s, (c[1] - r) * s, (c[0] + r) * s, (c[1] + r) * s],
                       fill=fill, outline=outline, width=int(width * s))

    def rect(self, c, hw, hh, rad, fill=None, outline=None, width=0):
        s = SS
        self.d.rounded_rectangle([(c[0] - hw) * s, (c[1] - hh) * s, (c[0] + hw) * s, (c[1] + hh) * s],
                                 radius=rad * s, fill=fill, outline=outline, width=int(width * s))

    def line(self, p, q, fill, width):
        s = SS
        self.d.line([(p[0] * s, p[1] * s), (q[0] * s, q[1] * s)], fill=fill, width=int(width * s))


def bubble(pen, c, alpha=1.0, scale=1.0):
    """A small chat bubble: the message in flight."""
    col = mix(PAPER, ACCENT, alpha)
    w, h = 40 * scale, 26 * scale
    pen.rect(c, w / 2, h / 2, 9 * scale, fill=col)
    tail = [(c[0] - w * 0.18, c[1] + h / 2 - 1), (c[0] - w * 0.38, c[1] + h / 2 + 10 * scale),
            (c[0] + w * 0.02, c[1] + h / 2 - 1)]
    pen.d.polygon([(x * SS, y * SS) for x, y in tail], fill=col)
    for k in (-1, 0, 1):
        pen.circle((c[0] + k * 9.5 * scale, c[1]), 2.8 * scale, fill=mix(col, PAPER, 0.85))


def frame(t):
    img = Image.new("RGB", (W * SS, H * SS), PAPER)
    pen = Pen(ImageDraw.Draw(img))
    rnd, u = divmod(t, T_ROUND)
    sender = SENDERS[int(rnd) % len(SENDERS)]
    S = (CX, CY)

    # open connections
    for p in CLIENTS:
        pen.line(towards(S, p, SERVER), towards(p, S, CLIENT_R), WIRE, 2)

    # highlight the wires currently carrying the message
    up = ease((u - T_UP) / (T_WAKE - T_UP))
    down = ease((u - T_DOWN) / (T_RECV - T_DOWN))
    if T_UP <= u < T_WAKE + 0.1:
        a, b = towards(CLIENTS[sender], S, CLIENT_R), towards(S, CLIENTS[sender], SERVER)
        pen.line(a, lerp(a, b, up), mix(WIRE, ACCENT, 0.55), 2.5)
    if T_DOWN <= u < T_RECV + 0.15:
        for i, p in enumerate(CLIENTS):
            if i != sender:
                a, b = towards(S, p, SERVER), towards(p, S, CLIENT_R)
                pen.line(a, lerp(a, b, down), mix(WIRE, ACCENT, 0.55), 2.5)

    # the server: wakes (ring + tint) when the message arrives
    wake = max(0.0, 1 - abs(u - T_WAKE - 0.05) / 0.25)
    if T_WAKE <= u < T_WAKE + 0.6:
        g = (u - T_WAKE) / 0.6
        pen.rect(S, SERVER + 26 * g, SERVER + 26 * g, 18 + 10 * g,
                 outline=mix(PAPER, ACCENT, 0.45 * (1 - g)), width=2.5)
    pen.rect(S, SERVER, SERVER, 18, fill=mix(PAPER, TINT, wake), outline=INK, width=2.5)
    for k in (-1, 0, 1):   # a little rack
        y = CY + k * 22
        pen.rect((CX, y), 34, 7, 3.5, outline=mix(INK, ACCENT, wake), width=2)
        pen.circle((CX + 22, y), 2.6, fill=mix(INK, ACCENT, wake))

    # clients
    for i, p in enumerate(CLIENTS):
        if i == sender:
            glow = ease(u / 0.25) * (1 - ease((u - T_WAKE) / 0.4))
        else:
            arrive = T_RECV - 0.05
            glow = max(0.0, 1 - abs(u - arrive - 0.12) / 0.3) if u >= arrive - 0.15 else 0.0
        pen.circle(p, CLIENT_R, fill=mix(PAPER, TINT, glow), outline=mix(INK, ACCENT, glow), width=2.5)
        # a face-less person: head and shoulders
        col = mix(INK, ACCENT, glow)
        pen.circle((p[0], p[1] - 8), 8.5, outline=col, width=2.2)
        pen.d.arc([(p[0] - 17) * SS, (p[1] + 5) * SS, (p[0] + 17) * SS, (p[1] + 35) * SS],
                  200, 340, fill=col, width=int(2.2 * SS))

    # the message in flight
    if T_SEND <= u < T_UP:      # appears above the sender
        a = ease(u / (T_UP - T_SEND))
        bubble(pen, (CLIENTS[sender][0], CLIENTS[sender][1] - CLIENT_R - 26 * a), a, 0.7 + 0.3 * a)
    elif u < T_WAKE:
        start = (CLIENTS[sender][0], CLIENTS[sender][1] - CLIENT_R - 26)
        bubble(pen, lerp(start, S, up), 1.0, 1.0 - 0.25 * up)
    elif T_DOWN <= u < T_RECV:
        for i, p in enumerate(CLIENTS):
            if i != sender:
                bubble(pen, lerp(S, p, down * 0.86), 1.0, 0.75 + 0.15 * down)
    elif T_RECV <= u < T_ROUND:
        fade = 1 - ease((u - T_RECV) / (T_ROUND - T_RECV))
        for i, p in enumerate(CLIENTS):
            if i != sender:
                bubble(pen, lerp(S, p, 0.86), fade, 0.9)

    return img.resize((W, H), Image.LANCZOS)


def main():
    total = T_ROUND * len(SENDERS)
    n = int(round(total * FPS))
    with tempfile.TemporaryDirectory() as tmp:
        for k in range(n):
            frame(k / FPS).save(f"{tmp}/f{k:04d}.png")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(FPS),
                        "-i", f"{tmp}/f%04d.png", "-vf", "format=yuv420p",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "28", "-an",
                        "-movflags", "+faststart", OUT_MP4], check=True)
    # the still: the message fanning out
    frame(T_DOWN + 0.45 * (T_RECV - T_DOWN)).save(OUT_JPG, quality=90)
    print(f"  {os.path.relpath(OUT_MP4, ROOT)}  ({n} frames, {total:.1f} s)")
    print(f"  {os.path.relpath(OUT_JPG, ROOT)}")


if __name__ == "__main__":
    main()

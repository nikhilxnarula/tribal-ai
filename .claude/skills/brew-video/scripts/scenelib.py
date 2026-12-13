"""Building blocks for code-drawn scenes. Import gfx before this (render_video does).

Speed matters: a scene runs once per frame (4,400 times in a 148 s video). Draw what stays still once and cache
it (these helpers are lru_cached), and redraw only what moves. Keep every scene a pure function of (t, size):
render workers each start at their own frame, so nothing may be remembered between frames.

Sizes are (width, height) in pixels; positions and radii are fractions, so the same scene works at any zoom.
"""
import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw


def lerp(a, b, u):
    return a + (b - a) * u


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


@lru_cache(maxsize=32)
def gradient(size, stops):
    """Vertical gradient RGBA image. stops: tuple of (position 0..1, (r, g, b))."""
    w, h = size
    ys = np.linspace(0, 1, h)
    col = np.stack([np.interp(ys, [p for p, _ in stops], [c[i] for _, c in stops]) for i in range(3)], 1)
    return Image.fromarray(col[:, None, :].astype(np.uint8), "RGB").resize((w, h)).convert("RGBA")


@lru_cache(maxsize=64)
def _radial(radius, color, strength):
    s = int(radius * 2) + 1
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32) - radius
    a = np.exp(-((xx ** 2 + yy ** 2) / (radius * 0.45) ** 2)) * strength
    img = Image.new("RGBA", (s, s), color + (0,))
    img.putalpha(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), "L"))
    return img


def glow(frame, centre, radius, color, strength=0.6):
    """Soft light: composite a radial glow onto an RGBA frame. centre in fractions, radius as a fraction of width."""
    r = max(2, int(radius * frame.width))
    img = _radial(r, tuple(color), strength)
    x, y = int(centre[0] * frame.width) - r, int(centre[1] * frame.height) - r
    frame.alpha_composite(img, (x, y))


@lru_cache(maxsize=32)
def ridge(size, base, amp, color, seed, extra=0.35):
    """A hill silhouette, wider than the frame so it can drift for parallax. base and amp: fractions of height.

    Only the rows from the highest peak down are kept (info["top"] says where they start): compositing a whole
    transparent frame costs far more than the hill."""
    w, h = size
    wide = int(w * (1 + extra))
    rng = np.random.default_rng(seed)
    x = np.linspace(0, 1 + extra, wide)
    y = np.zeros(wide)
    for freq, weight in ((1.3, 1.0), (3.1, 0.45), (7.7, 0.18), (17.0, 0.07)):
        y += weight * np.sin(2 * math.pi * freq * x + rng.uniform(0, 6.28))
    top = (base - amp * y / 1.7) * h
    img = Image.new("RGBA", (wide, h), (0, 0, 0, 0))
    pts = [(i, float(top[i])) for i in range(0, wide, 4)] + [(wide - 1, float(top[-1])), (wide - 1, h), (0, h)]
    ImageDraw.Draw(img).polygon(pts, fill=tuple(color) + (255,))
    peak = max(0, int(top.min()) - 1)
    img = img.crop((0, peak, wide, h))
    img.info["top"] = peak
    return img


def parallax(frame, layer, shift):
    """Composite a ridge layer drifted by `shift` (fraction of the frame width, clamped to what the layer holds)."""
    spare = layer.width - frame.width
    ox = int(min(max(shift * frame.width, 0), spare))
    frame.alpha_composite(layer, (0, layer.info["top"]), (ox, 0, ox + frame.width, layer.height))


@lru_cache(maxsize=8)
def _star_field(n, seed):
    rng = np.random.default_rng(seed)
    return tuple(zip(rng.uniform(0, 1, n), rng.uniform(0, 1, n), rng.uniform(0.0008, 0.0024, n),
                     rng.uniform(0, 6.28, n), rng.uniform(0.6, 2.2, n)))


def stars(frame, t, n=160, seed=3, lowest=0.6):
    """Twinkling stars in the top `lowest` fraction of the frame."""
    d = ImageDraw.Draw(frame, "RGBA")
    for x, y, r, ph, sp in _star_field(n, seed):
        a = int(255 * (0.45 + 0.55 * abs(math.sin(t * sp + ph))))
        px, py, pr = x * frame.width, y * frame.height * lowest, max(1.0, r * frame.width)
        d.ellipse((px - pr, py - pr, px + pr, py + pr), fill=(255, 248, 230, a))


@lru_cache(maxsize=16)
def bird(width, flap):
    """A small bird silhouette at wing position flap (0..7), drawn 3x larger and shrunk for smooth edges."""
    ss = 3
    w, h = width * ss, int(width * 0.55) * ss
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    lift = math.sin(flap / 8 * 2 * math.pi)
    d = ImageDraw.Draw(img)
    mid = (w / 2, h * 0.55)
    for side in (-1, 1):
        tip = (w / 2 + side * w * 0.48, h * (0.55 - 0.42 * lift))
        knee = (w / 2 + side * w * 0.22, h * (0.55 - 0.30 * lift - 0.12))
        d.line([mid, knee, tip], fill=(30, 20, 30, 255), width=max(ss, w // 22), joint="curve")
    return img.resize((width, h // ss), Image.LANCZOS)


def flock(frame, t, n=5, start=(0.1, 0.32), speed=0.055, seed=11):
    """Birds crossing the frame, each with its own height and wing timing."""
    rng = np.random.default_rng(seed)
    for i in range(n):
        dx, dy, size, phase = rng.uniform(0, 0.22), rng.uniform(-0.05, 0.05), rng.uniform(0.03, 0.055), rng.uniform(0, 8)
        x = start[0] + dx + speed * t
        y = start[1] + dy - 0.01 * t + 0.006 * math.sin(t * 2 + i)
        sprite = bird(max(8, int(size * frame.width)), int(t * 9 + phase) % 8)
        px, py = int(x * frame.width), int(y * frame.height)
        if -sprite.width < px < frame.width and -sprite.height < py < frame.height:
            frame.alpha_composite(sprite, (px, py))

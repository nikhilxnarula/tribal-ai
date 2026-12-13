"""Three code-drawn scenes: dawn over the hills, a starry night, and a closing card with turning rays.

Each scene is scene(t, u, size) -> RGB image, t in seconds since the shot began, u 0..1. Copy this file with
plan.py into videos/<slug>/work/ and change the scenes to suit the script.
"""
import math

from PIL import Image, ImageDraw

from scenelib import flock, glow, gradient, lerp, ease, parallax, ridge, stars

# (top edge, height of the hills, colour, seed, drift per second): farthest first
DAWN_HILLS = ((0.66, 0.035, (118, 62, 98), 5, 0.004), (0.73, 0.045, (74, 36, 70), 9, 0.009),
              (0.82, 0.050, (38, 18, 40), 2, 0.018))
NIGHT_HILLS = ((0.70, 0.040, (24, 30, 66), 4, 0.004), (0.79, 0.050, (10, 14, 36), 8, 0.012))


def dawn(t, u, size):
    frame = gradient(size, ((0.0, (30, 34, 86)), (0.42, (148, 78, 122)), (0.62, (250, 158, 92)),
                            (1.0, (255, 196, 126)))).copy()
    sun_y = lerp(0.70, 0.56, ease(u))  # the sun rises behind the hills
    glow(frame, (0.5, sun_y), 0.55, (255, 188, 112), 0.85)
    d = ImageDraw.Draw(frame, "RGBA")
    r = 0.085 * size[0]
    cx, cy = 0.5 * size[0], sun_y * size[1]
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 236, 190, 255))
    for base, amp, color, seed, speed in DAWN_HILLS:
        parallax(frame, ridge(size, base, amp, color, seed), speed * t)
    flock(frame, t)
    return frame.convert("RGB")


def night(t, u, size):
    frame = gradient(size, ((0.0, (6, 8, 28)), (0.55, (24, 34, 82)), (0.75, (60, 52, 112)),
                            (1.0, (30, 26, 68)))).copy()
    stars(frame, t)
    glow(frame, (0.72, 0.19), 0.30, (190, 210, 255), 0.55)
    d = ImageDraw.Draw(frame, "RGBA")
    r = 0.075 * size[0]
    cx, cy = 0.72 * size[0], 0.19 * size[1]
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(238, 240, 255, 255))
    for base, amp, color, seed, speed in NIGHT_HILLS:
        parallax(frame, ridge(size, base, amp, color, seed), speed * t)
    for i in range(18):  # fireflies over the near hill
        x = (0.07 + 0.053 * i + 0.02 * math.sin(t * 0.7 + i)) % 1
        y = 0.80 + 0.07 * math.sin(i * 1.7) + 0.012 * math.sin(t * 1.3 + i * 2)
        glow(frame, (x, y), 0.012, (255, 232, 130), 0.5 + 0.5 * abs(math.sin(t * 1.9 + i)))
    return frame.convert("RGB")


def card(t, u, size):
    frame = gradient(size, ((0.0, (10, 20, 46)), (0.5, (30, 58, 104)), (1.0, (8, 14, 34)))).copy()
    w, h = size
    small = Image.new("RGBA", (w // 4, h // 4), (0, 0, 0, 0))  # rays drawn small, then enlarged: soft edges
    d = ImageDraw.Draw(small)
    cx, cy, far = small.width / 2, small.height * 0.42, small.height
    for i in range(14):
        a = i * 2 * math.pi / 14 + t * 0.12
        d.polygon([(cx, cy), (cx + far * math.cos(a - 0.09), cy + far * math.sin(a - 0.09)),
                   (cx + far * math.cos(a + 0.09), cy + far * math.sin(a + 0.09))], fill=(255, 214, 140, 26))
    frame.alpha_composite(small.resize((w, h), Image.BILINEAR))
    glow(frame, (0.5, 0.42), 0.6, (255, 204, 130), 0.55)
    return frame.convert("RGB")

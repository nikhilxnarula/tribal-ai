"""Animated scenes drawn in code, cut between the photos to show story beats no photograph can show.

Style: golden-hour shadow play. Gradient skies with a glowing sun and slow rays, layered hills fading into
haze, organic tree silhouettes, maroon-black figures with a warm rim light, golden dust, a little film grain.
render_video.py adds the vignette, dust, light leaks and banners on top, so the scenes sit in the same warm
look as the graded photos. Figures stay small in wide shots or are framed on objects (a crown, a kalash, a
chakra): close-ups of drawn people look like clip-art.

A scene is scene_<name>(t, dur, p) -> float32 HxWx3 (0..255): t seconds into the shot, dur its length,
p the shot's parameters from plan.json. render(name, t, dur, p) dispatches. Static layers are drawn once per
process and cached; moving parts are drawn per frame, supersampled 3x inside their bounding box.

Overlays draw on top of a photo shot, in the photo's own coordinates (fractions of the picture), so they
stay attached to it while the camera moves: overlay(name, frame, t, dur, p, to_screen).

  python scenes.py <name> [t ...] [--dur 4] [--p '{"hold": 0.1}'] [--work <work>] [--out dir]   # stills + a sheet
  python scenes.py mask <work> <key> [--below 118]                  # silhouette mask for the abhishek overlay
"""
import json
import math
import sys
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gfx  # noqa: E402  (first: registers FriBiDi before PIL's font module loads)

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

W, H = gfx.W, gfx.H
SIL = np.array([30, 9, 11], np.float32)        # silhouette maroon-black
RIM = np.array([255, 200, 120], np.float32)    # warm rim light
WORK = None                                     # the video's work folder, set by render_video (photo textures)


# ================================================================ basics

def clamp(u, a=0.0, b=1.0):
    return max(a, min(b, u))


def lerp(a, b, u):
    return a + (b - a) * u


def ease(u):
    return gfx.smooth(clamp(u))


def seg(t, a, b):
    """0..1 eased progress of t through [a, b]."""
    return ease((t - a) / max(1e-6, b - a))


def vgrad(stops, h=H, w=W):
    ys = np.linspace(0, 1, h)
    col = np.stack([np.interp(ys, [s[0] for s in stops], [s[1][c] for s in stops]) for c in range(3)], 1)
    return np.repeat(col[:, None, :], w, 1).astype(np.float32)


def mix_stops(sa, sb, u):
    return [(a[0], tuple(lerp(np.array(a[1], float), np.array(b[1], float), u))) for a, b in zip(sa, sb)]


def add_glow(frame, cx, cy, r, color, amount, power=2.0):
    """Additive radial glow (sun, lamp, spark)."""
    hh, ww = frame.shape[:2]
    x0, x1 = int(max(0, cx - r)), int(min(ww, cx + r + 1))
    y0, y1 = int(max(0, cy - r)), int(min(hh, cy + r + 1))
    if x0 >= x1 or y0 >= y1 or r <= 0:
        return frame
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r
    g = np.clip(1 - d, 0, 1) ** power * amount
    frame[y0:y1, x0:x1] += g[..., None] * np.asarray(color, np.float32)
    return frame


def screen(frame, layer, amount=1.0):
    return frame + layer * amount * (1 - np.clip(frame, 0, 255) / 255.0)


def rays(cx, cy, n=14, spread=0.5, phase=0.0, length=1.6):
    """Soft sun rays, a 0..1 map at frame size."""
    yy, xx = np.mgrid[0:H:4, 0:W:4].astype(np.float32)
    ang = np.arctan2(yy - cy, xx - cx)
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / (max(W, H) * length)
    r = (0.5 + 0.5 * np.cos(ang * n + phase)) ** 6 * np.clip(1 - d, 0, 1) ** 1.5 * spread
    im = Image.fromarray((np.clip(r, 0, 1) * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    return np.asarray(im.filter(ImageFilter.GaussianBlur(6)), np.float32) / 255.0


@lru_cache(maxsize=16)
def noise2(h, w, sigma, seed):
    rng = np.random.default_rng(seed)
    n = Image.fromarray((rng.random((max(2, h // 4), max(2, w // 4))) * 255).astype(np.uint8))
    n = n.resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(sigma))
    a = np.asarray(n, np.float32)
    return (a - a.mean()) / (a.std() + 1e-6)


def ridge(seed, w, base, amp, rough=0.55, octaves=6, period=900):
    """A hill line: y for every x, fractal noise."""
    rng = np.random.default_rng(seed)
    xs = np.arange(w, dtype=np.float32)
    y = np.full(w, float(base))
    a, p = amp, period
    for _ in range(octaves):
        y += a * np.sin(xs / p * 2 * np.pi + rng.uniform(0, 2 * np.pi)) * rng.uniform(0.6, 1.0)
        a *= rough
        p /= 2.1
    return y


def fill_below(frame, yline, color, alpha=1.0, grad=None):
    """Paint everything below a per-column line (hills); grad=(colour, px) darkens with depth below it."""
    h = frame.shape[0]
    yy = np.arange(h, dtype=np.float32)[:, None]
    m = np.clip(yy - yline[None, :] + 0.5, 0, 1)
    col = np.asarray(color, np.float32)
    if grad is not None:
        c2, dist = grad
        k = np.clip((yy - yline[None, :]) / dist, 0, 1)[..., None]
        col = col + (np.asarray(c2, np.float32) - col) * k
    a = (m * alpha)[..., None]
    frame[:] = frame * (1 - a) + col * a
    return frame


def grain(frame, t, amount=4.0):
    rng = np.random.default_rng(int(t * 30) % 997)
    n = rng.standard_normal((H // 2, W // 2)).astype(np.float32)
    n = np.repeat(np.repeat(n, 2, 0), 2, 1)
    return frame + n[..., None] * amount


def finish(frame, t):
    return np.clip(grain(frame, t), 0, 255)


# ================================================================ camera and vector drawing

def stage_cam(z=1.0, cx=W / 2, cy=H / 2, sw=W, sh=H):
    """Camera onto a stage of sw x sh units: a W/z x H/z window centred at (cx, cy), clamped inside."""
    ww, wh = W / z, H / z
    return (clamp(cx - ww / 2, 0, max(0, sw - ww)), clamp(cy - wh / 2, 0, max(0, sh - wh)), z)


def to_scr(cam, x, y):
    return (x - cam[0]) * cam[2], (y - cam[1]) * cam[2]


def crop_bg(bg, cam, scale=1.0):
    """The camera's view of a cached background (rendered at `scale` x stage units)."""
    x0, y0, z = cam
    im = bg if isinstance(bg, Image.Image) else Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8))
    box = (x0 * scale, y0 * scale, (x0 + W / z) * scale, (y0 + H / z) * scale)
    return np.asarray(im.resize((W, H), Image.BICUBIC, box=box), np.float32).copy()


class Pen:
    """Draws on a supersampled L mask whose top-left is (ox, oy) on screen; coordinates in stage units."""

    def __init__(self, d, ox, oy, ss, cam):
        self.d, self.ox, self.oy, self.ss = d, ox, oy, ss
        self.cx0, self.cy0, self.z = cam
        self.k = ss * self.z

    def P(self, x, y):
        return (((x - self.cx0) * self.z - self.ox) * self.ss, ((y - self.cy0) * self.z - self.oy) * self.ss)

    def poly(self, pts, fill=255):
        if len(pts) >= 3:
            self.d.polygon([self.P(*p) for p in pts], fill=fill)

    def ellipse(self, cx, cy, rx, ry, fill=255):
        x, y = self.P(cx, cy)
        self.d.ellipse((x - rx * self.k, y - ry * self.k, x + rx * self.k, y + ry * self.k), fill=fill)

    def circle(self, cx, cy, r, fill=255):
        self.ellipse(cx, cy, r, r, fill)

    def line(self, pts, w, fill=255):
        self.d.line([self.P(*p) for p in pts], fill=fill, width=max(1, int(w * self.k)), joint="curve")
        for p in (pts[0], pts[-1]):
            self.circle(p[0], p[1], w / 2, fill)

    def capsule(self, p0, p1, r0, r1, fill=255):
        (x0, y0), (x1, y1) = p0, p1
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy) or 1e-6
        nx, ny = -dy / L, dx / L
        self.poly([(x0 + nx * r0, y0 + ny * r0), (x1 + nx * r1, y1 + ny * r1),
                   (x1 - nx * r1, y1 - ny * r1), (x0 - nx * r0, y0 - ny * r0)], fill)
        self.circle(x0, y0, r0, fill)
        self.circle(x1, y1, r1, fill)

    def spline(self, pts, fill=255, n=8):
        """Closed Catmull-Rom spline through pts: smooth organic outlines (torsos, rocks)."""
        out = []
        m = len(pts)
        for i in range(m):
            p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % m], pts[(i + 2) % m]
            for j in range(n):
                u = j / n
                u2, u3 = u * u, u * u * u
                out.append(tuple(0.5 * ((2 * p1[c]) + (-p0[c] + p2[c]) * u + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * u2
                                        + (-p0[c] + 3 * p1[c] - 3 * p2[c] + p3[c]) * u3) for c in (0, 1)))
        self.poly(out, fill)

    def curve(self, pts_ctrl, w0, w1=None, n=20, fill=255, upto=1.0):
        """Tapered cubic bezier; upto < 1 draws only the first part (growing vines, pouring streams)."""
        p0, p1, p2, p3 = pts_ctrl
        w1 = w0 if w1 is None else w1
        pts = []
        for i in range(n + 1):
            u = i / n * upto
            a, b, c, e = (1 - u) ** 3, 3 * (1 - u) ** 2 * u, 3 * (1 - u) * u ** 2, u ** 3
            pts.append((a * p0[0] + b * p1[0] + c * p2[0] + e * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + e * p3[1]))
        for i in range(n):
            self.capsule(pts[i], pts[i + 1], lerp(w0, w1, i / n * upto) / 2, lerp(w0, w1, (i + 1) / n * upto) / 2, fill)
        return pts


def draw_layer(frame, cam, bbox, fn, color, alpha=1.0, rim=None, rim_dir=(0, -1), rim_w=3.0, ss=3, glow=None, soft=0.0):
    """Rasterise fn(pen) inside a stage bbox and paint it in `color` (rgb, or f(sx0,sy0,sx1,sy1) -> array).
    rim: colour of a lit edge on the side facing rim_dir; glow: (rgb, blur px, amount) light around it."""
    x0, y0 = to_scr(cam, bbox[0], bbox[1])
    x1, y1 = to_scr(cam, bbox[2], bbox[3])
    pad = int(rim_w * 2 + (glow[1] * 2 if glow else 0) + 4)
    sx0, sy0 = int(max(0, math.floor(x0) - pad)), int(max(0, math.floor(y0) - pad))
    sx1, sy1 = int(min(W, math.ceil(x1) + pad)), int(min(H, math.ceil(y1) + pad))
    if sx0 >= sx1 or sy0 >= sy1:
        return frame
    m = Image.new("L", ((sx1 - sx0) * ss, (sy1 - sy0) * ss), 0)
    fn(Pen(ImageDraw.Draw(m), sx0, sy0, ss, cam))
    m = m.reduce(ss)
    if soft:
        m = m.filter(ImageFilter.GaussianBlur(soft))
    mask = np.asarray(m, np.float32) / 255.0
    if mask.max() == 0:
        return frame
    region = frame[sy0:sy1, sx0:sx1]
    if glow is not None:
        gcol, grad, gamt = glow
        g = np.asarray(m.filter(ImageFilter.GaussianBlur(grad)), np.float32) / 255.0
        region += (g * (1 - mask))[..., None] * np.asarray(gcol, np.float32) * gamt
    col = color(sx0, sy0, sx1, sy1) if callable(color) else np.asarray(color, np.float32)
    a = (mask * alpha)[..., None]
    region[:] = region * (1 - a) + col * a
    if rim is not None:
        dx, dy = rim_dir
        n = math.hypot(dx, dy) or 1
        shifted = np.roll(mask, shift=(int(round(-dy / n * rim_w)), int(round(-dx / n * rim_w))), axis=(0, 1))
        edge = np.clip(mask - shifted, 0, 1)
        edge = np.asarray(Image.fromarray((edge * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7)),
                          np.float32) / 255.0
        region += (edge * alpha)[..., None] * (np.asarray(rim, np.float32) - region) * 0.85
    return frame


# ================================================================ figures

def figure(pen, x, y, h, pose):
    """A figure with feet at (x, y) and height h (top of the head; a crown adds to it).

    pose: view 'front'|'side'; face +1 right / -1 left (side view); build 'heroic'|'lean'|'elder';
    arms [(shoulder_deg, elbow_deg)] x2 (0 = hanging; + = forward in side view / outward in front view);
    legs [(hip_deg, knee_deg)] x2; lean_deg; seated 'throne'; crown, bun, curls, ears, dhoti;
    items {sword|pichhi|kamandal: arm index}."""
    view, f, build = pose.get("view", "front"), pose.get("face", 1), pose.get("build", "lean")
    seated = pose.get("seated")
    k = {"heroic": 1.1, "lean": 1.0, "elder": 0.95}[build]
    hip_y = y - (0.5 if not seated else 0.3) * h
    lean = math.radians(pose.get("lean_deg", 0)) * (f if view == "side" else 0)

    def T(px, py):  # torso point relative to the hip centre, leaning about the hips
        return (x + px * math.cos(lean) - py * math.sin(lean), hip_y + px * math.sin(lean) + py * math.cos(lean))

    head_r = 0.058 * h
    sh_y = -0.31 * h        # shoulder line, from the hips
    head_y = -0.44 * h      # head centre
    sh_half = 0.118 * h * k
    waist_half, hip_half = 0.062 * h * k, 0.074 * h

    # ---- legs (behind the torso)
    legs = pose.get("legs", [(0, 0), (0, 0)])
    thigh, shin = 0.245 * h, 0.235 * h
    for i, (hd, kd) in enumerate(legs):
        if view == "front":
            side = -1 if i == 0 else 1
            hx = x + side * hip_half * 0.62
            a1 = math.radians(hd) * side
            a2 = a1 + math.radians(kd) * side
        else:
            side = f
            hx = x
            a1 = math.radians(hd) * f
            a2 = a1 - math.radians(kd) * f
        hy = hip_y
        kx, ky = hx + math.sin(a1) * thigh, hy + math.cos(a1) * thigh
        if seated == "throne":
            if view == "front":
                kx, ky = hx + side * 0.03 * h, hy - 0.005 * h
            else:
                kx, ky = hx + f * thigh * 0.95, hy - 0.01 * h
            a2 = 0.0
        ax, ay = kx + math.sin(a2) * shin, ky + math.cos(a2) * shin
        cloth = 1.18 if pose.get("dhoti") else 1.0
        tr = (0.05 if view == "front" else 0.058) * h * k * cloth
        pen.capsule((hx, hy), (kx, ky), tr, 0.036 * h * cloth)
        cx_, cy_ = lerp(kx, ax, 0.3), lerp(ky, ay, 0.3)
        pen.capsule((kx, ky), (cx_, cy_), 0.036 * h, 0.04 * h * k)
        pen.capsule((cx_, cy_), (ax, ay), 0.04 * h * k, 0.021 * h)
        if view == "front":
            pen.ellipse(ax + side * 0.008 * h, ay + 0.012 * h, 0.028 * h, 0.016 * h)
        else:
            pen.poly([(ax - f * 0.022 * h, ay - 0.012 * h), (ax + f * 0.075 * h, ay + 0.012 * h),
                      (ax + f * 0.072 * h, ay + 0.024 * h), (ax - f * 0.026 * h, ay + 0.024 * h)])

    # ---- torso: a smooth outline through anatomical landmarks (fractions of h; y up from the hips)
    if view == "front":
        q = [(-0.03, 0.335), (-0.085, 0.322), (-sh_half / h, 0.3), (-sh_half / h - 0.008, 0.27), (-0.1 * k, 0.2),
             (-0.078 * k, 0.12), (-waist_half / h, 0.07), (-hip_half / h, 0.0), (-0.05, -0.04), (0.0, -0.035),
             (0.05, -0.04), (hip_half / h, 0.0), (waist_half / h, 0.07), (0.078 * k, 0.12), (0.1 * k, 0.2),
             (sh_half / h + 0.008, 0.27), (sh_half / h, 0.3), (0.085, 0.322), (0.03, 0.335)]
        pen.spline([T(a * h, -b * h) for a, b in q])
    else:
        q = [(-0.022, 0.36), (-0.055, 0.31), (-0.06, 0.22), (-0.048, 0.12), (-0.045, 0.06), (-0.068, 0.0),
             (-0.055, -0.045), (0.0, -0.03), (0.045, -0.02), (0.054, 0.06), (0.047, 0.11), (0.055 * k, 0.17),
             (0.07 * k, 0.24), (0.06 * k, 0.3), (0.035, 0.345), (0.02, 0.37)]
        pen.spline([T(a * h * f, -b * h) for a, b in q])
        if build == "elder":
            pen.ellipse(*T(-0.04 * h * f, -0.29 * h), 0.042 * h, 0.05 * h)

    # ---- dhoti: a short wrap at the hips with a hanging front pleat and sash ends
    if pose.get("dhoti") and not seated:
        if view == "front":
            pen.poly([T(-waist_half * 1.15, -0.075 * h), T(waist_half * 1.15, -0.075 * h), T(hip_half * 1.25, 0.06 * h),
                      T(hip_half * 1.1, 0.13 * h), T(-hip_half * 1.1, 0.13 * h), T(-hip_half * 1.25, 0.06 * h)])
            pen.poly([T(-0.022 * h, 0.02 * h), T(0.022 * h, 0.02 * h), T(0.03 * h, 0.27 * h), T(-0.03 * h, 0.27 * h)])
        else:
            pen.poly([T(-0.068 * h * f, -0.07 * h), T(0.062 * h * f, -0.07 * h), T(0.075 * h * f, 0.1 * h),
                      T(-0.075 * h * f, 0.1 * h)])
            pen.poly([T(0.03 * h * f, 0.05 * h), T(0.07 * h * f, 0.05 * h), T(0.06 * h * f, 0.24 * h), T(0.035 * h * f, 0.24 * h)])
    elif pose.get("dhoti") and seated == "throne":
        if view == "front":
            pen.poly([T(-waist_half * 1.2, -0.07 * h), T(waist_half * 1.2, -0.07 * h), T(0.12 * h, 0.03 * h),
                      T(0.1 * h, 0.2 * h), T(-0.1 * h, 0.2 * h), T(-0.12 * h, 0.03 * h)])

    # ---- arms
    arms = pose.get("arms", [(6, 0), (6, 0)])
    upper, fore = 0.168 * h, 0.15 * h
    hands = []
    for i, (sd, ed) in enumerate(arms):
        if view == "front":
            side = -1 if i == 0 else 1
            sx, sy = T(side * (sh_half - 0.026 * h), sh_y + 0.03 * h)
            a1 = math.radians(sd) * side
            a2 = a1 + math.radians(ed) * side
        else:
            sx, sy = T(-0.004 * h * f, sh_y + 0.03 * h)
            a1 = math.radians(sd) * f + lean
            a2 = a1 + math.radians(ed) * f
        ex, ey = sx + math.sin(a1) * upper, sy + math.cos(a1) * upper
        wx, wy = ex + math.sin(a2) * fore, ey + math.cos(a2) * fore
        bx, by = lerp(sx, ex, 0.4), lerp(sy, ey, 0.4)
        pen.capsule((sx, sy), (bx, by), 0.04 * h * k, 0.038 * h * k)
        pen.capsule((bx, by), (ex, ey), 0.038 * h * k, 0.027 * h)
        mx, my = lerp(ex, wx, 0.3), lerp(ey, wy, 0.3)
        pen.capsule((ex, ey), (mx, my), 0.027 * h, 0.03 * h * k)
        pen.capsule((mx, my), (wx, wy), 0.03 * h * k, 0.019 * h)
        hx, hy = wx + math.sin(a2) * 0.03 * h, wy + math.cos(a2) * 0.03 * h
        pen.ellipse(hx, hy, 0.023 * h, 0.03 * h)
        hands.append((hx, hy, a2))

    # ---- neck and head
    hxc, hyc = T((0.014 * h * f) if view == "side" else 0, head_y)
    if view == "front":
        pen.poly([T(-0.026 * h, sh_y - 0.06 * h), T(0.026 * h, sh_y - 0.06 * h), T(sh_half * 0.62, sh_y + 0.004 * h),
                  T(-sh_half * 0.62, sh_y + 0.004 * h)])
        pen.capsule(T(0, sh_y), (hxc, hyc), 0.028 * h, 0.026 * h)
        pen.ellipse(hxc, hyc + 0.004 * h, head_r * 0.82, head_r)
    else:
        pen.capsule(T(0, sh_y), (hxc - f * 0.004 * h, hyc + 0.02 * h), 0.028 * h, 0.026 * h)
        pen.ellipse(hxc, hyc, head_r * 0.92, head_r)
        pen.poly([(hxc + f * head_r * 0.8, hyc - 0.014 * h), (hxc + f * (head_r * 0.92 + 0.013 * h), hyc + 0.01 * h),
                  (hxc + f * head_r * 0.78, hyc + 0.018 * h)])
        pen.ellipse(hxc + f * head_r * 0.42, hyc + head_r * 0.72, head_r * 0.5, head_r * 0.36)
    if pose.get("ears"):
        for s_ in (-1, 1):
            pen.ellipse(hxc + s_ * head_r * 0.8, hyc + 0.022 * h, 0.011 * h, 0.04 * h)
    if pose.get("curls"):
        for j in range(9):
            a = math.pi * (0.06 + 0.88 * j / 8)
            pen.circle(hxc - math.cos(a) * head_r * 0.7, hyc - head_r * 0.42 - math.sin(a) * head_r * 0.5, 0.016 * h)
    if pose.get("bun"):
        bx = hxc - f * head_r * 0.55 if view == "side" else hxc
        pen.ellipse(bx, hyc - head_r * 1.02, 0.026 * h, 0.022 * h)
    if pose.get("crown"):  # mukut: a band with a tall central point and two lower ones
        top = hyc - head_r * 0.62
        if view == "front":
            cw = head_r * 0.92
            pen.poly([(hxc - cw, top + 0.016 * h), (hxc - cw * 1.04, top - 0.022 * h), (hxc - cw * 0.55, top - 0.05 * h),
                      (hxc - cw * 0.32, top - 0.03 * h), (hxc, top - 0.09 * h), (hxc + cw * 0.32, top - 0.03 * h),
                      (hxc + cw * 0.55, top - 0.05 * h), (hxc + cw * 1.04, top - 0.022 * h), (hxc + cw, top + 0.016 * h)])
            pen.circle(hxc, top - 0.096 * h, 0.009 * h)
        else:
            pen.poly([(hxc - f * head_r * 0.95, top + 0.02 * h), (hxc - f * head_r * 0.8, top - 0.035 * h),
                      (hxc - f * head_r * 0.15, top - 0.055 * h), (hxc + f * head_r * 0.3, top - 0.085 * h),
                      (hxc + f * head_r * 0.55, top - 0.03 * h), (hxc + f * head_r * 0.9, top + 0.02 * h)])
            pen.circle(hxc + f * head_r * 0.3, top - 0.092 * h, 0.008 * h)

    items = pose.get("items", {})
    if "sword" in items:
        hx, hy, a2 = hands[items["sword"]]
        ang = a2 + math.radians(pose.get("sword_deg", 0))
        L = 0.3 * h
        dx, dy = math.sin(ang), math.cos(ang)
        pen.capsule((hx - dx * 0.02 * h, hy - dy * 0.02 * h), (hx + dx * 0.05 * h, hy + dy * 0.05 * h), 0.007 * h, 0.007 * h)
        pen.capsule((hx + dy * 0.035 * h, hy - dx * 0.035 * h), (hx - dy * 0.035 * h, hy + dx * 0.035 * h), 0.007 * h, 0.007 * h)
        pen.poly([(hx + dx * 0.05 * h + dy * 0.012 * h, hy + dy * 0.05 * h - dx * 0.012 * h), (hx + dx * L, hy + dy * L),
                  (hx + dx * 0.05 * h - dy * 0.012 * h, hy + dy * 0.05 * h + dx * 0.012 * h)])
    if "pichhi" in items:
        hx, hy, _ = hands[items["pichhi"]]
        tip = (hx + f * 0.04 * h, hy - 0.1 * h)
        pen.capsule((hx, hy), tip, 0.006 * h, 0.006 * h)
        for j in range(9):
            a = math.radians(-70 + j * 17.5)
            pen.ellipse(tip[0] + math.sin(a) * 0.04 * h * f, tip[1] - math.cos(a) * 0.04 * h, 0.016 * h, 0.027 * h)
    if "kamandal" in items:
        hx, hy, _ = hands[items["kamandal"]]
        pen.capsule((hx, hy), (hx, hy + 0.028 * h), 0.006 * h, 0.006 * h)
        pen.ellipse(hx, hy + 0.06 * h, 0.038 * h, 0.034 * h)
        pen.capsule((hx + f * 0.028 * h, hy + 0.05 * h), (hx + f * 0.068 * h, hy + 0.026 * h), 0.007 * h, 0.005 * h)
    return hands


def figure_bbox(x, y, h, extra=0.4):
    return (x - h * (0.45 + extra), y - h * 1.2, x + h * (0.45 + extra), y + h * 0.06)


def walk(phase, amp=17):
    """Leg and arm angles of a walk cycle."""
    s = math.sin(phase)
    return dict(legs=[(amp * s, max(0, -s) * 26 + 5), (-amp * s, max(0, s) * 26 + 5)],
                arms=[(-amp * 0.9 * s, -12), (amp * 0.9 * s, -12)])


# ================================================================ landscape pieces

SUNSET = [(0.0, (52, 16, 30)), (0.32, (140, 44, 40)), (0.52, (226, 112, 52)), (0.62, (252, 178, 92)),
          (0.7, (255, 216, 150)), (1.0, (255, 226, 170))]
DAWN = [(0.0, (40, 30, 62)), (0.35, (120, 70, 96)), (0.55, (232, 140, 110)), (0.62, (255, 196, 140)),
        (0.7, (255, 226, 180)), (1.0, (255, 232, 190))]
NIGHT = [(0.0, (8, 10, 30)), (0.35, (18, 22, 56)), (0.55, (40, 36, 82)), (0.62, (70, 50, 96)),
         (0.7, (96, 64, 104)), (1.0, (110, 72, 110))]
DAY = [(0.0, (110, 140, 180)), (0.35, (190, 192, 196)), (0.55, (246, 214, 160)), (0.62, (255, 226, 176)),
       (0.7, (255, 236, 196)), (1.0, (255, 238, 200))]


def sky(stops, sun=None, sun_r=70, sun_glow=900, rays_amt=0.0, ray_phase=0.0):
    f = vgrad(stops)
    if sun is not None:
        sx, sy = sun
        add_glow(f, sx, sy, sun_glow, (255, 170, 80), 0.55, 1.8)
        add_glow(f, sx, sy, sun_glow * 0.35, (255, 220, 160), 0.7, 1.6)
        add_glow(f, sx, sy, sun_r * 1.6, (255, 245, 220), 1.0, 0.8)
        if rays_amt:
            f = screen(f, rays(sx, sy, phase=ray_phase)[..., None] * np.array([255, 210, 140], np.float32), rays_amt)
    return f


@lru_cache(maxsize=16)
def streaks(h, w, seed, sx=14, sy=40):
    """Smooth, horizontally stretched noise for wispy clouds and rock stains (mean 0, std 1)."""
    rng = np.random.default_rng(seed)
    small = rng.random((max(3, h // sy), max(3, w // sx))).astype(np.float32)
    im = Image.fromarray((small * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(max(2, sy // 6))), np.float32)
    return (a - a.mean()) / (a.std() + 1e-6)


def clouds(frame, y0, y1, seed, color, amount=0.35, drift=0.0):
    h = y1 - y0
    n = streaks(h, frame.shape[1] + 400, seed, sx=60, sy=26)
    off = int(drift) % 400
    n = n[:, off:off + frame.shape[1]]
    m = np.clip(n * 0.45 - 0.15, 0, 1) ** 1.2 * amount
    band = np.sin(np.linspace(0, np.pi, h))[:, None]
    frame[y0:y1] += (m * band)[..., None] * (np.asarray(color, np.float32) - frame[y0:y1])
    return frame


def haze(frame, y, height, color, amount):
    yy = np.arange(frame.shape[0], dtype=np.float32)[:, None, None]
    g = np.exp(-((yy - y) / height) ** 2) * amount
    frame += g * (np.asarray(color, np.float32) - frame)
    return frame


def tree(pen, x, y, size, seed, kind="banyan"):
    """An organic tree silhouette: forked trunk, branching limbs, clustered foliage."""
    rng = np.random.default_rng(seed)
    trunk_h = size * rng.uniform(0.45, 0.6)
    top = (x + rng.uniform(-0.05, 0.05) * size, y - trunk_h)
    pen.capsule((x, y), top, size * 0.045, size * 0.03)
    pen.poly([(x - size * 0.09, y), (x + size * 0.09, y), (x + size * 0.03, y - size * 0.08), (x - size * 0.03, y - size * 0.08)])

    def branch(p, ang, length, width, depth):
        q = (p[0] + math.sin(ang) * length, p[1] - math.cos(ang) * length)
        pen.capsule(p, q, width, width * 0.65)
        if depth == 0:
            for _ in range(5):
                pen.ellipse(q[0] + rng.uniform(-1, 1) * size * 0.1, q[1] + rng.uniform(-1, 0.6) * size * 0.07,
                            size * rng.uniform(0.07, 0.13), size * rng.uniform(0.05, 0.09))
            return
        for _ in range(rng.integers(2, 4)):
            branch(q, ang + rng.uniform(-0.75, 0.75), length * rng.uniform(0.55, 0.75), width * 0.65, depth - 1)

    for a in (-0.7, -0.2, 0.3, 0.8):
        branch(top, a + rng.uniform(-0.15, 0.15), size * rng.uniform(0.22, 0.3), size * 0.028, 3)
    if kind == "banyan":  # hanging aerial roots
        for _ in range(6):
            rx_ = top[0] + rng.uniform(-0.4, 0.4) * size
            pen.line([(rx_, top[1] - size * 0.05), (rx_ + rng.uniform(-6, 6), y - rng.uniform(0, 0.2) * size)], size * 0.006)


def birds(frame, cam, t, seed, n=5, y=520, speed=60, size=14, color=SIL):
    rng = np.random.default_rng(seed)
    base = [(rng.uniform(-200, W), y + rng.uniform(-80, 80), rng.uniform(0.8, 1.2), rng.uniform(0, 6)) for _ in range(n)]

    def fn(pen):
        for bx, by, k, ph in base:
            x = bx + speed * k * t
            flap = math.sin(t * 9 * k + ph) * 0.6
            s = size * k
            pen.line([(x - s, by - s * flap), (x - s * 0.25, by), (x, by + s * 0.12), (x + s * 0.25, by), (x + s, by - s * flap)], 2.2)
    return draw_layer(frame, cam, (-300, y - 160, W + 800, y + 160), fn, color, alpha=0.85)


def particles(frame, cam, t, seed, n, region, vel, size, color, life=3.0, amount=0.8, gravity=0.0):
    """Drifting glowing particles (dust, embers, fireflies, chips) inside a stage region."""
    rng = np.random.default_rng(seed)
    x0, y0, x1, y1 = region
    for i in range(n):
        px, py = rng.uniform(x0, x1), rng.uniform(y0, y1)
        ph = rng.uniform(0, life)
        age = (t + ph) % life
        k = age / life
        x = px + vel[0] * age + 12 * math.sin(t * 1.3 + i)
        y = py + vel[1] * age + gravity * age * age
        sx, sy = to_scr(cam, x, y)
        add_glow(frame, sx, sy, size * cam[2] * rng.uniform(0.6, 1.4), color, amount * math.sin(math.pi * k), 1.6)
    return frame


# ================================================================ the statue (granite)

KAYOTSARGA = dict(view="front", build="heroic", arms=[(3, 2), (3, 2)], legs=[(1, 0), (1, 0)], curls=True, ears=True)


def rock_tex(h, w, base, light_from=-1, seed=5, streak=0.10):
    """Weathered granite: a smooth light-to-shadow ramp, broad tonal patches and vertical rain stains."""
    xs = np.linspace(-1, 1, w, dtype=np.float32)[None, :] * light_from
    shade = np.clip(1.02 - 0.42 * (xs + 1) / 2, 0.5, 1.05)
    patches = streaks(h, w, seed, sx=160, sy=120) * 0.025
    stains = streaks(h, w, seed + 1, sx=5, sy=260) * streak
    fine = noise2(h, w, 1.0, seed + 2) * 0.008
    return np.clip(np.asarray(base, np.float32)[None, None, :] * (shade + patches - np.abs(stains) * 0.6 + fine)[..., None], 0, 255)


def granite(sx0, sy0, sx1, sy1, light_from=-1, seed=4, base=(205, 192, 172)):
    """Granite colour for a region: lit side, shadow side, speckle."""
    h, w = sy1 - sy0, sx1 - sx0
    xs = np.linspace(-1, 1, w)[None, :] * light_from
    shade = np.clip(0.97 - 0.4 * (xs + 1) / 2, 0.55, 1.0)
    tex = noise2(h, w, 1.2, seed) * 0.045 + noise2(h, w, 6, seed + 1) * 0.05
    return np.clip(np.asarray(base, np.float32)[None, None, :] * (shade + tex)[..., None], 0, 255)


def draw_vines(pen, x, y, h, grow, seed=9, leaf=True):
    """Creepers spiralling up the legs and arms of a front-view standing figure; grow 0..1."""
    hip_y = y - 0.52 * h
    paths = []
    for side in (-1, 1):
        lx = x + side * 0.082 * h * 0.5
        paths.append([(lx + side * 0.035 * h * math.sin(j * 1.25 + side), y - j * 0.058 * h) for j in range(0, 10)])
    for side in (-1, 1):
        ax = x + side * (0.128 * 1.12 * h + 0.004 * h)
        paths.append([(ax + side * 0.024 * h * math.sin(j * 1.45), hip_y + 0.07 * h - j * 0.046 * h) for j in range(0, 9)])
    for path in paths:
        n = len(path) - 1
        reach = grow * n
        for i in range(n):
            if i >= reach:
                break
            u = min(1.0, reach - i)
            a, b = path[i], path[i + 1]
            end = (lerp(a[0], b[0], u), lerp(a[1], b[1], u))
            pen.capsule(a, end, 0.0075 * h, 0.0065 * h)
            if leaf and u > 0.5:
                s_ = 1 if i % 2 else -1
                g = min(1, (u - 0.5) * 2)
                pen.ellipse(end[0] + s_ * 0.024 * h, end[1] - 0.008 * h, 0.018 * h * g, 0.009 * h * g)
                pen.ellipse(end[0] - s_ * 0.016 * h, end[1] + 0.012 * h, 0.012 * h * g, 0.007 * h * g)


def statue(frame, cam, x, y, h, carve_y=None, light_from=-1, details=True, glow=None, base=(205, 192, 172)):
    """The Gommateshwara figure in granite, feet at (x, y), height h. carve_y: stage y below which it is not
    carved yet (only what is above shows)."""
    bb = figure_bbox(x, y, h, 0.0)

    def masked(fn):
        def g(pen):
            fn(pen)
            if carve_y is not None:
                pen.poly([(bb[0] - 60, carve_y), (bb[2] + 60, carve_y), (bb[2] + 60, bb[3] + 60), (bb[0] - 60, bb[3] + 60)], fill=0)
        return g

    draw_layer(frame, cam, bb, masked(lambda pen: figure(pen, x, y, h, KAYOTSARGA)),
               lambda a, b, c, d: granite(a, b, c, d, light_from, base=base), rim=(255, 236, 200),
               rim_dir=(light_from, -0.4), rim_w=2.5, glow=glow)
    if details:
        hxc, hyc = x, y - 0.52 * h - 0.395 * h
        rx = 0.046 * h

        def face(pen):
            for s_ in (-1, 1):
                pen.line([(hxc + s_ * rx * 0.62, hyc - 0.003 * h), (hxc + s_ * rx * 0.18, hyc + 0.001 * h)], 0.004 * h)
                pen.line([(hxc + s_ * rx * 0.72, hyc - 0.017 * h), (hxc + s_ * rx * 0.14, hyc - 0.021 * h)], 0.0032 * h)
            pen.line([(hxc + rx * 0.06, hyc - 0.012 * h), (hxc + rx * 0.12, hyc + 0.024 * h)], 0.0042 * h)
            pen.line([(hxc - rx * 0.28, hyc + 0.038 * h), (hxc + rx * 0.28, hyc + 0.038 * h)], 0.004 * h)
            for kk in (0.065, 0.078):
                pen.line([(hxc - rx * 0.48, hyc + kk * h), (hxc + rx * 0.48, hyc + kk * h)], 0.0024 * h)
            pen.circle(x, y - 0.52 * h - 0.065 * h, 0.006 * h)

        draw_layer(frame, cam, (hxc - rx * 2, hyc - 0.08 * h, hxc + rx * 2, y - 0.5 * h), masked(face), (88, 74, 64), alpha=0.7)
    return frame


# ================================================================ scenes

# ---------------------------------------------------------------- L10 / L13: penance with growing creepers

def sky_cycle(u):
    keys = [(0.0, DAY), (0.25, SUNSET), (0.5, NIGHT), (0.75, DAWN), (1.0, DAY)]
    for (ua, sa), (ub, sb) in zip(keys, keys[1:]):
        if ua <= u <= ub:
            return mix_stops(sa, sb, (u - ua) / (ub - ua))
    return DAY


@lru_cache(maxsize=2)
def _forest_masks():
    """Tree and hill masks of the penance clearing (stage size), drawn once."""
    out = {}
    m = Image.new("L", (W * 2, H * 2), 0)
    pen = Pen(ImageDraw.Draw(m), 0, 0, 2, (0, 0, 1))
    for tx, size, seed in ((60, 620, 1), (230, 470, 2), (900, 560, 3), (1060, 680, 4)):
        tree(pen, tx, 1470, size, seed)
    out["trees"] = np.asarray(m.reduce(2), np.float32) / 255
    return out


def scene_penance(t, dur, p):
    """Bahubali standing in kayotsarga on a rock while days and nights race past and creepers climb him."""
    u = t / dur
    cyc = (u * p.get("cycles", 1.0) + p.get("phase", 0.1)) % 1.0
    stops = sky_cycle(cyc)
    night = max(0.0, 1 - abs(cyc - 0.5) / 0.2)
    light = 0.3 + 0.7 * (1 - night)
    f = vgrad(stops)
    a = cyc * 2 * math.pi
    sx, sy = 540 - 560 * math.sin(a), 1250 - 820 * math.cos(a)
    if sy < 1250:
        add_glow(f, sx, sy, 800, (255, 170, 80), 0.5 * (1 - night), 1.8)
        add_glow(f, sx, sy, 75, (255, 240, 210), 1.0, 0.8)
    mx, my = 540 + 560 * math.sin(a), 1250 + 820 * math.cos(a)
    if my < 1250:
        add_glow(f, mx, my, 300, (170, 180, 255), 0.25, 2.0)
        add_glow(f, mx, my, 44, (235, 238, 255), 1.0, 0.6)
    if night > 0.02:
        rng = np.random.default_rng(3)
        for _ in range(160):
            x, y = rng.uniform(0, W), rng.uniform(0, 1150)
            add_glow(f, x, y, rng.uniform(2.5, 5), (255, 255, 255), night * (0.6 + 0.4 * math.sin(t * 3 + x)), 1.0)
    cam = stage_cam(lerp(1.0, 1.07, ease(u)), 540, 1150)
    land = SIL * (0.75 + 0.25 * light) + np.array([8, 8, 22], np.float32) * night
    horizon = np.array(stops[3][1], np.float32)
    for k, (base, amp, ck) in enumerate(((1230, 70, 0.35), (1310, 55, 0.6), (1420, 40, 0.85))):
        line = ridge(40 + k, W * 2, base, amp, period=650)
        xs = (np.arange(W) / cam[2] + cam[0]).astype(int).clip(0, W * 2 - 1)
        fill_below(f, (line[xs] - cam[1]) * cam[2], lerp(horizon, land, ck))
    f = haze(f, (1300 - cam[1]) * cam[2], 120, horizon, 0.25)
    trees = _forest_masks()["trees"]
    tim = Image.fromarray((trees * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC,
                                                                 box=(cam[0], cam[1], cam[0] + W / cam[2], cam[1] + H / cam[2]))
    tm = np.asarray(tim, np.float32)[..., None] / 255
    f = f * (1 - tm) + land * 0.95 * tm
    grow = lerp(p.get("vines_from", 0.05), p.get("vines_to", 0.95), ease(u))

    def rock(pen):
        pen.poly([(260, 1484), (380, 1470), (540, 1462), (700, 1468), (820, 1482), (900, 1540), (990, 1600),
                   (1000, 1650), (80, 1650), (120, 1590), (190, 1530)])
        pen.ellipse(330, 1500, 120, 40)
        pen.ellipse(760, 1505, 140, 46)
        g = 0.15 + 0.85 * grow  # anthill growing at his feet
        pen.poly([(470, 1478), (488, 1478 - 55 * g), (505, 1478 - 80 * g), (523, 1478 - 50 * g), (548, 1478 - 72 * g),
                  (570, 1478 - 40 * g), (610, 1478)])
    draw_layer(f, cam, (90, 1380, 990, 1650), rock, land, rim=RIM * light, rim_w=2)
    f[int((1640 - cam[1]) * cam[2]):] = land * 0.9
    fh = p.get("fig_h", 400)
    fig = dict(view="front", build="heroic", arms=[(3, 2), (3, 2)], legs=[(1, 0), (1, 0)], bun=True)
    draw_layer(f, cam, figure_bbox(540, 1478, fh), lambda pen: figure(pen, 540, 1478, fh, fig), land * 0.75,
               rim=RIM * light + np.array([70, 80, 130]) * night, rim_w=3, glow=((255, 190, 120), 18, 0.4 * light))
    draw_layer(f, cam, figure_bbox(540, 1478, fh), lambda pen: draw_vines(pen, 540, 1478, fh, grow),
               np.array([74, 100, 54], np.float32) * (0.45 + 0.55 * light), rim=np.array([210, 225, 130]) * light, rim_w=1.4)
    f = particles(f, cam, t, 12, 12, (0, 400, W, 1300), (14, 70), 5, (210, 160, 70), life=5, amount=0.7 * light)
    if night > 0.3:
        f = particles(f, cam, t, 13, 18, (100, 1100, 980, 1500), (5, -6), 4, (220, 255, 140), life=3, amount=night)
    if light > 0.6:
        f = birds(f, cam, t, 5, n=4, y=760, speed=90)
    return finish(f, t)


# ---------------------------------------------------------------- L13: renunciation (crown left on a rock)

@lru_cache(maxsize=2)
def _dusk_bg():
    S = 1.15
    w, h = int(W * S), int(H * S)
    f = vgrad([(0.0, (36, 20, 44)), (0.32, (104, 44, 70)), (0.5, (206, 96, 70)), (0.58, (250, 160, 90)),
               (0.64, (255, 200, 130)), (1.0, (255, 210, 150))], h, w)
    add_glow(f, 820 * S, 1150 * S, 1000 * S, (255, 150, 80), 0.6, 1.8)
    add_glow(f, 820 * S, 1150 * S, 90 * S, (255, 240, 210), 1.0, 0.8)
    clouds(f, int(300 * S), int(950 * S), 61, (90, 36, 60), 0.45)
    for k, (base, amp, col) in enumerate(((1180, 80, (150, 70, 80)), (1250, 60, (100, 40, 52)), (1340, 30, (60, 20, 26)))):
        fill_below(f, ridge(60 + k, w, base * S, amp * S, period=600 * S), col)
    m = Image.new("L", (w * 2, h * 2), 0)
    pen = Pen(ImageDraw.Draw(m), 0, 0, 2 * S, (0, 0, 1))
    for tx, size, seed in ((870, 360, 11), (980, 480, 12), (1080, 420, 13), (760, 300, 14)):
        tree(pen, tx, 1345, size, seed)
    tm = np.asarray(m.reduce(2), np.float32)[..., None] / 255
    f = f * (1 - tm) + np.array([48, 16, 22]) * tm
    haze(f, 1340 * S, 70 * S, (255, 160, 110), 0.25)
    return Image.fromarray(np.clip(f, 0, 255).astype(np.uint8))


def crown_shape(pen, x, y, s):
    """A royal crown (mukut) resting on its base at (x, y), size s."""
    pen.poly([(x - s * 0.5, y), (x + s * 0.5, y), (x + s * 0.46, y - s * 0.2), (x - s * 0.46, y - s * 0.2)])
    pts = [(x - s * 0.5, y - s * 0.18)]
    for j, hgt in enumerate((0.42, 0.62, 0.95, 0.62, 0.42)):
        cx_ = x - s * 0.4 + j * s * 0.2
        pts += [(cx_ - s * 0.07, y - s * 0.22), (cx_, y - s * hgt), (cx_ + s * 0.07, y - s * 0.22)]
    pts += [(x + s * 0.5, y - s * 0.18)]
    pen.poly(pts)
    pen.circle(x, y - s * 1.0, s * 0.05)


# ---------------------------------------------------------------- L07: Chamundaraya before the hill

@lru_cache(maxsize=2)
def _dawn_hill_bg():
    S = 1.15
    w, h = int(W * S), int(H * S)
    f = vgrad(DAWN, h, w)
    add_glow(f, 140 * S, 1050 * S, 900 * S, (255, 170, 110), 0.6, 1.8)
    add_glow(f, 140 * S, 1050 * S, 80 * S, (255, 240, 220), 1.0, 0.8)
    clouds(f, int(250 * S), int(800 * S), 71, (255, 190, 170), 0.3)
    fill_below(f, ridge(72, w, 1260 * S, 30 * S, period=500 * S), (160, 100, 110))
    # Vindhyagiri: a great granite dome with a huge boulder on top, lit from the left
    xs = np.arange(w, dtype=np.float32) / S
    dome = 1290 - 520 * np.exp(-np.abs((xs - 640) / 340) ** 2.3)
    m = np.clip(np.arange(h, dtype=np.float32)[:, None] / S - dome[None, :], 0, 1)
    rock = rock_tex(h, w, (176, 128, 118), light_from=-1, seed=73, streak=0.14)
    f = f * (1 - m[..., None]) + rock * m[..., None]
    bm = Image.new("L", (w, h), 0)  # the boulder that will become the statue
    pen = Pen(ImageDraw.Draw(bm), 0, 0, 1, (0, 0, S))
    pen.spline([(548, 830), (536, 735), (548, 640), (582, 548), (640, 502), (706, 514), (750, 580),
                (768, 676), (762, 770), (748, 830)])
    bm = np.asarray(bm.filter(ImageFilter.GaussianBlur(2)), np.float32)[..., None] / 255
    xb = np.clip((np.arange(w, dtype=np.float32) / S - 540) / 228, 0, 1)[None, :, None]
    brock = rock_tex(h, w, (206, 166, 150), light_from=-1, seed=76, streak=0.12) * np.clip(1.15 - 0.6 * xb, 0.5, 1.15)
    f = f * (1 - bm) + brock * bm
    fill_below(f, ridge(74, w, 1480 * S, 26 * S, period=400 * S), (52, 22, 30), grad=((22, 8, 12), 300 * S))
    haze(f, 1300 * S, 90 * S, (255, 200, 170), 0.25)
    return Image.fromarray(np.clip(f, 0, 255).astype(np.uint8))


def flag(pen, x, y, h, t, emblem=False):
    pen.capsule((x, y), (x, y - h), 5, 4)
    pts_top, pts_bot = [], []
    for j in range(9):
        k = j / 8
        wv = math.sin(t * 5 - k * 4) * 14 * k
        pts_top.append((x + k * 190, y - h + 6 + wv))
        pts_bot.append((x + k * 190, y - h + 110 + wv + k * 8))
    pen.poly(pts_top + pts_bot[::-1])


# ---------------------------------------------------------------- L11: Rishabhdev and his sons, as a family tree

def medallion(frame, cam, cx, cy, r, pop, icon):
    """A gold-rimmed maroon medallion that pops in (pop 0..1), with an icon drawn in gold inside."""
    if pop <= 0:
        return frame
    s = gfx.ease_out_back(clamp(pop))
    rr = r * s
    add_glow(frame, *to_scr(cam, cx, cy), rr * 2.0 * cam[2], (255, 190, 100), 0.45 * clamp(pop * 2), 1.8)
    gold = lambda a, b, c, d: vgrad([(0, (255, 236, 170)), (0.5, (222, 158, 52)), (1, (150, 90, 24))], d - b, c - a)
    draw_layer(frame, cam, (cx - rr, cy - rr, cx + rr, cy + rr), lambda pen: pen.circle(cx, cy, rr), gold)
    draw_layer(frame, cam, (cx - rr, cy - rr, cx + rr, cy + rr), lambda pen: pen.circle(cx, cy, rr * 0.9),
               lambda a, b, c, d: vgrad([(0, (126, 24, 32)), (1, (58, 8, 14))], d - b, c - a))
    draw_layer(frame, cam, (cx - rr, cy - rr, cx + rr, cy + rr),
               lambda pen: (pen.circle(cx, cy, rr * 0.84), pen.circle(cx, cy, rr * 0.81, fill=0)), (236, 180, 80))
    for j in range(24):  # beads around the rim
        a = j / 24 * 2 * math.pi
        draw_layer(frame, cam, (cx - rr, cy - rr, cx + rr, cy + rr),
                   lambda pen, a=a: pen.circle(cx + math.cos(a) * rr * 0.95, cy + math.sin(a) * rr * 0.95, rr * 0.025),
                   (255, 240, 190))
    draw_layer(frame, cam, (cx - rr, cy - rr, cx + rr, cy + rr), lambda pen: icon(pen, cx, cy, rr * 0.8), gold,
               rim=(255, 250, 220), rim_w=1.5)
    return frame


def icon_tirthankara(pen, cx, cy, r):
    """A seated Tirthankara in meditation (padmasana) under a halo ring."""
    pen.circle(cx, cy - r * 0.42, r * 0.3)
    pen.circle(cx, cy - r * 0.42, r * 0.26, fill=0)
    pen.circle(cx, cy - r * 0.42, r * 0.17)                         # head
    pen.capsule((cx, cy - r * 0.3), (cx, cy - r * 0.2), r * 0.07, r * 0.07)
    pen.spline([(cx - r * 0.3, cy - r * 0.18), (cx + r * 0.3, cy - r * 0.18), (cx + r * 0.36, cy - r * 0.05),
                (cx + r * 0.26, cy + r * 0.22), (cx - r * 0.26, cy + r * 0.22), (cx - r * 0.36, cy - r * 0.05)])
    pen.ellipse(cx, cy + r * 0.34, r * 0.6, r * 0.17)                # crossed legs
    pen.ellipse(cx, cy + r * 0.27, r * 0.2, r * 0.09, fill=0)         # hands resting in the lap
    pen.ellipse(cx, cy + r * 0.27, r * 0.15, r * 0.06)


def icon_chakravarti(pen, cx, cy, r):
    """Bharat Chakravarti: a crown in front of the chakra wheel."""
    pen.circle(cx, cy - r * 0.08, r * 0.62)
    pen.circle(cx, cy - r * 0.08, r * 0.54, fill=0)
    for j in range(12):
        a = j * math.pi / 6
        pen.capsule((cx + math.cos(a) * r * 0.2, cy - r * 0.08 + math.sin(a) * r * 0.2),
                    (cx + math.cos(a) * r * 0.56, cy - r * 0.08 + math.sin(a) * r * 0.56), r * 0.025, r * 0.02)
    pen.circle(cx, cy - r * 0.08, r * 0.14)
    crown_shape(pen, cx, cy + r * 0.62, r * 0.75)


def icon_bahubali(pen, cx, cy, r):
    """Bahubali standing in kayotsarga, creepers on his legs."""
    figure(pen, cx, cy + r * 0.78, r * 1.5, dict(view="front", build="heroic", arms=[(3, 2), (3, 2)], legs=[(1, 0), (1, 0)],
                                                curls=True, ears=True))
    for s_ in (-1, 1):
        pen.curve([(cx + s_ * r * 0.18, cy + r * 0.78), (cx + s_ * r * 0.02, cy + r * 0.5), (cx + s_ * r * 0.2, cy + r * 0.3),
                   (cx + s_ * r * 0.05, cy + r * 0.1)], r * 0.035, r * 0.02, n=12, fill=0)


TREE_TOP, TREE_L, TREE_R = (540, 600), (290, 1210), (790, 1210)


def scene_family(t, dur, p):
    """Rishabhdev, the first Tirthankara, and his two sons: Bharat Chakravarti and Bahubali, the younger.
    Medallions and gold lines draw in one after another. The names come from banners in the plan:
    under the top medallion at y 800 and under the two sons at y 1420 (x 290 and 790)."""
    f = vgrad([(0.0, (34, 8, 14)), (0.5, (78, 18, 24)), (1.0, (28, 6, 10))])
    cam = stage_cam(lerp(1.0, 1.04, ease(t / dur)), 540, 960)
    cx, cy = to_scr(cam, 540, 960)
    # faint mandala behind everything
    def mandala(pen):
        for k_ in range(3):
            r = 280 + k_ * 170
            pen.circle(540, 960, r)
            pen.circle(540, 960, r - 3, fill=0)
        for j in range(32):
            a = j / 32 * 2 * math.pi + t * 0.05
            pen.ellipse(540 + math.cos(a) * 520, 960 + math.sin(a) * 520, 26, 26)
    draw_layer(f, cam, (0, 300, W, 1620), mandala, (120, 50, 40), alpha=0.35)
    f = screen(f, rays(cx, cy, n=24, phase=t * 0.1, spread=0.35)[..., None] * np.array([255, 190, 110], np.float32), 0.2)
    p_top = seg(t, 0.0, 0.6)
    line = seg(t, 0.7, 1.5)
    p_l, p_r = seg(t, 1.4, 1.9), seg(t, 1.9, 2.4)
    bro = seg(t, 2.6, 3.3)

    def branches(pen):
        tx, ty = TREE_TOP
        mid_y = 905
        for (bx, by) in (TREE_L, TREE_R):
            k = line
            pts = [(tx, ty + 170), (tx, mid_y), (bx, mid_y), (bx, by - 150)]
            total = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))
            dist = total * k
            for a, b in zip(pts, pts[1:]):
                L = math.hypot(b[0] - a[0], b[1] - a[1])
                if dist <= 0:
                    break
                u = min(1.0, dist / L)
                pen.line([a, (lerp(a[0], b[0], u), lerp(a[1], b[1], u))], 7)
                dist -= L
    draw_layer(f, cam, (200, 760, 880, 1080), branches, (236, 184, 86), glow=((255, 200, 110), 8, 0.6))
    if bro > 0:  # brothers' link: a dotted line between the sons
        def link(pen):
            n = int(16 * bro)
            for j in range(n):
                x = lerp(TREE_L[0] + 140, TREE_R[0] - 140, j / 15)
                pen.circle(x, TREE_L[1], 5)
        draw_layer(f, cam, (420, 1190, 660, 1230), link, (255, 214, 140))
    medallion(f, cam, *TREE_TOP, 170, p_top, icon_tirthankara)
    medallion(f, cam, *TREE_L, 140, p_l, icon_chakravarti)
    medallion(f, cam, *TREE_R, 140, p_r, icon_bahubali)
    f = particles(f, cam, t, 141, 30, (0, 300, W, 1700), (4, -16), 5, (255, 210, 140), life=4, amount=0.55)
    return finish(f, t)


# ---------------------------------------------------------------- L12: the conflict, Bharat's chakra

@lru_cache(maxsize=2)
def _plain_bg():
    S = 1.15
    w, h = int(W * S), int(H * S)
    f = vgrad([(0.0, (40, 12, 22)), (0.3, (120, 38, 36)), (0.5, (214, 96, 46)), (0.58, (250, 168, 86)),
               (0.64, (255, 210, 140)), (1.0, (255, 220, 160))], h, w)
    add_glow(f, 540 * S, 1210 * S, 1100 * S, (255, 160, 70), 0.6, 1.8)
    add_glow(f, 540 * S, 1210 * S, 110 * S, (255, 240, 210), 1.0, 0.8)
    clouds(f, int(250 * S), int(950 * S), 21, (80, 24, 30), 0.6)
    fill_below(f, ridge(51, w, 1262 * S, 18 * S, period=500 * S), (150, 62, 46))
    m = Image.new("L", (w * 2, h * 2), 0)  # two armies waiting on the horizon
    d = ImageDraw.Draw(m)
    rng = np.random.default_rng(8)
    q = 2 * S
    for side in (-1, 1):
        for _ in range(170):
            x = (540 + side * rng.uniform(190, 620)) * q
            y = (1296 + rng.uniform(-6, 22)) * q
            hh = rng.uniform(26, 44) * q
            d.rectangle((x - 3 * q, y - hh, x + 3 * q, y), fill=255)
            d.ellipse((x - 8 * q, y - hh * 0.95, x + 8 * q, y - hh * 0.6), fill=255)
            d.line((x, y - hh, x + side * rng.uniform(-6, 6) * q, y - hh - rng.uniform(40, 70) * q), fill=255, width=int(2.2 * q))
            if rng.random() < 0.07:
                top = y - hh - 78 * q
                d.line((x, y - hh, x, top), fill=255, width=int(3 * q))
                d.polygon([(x, top), (x - side * 44 * q, top + 14 * q), (x, top + 28 * q)], fill=255)
    army = np.asarray(m.reduce(2), np.float32)[..., None] / 255
    f = f * (1 - army) + np.array([60, 18, 18]) * army
    fill_below(f, ridge(52, w, 1334 * S, 12 * S, period=800 * S), (70, 24, 20), grad=((22, 7, 9), 500 * S))
    haze(f, 1304 * S, 60 * S, (255, 170, 100), 0.3)
    return Image.fromarray(np.clip(f, 0, 255).astype(np.uint8))


def draw_chakra(f, cam, x, y, r, t):
    add_glow(f, *to_scr(cam, x, y), r * 3.2 * cam[2], (255, 190, 90), 0.95, 1.6)

    def wheel(pen):
        pen.circle(x, y, r)
        pen.circle(x, y, r * 0.78, fill=0)
        for j in range(12):
            a = t * 7 + j * math.pi / 6
            c, s_ = math.cos(a), math.sin(a)
            pen.capsule((x, y), (x + c * r * 0.82, y + s_ * r * 0.82), r * 0.055, r * 0.04)
            pen.poly([(x + math.cos(a - 0.14) * r * 0.97, y + math.sin(a - 0.14) * r * 0.97),
                      (x + math.cos(a + 0.2) * r * 1.3, y + math.sin(a + 0.2) * r * 1.3),
                      (x + math.cos(a + 0.2) * r * 0.97, y + math.sin(a + 0.2) * r * 0.97)])
        pen.circle(x, y, r * 0.3)
    gold = lambda a, b, c, d: vgrad([(0, (255, 248, 200)), (0.5, (255, 205, 100)), (1, (220, 140, 40))], d - b, c - a)
    draw_layer(f, cam, (x - r * 1.4, y - r * 1.4, x + r * 1.4, y + r * 1.4), wheel, gold)
    add_glow(f, *to_scr(cam, x, y), r * 0.6 * cam[2], (255, 255, 230), 0.9, 1.3)


def scene_chakra(t, dur, p):
    """Bharat hurls his chakra at Bahubali; it circles his brother without touching him."""
    v = t / dur
    cam = stage_cam(lerp(1.06, 1.16, ease(v)), 540, 1250)
    f = crop_bg(_plain_bg(), cam, 1.15)
    f = particles(f, cam, t, 31, 26, (0, 1150, W, 1500), (40, -4), 9, (255, 190, 120), life=3.5, amount=0.3)
    bx, by, bh = 735, 1500, 520
    centre = (bx, by - bh * 0.62)
    hand = (372, 1035)

    def where(v):  # position, whether it is behind Bahubali, and size
        orbit = clamp((v - 0.42) / 0.55)
        if orbit <= 0:
            e = ease(clamp((v - 0.1) / 0.32))
            a, b = hand, (centre[0] - 250, centre[1])
            c = ((a[0] + b[0]) / 2, 700)
            x, y = [(1 - e) ** 2 * a[i] + 2 * (1 - e) * e * c[i] + e * e * b[i] for i in (0, 1)]
            return x, y, False, 1.0
        ang = math.pi + ease(orbit) * 2 * math.pi
        return centre[0] + math.cos(ang) * 250, centre[1] + math.sin(ang) * 95, math.sin(ang) < -0.02, 1 + 0.25 * math.sin(ang)

    x, y, behind, size = where(v)
    r = 58 * size

    def wheel_and_trail():
        if v > 0.12:
            for k in range(1, 12):
                px_, py_, _, _ = where(max(0.1, v - k * 0.012))
                add_glow(f, *to_scr(cam, px_, py_), (46 - 3 * k) * cam[2], (255, 190, 100), 0.55 * (1 - k / 12), 1.5)
        draw_chakra(f, cam, x, y, r, t)

    if behind:
        wheel_and_trail()
    throw = seg(t, dur * 0.1, dur * 0.3)
    bharat = dict(view="side", face=1, build="lean", crown=True, dhoti=True, lean_deg=lerp(2, 10, throw),
                  arms=[(lerp(130, 78, throw), lerp(15, 5, throw)), (-18, -10)], legs=[(16, 4), (-14, 8)])
    draw_layer(f, cam, figure_bbox(270, 1500, 400, 0.6), lambda pen: figure(pen, 270, 1500, 400, bharat), SIL,
               rim=RIM, rim_dir=(1, -0.5), rim_w=3, glow=((255, 180, 100), 14, 0.35))
    bahu = dict(view="front", build="heroic", crown=True, dhoti=True, arms=[(5, 2), (5, 2)], legs=[(3, 0), (3, 0)])
    calm = seg(v, 0.45, 0.95)
    draw_layer(f, cam, figure_bbox(bx, by, bh), lambda pen: figure(pen, bx, by, bh, bahu), SIL,
               rim=RIM, rim_dir=(-1, -0.6), rim_w=3, glow=((255, 214, 140), 22, 0.35 + 0.55 * calm))
    if not behind:
        wheel_and_trail()
    return finish(f, t)


# ---------------------------------------------------------------- L12: the crown turns to dust (impermanence)

@lru_cache(maxsize=1)
def _crown_sprite(size=420):
    """RGBA crown with jewels, for the dissolve."""
    S = 3
    w, h = int(size * 1.25), int(size * 1.15)
    m = Image.new("L", (w * S, h * S), 0)
    pen = Pen(ImageDraw.Draw(m), 0, 0, S, (0, 0, 1))
    crown_shape(pen, w / 2, h * 0.92, size)
    mask = np.asarray(m.reduce(S), np.float32) / 255
    col = vgrad([(0, (255, 240, 180)), (0.45, (240, 180, 70)), (0.75, (196, 128, 36)), (1, (130, 76, 20))], h, w)
    xs = np.linspace(-1, 1, w)[None, :]
    col *= (1.08 - 0.22 * (xs + 1) / 2)[..., None]
    rgba = np.dstack([np.clip(col, 0, 255), mask * 255])
    im = Image.fromarray(rgba.astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(im)
    for jx, jy, jc in ((0.5, 0.86, (200, 20, 40)), (0.3, 0.86, (20, 140, 80)), (0.7, 0.86, (20, 140, 80)),
                       (0.5, 0.33, (200, 20, 40)), (0.34, 0.6, (40, 80, 200)), (0.66, 0.6, (40, 80, 200))):
        r = size * 0.035
        d.ellipse((jx * w - r, jy * h - r, jx * w + r, jy * h + r), fill=jc + (255,), outline=(255, 230, 160, 255), width=3)
    return np.asarray(im, np.float32)


def scene_crowndust(t, dur, p):
    """A golden crown on a cushion, lit in the dark, crumbles into gold dust carried away by the wind."""
    f = vgrad([(0.0, (14, 6, 10)), (0.5, (40, 14, 16)), (1.0, (16, 6, 8))])
    add_glow(f, 540, 820, 900, (255, 160, 80), 0.35, 1.8)
    cam = stage_cam(lerp(1.0, 1.05, ease(t / dur)), 540, 960)
    # the cushion
    def cushion(pen):
        pen.spline([(330, 1060), (540, 1030), (750, 1060), (790, 1130), (750, 1200), (540, 1225), (330, 1200), (290, 1130)])
        for s_ in (-1, 1):
            pen.line([(540 + s_ * 260, 1180), (540 + s_ * 280, 1270)], 6)
            pen.ellipse(540 + s_ * 280, 1280, 14, 20)
    draw_layer(f, cam, (260, 1010, 820, 1320), cushion,
               lambda a, b, c, d: vgrad([(0, (150, 28, 40)), (1, (60, 8, 16))], d - b, c - a), rim=(255, 170, 120), rim_w=2)
    spr = _crown_sprite()
    sh, sw = spr.shape[:2]
    ox, oy = 540 - sw / 2, 1075 - sh * 0.92
    rng = np.random.default_rng(151)
    ys, xs = np.nonzero(spr[::3, ::3, 3] > 100)
    ys, xs = ys * 3, xs * 3
    cols = spr[ys, xs, :3]
    thresh = (1 - ys / sh) * 0.75 + rng.random(len(ys)) * 0.25 + (xs / sw) * 0.1
    start = p.get("dissolve_at", 0.9)
    prog = clamp((t - start) / max(0.1, dur - start - 0.3)) * 1.15
    rel_t = (prog - thresh) * (dur - start)  # seconds since each particle let go
    released = rel_t > 0
    age = np.where(released, rel_t, 0)
    vx = rng.uniform(80, 260, len(ys))
    vy = rng.uniform(-170, -40, len(ys))
    px = ox + xs + vx * age + 30 * np.sin(age * 3 + ys * 0.05) * released
    py = oy + ys + vy * age - 20 * age * age * released
    alpha = np.where(released, np.clip(1 - age / 1.6, 0, 1), 1.0)
    sx = ((px - cam[0]) * cam[2]).astype(int)
    sy = ((py - cam[1]) * cam[2]).astype(int)
    acc = np.zeros((H, W, 3), np.float32)
    aac = np.zeros((H, W), np.float32)
    size = max(2, int(round(3 * cam[2])))
    for dy in range(size):
        for dx in range(size):
            xx, yy = sx + dx, sy + dy
            ok = (xx >= 0) & (xx < W) & (yy >= 0) & (yy < H)
            np.add.at(aac, (yy[ok], xx[ok]), alpha[ok])
            np.add.at(acc, (yy[ok], xx[ok]), cols[ok] * alpha[ok][:, None])
    a = np.clip(aac, 0, 1)[..., None]
    col = acc / np.maximum(aac, 1e-6)[..., None]
    f = f * (1 - a) + col * a
    glowing = released & (alpha > 0.05)
    for i in np.nonzero(glowing)[0][::25]:  # some motes glow as they fly
        add_glow(f, sx[i], sy[i], 10, (255, 210, 120), 0.5 * alpha[i], 1.4)
    if prog <= 0:
        for k, (gx, gy) in enumerate(((540, 760), (460, 900), (620, 900))):
            tw = max(0.0, math.sin(t * 2.6 + k * 2.1))
            add_glow(f, *to_scr(cam, gx, gy), 30, (255, 250, 230), 1.4 * tw ** 3, 1.2)
    return finish(f, t)


# ---------------------------------------------------------------- L13: renunciation (crown left behind, footprints)

def foot(pen, x, y, s, right):
    pen.ellipse(x, y, s * 0.32, s * 0.5)
    pen.ellipse(x + (0.05 if right else -0.05) * s, y + s * 0.62, s * 0.26, s * 0.24)
    for j in range(5):
        a = (-0.7 + j * 0.35) * (1 if right else -1)
        pen.circle(x + math.sin(a) * s * 0.3, y - s * 0.55 - math.cos(a) * s * 0.06 + abs(j - 1.5) * s * 0.04, s * 0.06)


def scene_renounce(t, dur, p):
    """The crown and sword left on a rock in the foreground; footprints lead away into the forest at dusk."""
    u = t / dur
    cam = stage_cam(lerp(1.0, 1.06, ease(u)), 540, 1200)
    f = crop_bg(_dusk_bg(), cam, 1.15)
    # a path of earth from the rock to the trees
    draw_layer(f, cam, (0, 1330, W, 1960), lambda pen: pen.poly([(300, 1960), (800, 1960), (845, 1345), (795, 1345)]),
               lambda a, b, c, d: vgrad([(0, (214, 130, 96)), (1, (130, 66, 56))], d - b, c - a), alpha=0.7)
    steps = 9
    shown = clamp((u - 0.15) / 0.75) * steps
    for i in range(steps):
        if i >= shown:
            break
        q = i / (steps - 1)
        x = lerp(560, 815, q ** 0.8) + (12 if i % 2 else -12) * (1 - q)
        y = lerp(1800, 1360, q ** 0.7)
        s = lerp(60, 14, q)
        a = clamp(shown - i)
        draw_layer(f, cam, (x - s, y - s, x + s, y + s), lambda pen, x=x, y=y, s=s, i=i: foot(pen, x, y, s, i % 2 == 0),
                   (36, 14, 16), alpha=0.9 * a, rim=(255, 186, 120), rim_dir=(0.6, -1), rim_w=2, glow=((255, 170, 110), 6, 0.5 * a))

    def rock(pen):
        pen.spline([(-40, 1700), (110, 1575), (330, 1540), (520, 1590), (590, 1720), (560, 1980), (-40, 1980)])
    draw_layer(f, cam, (-60, 1500, 640, 1980), rock, (34, 12, 14), rim=RIM, rim_dir=(1, -1), rim_w=3)
    gold = lambda a, b, c, d: vgrad([(0, (255, 236, 160)), (0.5, (226, 160, 60)), (1, (140, 80, 20))], d - b, c - a)
    draw_layer(f, cam, (170, 1340, 430, 1560), lambda pen: crown_shape(pen, 300, 1555, 240), gold,
               rim=(255, 250, 220), rim_dir=(1, -1), rim_w=2, glow=((255, 200, 110), 10, 0.5))
    draw_layer(f, cam, (60, 1550, 580, 1620), lambda pen: (pen.poly([(90, 1592), (470, 1574), (476, 1582), (96, 1602)]),
                                                         pen.capsule((470, 1566), (482, 1592), 5, 5),
                                                         pen.capsule((478, 1578), (540, 1574), 7, 5)), gold, rim=(255, 250, 220), rim_w=1.5)
    for k, (gx, gy) in enumerate(((300, 1318), (226, 1470), (374, 1460))):
        tw = max(0.0, math.sin(t * 2.2 + k * 2.1))
        add_glow(f, *to_scr(cam, gx, gy), 26 * cam[2], (255, 250, 230), 1.4 * tw ** 3, 1.2)
    f = particles(f, cam, t, 41, 20, (0, 900, W, 1500), (8, -10), 5, (255, 200, 130), life=4, amount=0.6)
    return finish(f, t)


# ---------------------------------------------------------------- L07: the Ganga banner over the hill at dawn

def scene_chamundaraya(t, dur, p):
    """Dawn over the granite hill and its great boulder; the Ganga kingdom's elephant banner flies in front."""
    u = t / dur
    cam = stage_cam(lerp(1.04, 1.16, ease(u)), 600, 1080)
    f = crop_bg(_dawn_hill_bg(), cam, 1.15)
    sx, sy = to_scr(cam, 140, 1050)
    f = screen(f, rays(sx, sy, n=12, phase=t * 0.1, spread=0.4)[..., None] * np.array([255, 200, 150], np.float32), 0.3)
    f = birds(f, cam, t, 72, n=6, y=560, speed=70, color=(70, 30, 40))
    vision = seg(t, dur * 0.3, dur * 0.75)
    if vision > 0:  # the statue he has in mind, drawing itself in light inside the boulder
        layer = np.zeros_like(f)
        draw_layer(layer, cam, figure_bbox(652, 826, 310, 0.0), lambda pen: figure(pen, 652, 826, 310, KAYOTSARGA),
                   (255, 255, 255))
        m = Image.fromarray(layer[..., 0].astype(np.uint8))
        box = m.getbbox()
        if box:
            x0_, y0_ = max(0, box[0] - 60), max(0, box[1] - 60)
            x1_, y1_ = min(W, box[2] + 60), min(H, box[3] + 60)
            c = m.crop((x0_, y0_, x1_, y1_))
            fill = np.asarray(c, np.float32) / 255
            edge = (np.asarray(c.filter(ImageFilter.MaxFilter(7)), np.float32) - np.asarray(c.filter(ImageFilter.MinFilter(3)), np.float32)) / 255
            halo = np.asarray(Image.fromarray((edge * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(12)), np.float32) / 255
            front_ = np.clip((np.linspace(1, 0, y1_ - y0_)[:, None] - (1 - vision * 1.25)) * 6, 0, 1)  # drawn feet first
            region = f[y0_:y1_, x0_:x1_]
            region += (fill * front_ * 0.22)[..., None] * np.array([255, 208, 130], np.float32)
            region += (edge * front_)[..., None] * (np.array([255, 232, 160], np.float32) - region)
            region += (halo * front_)[..., None] * np.array([255, 190, 100], np.float32) * 1.3
    pole_x, pole_top = 300, 900

    def banner(pen):
        pen.capsule((pole_x, 1960), (pole_x, pole_top), 9, 7)
        pen.circle(pole_x, pole_top - 12, 16)
        top, bot = [], []
        for j in range(13):
            k = j / 12
            wv = math.sin(t * 4.2 - k * 5) * 26 * k
            top.append((pole_x + k * 420, pole_top + 20 + wv))
            bot.append((pole_x + k * 420 + 10 * k, pole_top + 260 + wv + k * 20))
        pen.poly(top + bot[::-1])
    draw_layer(f, cam, (pole_x - 30, pole_top - 40, pole_x + 480, 1960), banner,
               lambda a, b, c, d: vgrad([(0, (176, 34, 40)), (1, (110, 16, 24))], d - b, c - a), rim=RIM, rim_w=2)

    def elephant(pen):  # the gold elephant of the Ganga kings, moving with the cloth
        k = 0.55
        wv = math.sin(t * 4.2 - k * 5) * 26 * k
        ex, ey = pole_x + 230, pole_top + 150 + wv
        pen.spline([(ex - 70, ey - 10), (ex - 40, ey - 48), (ex + 30, ey - 50), (ex + 62, ey - 30), (ex + 70, ey + 10),
                    (ex + 40, ey + 34), (ex - 50, ey + 34), (ex - 74, ey + 16)])
        pen.ellipse(ex + 70, ey - 26, 32, 30)
        pen.curve([(ex + 96, ey - 18), (ex + 112, ey + 10), (ex + 100, ey + 46), (ex + 116, ey + 64)], 14, 8, n=10)
        for lx in (-48, -22, 22, 46):
            pen.capsule((ex + lx, ey + 20), (ex + lx, ey + 70), 11, 11)
        pen.poly([(ex + 84, ey - 4), (ex + 120, ey + 2), (ex + 86, ey + 8)])
    draw_layer(f, cam, (pole_x + 120, pole_top + 60, pole_x + 380, pole_top + 260), elephant, (246, 196, 96),
               rim=(255, 240, 200), rim_w=1.5)
    draw_layer(f, cam, (0, 1700, W, 1960), lambda pen: pen.spline([(-40, 1760), (300, 1730), (700, 1760), (1120, 1740),
                                                               (1120, 1990), (-40, 1990)]), (26, 10, 14), rim=RIM, rim_w=2)
    f = particles(f, cam, t, 75, 18, (100, 700, 1000, 1500), (10, -8), 5, (255, 210, 170), life=4, amount=0.5)
    return finish(f, t)


# ---------------------------------------------------------------- L15: the two hills and Chandragiri's temples

@lru_cache(maxsize=2)
def _twohills_bg():
    """Wide stage (2 x W): Vindhyagiri with the statue on the left, the tank and town, Chandragiri on the right."""
    S = 1.0
    w, h = int(W * 2), H
    f = vgrad(SUNSET, h, w)
    add_glow(f, 1080, 1060, 1200, (255, 170, 80), 0.55, 1.8)
    add_glow(f, 1080, 1060, 90, (255, 244, 220), 1.0, 0.8)
    clouds(f, 300, 900, 91, (110, 40, 50), 0.35)
    fill_below(f, ridge(92, w, 1210, 20, period=600), (170, 84, 64))
    xs = np.arange(w, dtype=np.float32)
    vg = 1330 - 560 * np.exp(-np.abs((xs - 420) / 300) ** 2.2)          # Vindhyagiri, tall granite dome
    cg = 1330 - 330 * np.exp(-((xs - 1620) / 380) ** 2.0)         # Chandragiri, lower and longer
    fill_below(f, np.minimum(vg, 2000), (120, 52, 48), grad=((64, 22, 24), 500))
    fill_below(f, cg, (92, 40, 40), grad=((52, 18, 20), 500))
    # the tank (Kalyani) between the hills, reflecting the sky
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    rng = np.random.default_rng(93)
    roofs = []
    for _ in range(90):  # the town between the hills: low houses in rows
        x = rng.uniform(600, 1640)
        y = rng.choice([1395, 1420, 1450, 1560, 1590, 1620]) + rng.uniform(-6, 6)
        bw_, bh_ = rng.uniform(30, 64), rng.uniform(20, 40)
        d.rectangle((x, y - bh_, x + bw_, y), fill=255)
        d.polygon([(x - 4, y - bh_), (x + bw_ + 4, y - bh_), (x + bw_ / 2, y - bh_ - 12)], fill=255)
        roofs.append((x, y, bw_, bh_))
    hm = np.asarray(m.filter(ImageFilter.GaussianBlur(0.6)), np.float32)[..., None] / 255
    f = f * (1 - hm) + np.array([66, 26, 26]) * hm
    for x, y, bw_, bh_ in roofs:  # lamp-lit windows
        for _ in range(rng.integers(0, 3)):
            wx_, wy_ = x + rng.uniform(6, bw_ - 6), y - rng.uniform(6, bh_ - 6)
            add_glow(f, wx_, wy_, 9, (255, 200, 110), 0.9, 1.2)
    ty0, ty1 = 1468, 1548  # the tank, in perspective, reflecting the sky
    pool = [(882, ty0), (1282, ty0), (1352, ty1), (812, ty1)]
    wm = Image.new("L", (w, h), 0)
    ImageDraw.Draw(wm).polygon(pool, fill=255)
    wm = np.asarray(wm, np.float32)[..., None] / 255
    water = vgrad([(0, (255, 205, 130)), (ty0 / h, (255, 205, 130)), (ty1 / h, (176, 92, 62)), (1, (176, 92, 62))], h, w)
    water *= (1 - 0.16 * (np.sin(np.arange(h) * 0.75)[:, None, None] > 0.55))
    f = f * (1 - wm) + water * wm
    edge_im = Image.new("L", (w, h), 0)
    ImageDraw.Draw(edge_im).line(pool + pool[:1], fill=255, width=7)
    em = np.asarray(edge_im.filter(ImageFilter.GaussianBlur(1)), np.float32)[..., None] / 255
    f = f * (1 - em) + np.array([82, 34, 30]) * em
    f[1650:] = vgrad([(0, (56, 20, 20)), (1, (22, 8, 10))], h - 1650, w)
    # the statue and the temple walls on Vindhyagiri's summit
    m = Image.new("L", (w * 2, h * 2), 0)
    pen = Pen(ImageDraw.Draw(m), 0, 0, 2, (0, 0, 1))
    pen.poly([(300, 790), (540, 790), (540, 830), (300, 830)])
    pen.poly([(300, 790), (320, 760), (360, 790)])
    pen.poly([(480, 790), (520, 760), (540, 790)])
    figure(pen, 420, 792, 260, KAYOTSARGA)
    sm = np.asarray(m.reduce(2), np.float32)[..., None] / 255
    f = f * (1 - sm) + np.array([60, 20, 20]) * sm
    return Image.fromarray(np.clip(f, 0, 255).astype(np.uint8))


TEMPLE_SPOTS = [(1290, 1180), (1340, 1150), (1390, 1120), (1440, 1095), (1490, 1080), (1540, 1068), (1590, 1062),
                (1640, 1062), (1690, 1066), (1740, 1078), (1790, 1095), (1840, 1118), (1890, 1148), (1940, 1180)]


def temple(pen, x, y, s):
    """A basadi: plinth, walls, stepped tower and a flag."""
    pen.poly([(x - s * 0.6, y), (x + s * 0.6, y), (x + s * 0.55, y - s * 0.1), (x - s * 0.55, y - s * 0.1)])
    pen.poly([(x - s * 0.45, y - s * 0.1), (x + s * 0.45, y - s * 0.1), (x + s * 0.45, y - s * 0.55), (x - s * 0.45, y - s * 0.55)])
    pen.poly([(x - s * 0.35, y - s * 0.55), (x + s * 0.35, y - s * 0.55), (x + s * 0.2, y - s * 0.85), (x - s * 0.2, y - s * 0.85)])
    pen.poly([(x - s * 0.18, y - s * 0.85), (x + s * 0.18, y - s * 0.85), (x, y - s * 1.1)])
    pen.line([(x, y - s * 1.1), (x, y - s * 1.35)], s * 0.03)
    pen.poly([(x, y - s * 1.35), (x + s * 0.22, y - s * 1.29), (x, y - s * 1.23)])


def scene_twohills(t, dur, p):
    """Pan from the statue on Vindhyagiri across the tank to Chandragiri, where its temples light up one by one."""
    u = t / dur
    pan = ease(clamp((u - p.get("hold", 0.12)) / 0.45))
    cam = stage_cam(1.0, lerp(540, 1580, pan), 1060, sw=2 * W)
    f = crop_bg(_twohills_bg(), cam)
    k = clamp((u - 0.45) / 0.5)
    shown = int(round(k * len(TEMPLE_SPOTS) + 0.49)) if k > 0 else 0
    for i, (x, y) in enumerate(TEMPLE_SPOTS[:shown]):
        age = (u - 0.45) / 0.5 * len(TEMPLE_SPOTS) - i
        pop = clamp(age * 2.5)
        s = 62 * gfx.ease_out_back(pop)
        if s < 2:
            continue
        draw_layer(f, cam, (x - 50, y - 95, x + 50, y + 6), lambda pen, x=x, y=y, s=s: temple(pen, x, y, s), (58, 18, 18),
                   rim=RIM, rim_w=2, glow=((255, 210, 130), 8, 0.6 * pop))
        add_glow(f, *to_scr(cam, x, y - 30), 60, (255, 210, 130), 0.5 * max(0, 1 - age / 3), 1.6)
    f = birds(f, cam, t, 94, n=6, y=640, speed=90)
    f = particles(f, cam, t, 95, 20, (cam[0], 700, cam[0] + W, 1500), (10, -8), 5, (255, 200, 130), life=4, amount=0.5)
    return finish(f, t)


# ---------------------------------------------------------------- L17: Bhadrabahu and Chandragupta journey south

@lru_cache(maxsize=2)
def _night_layers():
    w = W * 3
    f = vgrad([(0.0, (6, 8, 26)), (0.4, (20, 24, 62)), (0.62, (58, 44, 96)), (0.7, (110, 70, 110)), (1.0, (120, 76, 112))], H, w)
    rng = np.random.default_rng(101)
    for _ in range(700):
        x, y = rng.uniform(0, w), rng.uniform(0, 1250)
        add_glow(f, x, y, rng.uniform(2, 4.5), (255, 255, 255), rng.uniform(0.4, 1.0), 1.0)
    layers = []
    for k, (base, amp, col) in enumerate(((1250, 90, (64, 40, 80)), (1340, 70, (40, 24, 54)), (1440, 50, (22, 12, 30)))):
        line = ridge(110 + k, w, base, amp, period=700)
        layers.append((line, np.array(col, np.float32)))
    return f, layers


def scene_journey(t, dur, p):
    """Acharya Bhadrabahu and his disciple Chandragupta walking south by moonlight, a pichhi and kamandal in hand."""
    u = t / dur
    sky_, layers = _night_layers()
    off = t * 60
    f = sky_[:, int(off * 0.1):int(off * 0.1) + W].copy()
    add_glow(f, 760, 520, 420, (150, 160, 255), 0.25, 2.0)
    add_glow(f, 760, 520, 72, (240, 240, 255), 1.0, 0.5)
    for k, (line, col) in enumerate(layers):
        speed = (0.25, 0.55, 1.0)[k]
        x0 = int(off * speed)
        fill_below(f, line[x0:x0 + W], col)
        if k == 1:  # Chandragiri with its cave ahead, on the middle layer
            pass
    cam = (0, 0, 1.0)
    # the path
    draw_layer(f, cam, (0, 1530, W, 1640), lambda pen: pen.poly([(0, 1560), (W, 1548), (W, 1600), (0, 1615)]), (70, 50, 80), alpha=0.7)
    for k, (x, size, ph, build) in enumerate(((620, 300, 0.0, "elder"), (430, 330, 1.2, "lean"))):
        w_ = walk(t * 3.6 + ph, 20)
        pose = dict(view="side", face=1, build=build, bun=False, lean_deg=8 if build == "elder" else 3,
                    legs=w_["legs"], arms=[(lerp(30, 40, 0.5), -60), (w_["arms"][1][0] * 0.6 + 5, -15)],
                    items={"pichhi": 0, "kamandal": 1})
        draw_layer(f, cam, figure_bbox(x, 1580, size), lambda pen, x=x, size=size, pose=pose: figure(pen, x, 1580, size, pose),
                   (16, 10, 24), rim=(190, 200, 255), rim_dir=(1, -1), rim_w=2.5, glow=((150, 160, 255), 10, 0.25))
    f = particles(f, cam, t, 103, 24, (0, 1100, W, 1600), (-20, -6), 4, (220, 255, 150), life=3, amount=0.9)
    f[1640:] = np.array([12, 8, 18], np.float32)
    return finish(f, t)


# ---------------------------------------------------------------- L20: devotees from India and abroad

@lru_cache(maxsize=1)
def _land_grid():
    """Land/sea lookup on a 0.5 degree grid from Natural Earth's land polygons (no country borders)."""
    path = HERE.parent / "assets" / "data" / "ne_110m_land.geojson"  # Natural Earth, public domain
    gj = json.loads(path.read_text(encoding="utf-8"))
    im = Image.new("L", (720, 360), 0)
    d = ImageDraw.Draw(im)
    for feat in gj["features"]:
        geom = feat["geometry"]
        polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        for poly in polys:
            ring = poly[0]
            d.polygon([((lon + 180) * 2, (90 - lat) * 2) for lon, lat in ring], fill=255)
    return np.asarray(im, np.uint8) > 0


def scene_globe(t, dur, p):
    """A dotted globe turns; glowing arcs rise from across the world and converge on Shravanabelagola."""
    u = t / dur
    f = vgrad([(0.0, (6, 6, 20)), (0.5, (14, 12, 36)), (1.0, (30, 14, 30))])
    rng = np.random.default_rng(121)
    for _ in range(220):
        add_glow(f, rng.uniform(0, W), rng.uniform(0, H), rng.uniform(1.5, 3.5), (255, 255, 255), rng.uniform(0.3, 0.9), 1.0)
    land = _land_grid()
    cx, cy, R = 540, 980, 430
    lon0 = math.radians(lerp(40, 70, ease(u)))
    lat0 = math.radians(18)
    add_glow(f, cx, cy, R * 1.35, (255, 170, 90), 0.35, 2.0)
    yy, xx = np.mgrid[cy - R:cy + R, cx - R:cx + R].astype(np.float32)
    nx, ny = (xx - cx) / R, -(yy - cy) / R
    rr = nx ** 2 + ny ** 2
    inside = rr <= 1
    nz = np.sqrt(np.clip(1 - rr, 0, 1))
    lat = np.arcsin(np.clip(ny * math.cos(lat0) + nz * math.sin(lat0), -1, 1))
    lon = lon0 + np.arctan2(nx, nz * math.cos(lat0) - ny * math.sin(lat0))
    li = ((math.pi / 2 - lat) / math.pi * 360).astype(int).clip(0, 359)
    lj = (((lon + math.pi) % (2 * math.pi)) / (2 * math.pi) * 720).astype(int).clip(0, 719)
    is_land = land[li, lj] & inside
    dots = ((np.round(xx) % 9 < 4) & (np.round(yy) % 9 < 4))
    shade = (0.35 + 0.65 * nz)
    sphere = f[cy - R:cy + R, cx - R:cx + R]
    sphere[inside] = sphere[inside] * 0.4 + np.array([40, 22, 40], np.float32) * 0.6
    landc = np.array([255, 196, 110], np.float32)
    m = (is_land & dots)
    sphere[m] = sphere[m] * 0.2 + (landc * shade[m][:, None]) * 0.8
    rim = np.clip(1 - np.abs(np.sqrt(rr) - 1) / 0.03, 0, 1) * (rr < 1.1)
    sphere += rim[..., None] * np.array([255, 190, 110], np.float32) * 0.8

    def proj(la, lo):
        la, lo = math.radians(la), math.radians(lo) - lon0
        x3 = math.cos(la) * math.sin(lo)
        y3 = math.sin(la) * math.cos(lat0) - math.cos(la) * math.cos(lo) * math.sin(lat0)
        z3 = math.sin(la) * math.sin(lat0) + math.cos(la) * math.cos(lo) * math.cos(lat0)
        return cx + x3 * R, cy - y3 * R, z3

    tx, ty, _ = proj(12.86, 76.49)
    srcs = [(51.5, -0.1), (40.7, -74), (37.8, -122), (48.9, 2.3), (-33.9, 151.2), (1.35, 103.8), (25.2, 55.3),
            (35.7, 139.7), (-26.2, 28.0), (43.7, -79.4), (52.5, 13.4), (28.6, 77.2), (19.1, 72.9), (22.6, 88.4), (-1.3, 36.8)]
    for i, (la, lo) in enumerate(srcs):
        st = 0.1 + i * 0.045
        k = clamp((u - st) / 0.35)
        if k <= 0:
            continue
        sxp, syp, sz = proj(la, lo)
        if sz < -0.2:
            continue
        mx, my = (sxp + tx) / 2, (syp + ty) / 2
        dist = math.hypot(sxp - tx, syp - ty)
        nxv, nyv = (mx - cx), (my - cy)
        nl = math.hypot(nxv, nyv) or 1
        ctrl = (mx + nxv / nl * dist * 0.45, my + nyv / nl * dist * 0.45)
        n = 30
        for j in range(int(n * k)):
            q = j / n
            x = (1 - q) ** 2 * sxp + 2 * (1 - q) * q * ctrl[0] + q * q * tx
            y = (1 - q) ** 2 * syp + 2 * (1 - q) * q * ctrl[1] + q * q * ty
            add_glow(f, x, y, 4.5, (255, 210, 130), 0.55, 1.2)
        q = k
        hxp = (1 - q) ** 2 * sxp + 2 * (1 - q) * q * ctrl[0] + q * q * tx
        hyp = (1 - q) ** 2 * syp + 2 * (1 - q) * q * ctrl[1] + q * q * ty
        add_glow(f, hxp, hyp, 16, (255, 240, 200), 1.2 * (1 - k * 0.6), 1.4)
        add_glow(f, sxp, syp, 10, (255, 220, 160), 0.9, 1.4)
    pulse = 0.6 + 0.4 * math.sin(t * 5)
    add_glow(f, tx, ty, 90, (255, 200, 120), 0.9 * pulse, 1.6)
    add_glow(f, tx, ty, 16, (255, 250, 230), 1.5, 1.0)
    for r_k in range(3):
        ph = (t * 0.8 + r_k / 3) % 1
        rr_ = 20 + ph * 110
        cam = (0, 0, 1.0)
        draw_layer(f, cam, (tx - rr_ - 5, ty - rr_ - 5, tx + rr_ + 5, ty + rr_ + 5),
                   lambda pen, rr_=rr_: (pen.circle(tx, ty, rr_), pen.circle(tx, ty, rr_ - 3, fill=0)), (255, 214, 140), alpha=(1 - ph) * 0.8)
    return finish(f, t)


# ---------------------------------------------------------------- L04: an old book of history by lamplight

def scene_scroll(t, dur, p):
    """A parchment scroll unrolls by the light of a diya, showing an old photograph of the statue."""
    u = t / dur
    f = vgrad([(0.0, (26, 12, 10)), (0.5, (52, 24, 16)), (1.0, (20, 8, 6))])
    grain_ = noise2(H, W, 1, 131)
    stripes = np.sin(np.arange(W, dtype=np.float32)[None, :] / 9 + noise2(H, W, 30, 132) * 2.5) * 0.5
    f *= (1 + (grain_ * 0.03 + stripes * 0.05)[..., None])
    flick = 0.85 + 0.15 * math.sin(t * 13) * math.sin(t * 7.3 + 1)
    add_glow(f, 230, 1530, 900, (255, 150, 60), 0.45 * flick, 1.8)
    cam = stage_cam(lerp(1.0, 1.05, ease(u)), 540, 1000)
    open_ = seg(t, 0.1, min(1.6, dur * 0.45))
    half = lerp(30, 440, open_)
    cx, cy, sh = 540, 1030, 760
    # parchment with the old photograph printed on it
    px0, px1 = int(cx - half), int(cx + half)
    if px1 - px0 > 4:
        pw = px1 - px0
        photo = None
        if WORK is not None and (WORK / p.get("photo", "images/graded/0134.jpg")).exists():
            ph_im = Image.open(WORK / p.get("photo", "images/graded/0134.jpg")).convert("L")
            iw, ih = ph_im.size
            box_w = 760
            ph_im = ph_im.resize((box_w, int(ih * box_w / iw)))
            top = max(0, (ph_im.height - (sh - 120)) // 3)
            ph_im = ph_im.crop((0, top, box_w, top + sh - 120))
            photo = np.asarray(ph_im, np.float32) / 255
        sepia = vgrad([(0, (236, 214, 166)), (1, (214, 186, 140))], sh, pw)
        sepia *= (1 + noise2(sh, pw, 6, 133)[..., None] * 0.05)
        if photo is not None:
            ox = (760 - pw) // 2
            vis = photo[:, max(0, ox):max(0, ox) + pw] if ox >= 0 else photo
            pad_l = max(0, -ox)
            ink = np.ones((sh, pw), np.float32)
            hh = min(vis.shape[0], sh - 120)
            ww = min(vis.shape[1], pw - pad_l)
            ink[60:60 + hh, pad_l:pad_l + ww] = 0.35 + 0.65 * vis[:hh, :ww]
            sepia *= ink[..., None] ** 1.1 * np.array([1.0, 0.93, 0.82])[None, None, :]
        edge = np.minimum(np.linspace(0, 1, pw) * 8, 1)[None, :] * np.minimum(np.linspace(1, 0, pw) * 8, 1)[None, :]
        edge = edge * np.minimum(np.linspace(0, 1, sh) * 12, 1)[:, None] * np.minimum(np.linspace(1, 0, sh) * 12, 1)[:, None]
        sepia *= (0.75 + 0.25 * edge)[..., None]
        sx0, sy0 = to_scr(cam, px0, cy - sh / 2)
        im = Image.fromarray(np.clip(sepia, 0, 255).astype(np.uint8)).resize((max(1, int(pw * cam[2])), int(sh * cam[2])))
        a = np.asarray(im, np.float32)
        y0i, x0i = int(sy0), int(sx0)
        y1i, x1i = min(H, y0i + a.shape[0]), min(W, x0i + a.shape[1])
        f[max(0, y0i):y1i, max(0, x0i):x1i] = a[max(0, -y0i):y1i - y0i, max(0, -x0i):x1i - x0i]
    # the two rollers
    for side in (-1, 1):
        rx_ = cx + side * half

        def roller(pen, rx_=rx_):
            pen.capsule((rx_, cy - sh / 2 - 40), (rx_, cy + sh / 2 + 40), 26, 26)
            pen.circle(rx_, cy - sh / 2 - 58, 16)
            pen.circle(rx_, cy + sh / 2 + 58, 16)
        draw_layer(f, cam, (rx_ - 40, cy - sh / 2 - 90, rx_ + 40, cy + sh / 2 + 90), roller,
                   lambda a, b, c, d: vgrad([(0, (120, 70, 30)), (0.5, (226, 170, 90)), (1, (110, 60, 26))], d - b, c - a),
                   rim=(255, 230, 170), rim_w=2)
    # the diya: a clay lamp with a flickering flame
    def lamp(pen):
        pen.ellipse(230, 1600, 110, 36)
        pen.poly([(130, 1600), (330, 1600), (300, 1650), (160, 1650)])
        pen.poly([(320, 1590), (380, 1570), (330, 1612)])
    draw_layer(f, cam, (100, 1540, 400, 1670), lamp, (120, 52, 28), rim=(255, 190, 110), rim_w=2.5)
    fl = 1 + 0.12 * math.sin(t * 17) + 0.08 * math.sin(t * 29 + 1)
    draw_layer(f, cam, (340, 1440, 420, 1580), lambda pen: pen.poly([(366, 1572), (390, 1572), (384 + 6 * math.sin(t * 9), 1572 - 90 * fl)]),
               (255, 220, 120), glow=((255, 160, 60), 16, 0.9))
    add_glow(f, *to_scr(cam, 380, 1530), 260, (255, 170, 70), 0.6 * fl, 1.8)
    f = particles(f, cam, t, 135, 18, (100, 500, 1000, 1500), (4, -12), 4, (255, 200, 120), life=4, amount=0.45)
    return finish(f, t)


# ================================================================ overlays on photos

def overlay_ruler(frame, t, dur, p, to_screen):
    """A gold ruler rising beside the statue from its base to the top of its head, ticking off the feet.
    p: x (ruler x as a fraction of the picture), base, top (y fractions), feet (58), start, grow (seconds)."""
    feet = p.get("feet", 58)
    k = seg(t, p.get("start", 0.1), p.get("start", 0.1) + p.get("grow", 1.4))
    x, yb = to_screen(p["x"], p["base"])
    _, yt = to_screen(p["x"], p["top"])
    ycur = lerp(yb, yt, k)
    img = Image.fromarray(np.clip(frame, 0, 255).astype(np.uint8)).convert("RGBA")
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rectangle((x - 5, ycur, x + 5, yb), fill=(255, 214, 120, 235), outline=(60, 20, 10, 255), width=2)
    fnt = gfx.font(40)
    for ft in range(10, feet + 1, 10):
        yy = lerp(yb, yt, ft / feet)
        if yy < ycur - 1:
            continue
        d.line((x - 24, yy, x + 24, yy), fill=(255, 226, 150, 255), width=4)
        d.text((x + 32, yy), str(ft), font=fnt, fill=(255, 236, 180, 255), anchor="lm", stroke_width=3, stroke_fill=(40, 10, 6, 255))
    d.line((x - 30, yb, x + 30, yb), fill=(255, 226, 150, 255), width=5)
    if k >= 0.999:  # the top line, across to the crown of the head
        a = int(255 * seg(t, p.get("start", 0.1) + p.get("grow", 1.4), p.get("start", 0.1) + p.get("grow", 1.4) + 0.3))
        for xx in range(int(x), int(to_screen(0.5, p["top"])[0]), 22):
            d.line((xx, yt, xx + 12, yt), fill=(255, 236, 170, a), width=4)
    img.alpha_composite(lay)
    out = np.asarray(img.convert("RGB"), np.float32)
    add_glow(out, x, ycur, 50, (255, 220, 140), 0.9, 1.5)
    return out


def overlay_carve(frame, t, dur, p, to_screen):
    """The real statue emerging from a drawn boulder: the rock line sinks from the head toward the hips while
    sculptors on scaffolding chip at it. p: from, to (y fractions of the picture where the rock top starts/ends)."""
    u = ease(t / dur)
    _, ly = to_screen(0.5, lerp(p["from"], p["to"], u))
    xs = np.arange(W, dtype=np.float32)
    edge = ly + 190 * ((xs - 540) / 540) ** 2 + ridge(141, W, 0, 9, period=140)
    yy = np.arange(H, dtype=np.float32)[:, None]
    below = np.clip(yy - edge[None, :], 0, 1)
    rock = _carve_rock()
    depth = np.clip((yy - edge[None, :]) / 70, 0, 1)
    side = 1 - 0.35 * ((xs - 540) / 540) ** 2                  # the boulder rounds away at its sides
    rock_sh = rock * ((0.62 + 0.38 * depth) * side[None, :])[..., None]
    lip = np.exp(-((yy - edge[None, :] - 3) / 4) ** 2)          # the freshly cut, sunlit lip
    rock_sh += lip[..., None] * np.array([90, 70, 40], np.float32)
    f = frame * (1 - below[..., None]) + rock_sh * below[..., None]
    f = haze(f, ly - 20, 70, (250, 226, 196), 0.22)            # stone dust over the line
    cam = (0, 0, 1.0)
    def cracks(pen):
        for cx_, ln, sd in ((300, 340, 1), (720, 420, -1), (520, 260, 1)):
            y0_ = edge[cx_] + 40
            pen.curve([(cx_, y0_), (cx_ + sd * 30, y0_ + ln * 0.3), (cx_ - sd * 20, y0_ + ln * 0.6), (cx_ + sd * 40, y0_ + ln)],
                      4, 1.5, n=14)
    draw_layer(f, cam, (200, ly, 860, H), cracks, (90, 70, 52), alpha=0.55)
    def scaffold(pen):
        for x in (70, 1010):
            pen.line([(x, ly - 520), (x, ly + 380)], 12)
        for x in (250, 830):
            pen.line([(x, ly - 300), (x, ly + 380)], 9)
        for yb in (ly - 26, ly + 190):
            pen.line([(30, yb), (330, yb)], 13)
            pen.line([(750, yb), (1050, yb)], 13)
        pen.line([(70, ly - 470), (250, ly - 30)], 5)
        pen.line([(1010, ly - 470), (830, ly - 30)], 5)
    draw_layer(f, cam, (0, ly - 560, W, ly + 420), scaffold, (74, 42, 24), rim=RIM, rim_dir=(-1, -1), rim_w=2)
    hits = []
    for k, (wx, face, ph, fy) in enumerate(((150, 1, 0.0, ly - 32), (275, 1, 1.9, ly + 184),
                                             (930, -1, 0.8, ly - 32), (805, -1, 2.7, ly + 184))):
        swing = (math.sin(t * 6.5 + ph) + 1) / 2
        pose = dict(view="side", face=face, build="lean", bun=True, dhoti=True, lean_deg=12,
                    arms=[(lerp(55, 160, swing), -35), (85, -25)], legs=[(12, 20), (-8, 10)])
        draw_layer(f, cam, figure_bbox(wx, fy, 230), lambda pen, wx=wx, fy=fy, pose=pose: figure(pen, wx, fy, 230, pose),
                   (44, 20, 16), rim=RIM, rim_dir=(-face, -0.6), rim_w=2)
        hits.append((wx + face * 92, fy - 150, ph))
    for hx, hy, ph in hits:
        k = ((t * 6.5 + ph + math.pi / 2) / (2 * math.pi)) % 1.0
        if k < 0.3:
            add_glow(f, hx, hy, 34, (255, 236, 180), 1.4 * (1 - k / 0.3), 1.4)
        f = particles(f, cam, t + ph, int(hx), 7, (hx - 14, hy - 8, hx + 14, hy + 8), (0, 0), 3.5, (236, 214, 180),
                      life=0.8, amount=0.9, gravity=320)
    return np.clip(f, 0, 255)


@lru_cache(maxsize=1)
def _carve_rock():
    base = rock_tex(H, W, (150, 126, 106), light_from=-1, seed=142, streak=0.22)
    chips = streaks(H, W, 143, sx=10, sy=10)  # rough, chipped surface
    speck = noise2(H, W, 0.8, 144)
    return np.clip(base * (1 + 0.07 * chips + 0.05 * speck)[..., None], 0, 255)


LIQUIDS = [  # name, colour, opacity, in the order the script names them
    ("milk", (250, 250, 244), 0.90),
    ("curd", (243, 234, 203), 0.95),
    ("kesar", (247, 140, 26), 0.86),
    ("chandan", (228, 202, 142), 0.93),
]


def wobbly(pts, t, amp=6.0, freq=3.0, n=26):
    """Points along a cubic bezier with a travelling wobble, for liquid."""
    p0, p1, p2, p3 = pts
    out = []
    for i in range(n + 1):
        u = i / n
        a_, b_, c_, e_ = (1 - u) ** 3, 3 * (1 - u) ** 2 * u, 3 * (1 - u) * u ** 2, u ** 3
        x = a_ * p0[0] + b_ * p1[0] + c_ * p2[0] + e_ * p3[0]
        y = a_ * p0[1] + b_ * p1[1] + c_ * p2[1] + e_ * p3[1]
        out.append((x + amp * math.sin(u * freq * 2 * math.pi - t * 9) * u, y))
    return out


def liquid(pen, pts, w0, w1, upto=1.0):
    n = len(pts) - 1
    last = max(1, int(n * upto))
    for i in range(last):
        pen.capsule(pts[i], pts[i + 1], lerp(w0, w1, i / n) / 2, lerp(w0, w1, (i + 1) / n) / 2)


@lru_cache(maxsize=4)
def _mask_image(path):
    return Image.open(path).convert("L")


def mask_on_screen(path, to_screen, w, h):
    """A greyscale mask of a photo (any resolution) mapped through the shot's camera, as a w x h 0..1 array."""
    im = _mask_image(str(path))
    x0, y0 = to_screen(0.0, 0.0)
    x1, y1 = to_screen(1.0, 1.0)
    kx, ky = im.width / (x1 - x0), im.height / (y1 - y0)
    box = (max(0.0, -x0 * kx), max(0.0, -y0 * ky), min(im.width, (W - x0) * kx), min(im.height, (H - y0) * ky))
    return np.asarray(im.resize((w, h), Image.BILINEAR, box=box), np.float32) / 255.0


@lru_cache(maxsize=8)
def _column_speeds(w, seed):
    """How fast each column of liquid runs: a slow variation, plus a few narrow drips that run ahead."""
    rng = np.random.default_rng(seed)
    xs = np.arange(w, dtype=np.float32)
    knots = np.linspace(0, w, 6)  # steep changes from column to column read as icicles, so keep it gentle
    v = np.interp(xs, knots, rng.uniform(0.84, 0.97, len(knots)))
    k = np.exp(-(np.arange(-60, 61) / 28.0) ** 2)
    v = np.convolve(np.pad(v, 60, mode="edge"), k / k.sum(), mode="valid")
    for _ in range(9):
        v += rng.uniform(0.03, 0.075) * np.exp(-((xs - rng.uniform(0, w)) / rng.uniform(7, 13)) ** 2)
    return v.astype(np.float32)


def overlay_abhishek(frame, t, dur, p, to_screen):
    """The abhishek on a real photo of the statue: milk, curd, saffron and sandal pour from above the frame,
    one after another on the words, and run down the head and shoulders, each colouring over the last. The
    liquid is clipped to the statue's silhouette and shaded by the photo's own light.
    p: mask (greyscale PNG of the statue, relative to the work folder; make one with `scenes.py mask`),
    head (x, y of the top of the head), half (head half-width), chin (y), all as fractions of the picture,
    starts (seconds into the shot at which each liquid starts)."""
    h2, w2 = H // 2, W // 2
    body = mask_on_screen(WORK / p["mask"], to_screen, w2, h2)
    hx, hy = to_screen(*p["head"])
    hw = abs(to_screen(p["head"][0] + p["half"], p["head"][1])[0] - hx)
    fh = to_screen(p["head"][0], p["chin"])[1] - hy
    f = frame.copy()
    small = np.asarray(Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).resize((w2, h2), Image.BILINEAR), np.float32)
    lum = small @ np.array([0.299, 0.587, 0.114], np.float32)
    on = body > 0.5
    ref = np.percentile(lum[on], 94) if on.any() else 128.0
    shade = np.clip(lum / max(ref, 1.0), 0, 1.2)
    ys = (np.arange(h2, dtype=np.float32) * 2)[:, None]
    xs = np.arange(w2, dtype=np.float32) * 2
    coat = np.zeros((h2, w2, 4), np.float32)  # premultiplied colour + alpha
    starts = p.get("starts", [0.3, 1.3, 2.3, 3.3])
    cam = (0, 0, 1.0)
    for i, (name, col, opacity) in enumerate(LIQUIDS):
        age = t - starts[i] - 0.18
        if age <= 0:
            continue
        cx_ = hx + (i - 1.5) * hw * 0.3
        spread = hw * (0.42 + 1.55 * ease(age / 2.0))
        side = np.exp(-np.abs((xs - cx_) / spread) ** 4)
        front = hy - 30 + fh * 2.0 * (1 - math.exp(-age / 1.15)) * _column_speeds(w2, 170 + i)
        cov = np.clip((front[None, :] - ys) / 70, 0, 1) * side[None, :] * body
        off = h2 - min(h2, int(t * 140))  # slide down a double-height texture; np.roll would show its seam
        tex = streaks(2 * h2, w2, 180 + i, sx=6, sy=150)[off:off + h2]
        a = cov * np.clip(0.80 + 0.2 * tex, 0.42, 1.0) * opacity
        rgb = np.asarray(col, np.float32) * (0.40 + 0.64 * shade)[..., None] + 80 * np.clip(tex - 1.1, 0, 1)[..., None]
        coat[..., :3] = coat[..., :3] * (1 - a[..., None]) + rgb * a[..., None]
        coat[..., 3] = coat[..., 3] * (1 - a) + a
    if coat[..., 3].max() > 0:
        up = np.asarray(Image.fromarray(np.dstack([np.clip(coat[..., :3], 0, 255), coat[..., 3:] * 255]).astype(np.uint8),
                                        "RGBA").resize((W, H), Image.BILINEAR), np.float32)
        f = f * (1 - up[..., 3:] / 255) + up[..., :3]
    for i, (name, col, opacity) in enumerate(LIQUIDS):  # the falling stream of each pour, and its splash
        st = starts[i]
        stop = seg(t, st + 1.5, st + 2.0)
        if t < st or stop >= 1:
            continue
        cx_ = hx + (i - 1.5) * hw * 0.3
        flow = clamp((t - st) / 0.22)
        top_y = lerp(-40, hy, stop)
        sway = math.sin(t * 3 + i) * 10
        pts = wobbly([(cx_ + sway, top_y), (cx_ + sway * 0.6, lerp(top_y, hy, 0.4)), (cx_, lerp(top_y, hy, 0.75)),
                      (cx_, hy + 14)], t, amp=4, freq=2)
        draw_layer(f, cam, (cx_ - 80, -60, cx_ + 80, hy + 50), lambda pen, pts=pts, flow=flow: liquid(pen, pts, 30, 21, flow),
                   col, alpha=opacity, soft=1.5, rim=(255, 255, 255), rim_dir=(-1, 0), rim_w=4)
        for j in range(5):
            q = (t * 2.2 + j / 5) % 1.0 * flow
            px_, py_ = pts[min(len(pts) - 1, int(q * (len(pts) - 1)))]
            add_glow(f, px_ - 5, py_, 12, (255, 255, 255), 0.45 * (1 - stop), 1.4)
        if flow >= 1:
            for j in range(10):
                ang = -math.pi * (0.1 + 0.8 * j / 9)
                k = ((t - st) * 1.8 + j * 0.11) % 1.0
                add_glow(f, cx_ + math.cos(ang) * 120 * k, hy + math.sin(ang) * 110 * k + 190 * k * k,
                         9, col, 1.1 * (1 - k) * (1 - stop), 1.2)
    return np.clip(f, 0, 255)


def leaf_shape(pen, base, ang, length):
    dx, dy = math.cos(ang), math.sin(ang)
    up, down = [], []
    for k in range(13):
        u = k / 12
        half = math.sin(math.pi * u ** 0.8) * 0.36 * length
        cx_, cy_ = base[0] + dx * u * length, base[1] + dy * u * length
        up.append((cx_ - dy * half, cy_ + dx * half))
        down.append((cx_ + dy * half, cy_ - dx * half))
    pen.poly(up + down[::-1])


def overlay_vines(frame, t, dur, p, to_screen):
    """Creepers climb the legs of the real statue, leaves unfolding behind the growing tip.
    p: legs [(centre x, half-width)] as fractions of the picture, y0 (ankles) and y1 (top) as y fractions,
    turns (wraps per leg), start and grow (seconds)."""
    u = seg(t, p.get("start", 0.1), p.get("start", 0.1) + p.get("grow", dur * 0.85))
    f = frame.copy()
    lum = frame @ np.array([0.299, 0.587, 0.114], np.float32)
    cam = (0, 0, 1.0)

    def lit(rgb):  # the plant takes the photo's own light
        def col(a, b, c, d):
            shade = np.clip(lum[b:d, a:c] / 165, 0.38, 1.25)
            return np.asarray(rgb, np.float32) * shade[..., None]
        return col

    for li, (lc, lw) in enumerate(p["legs"]):
        n, turns = 90, p.get("turns", 2.2)
        pts, front = [], []
        for i in range(n + 1):
            q = i / n
            ang = q * turns * 2 * math.pi + li * 1.3
            pts.append(to_screen(lc + math.sin(ang) * lw, lerp(p["y0"], p["y1"], q)))
            front.append(math.cos(ang) > -0.08)  # the part of the spiral in front of the leg
        reach = u * n

        def stem(pen, off=(0, 0)):
            for i in range(n):
                if i >= reach:
                    break
                if not front[i]:
                    continue
                k = min(1.0, reach - i)
                a, b = pts[i], pts[i + 1]
                end = (lerp(a[0], b[0], k), lerp(a[1], b[1], k))
                r0, r1 = lerp(7.5, 3.2, i / n), lerp(7.5, 3.2, (i + 1) / n)
                pen.capsule((a[0] + off[0], a[1] + off[1]), (end[0] + off[0], end[1] + off[1]), r0, r1)

        def leaves(pen, off=(0, 0), which=0):
            for i in range(4, n, 5):
                if i >= reach or not front[i] or (i // 5) % 2 != which:
                    continue
                g = ease((reach - i) / 10)
                if g < 0.03:
                    continue
                a, b = pts[i - 1], pts[i + 1]
                along = math.atan2(b[1] - a[1], b[0] - a[0])
                side = 1 if (i // 5) % 3 else -1
                leaf_shape(pen, (pts[i][0] + off[0], pts[i][1] + off[1]), along + side * 0.95,
                           (92 - 34 * i / n) * g)

        xs = [q[0] for q in pts]
        ys = [q[1] for q in pts]
        bb = (min(xs) - 110, min(ys) - 110, max(xs) + 110, max(ys) + 110)
        off = (12, 16)
        draw_layer(f, cam, bb, lambda pen: (stem(pen, off), leaves(pen, off, 0), leaves(pen, off, 1)), (26, 18, 10),
                   alpha=0.34, soft=5)
        draw_layer(f, cam, bb, stem, lit((92, 96, 40)), rim=(206, 212, 140), rim_dir=(-1, -1), rim_w=1.6)
        draw_layer(f, cam, bb, lambda pen: leaves(pen, which=0), lit((104, 134, 48)), rim=(220, 232, 150),
                   rim_dir=(-1, -1), rim_w=2)
        draw_layer(f, cam, bb, lambda pen: leaves(pen, which=1), lit((134, 152, 58)), rim=(230, 236, 160),
                   rim_dir=(-1, -1), rim_w=2)
        if 0.01 < u < 0.995:
            tip = pts[min(n, int(reach))]
            add_glow(f, tip[0], tip[1], 30, (226, 250, 150), 0.55, 1.5)
    return np.clip(f, 0, 255)


OVERLAYS = {"ruler": overlay_ruler, "vines": overlay_vines, "carve": overlay_carve, "abhishek": overlay_abhishek}
SCENES = {name[6:]: fn for name, fn in globals().items() if name.startswith("scene_")}


def render(name, t, dur, p):
    return SCENES[name](t, dur, p or {})


def overlay(name, frame, t, dur, p, to_screen):
    return OVERLAYS[name](frame, t, dur, p or {}, to_screen)


def make_mask(work, key, below=118):
    """Mask of a statue that is darker than the sky behind it: threshold the graded photo and keep the shape
    under the bottom centre. Writes images/masks/<key>.png and a red preview beside it; look at the preview."""
    from scipy import ndimage as nd
    im = Image.open(Path(work) / "images" / "graded" / f"{key}.jpg").convert("RGB")
    a = np.asarray(im.resize((im.width // 4, im.height // 4), Image.BILINEAR), np.float32)
    m = nd.binary_opening(a @ np.array([0.299, 0.587, 0.114], np.float32) < below, iterations=1)
    lab, _ = nd.label(m)
    keep = lab == lab[int(m.shape[0] * 0.9), int(m.shape[1] * 0.5)]
    keep = nd.binary_fill_holes(nd.binary_closing(keep, iterations=3))
    out = Path(work) / "images" / "masks"
    out.mkdir(parents=True, exist_ok=True)
    Image.fromarray((keep * 255).astype(np.uint8)).save(out / f"{key}.png")
    a[keep] = a[keep] * 0.4 + np.array([255, 40, 40]) * 0.6
    Image.fromarray(a.astype(np.uint8)).save(out / f"{key}_preview.jpg")
    print(f"{out / (key + '.png')}  ({keep.mean():.0%} of the picture) - check {key}_preview.jpg")


def _cli():
    import argparse
    import time as _t
    if sys.argv[1:2] == ["mask"]:
        mp = argparse.ArgumentParser(prog="scenes.py mask")
        mp.add_argument("work")
        mp.add_argument("key")
        mp.add_argument("--below", type=int, default=118, help="luminance under which a pixel is statue")
        m = mp.parse_args(sys.argv[2:])
        make_mask(m.work, m.key, m.below)
        return
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("times", nargs="*", type=float)
    ap.add_argument("--dur", type=float, default=4.0)
    ap.add_argument("--out", default=str(Path.home() / "scene_test"))
    ap.add_argument("--work", default=None)
    ap.add_argument("--p", default="{}")
    a = ap.parse_args()
    global WORK
    if a.work:
        WORK = Path(a.work)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    times = a.times or [0.0, a.dur / 2, a.dur]
    ims = []
    vig = gfx.vignette(0.40)[..., None]
    for t in times:
        t0 = _t.time()
        fr = render(a.name, t, a.dur, json.loads(a.p))
        im = Image.fromarray(np.clip(fr * vig, 0, 255).astype(np.uint8))
        im.save(out / f"{a.name}_{t:05.2f}.jpg", quality=88)
        ims.append(im)
        print(f"{a.name} t={t:.2f}: {_t.time() - t0:.2f}s")
    sheet = Image.new("RGB", (360 * len(ims), 640))
    for i, im in enumerate(ims):
        sheet.paste(im.resize((360, 640), Image.LANCZOS), (360 * i, 0))
    sheet.save(out / f"{a.name}_sheet.jpg", quality=88)
    print(out / f"{a.name}_sheet.jpg")


if __name__ == "__main__":
    _cli()

"""Graphics for the Jain Dharohar look: warm photo grade, maroon-and-gold banners, parchment scrolls, map pin,
dust motes, light leaks. Import this module before anything else that imports PIL (see below).

Devanagari needs complex text layout. Pillow's Windows wheel has libraqm built in but loads FriBiDi at runtime,
and Python 3.8+ only finds DLLs in folders registered with os.add_dll_directory. So this module registers a
folder holding fribidi.dll before PIL.ImageFont loads: $FRIBIDI_DIR, or <skill>/.cache/fribidi, which it fills
from Strawberry Perl's or MSYS2's FriBiDi the first time. Without it, matras and conjuncts render broken.
"""
import math
import os
import shutil
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
FONTS = SKILL / "assets" / "fonts"
FRIBIDI_SOURCES = [Path("C:/Strawberry/c/bin/libfribidi-0__.dll"), Path("C:/msys64/mingw64/bin/libfribidi-0.dll"),
                   Path("C:/msys64/ucrt64/bin/libfribidi-0.dll")]


def _register_fribidi():
    if not hasattr(os, "add_dll_directory"):
        return  # Linux/macOS: Pillow finds libfribidi through the normal library search path
    cache = SKILL / ".cache" / "fribidi"
    if not (cache / "fribidi.dll").exists():
        for src in FRIBIDI_SOURCES:
            if src.exists():
                cache.mkdir(parents=True, exist_ok=True)
                shutil.copy(src, cache / "fribidi.dll")
                break
    for d in (os.environ.get("FRIBIDI_DIR"), cache):
        if d and Path(d).is_dir():
            os.add_dll_directory(str(d))


_register_fribidi()

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter, ImageFont, features  # noqa: E402

if not features.check("raqm"):
    raise SystemExit("Pillow cannot shape Devanagari (no raqm/FriBiDi). Put fribidi.dll in a folder and set "
                     "FRIBIDI_DIR to it, or install Strawberry Perl or MSYS2's fribidi. See brew-video SKILL.md, Setup.")

W, H = 1080, 1920
FONT_MAIN = FONTS / "Laila-Bold.ttf"  # banners: bold, lining numerals, renders ई and ि correctly
FONT_DISPLAY = FONTS / "YatraOne-Regular.ttf"  # big display words: "लेकिन...", "जय जिनेंद्र"

MAROON_TOP = (128, 22, 30)
MAROON_BOT = (62, 6, 12)
GOLD_STOPS = [(0.0, (255, 247, 214)), (0.38, (250, 214, 112)), (0.55, (232, 172, 58)), (1.0, (178, 112, 26))]
INK = (74, 12, 18)


@lru_cache(maxsize=64)
def font(size, display=False):
    return ImageFont.truetype(str(FONT_DISPLAY if display else FONT_MAIN), size, layout_engine=ImageFont.Layout.RAQM)


# ---------------------------------------------------------------- helpers

def vgradient(w, h, stops):
    """Vertical gradient image from [(pos, (r,g,b)), ...]."""
    ys = np.linspace(0, 1, h)[:, None]
    out = np.zeros((h, 1, 3), np.float32)
    pos = [s[0] for s in stops]
    for c in range(3):
        out[:, 0, c] = np.interp(ys[:, 0], pos, [s[1][c] for s in stops])
    return Image.fromarray(np.repeat(out, w, axis=1).clip(0, 255).astype(np.uint8), "RGB")


def ease_out_back(u, k=1.4):
    u = min(max(u, 0.0), 1.0) - 1
    return 1 + (k + 1) * u ** 3 + k * u ** 2


def smooth(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def text_block_mask(lines, fnt, spacing=1.18, stroke=0):
    """Mask of centred lines of text, tight to the ink. Returns (mask, width, height)."""
    masks = []
    for line in lines:
        x0, y0, x1, y1 = fnt.getbbox(line, stroke_width=stroke)
        m = Image.new("L", (x1 - x0, y1 - y0), 0)
        ImageDraw.Draw(m).text((-x0, -y0), line, font=fnt, fill=255, stroke_width=stroke, stroke_fill=255)
        masks.append((m, y0))
    asc, desc = fnt.getmetrics()
    step = int((asc + desc) * spacing * 0.78)
    w = max(m.width for m, _ in masks)
    # first line's ink top to last line's ink bottom
    tops = [i * step + y0 for i, (_, y0) in enumerate(masks)]
    bottoms = [t + m.height for t, (m, _) in zip(tops, masks)]
    top, bottom = min(tops), max(bottoms)
    out = Image.new("L", (w, bottom - top), 0)
    for t, (m, _) in zip(tops, masks):
        out.paste(m, ((w - m.width) // 2, t - top))
    return out


def gold_text(lines, size, display=False, outline=4, glow=True, fill_stops=GOLD_STOPS, outline_color=(36, 4, 6)):
    """Gold-gradient text with a dark outline and soft shadow, as RGBA."""
    fnt = font(size, display)
    core = text_block_mask(lines, fnt)
    pad = outline + 18
    w, h = core.width + 2 * pad, core.height + 2 * pad
    core_p = Image.new("L", (w, h), 0)
    core_p.paste(core, (pad, pad))
    ol = core_p.filter(ImageFilter.MaxFilter(2 * outline + 1)) if outline else core_p
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if glow:
        sh = ol.filter(ImageFilter.GaussianBlur(7)).point(lambda v: int(v * 0.75))
        shadow = Image.new("RGBA", (w, h), (10, 0, 0, 255))
        shadow.putalpha(sh)
        out.alpha_composite(shadow, (0, 4))
    dark = Image.new("RGBA", (w, h), outline_color + (255,))
    dark.putalpha(ol)
    out.alpha_composite(dark)
    gold = vgradient(w, h, [(pad / h + s * (core.height / h), c) for s, c in fill_stops]).convert("RGBA")
    gold.putalpha(core_p)
    out.alpha_composite(gold)
    return out


def ink_text(lines, size, color=INK, display=False):
    """Dark text for parchment, with a faint light emboss below."""
    fnt = font(size, display)
    core = text_block_mask(lines, fnt)
    pad = 6
    w, h = core.width + 2 * pad, core.height + 2 * pad
    m = Image.new("L", (w, h), 0)
    m.paste(core, (pad, pad))
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    hi = Image.new("RGBA", (w, h), (255, 246, 220, 255))
    hi.putalpha(m.point(lambda v: v * 60 // 100))
    out.alpha_composite(hi, (0, 2))
    ink = Image.new("RGBA", (w, h), color + (255,))
    ink.putalpha(m)
    out.alpha_composite(ink)
    return out


# ---------------------------------------------------------------- banners

def _lotus(d, cx, cy, s, fill, outline):
    """Small three-petal lotus crest."""
    for ang, sc in ((0, 1.0), (-38, 0.8), (38, 0.8)):
        pet = Image.new("L", (int(4 * s), int(4 * s)), 0)
        ImageDraw.Draw(pet).ellipse((1.5 * s, 0.4 * s, 2.5 * s, 2.0 * s), fill=255)
        pet = pet.rotate(ang, resample=Image.BICUBIC, center=(2 * s, 2.0 * s))
        yield pet, (int(cx - 2 * s), int(cy - 2.0 * s)), sc


def maroon_banner(lines, size=78, display=False, pad=(64, 30), min_w=0, crest=True):
    """Deep maroon plate, double gold border, corner diamonds, lotus crest; gold text. RGBA, 2x supersampled."""
    txt = gold_text(lines, size, display)
    S = 2
    tw, th = txt.size
    bw = max(min_w, tw - 36 + 2 * pad[0])
    bh = th - 36 + 2 * pad[1]
    margin = 40
    Wb, Hb = bw + 2 * margin, bh + 2 * margin
    big = Image.new("RGBA", (Wb * S, Hb * S), (0, 0, 0, 0))
    r = 26 * S
    box = (margin * S, margin * S, (margin + bw) * S, (margin + bh) * S)

    # shadow
    sh = Image.new("L", big.size, 0)
    ImageDraw.Draw(sh).rounded_rectangle((box[0], box[1] + 14 * S, box[2], box[3] + 14 * S), r, fill=170)
    sh = sh.filter(ImageFilter.GaussianBlur(18 * S))
    shadow = Image.new("RGBA", big.size, (0, 0, 0, 255))
    shadow.putalpha(sh)
    big.alpha_composite(shadow)

    # gold outer frame
    frame_m = Image.new("L", big.size, 0)
    ImageDraw.Draw(frame_m).rounded_rectangle(box, r, fill=255)
    gold = vgradient(big.width, big.height, [(0, (255, 236, 170)), (0.5, (214, 150, 44)), (1, (150, 92, 20))]).convert("RGBA")
    gold.putalpha(frame_m)
    big.alpha_composite(gold)

    # maroon plate
    inset = 7 * S
    plate_box = (box[0] + inset, box[1] + inset, box[2] - inset, box[3] - inset)
    plate_m = Image.new("L", big.size, 0)
    ImageDraw.Draw(plate_m).rounded_rectangle(plate_box, r - inset, fill=255)
    plate = vgradient(big.width, big.height, [(0, MAROON_TOP), (0.55, (98, 14, 22)), (1, MAROON_BOT)]).convert("RGBA")
    # soft inner light at the top centre
    glow = Image.new("L", big.size, 0)
    gx, gy = big.width // 2, plate_box[1]
    ImageDraw.Draw(glow).ellipse((gx - bw * S * 0.45, gy - bh * S * 0.7, gx + bw * S * 0.45, gy + bh * S * 0.55), fill=70)
    glow = glow.filter(ImageFilter.GaussianBlur(30 * S))
    plate = Image.composite(Image.new("RGBA", big.size, (190, 60, 50, 255)), plate, glow)
    plate.putalpha(plate_m)
    big.alpha_composite(plate)

    # inner thin gold line
    d = ImageDraw.Draw(big)
    i2 = 15 * S
    line_box = (box[0] + i2, box[1] + i2, box[2] - i2, box[3] - i2)
    d.rounded_rectangle(line_box, r - i2 + 4 * S, outline=(232, 182, 80, 255), width=2 * S)

    # corner diamonds and side beads
    def diamond(cx, cy, s, col):
        d.polygon([(cx, cy - s), (cx + s, cy), (cx, cy + s), (cx - s, cy)], fill=col)
    for cx, cy in ((line_box[0], line_box[1]), (line_box[2], line_box[1]), (line_box[0], line_box[3]), (line_box[2], line_box[3])):
        diamond(cx, cy, 9 * S, (255, 222, 130, 255))
        diamond(cx, cy, 4 * S, (120, 20, 26, 255))
    for cx in (box[0] + inset // 2, box[2] - inset // 2):
        cy = (box[1] + box[3]) // 2
        diamond(cx, cy, 13 * S, (255, 226, 140, 255))
        diamond(cx, cy, 6 * S, (130, 24, 30, 255))

    if crest:  # lotus crest sitting on the top edge
        cx, cy = big.width // 2, box[1] + 2 * S
        s = 11 * S
        for pet, pos, _ in _lotus(d, cx, cy, s, None, None):
            o = pet.filter(ImageFilter.MaxFilter(5))
            dark = Image.new("RGBA", pet.size, (90, 40, 6, 255))
            dark.putalpha(o)
            big.alpha_composite(dark, pos)
            g = vgradient(pet.width, pet.height, [(0, (255, 244, 200)), (1, (214, 150, 44))]).convert("RGBA")
            g.putalpha(pet)
            big.alpha_composite(g, pos)
        diamond(cx, cy + 6 * S, 5 * S, (255, 236, 170, 255))

    out = big.resize((Wb, Hb), Image.LANCZOS)
    out.alpha_composite(txt, ((Wb - tw) // 2, (Hb - th) // 2 + 2))
    return out


def _noise(h, w, sigma, rng):
    n = Image.fromarray((rng.random((h, w)) * 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(sigma))
    a = np.asarray(n, np.float32)
    return (a - a.mean()) / (a.std() + 1e-6)


def parchment_banner(lines, size=72, display=False, pad=(70, 34), seed=3, color=INK):
    """Parchment scroll with rolled ends; dark maroon text. RGBA."""
    rng = np.random.default_rng(seed)
    txt = ink_text(lines, size, color, display)
    tw, th = txt.size
    bw, bh = tw + 2 * pad[0], th + 2 * pad[1]
    rod_w, rod_extra = 30, 22
    margin = 36
    Wb, Hb = bw + 2 * rod_w + 2 * margin, bh + 2 * rod_extra + 2 * margin
    out = Image.new("RGBA", (Wb, Hb), (0, 0, 0, 0))
    bx, by = margin + rod_w, margin + rod_extra

    # paper texture
    base = np.array([236, 214, 164], np.float32)
    blot = _noise(bh, bw, 28, rng) * 0.055 + _noise(bh, bw, 6, rng) * 0.025 + _noise(bh, bw, 1, rng) * 0.02
    yy, xx = np.mgrid[0:bh, 0:bw]
    ex = np.minimum(xx, bw - 1 - xx) / (bw * 0.5)
    ey = np.minimum(yy, bh - 1 - yy) / (bh * 0.5)
    edge = np.clip(np.minimum(ex * 2.6, ey * 2.0), 0, 1) ** 0.6
    shade = (0.70 + 0.30 * edge) * (1 + blot)
    paper = np.clip(base[None, None, :] * shade[..., None] * np.array([1.0, 0.97, 0.9]), 0, 255).astype(np.uint8)
    pm = Image.fromarray(paper, "RGB").convert("RGBA")
    # ragged top and bottom edge
    alpha = np.full((bh, bw), 255, np.uint8)
    rag = (_noise(1, bw, 3, rng)[0] * 2.2 + 3).clip(0, 7).astype(int)
    rag2 = (_noise(1, bw, 3, rng)[0] * 2.2 + 3).clip(0, 7).astype(int)
    for x in range(bw):
        alpha[: rag[x], x] = 0
        alpha[bh - rag2[x]:, x] = 0
    pm.putalpha(Image.fromarray(alpha, "L"))

    sh = Image.new("L", (Wb, Hb), 0)
    ImageDraw.Draw(sh).rectangle((bx, by + 12, bx + bw, by + bh + 12), fill=150)
    sh = sh.filter(ImageFilter.GaussianBlur(16))
    shadow = Image.new("RGBA", (Wb, Hb), (0, 0, 0, 255))
    shadow.putalpha(sh)
    out.alpha_composite(shadow)
    out.alpha_composite(pm, (bx, by))

    # rolled ends: shaded cylinders with gold knobs
    cyl_h = bh + 2 * rod_extra
    xs = np.linspace(-1, 1, rod_w)
    prof = np.clip(0.55 + 0.45 * np.cos(xs * math.pi / 2) ** 0.8 - 0.15 * (xs > 0.3), 0.3, 1.0)
    cyl = np.clip(np.array([214, 180, 118])[None, :] * prof[:, None], 0, 255).astype(np.uint8)
    cyl_img = Image.fromarray(np.repeat(cyl[None, :, :], cyl_h, axis=0), "RGB").convert("RGBA")
    cm = Image.new("L", (rod_w, cyl_h), 0)
    ImageDraw.Draw(cm).rounded_rectangle((0, 0, rod_w - 1, cyl_h - 1), rod_w // 2, fill=255)
    cyl_img.putalpha(cm)
    for x in (bx - rod_w + 6, bx + bw - 6):
        out.alpha_composite(cyl_img, (x, by - rod_extra))
        d = ImageDraw.Draw(out)
        for ky in (by - rod_extra - 6, by + bh + rod_extra - 10):
            kx = x + rod_w // 2
            d.ellipse((kx - 11, ky - 2, kx + 11, ky + 16), fill=(120, 74, 18, 255))
            d.ellipse((kx - 9, ky, kx + 9, ky + 13), fill=(236, 186, 80, 255))
            d.ellipse((kx - 4, ky + 2, kx + 3, ky + 6), fill=(255, 240, 190, 255))
    out.alpha_composite(txt, (bx + (bw - tw) // 2, by + (bh - th) // 2))
    return out


def tag(lines, size=40):
    """Small cream-on-maroon label, used above or below a main banner."""
    txt = gold_text(lines, size, outline=2, glow=False,
                    fill_stops=[(0, (255, 248, 226)), (1, (246, 220, 160))])
    tw, th = txt.size
    w, h = tw - 20 + 2 * 34, th - 20 + 2 * 12
    S = 2
    big = Image.new("RGBA", ((w + 40) * S, (h + 40) * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    sh = Image.new("L", big.size, 0)
    ImageDraw.Draw(sh).rounded_rectangle((20 * S, 26 * S, (20 + w) * S, (26 + h) * S), h * S // 2, fill=150)
    shadow = Image.new("RGBA", big.size, (0, 0, 0, 255))
    shadow.putalpha(sh.filter(ImageFilter.GaussianBlur(10 * S)))
    big.alpha_composite(shadow)
    d.rounded_rectangle((20 * S, 20 * S, (20 + w) * S, (20 + h) * S), h * S // 2, fill=(110, 16, 24, 236),
                        outline=(234, 184, 82, 255), width=3 * S)
    out = big.resize((w + 40, h + 40), Image.LANCZOS)
    out.alpha_composite(txt, ((out.width - tw) // 2, (out.height - th) // 2))
    return out


# ---------------------------------------------------------------- photo grade

def grade(img, warmth=1.0, sat=1.18, contrast=1.08, lift=0.03, bloom=0.22):
    """Warm golden-hour grade for a photo: levels, warm split-tone, saturation, highlight bloom."""
    a = np.asarray(img.convert("RGB"), np.float32) / 255.0
    lo, hi = np.percentile(a, 0.6), np.percentile(a, 99.6)
    a = np.clip((a - lo) / max(hi - lo, 1e-3), 0, 1)
    a = np.clip((a - 0.5) * contrast + 0.5, 0, 1)
    lum = a @ np.array([0.299, 0.587, 0.114], np.float32)
    # split tone: shadows toward deep red-brown, highlights toward gold
    sh_t = np.array([0.10, 0.03, 0.00], np.float32) * warmth
    hi_t = np.array([0.06, 0.025, -0.07], np.float32) * warmth
    a = a + (1 - lum)[..., None] ** 2 * sh_t * 0.6 + lum[..., None] ** 1.5 * hi_t
    a = a * (1 - lift) + lift * np.array([0.16, 0.08, 0.04], np.float32)
    lum = a @ np.array([0.299, 0.587, 0.114], np.float32)
    # tame saturated blue skies so the warm subject leads
    blue = np.clip((a[..., 2] - np.maximum(a[..., 0], a[..., 1])) * 4, 0, 1)[..., None]
    a = a + blue * ((lum[..., None] - a) * 0.4 + np.array([0.03, 0.015, -0.03], np.float32))
    a = lum[..., None] + (a - lum[..., None]) * sat
    a = np.clip(a, 0, 1)
    if bloom:
        hi_mask = np.clip((lum - 0.62) / 0.38, 0, 1)[..., None] * a
        b = Image.fromarray((hi_mask * 255).astype(np.uint8), "RGB").filter(ImageFilter.GaussianBlur(max(6, img.width // 90)))
        bb = np.asarray(b, np.float32) / 255.0 * np.array([1.0, 0.85, 0.6], np.float32)
        a = 1 - (1 - a) * (1 - bb * bloom)
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB")


def light_leak(where, w=W, h=H):
    """Soft warm sun glow from a corner, 0..1 float map, for a screen blend."""
    cx, cy = {"tl": (0.12, 0.06), "tr": (0.88, 0.06), "tc": (0.5, -0.04)}[where]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((xx - cx * w) / w) ** 2 + ((yy - cy * h) / w) ** 2)
    g = np.exp(-(d / 0.62) ** 2)
    return (g[..., None] * np.array([1.0, 0.74, 0.42], np.float32)).astype(np.float32)


def vignette(strength=0.42, w=W, h=H):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx, ny = (xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2)
    r = np.sqrt(nx ** 2 * 0.9 + ny ** 2 * 0.75)
    return (1 - strength * np.clip(r - 0.35, 0, None) ** 1.6).astype(np.float32)


# ---------------------------------------------------------------- dust / bokeh

class Dust:
    """Slow golden dust motes drifting upward, added on top of the picture."""

    def __init__(self, n=34, seed=7):
        rng = np.random.default_rng(seed)
        self.p = [dict(x=rng.uniform(0, W), y=rng.uniform(0, H), r=rng.uniform(2.5, 10), v=rng.uniform(10, 34),
                       sw=rng.uniform(8, 30), ph=rng.uniform(0, 6.28), b=rng.uniform(0.25, 0.9),
                       tw=rng.uniform(0.4, 1.3)) for _ in range(n)]
        self.sprites = {}

    def sprite(self, r):
        k = round(r * 2) / 2
        if k not in self.sprites:
            s = int(k * 4) + 3
            yy, xx = np.mgrid[0:s, 0:s].astype(np.float32) - (s - 1) / 2
            g = np.exp(-(xx ** 2 + yy ** 2) / (2 * (k * 0.9) ** 2))
            self.sprites[k] = g[..., None] * np.array([255, 214, 140], np.float32)
        return self.sprites[k]

    def draw(self, frame, t, amount):
        if amount <= 0:
            return frame
        for q in self.p:
            y = (q["y"] - q["v"] * t) % (H + 60) - 30
            x = q["x"] + q["sw"] * math.sin(t * 0.5 + q["ph"])
            a = amount * q["b"] * (0.55 + 0.45 * math.sin(t * q["tw"] + q["ph"]))
            sp = self.sprite(q["r"])
            s = sp.shape[0]
            x0, y0 = int(x - s / 2), int(y - s / 2)
            xa, ya, xb, yb = max(x0, 0), max(y0, 0), min(x0 + s, W), min(y0 + s, H)
            if xa >= xb or ya >= yb:
                continue
            frame[ya:yb, xa:xb] += sp[ya - y0:yb - y0, xa - x0:xb - x0] * a
        return frame


# ---------------------------------------------------------------- map pin

def map_pin(scale=1.0):
    """Gold-rimmed maroon map pin, tip at the bottom centre. Returns (RGBA, tip_xy)."""
    S = 4
    w, h = int(70 * scale), int(100 * scale)
    big = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    cx, cy, r = w * S / 2, w * S / 2, w * S / 2 - 3 * S
    d.polygon([(cx - r * 0.72, cy + r * 0.55), (cx + r * 0.72, cy + r * 0.55), (cx, h * S - 2 * S)], fill=(234, 184, 82, 255))
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(234, 184, 82, 255))
    r2 = r - 6 * S
    d.polygon([(cx - r2 * 0.7, cy + r2 * 0.6), (cx + r2 * 0.7, cy + r2 * 0.6), (cx, h * S - 12 * S)], fill=(150, 18, 28, 255))
    d.ellipse((cx - r2, cy - r2, cx + r2, cy + r2), fill=(150, 18, 28, 255))
    r3 = r2 * 0.42
    d.ellipse((cx - r3, cy - r3, cx + r3, cy + r3), fill=(255, 236, 170, 255))
    return big.resize((w, h), Image.LANCZOS), (w // 2, h - 1)

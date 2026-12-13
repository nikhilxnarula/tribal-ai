"""Grade downloaded pictures to the channel's warm golden look: images/raw/<key>.* -> images/graded/<key>.jpg.

  python prepare_images.py <work> [keys...]      # default: every picture in images/raw

Per-picture options come from <work>/images/grade.json, e.g.
  {"0351": {"mode": "sepia"}, "L004": {"mode": "framed", "y": 0.42},
   "L023": {"crop": [0, 0, 1, 0.8], "sat": 1.05}, "0174": {"warmth": 1.2}}
mode   photo (default): levels, warm split-tone, tamed blue sky, saturation, highlight bloom
       sepia: old photographs, for "history says" beats
       framed: a painting or manuscript too small or too wide for a full-bleed 9:16 crop, shown in a gold
               frame over a blurred copy of itself; y = the frame's centre height (0..1)
crop   [left, top, right, bottom] fractions, applied first (e.g. to cut a museum label off a photo)
warmth, sat, contrast, lift, bloom   grade strengths (defaults 1.0, 1.18, 1.08, 0.03, 0.22)

Photos are scaled down so the 9:16 window is at most 1.4x the frame (1512x2688): sharp at the zooms the
plans use, and light enough for three render workers.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gfx  # noqa: E402  (first: registers FriBiDi before PIL loads its font module)

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter, ImageOps  # noqa: E402

TARGET_H, TARGET_W = 2688, 1512
EXTS = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp"}


def working_size(im):
    iw, ih = im.size
    s = min(1.0, TARGET_H / ih) if iw / ih > 1080 / 1920 else min(1.0, TARGET_W / iw)
    return im if s >= 0.999 else im.resize((round(iw * s), round(ih * s)), Image.LANCZOS)


def sepia(im):
    g = np.asarray(ImageOps.autocontrast(im.convert("L"), cutoff=1), np.float32) / 255
    lo, hi = np.array([46, 26, 14], np.float32), np.array([250, 228, 186], np.float32)
    a = lo + (hi - lo) * g[..., None] ** 0.95
    out = Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGB")
    return gfx.grade(out, warmth=0.6, sat=1.0, contrast=1.05, bloom=0.1)


def framed(im, y_frac):
    """Picture in a gold frame over a blurred, darkened copy of itself, on a 1.25x frame canvas."""
    cw, ch = int(1080 * 1.25), int(1920 * 1.25)
    bg = ImageOps.fit(im, (cw // 4, ch // 4), Image.LANCZOS).filter(ImageFilter.GaussianBlur(10)).resize((cw, ch), Image.BICUBIC)
    bg = Image.fromarray((np.asarray(bg, np.float32) * np.array([0.42, 0.33, 0.28])).astype(np.uint8), "RGB")
    fw = int(cw * 0.9)
    fg = im.resize((fw, round(im.height * fw / im.width)), Image.LANCZOS)
    fg = gfx.grade(fg, warmth=0.5, sat=1.06, contrast=1.04, bloom=0.08)
    canvas = bg.convert("RGBA")
    x, y = (cw - fw) // 2, int(ch * y_frac - fg.height / 2)
    b = 16
    sh = Image.new("L", (cw, ch), 0)
    ImageDraw.Draw(sh).rectangle((x - b, y - b + 22, x + fw + b, y + fg.height + b + 22), fill=200)
    shadow = Image.new("RGBA", (cw, ch), (0, 0, 0, 255))
    shadow.putalpha(sh.filter(ImageFilter.GaussianBlur(26)))
    canvas.alpha_composite(shadow)
    frame = gfx.vgradient(fw + 2 * b, fg.height + 2 * b,
                          [(0, (255, 232, 160)), (0.5, (204, 142, 42)), (1, (140, 86, 18))]).convert("RGBA")
    canvas.alpha_composite(frame, (x - b, y - b))
    ImageDraw.Draw(canvas).rectangle((x - 5, y - 5, x + fw + 4, y + fg.height + 4), outline=(70, 30, 8, 255), width=3)
    canvas.paste(fg, (x, y))
    return canvas.convert("RGB")


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    work = Path(sys.argv[1])
    keys = set(sys.argv[2:])
    raw, out_dir = work / "images" / "raw", work / "images" / "graded"
    out_dir.mkdir(parents=True, exist_ok=True)
    gj = work / "images" / "grade.json"
    settings = json.loads(gj.read_text(encoding="utf-8")) if gj.exists() else {}
    files = sorted(f for f in raw.iterdir() if f.suffix.lower() in EXTS and not f.stem.startswith("map"))
    for f in files:
        key = f.stem
        if keys and key not in keys:
            continue
        opt = settings.get(key, {})
        im = ImageOps.exif_transpose(Image.open(f)).convert("RGB")
        if "crop" in opt:
            l, t, r, b = opt["crop"]
            im = im.crop((int(l * im.width), int(t * im.height), int(r * im.width), int(b * im.height)))
        mode = opt.get("mode", "photo")
        if mode == "framed":
            out = framed(im, opt.get("y", 0.45))
        else:
            im = working_size(im)
            if mode == "sepia":
                out = sepia(im)
            else:
                out = gfx.grade(im, warmth=opt.get("warmth", 1.0), sat=opt.get("sat", 1.18),
                                contrast=opt.get("contrast", 1.08), lift=opt.get("lift", 0.03),
                                bloom=opt.get("bloom", 0.22))
        out.save(out_dir / f"{key}.jpg", quality=94)
        print(key, mode, out.size, flush=True)


if __name__ == "__main__":
    main()

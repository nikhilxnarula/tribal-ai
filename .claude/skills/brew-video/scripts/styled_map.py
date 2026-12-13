"""Place-intro map: a Commons district locator map restyled to the channel's look, with the pin position.

  python styled_map.py <work> --map "File:Hassan in Karnataka (India).svg" --module "India Karnataka" \
      --lat 12.8586 --lon 76.4870 [--inset 0.262 0.215]

What it does:
1. Downloads a 3840 px render of the map (borders stay crisp at a 2.5x zoom; the 1280 px render looked
   stair-stepped) to images/raw/map_src.png and records its credit under "map" in images/credits.json.
2. Reads the map's bounds from Wikipedia's Module:Location map/data/<module> (the "<District> in <State>
   (India).svg" maps are derivatives of "India <State> location map.svg" and share its geometry) and puts the
   pin at the given latitude and longitude. It checks that the pin lands inside the highlighted district.
3. Restyles the PlaneMad colour scheme: dark maroon surroundings, dark sea, parchment-gold state, glowing
   saffron district. --inset blanks the top-left box (width, height as fractions) that holds the small India
   map: India-wide maps carry disputed-border shading that viewers in India object to, so leave it out.
4. Writes images/graded/map.png, images/map.json (pin, end_view framing the district, pin_screen_end = where
   the pin sits on screen when the zoom ends, for the place-name label) and images/map_preview.jpg.
Then use MAP() in plan.py; it reads map.json.
"""
import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gfx  # noqa: E402,F401  (first: registers FriBiDi before PIL loads its font module)

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

from commons import fetch, info, polite_open  # noqa: E402

CLASSES = {  # PlaneMad locator-map colour -> new colour
    (198, 236, 255): (24, 34, 46),    # sea
    (245, 245, 245): (52, 20, 18),    # neighbouring states
    (225, 225, 225): (52, 20, 18),    # grey fill
    (254, 254, 233): (226, 192, 128),  # the state
    (193, 40, 56): (246, 150, 40),    # the highlighted district
    (100, 100, 100): (92, 46, 20),    # borders
    (132, 188, 213): (40, 56, 70),    # coast line
}
HIGHLIGHT, STATE = 4, 3  # indexes in CLASSES


def bounds(module):
    url = ("https://en.wikipedia.org/w/index.php?title=" + ("Module:Location_map/data/" + module).replace(" ", "_")
           + "&action=raw")
    with polite_open(url) as r:
        text = r.read().decode("utf-8")
    vals = {k: float(re.search(rf"\b{k}\s*=\s*(-?[\d.]+)", text).group(1)) for k in ("top", "bottom", "left", "right")}
    return vals, text


def restyle(src, inset):
    bg = Image.new("RGBA", src.size, (245, 245, 245, 255))
    bg.alpha_composite(src.convert("RGBA"))
    a = np.asarray(bg.convert("RGB"), np.float32).copy()
    h, w = a.shape[:2]
    if inset:
        a[: int(h * inset[1]), : int(w * inset[0])] = (245, 245, 245)
    src_c = np.array(list(CLASSES.keys()), np.float32)
    dst_c = np.array(list(CLASSES.values()), np.float32)
    out = np.empty((h, w, 3), np.float32)
    hl = np.empty((h, w), np.float32)
    land = np.empty((h, w), np.float32)
    sure = 0
    for r0 in range(0, h, 256):  # bands of rows keep memory low on a 3840x5443 map
        blk = a[r0:r0 + 256]
        dist = ((blk[..., None, :] - src_c[None, None]) ** 2).sum(-1)
        wts = np.exp(-(dist - dist.min(-1, keepdims=True)) / 40.0)
        wts /= wts.sum(-1, keepdims=True)
        out[r0:r0 + 256] = wts @ dst_c
        hl[r0:r0 + 256] = wts[..., HIGHLIGHT]
        land[r0:r0 + 256] = wts[..., STATE] + wts[..., HIGHLIGHT]
        sure += int((dist.min(-1) < 300).sum())
    k = w / 1280  # texture and glow sizes were tuned on a 1280 px map
    rng = np.random.default_rng(5)
    tex = Image.fromarray((rng.random((h, w)) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6 * k))
    out *= (1 + 0.05 * (np.asarray(tex, np.float32) - 127) / 127 * land)[..., None]
    glow = Image.fromarray((hl * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(24 * k))
    out += (np.asarray(glow, np.float32) / 255)[..., None] * np.array([90, 50, 0], np.float32) * (1 - hl[..., None])
    return Image.fromarray(out.clip(0, 255).astype(np.uint8), "RGB"), hl, sure / (h * w)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("work")
    ap.add_argument("--map", required=True, help='Commons title, e.g. "File:Hassan in Karnataka (India).svg"')
    ap.add_argument("--module", required=True, help='Location map module, e.g. "India Karnataka"')
    ap.add_argument("--lat", type=float, required=True)
    ap.add_argument("--lon", type=float, required=True)
    ap.add_argument("--inset", type=float, nargs=2, metavar=("W", "H"), help="blank this top-left box (fractions)")
    ap.add_argument("--margin", type=float, default=0.3, help="space around the district in the end view")
    a = ap.parse_args()
    work = Path(a.work)
    raw, graded = work / "images" / "raw", work / "images" / "graded"
    raw.mkdir(parents=True, exist_ok=True)
    graded.mkdir(parents=True, exist_ok=True)

    r = info([a.map], 3840)[0]
    src_path = raw / "map_src.png"
    fetch(r["thumb"], src_path)
    cred_path = work / "images" / "credits.json"
    credits = json.loads(cred_path.read_text(encoding="utf-8")) if cred_path.exists() else {}
    credits["map"] = {k: r[k] for k in ("title", "artist", "license", "page", "w", "h")}
    cred_path.write_text(json.dumps(credits, ensure_ascii=False, indent=1), encoding="utf-8")

    b, module_text = bounds(a.module)
    fx = (a.lon - b["left"]) / (b["right"] - b["left"])
    fy = (b["top"] - a.lat) / (b["top"] - b["bottom"])
    src = Image.open(src_path)
    w, h = src.size
    px = src.convert("RGB").getpixel((int(fx * w), int(fy * h)))
    inside = sum((p - q) ** 2 for p, q in zip(px, (193, 40, 56))) < 1500
    print(f"map {w}x{h}, bounds {b}, pin at ({fx:.4f}, {fy:.4f}), pixel {px}: "
          + ("inside the highlighted district" if inside else "WARN not on the highlight colour; check the module"))

    styled, hl, sure = restyle(src, a.inset)
    if sure < 0.85:
        print(f"WARN only {sure:.0%} of pixels match the PlaneMad colours; this map may need its own palette")
    styled.save(graded / "map.png")

    ys, xs = np.nonzero(hl > 0.5)
    x0, x1, y0, y1 = xs.min() / w, xs.max() / w, ys.min() / h, ys.max() / h
    bw = h * 9 / 16 if w / h > 9 / 16 else w  # zoom 1 window, in pixels
    bh = h if w / h > 9 / 16 else w * 16 / 9
    m = 1 + 2 * a.margin
    z = min(bw / ((x1 - x0) * w * m), bh / ((y1 - y0) * h * m))
    z = max(1.2, min(3.5, z))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    ww, wh = bw / z, bh / z
    left = min(max(cx * w - ww / 2, 0), w - ww)
    top = min(max(cy * h - wh / 2, 0), h - wh)
    sx, sy = (fx * w - left) * 1080 / ww, (fy * h - top) * 1920 / wh
    info_out = {"pin": [round(float(fx), 4), round(float(fy), 4)], "end_view": [round(float(cx), 4), round(float(cy), 4), round(float(z), 2)],
                "pin_screen_end": [round(sx), round(sy)], "district_box": [round(v, 4) for v in (x0, y0, x1, y1)],
                "map": a.map, "module": a.module, "lat": a.lat, "lon": a.lon}
    (work / "images" / "map.json").write_text(json.dumps(info_out, indent=1), encoding="utf-8")

    prev = styled.resize((1080, 1920), Image.BICUBIC, box=(left, top, left + ww, top + wh))
    pin, (tx, ty) = gfx.map_pin(1.25)
    prev = prev.convert("RGBA")
    prev.alpha_composite(pin, (int(sx - tx), int(sy - ty)))
    prev.convert("RGB").resize((540, 960)).save(work / "images" / "map_preview.jpg", quality=88)
    print(f"end view {info_out['end_view']}, pin on screen at {info_out['pin_screen_end']} -> images/map.json, "
          "images/map_preview.jpg")
    if not 80 < sx < 1000 or not 300 < sy < 1450:
        print("WARN the pin ends near the frame edge; set MAP(b=...) by hand")


if __name__ == "__main__":
    main()

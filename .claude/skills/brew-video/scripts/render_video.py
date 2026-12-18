"""Render the silent 9:16 video from a plan.json (written by a video's plan.py with planlib).

Photos get a slow zoom or pan and cross-dissolve into each other, optionally with an animated overlay drawn on
the photo (scenes.py: a measuring ruler, creepers growing, the rock being carved away, kalash pots pouring);
scene shots are animated illustrations drawn in code (scenes.py); clip shots play real video footage prepared
by prepare_clip.py; the map shot drops a pin on the place;
maroon/parchment banners pop in with a gold shine; dust motes, vignette, light leaks and warm flashes on the turns.
Image paths in the plan are relative to the plan's folder (the video's work folder); segments, stills and the
default output go there too.

  python render_video.py --plan <work>/plan.json                      # full render -> <work>/video.mp4
  python render_video.py --plan <work>/plan.json --segments 0,1       # redo some segments, keep the others
  python render_video.py --plan <work>/plan.json --stills mid         # one QA still per shot + a labelled sheet
  python render_video.py --plan <work>/plan.json --stills edges       # first and last moment of every shot
  python render_video.py --plan <work>/plan.json --stills 1.0,5.5,12  # chosen times
The video is always cut into --chunks segments (default 6) so a partial re-render lines up with the full one.
"""
import argparse
import json
import math
import subprocess
import sys
import time
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gfx  # noqa: E402  (first: registers the FriBiDi DLL before PIL loads its font module)
import scenes  # noqa: E402

import imageio_ffmpeg  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

from gfx import H, W  # noqa: E402

FPS = 30
ROOT = None  # the plan's folder
PLAN = None
VIG = None
DUST = None
IMG_CACHE = {}
BANNER_CACHE = {}
LEAK_CACHE = {}


def load_plan(path):
    plan = json.loads(Path(path).read_text(encoding="utf-8"))
    for i, s in enumerate(plan["shots"]):
        s["_i"] = i
    return plan


def init(plan_path):
    global PLAN, VIG, DUST, ROOT
    ROOT = Path(plan_path).resolve().parent
    scenes.WORK = ROOT
    PLAN = load_plan(plan_path)
    VIG = gfx.vignette(0.40)[..., None]
    DUST = gfx.Dust(n=36)


def img(path):
    if path not in IMG_CACHE:
        if len(IMG_CACHE) > 4:
            IMG_CACHE.pop(next(iter(IMG_CACHE)))
        IMG_CACHE[path] = Image.open(ROOT / path).convert("RGB")
    return IMG_CACHE[path]


# ---------------------------------------------------------------- shots

def kb_window(iw, ih, cx, cy, z):
    if iw / ih > W / H:
        bh, bw = ih, ih * W / H
    else:
        bw, bh = iw, iw * H / W
    w, h = bw / z, bh / z
    x0 = min(max(cx * iw - w / 2, 0), iw - w)
    y0 = min(max(cy * ih - h / 2, 0), ih - h)
    return x0, y0, w, h


def lerp(a, b, u):
    return a + (b - a) * u


def photo_frame(s, u, t_local=0.0, dur=1.0):
    im = img(s["src"])
    a, b = s["a"], s["b"]
    ue = u if s.get("linear", True) else gfx.smooth(u)
    z = a[2] * (b[2] / a[2]) ** ue
    x0, y0, w, h = kb_window(im.width, im.height, lerp(a[0], b[0], ue), lerp(a[1], b[1], ue), z)
    frame = np.asarray(im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h)), np.float32)
    if s.get("overlay"):  # animation drawn on the photo, in the photo's own coordinates
        iw, ih = im.size

        def to_screen(fx, fy):
            return ((fx * iw - x0) * W / w, (fy * ih - y0) * H / h)
        frame = scenes.overlay(s["overlay"], frame, t_local, dur, s.get("op", {}), to_screen)
    return frame


CLIP_CACHE = {}


def clip_frame(s, t_local):
    """A frame of real footage, pre-cut to 9:16 and graded by prepare_clip.py into <src>/0000.jpg ..."""
    folder = ROOT / s["src"]
    if folder not in CLIP_CACHE:
        CLIP_CACHE[folder] = sorted(folder.glob("*.jpg"))
    files = CLIP_CACHE[folder]
    i = int(s.get("start", 0) * FPS + t_local * FPS * s.get("speed", 1.0))
    f = files[max(0, min(len(files) - 1, i))]
    return np.asarray(Image.open(f).convert("RGB"), np.float32)


def map_frame(s, t_local, dur):
    """Locator map: slow push from the whole state to the district, then a pin drop with pulsing rings."""
    im = img(s["src"])
    u = gfx.smooth(min(1.0, t_local / max(0.1, s.get("zoom_dur", dur))))
    a, b = s["a"], s["b"]
    z = a[2] * (b[2] / a[2]) ** u
    x0, y0, w, h = kb_window(im.width, im.height, lerp(a[0], b[0], u), lerp(a[1], b[1], u), z)
    frame = im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h)).convert("RGBA")
    sc = W / w
    px, py = (s["pin"][0] * im.width - x0) * sc, (s["pin"][1] * im.height - y0) * sc

    # pulsing rings under the pin
    tp = t_local - s.get("pin_t", 0.8)
    if tp > 0.2:
        ring = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ring)
        for k in range(3):
            ph = ((tp - 0.2) * 0.8 + k / 3) % 1.0
            r = 14 + ph * 90
            al = int(220 * (1 - ph) ** 1.5)
            d.ellipse((px - r, py - r * 0.42, px + r, py + r * 0.42), outline=(255, 214, 120, al), width=4)
        frame.alpha_composite(ring)
    if tp > 0:
        pin, (tx, ty) = gfx.map_pin(1.25)
        drop = max(0.0, 1 - tp / 0.45)
        bounce = abs(math.sin(min(tp, 0.9) * 7)) * 14 * max(0, 1 - tp / 0.9) if tp > 0.45 else 0
        oy = -220 * drop ** 2 - bounce
        al = min(1.0, tp / 0.2)
        if al < 1:
            pin.putalpha(pin.getchannel("A").point(lambda v: int(v * al)))
        frame.alpha_composite(pin, (int(px - tx), int(py - ty + oy)))
    return np.asarray(frame.convert("RGB"), np.float32)


def shot_frame(s, t):
    dur = s["t1"] - s["t0"]
    u = min(max((t - s["t0"]) / dur, 0.0), 1.0)
    if s["type"] == "map":
        return map_frame(s, t - s["t0"], dur)
    if s["type"] == "scene":
        return scenes.render(s["scene"], t - s["t0"], dur, s.get("p", {}))
    if s["type"] == "clip":
        return clip_frame(s, t - s["t0"])
    return photo_frame(s, u, t - s["t0"], dur)


def active_shots(t):
    """(shot, weight) pairs; a shot fades in over its 'fade' seconds on top of the one before it."""
    acts = [s for s in PLAN["shots"] if s["t0"] <= t < s["t1"]]
    if not acts:
        acts = [PLAN["shots"][-1]] if t >= PLAN["shots"][-1]["t0"] else [PLAN["shots"][0]]
    acts.sort(key=lambda s: s["t0"])
    out = []
    remaining = 1.0
    for s in reversed(acts):  # latest shot on top
        fade = s.get("fade", 0.5)
        wgt = 1.0 if fade <= 0 or s is acts[0] else gfx.smooth((t - s["t0"]) / fade)
        wgt *= remaining
        out.append((s, wgt))
        remaining -= wgt
        if remaining <= 1e-4:
            break
    return [(s, w) for s, w in out if w > 1e-4]


# ---------------------------------------------------------------- banners

def banner_img(bn):
    key = json.dumps({k: bn[k] for k in ("kind", "lines", "size") if k in bn}, ensure_ascii=False)
    if key not in BANNER_CACHE:
        kind, lines, size = bn["kind"], bn["lines"], bn.get("size", 72)
        if kind == "maroon":
            im = gfx.maroon_banner(lines, size, display=bn.get("display", False))
        elif kind == "parchment":
            im = gfx.parchment_banner(lines, size, display=bn.get("display", False))
        elif kind == "tag":
            im = gfx.tag(lines, size)
        elif kind == "gold":  # free-standing gold text
            im = gfx.gold_text(lines, size, display=bn.get("display", False), outline=5)
        else:
            raise ValueError(kind)
        BANNER_CACHE[key] = im
    return BANNER_CACHE[key]


def shine(im, p):
    """Diagonal light band across the banner at position p (0..1)."""
    a = np.asarray(im, np.float32)
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    c = p * (w + h * 0.6) - h * 0.3
    band = np.exp(-((xx - c - (yy - h / 2) * 0.55) ** 2) / (2 * (0.06 * w) ** 2))
    a[..., :3] = np.clip(a[..., :3] + band[..., None] * np.array([110, 95, 60], np.float32) * (a[..., 3:4] / 255), 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def draw_banners(frame, t):
    for bn in PLAN["banners"]:
        if not (bn["t0"] <= t < bn["t1"]):
            continue
        im = banner_img(bn)
        te, tx = t - bn["t0"], bn["t1"] - t
        enter = bn.get("enter", 0.45)
        s, al, dy = 1.0, 1.0, 0.0
        if te < enter:
            u = te / enter
            s = 0.80 + 0.20 * gfx.ease_out_back(u)
            al = gfx.smooth(u * 1.7)
            dy = (1 - gfx.smooth(u)) * 26
        if tx < 0.3:
            v = 1 - tx / 0.3
            al *= 1 - gfx.smooth(v)
            s *= 1 + 0.04 * v
        if bn.get("shine", True) and 0.3 < te < 1.3:
            im = shine(im, (te - 0.3) / 1.0)
        if abs(s - 1) > 1e-3:
            im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.BICUBIC)
        if al < 0.999:
            im = im.copy()
            im.putalpha(im.getchannel("A").point(lambda v: int(v * al)))
        x = int(bn.get("x", W / 2) - im.width / 2)
        y = int(bn["y"] - im.height / 2 + dy)
        frame.alpha_composite(im, (x, y))
    return frame


# ---------------------------------------------------------------- frame

def render(t):
    acc = None
    dust = 0.0
    leaks = {}
    for s, wgt in active_shots(t):
        f = shot_frame(s, t)
        acc = f * wgt if acc is None else acc + f * wgt
        dust += s.get("dust", 0.5) * wgt
        if s.get("glow"):
            leaks[s["glow"]] = leaks.get(s["glow"], 0.0) + s.get("glow_amt", 0.35) * wgt
    acc *= VIG
    for where, amt in leaks.items():  # warm sun glow, screen blend
        if where not in LEAK_CACHE:
            LEAK_CACHE[where] = gfx.light_leak(where) * 255
        acc = acc + LEAK_CACHE[where] * amt * (1 - acc / 255)
    acc = DUST.draw(acc, t, dust * 0.9)
    for fl in PLAN.get("flashes", []):
        d = (t - fl["t"]) / (fl.get("dur", 0.5) / 2.5)
        if abs(d) < 3:
            a = fl.get("peak", 0.6) * math.exp(-d * d)
            acc = acc + (np.array([255, 236, 190], np.float32) - acc) * a
    fade_in, fade_out = PLAN.get("fade_in", 0.0), PLAN.get("fade_out", 0.0)
    k = 1.0
    if fade_in and t < fade_in:
        k = gfx.smooth(t / fade_in)
    if fade_out and t > PLAN["duration"] - fade_out:
        k = gfx.smooth((PLAN["duration"] - t) / fade_out)
    frame = Image.fromarray(np.clip(acc, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    frame = draw_banners(frame, t).convert("RGB")
    if k < 1:  # fade picture and banners together
        frame = Image.fromarray((np.asarray(frame, np.float32) * k).astype(np.uint8), "RGB")
    return frame


def encode_cmd(out):
    return [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
            "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-g", "60",
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
            "-movflags", "+faststart", str(out)]


def render_range(job):
    plan_path, f0, f1, out = job
    if PLAN is None:
        init(plan_path)
    t0 = time.time()
    with subprocess.Popen(encode_cmd(out), stdin=subprocess.PIPE) as proc:
        for n in range(f0, f1):
            proc.stdin.write(render(n / FPS).tobytes())
    if proc.returncode:
        raise RuntimeError(f"ffmpeg failed for {out}")
    return out, f1 - f0, time.time() - t0


def stills(plan_path, spec, outdir):
    init(plan_path)
    d = ROOT / outdir
    d.mkdir(parents=True, exist_ok=True)
    for f in d.glob("*.jpg"):
        f.unlink()
    shots = PLAN["shots"]
    if spec in ("mid", "edges"):
        times = []
        for i, sh in enumerate(shots):
            # skip the dissolve overlaps so each still shows one shot
            a = sh["t0"] + sh.get("fade", 0.5) + 0.05
            b = shots[i + 1]["t0"] - 0.05 if i + 1 < len(shots) else sh["t1"] - 0.05
            b = max(a, b)
            pts = [(a + b) / 2] if spec == "mid" else [a, b]
            name = sh.get("scene") or Path(sh["src"]).stem
            times += [(t, f"{i:02d} {name} {sh.get('line', '')}") for t in pts]
    else:
        times = [(float(x), "") for x in spec.split(",")]
    files = []
    for t, label in times:
        f = d / f"t{t:07.2f}.jpg"
        render(t).save(f, quality=88)
        files.append((f, f"{t:.1f}s {label}".strip()))
    # labelled contact sheet, 8 across, for a quick look at framing and banners
    from PIL import ImageFont
    w, h, cols = 240, 427, 8
    rows = (len(files) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * (h + 22)), (20, 20, 20))
    dr = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("arial.ttf", 14)
    except OSError:
        font = ImageFont.load_default()
    for i, (f, label) in enumerate(files):
        x, y = (i % cols) * w, (i // cols) * (h + 22)
        sheet.paste(Image.open(f).resize((w, h), Image.LANCZOS), (x, y))
        dr.text((x + 4, y + h + 3), label, font=font, fill=(255, 215, 120))
    sheet_path = d / "sheet.jpg"
    sheet.save(sheet_path, quality=85)
    print(f"{len(files)} stills and {sheet_path}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plan", required=True)
    ap.add_argument("--out", help="default: <plan folder>/video.mp4")
    ap.add_argument("--workers", type=int, default=3, help="parallel renderers; each needs about 0.6 GB")
    ap.add_argument("--chunks", type=int, default=6, help="segments the video is cut into; keep it fixed per video")
    ap.add_argument("--segments", default="", help="re-render only these segment numbers, keep the others")
    ap.add_argument("--stills", default="", help="mid | edges | comma-separated times")
    ap.add_argument("--stills-dir", default="frames/stills")
    args = ap.parse_args()
    plan_path = str(Path(args.plan).resolve())
    root = Path(plan_path).parent

    if args.stills:
        stills(plan_path, args.stills, args.stills_dir)
        return

    plan = load_plan(plan_path)
    out = args.out or str(root / "video.mp4")
    n = int(round(plan["duration"] * FPS))
    k = args.chunks
    bounds = [round(i * n / k) for i in range(k + 1)]
    segdir = root / "segments"
    segdir.mkdir(exist_ok=True)
    layout = {"frames": n, "bounds": bounds}
    layout_file = segdir / "layout.json"
    if args.segments:
        # a partial re-render must use the same cut as the segments it is spliced with
        old = json.loads(layout_file.read_text()) if layout_file.exists() else None
        if old != layout:
            raise SystemExit(f"segments/layout.json is {old}, this run would cut {layout}: "
                             "the plan length or --chunks changed, so render the whole video instead")
    jobs = [(plan_path, bounds[i], bounds[i + 1], str(segdir / f"seg{i:02d}.mp4")) for i in range(k)]
    todo = [jobs[int(i)] for i in args.segments.split(",")] if args.segments else jobs
    t0 = time.time()
    with Pool(min(args.workers, len(todo))) as pool:
        for seg, frames, secs in pool.imap(render_range, todo):
            print(f"{Path(seg).name}: {frames} frames in {secs:.0f}s", flush=True)
    layout_file.write_text(json.dumps(layout))
    lst = segdir / "list.txt"
    lst.write_text("".join(f"file '{Path(j[3]).as_posix()}'\n" for j in jobs), encoding="utf-8")
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", str(lst), "-c", "copy", "-movflags", "+faststart", out], check=True)
    print(f"saved {out}: {n} frames, {n / FPS:.2f}s, in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()

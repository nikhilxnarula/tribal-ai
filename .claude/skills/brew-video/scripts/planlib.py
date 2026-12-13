"""Shot-plan helpers. A video's work/plan.py imports this, defines SEQ and calls build().

    import sys; sys.path.insert(0, r"<this folder>")
    from planlib import S, B, UP, LOW, MID, build
    SEQ = {"L01": ([S("dawn", a=(0.5, 0.5, 1.0), b=(0.5, 0.45, 1.12), fade=0)],
                   [B("plate", ["A headline"], 74, LOW, at=0.3, dur=3.0)]), ...}
    build(__file__, SEQ, flashes={"L04": 0.45})

The pictures are scene functions in work/scenes.py, drawn in code; a shot names one of them.

Timing model: each narration line owns the screen from just before it starts (LEAD) until just before the next
line starts. Its shots split that span by their `frac` weights; each shot dissolves in over its `fade` seconds
on top of the one before. Banners are timed from the line start (`at`), or from one of the line's shots (`on`).
See ../references/plan-format.md for every parameter and ../examples/ for a complete plan.
"""
import importlib.util
import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):  # Windows consoles default to cp1252, which cannot print Devanagari
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gfx  # noqa: E402  (first: registers FriBiDi before anything, scenes.py included, imports PIL's font module)

LEAD = 0.12   # cut a little before the line starts
TAIL = 2.6    # hold on the last card after the final line
# banner centre heights for a 1080x1920 Short: upper third, lower third, middle
UP, LOW, MID = 400, 1330, 860
CAPTION_Y = 1440  # burned-in captions sit just above the Shorts title area


def S(scene, frac=1.0, a=(0.5, 0.5, 1.0), b=(0.5, 0.5, 1.08), fade=0.5, dust=0.0, glow=None, glow_amt=0.35, **params):
    """A shot of one scene function from scenes.py, called as scene(t, u, size, **params).

    a and b are the camera [centre x, centre y, zoom] at start and end, as fractions of the scene image; zoom 1
    shows the whole image. dust (0..1) adds drifting motes, glow ("tl"/"tr"/"tc") a warm corner light leak."""
    d = {"scene": scene, "params": params, "frac": frac, "a": list(a), "b": list(b), "fade": fade, "dust": dust}
    if glow:
        d["glow"], d["glow_amt"] = glow, glow_amt
    return d


def B(kind, lines, size, y, at=0.25, dur=None, on=None, end_on=None, hold_to_end=False, **kw):
    """A banner. kind: plate | parchment | tag | title | caption. lines: list of text lines. y: centre height
    (UP, LOW, MID or a number). at: seconds after the line starts, or after shot `on` of the line appears. Ends
    after `dur` s, when shot `end_on` appears, at the end of the video (hold_to_end), or by default when the
    line's span ends. Extra: x (centre), display (Yatra One font), shine (False to skip the sweep),
    enter (pop-in seconds)."""
    d = {"kind": kind, "lines": list(lines), "size": size, "y": y, "at": at, "dur": dur, "hold_to_end": hold_to_end}
    if on is not None:
        d["on"] = on
    if end_on is not None:
        d["end_on"] = end_on
    d.update(kw)
    return d


def caption_chunks(text, max_chars=30):
    """Split a line into short subtitle chunks without breaking words."""
    chunks, cur = [], []
    for w in text.split():
        if cur and len(" ".join(cur + [w])) > max_chars:
            chunks.append(" ".join(cur))
            cur = []
        cur.append(w)
    return chunks + ([" ".join(cur)] if cur else [])


def load_scenes(path):
    """Import a video's scenes.py, with this folder importable so scenes can use gfx and scenelib."""
    sys.path.insert(0, str(Path(path).parent))
    spec = importlib.util.spec_from_file_location("video_scenes", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _banner_extent(bn):
    """Visible (opaque) width and height of a banner, without its soft shadow margin."""
    kind, lines, size = bn["kind"], bn["lines"], bn["size"]
    if kind == "plate":
        im = gfx.plate_banner(lines, size, display=bn.get("display", False))
    elif kind == "parchment":
        im = gfx.parchment_banner(lines, size, display=bn.get("display", False))
    elif kind == "tag":
        im = gfx.tag(lines, size)
    elif kind == "caption":
        im = gfx.caption(lines, size)
    else:
        im = gfx.gold_text(lines, size, display=bn.get("display", False), outline=5)
    box = im.getchannel("A").point(lambda v: 255 if v > 160 else 0).getbbox()
    return (box[2] - box[0], box[3] - box[1]) if box else im.size


def check(plan, work):
    """Warnings a person would otherwise find only in the stills."""
    warn = []
    w, h = plan["width"], plan["height"]
    portrait = h > w
    scenes = load_scenes(work / plan["scenes"])
    shots = plan["shots"]
    for i, s in enumerate(shots):
        if not callable(getattr(scenes, s["scene"], None)):
            warn.append(f"no scene function {s['scene']!r} in {plan['scenes']}")
        on_screen = (shots[i + 1]["t0"] if i + 1 < len(shots) else s["t1"]) - s["t0"]
        if on_screen < 2.0:
            warn.append(f"short shot {s['scene']} ({on_screen:.1f}s on screen) at {s['t0']:.1f}s")
    top, bottom = (h * 160 / 1920, h * 1500 / 1920) if portrait else (h * 0.04, h * 0.96)
    captions = [(b, _banner_extent(b)[1]) for b in plan["banners"] if b["kind"] == "caption"]
    for bn in plan["banners"]:
        bw, bh = _banner_extent(bn)
        x, y = bn.get("x", w / 2), bn["y"]
        left, right = x - bw / 2, x + bw / 2
        text = " / ".join(bn["lines"])
        if left < 0.01 * w or right > 0.99 * w:
            warn.append(f"banner wider than the frame ({bw}px): {text}")
        if not top <= y <= bottom:
            warn.append(f"banner at y={y} outside {top:.0f}-{bottom:.0f}: {text}")
        # Shorts puts the like/comment/share column at the right of the lower half
        if portrait and y > h * 950 / 1920 and right > w * 980 / 1080:
            warn.append(f"banner reaches x={right:.0f} under the Shorts side buttons (y={y}): {text}")
        if bn["kind"] != "caption" and any(c["t0"] < bn["t1"] and bn["t0"] < c["t1"]
                                           and abs(c["y"] - y) < (ch + bh) / 2 for c, ch in captions):
            warn.append(f"banner at y={y} overlaps the burned captions: {text}")
    return warn


def build(plan_py, seq, scenes="scenes.py", size=(1080, 1920), fps=30, theme=None, flashes=None, captions=False,
          lead=LEAD, tail=TAIL, fade_out=0.6, timings=None, check_banners=True):
    """Write plan.json beside plan_py from timings.json and SEQ; print a summary and warnings.

    captions=True burns short subtitle chunks of each line into the picture. `timings` replaces timings.json,
    for trying a plan before the narration exists."""
    work = Path(plan_py).resolve().parent
    tm = timings or json.loads((work / "timings.json").read_text(encoding="utf-8"))
    ids = [t["id"] for t in tm]
    missing = [i for i in ids if i not in seq]
    if missing:
        raise SystemExit(f"SEQ has no entry for {missing}")
    starts = {t["id"]: t["start"] for t in tm}
    total = round(tm[-1]["end"] + tail, 2)

    shots, banners, flash_list = [], [], []
    for i, lid in enumerate(ids):
        sh, bns = seq[lid]
        v0 = 0.0 if i == 0 else starts[lid] - lead
        v1 = total if i == len(ids) - 1 else starts[ids[i + 1]] - lead
        shot_t0 = []
        if sh:
            tot = sum(s["frac"] for s in sh)
            t = v0
            for s in sh:
                shot_t0.append(t)
                d = (v1 - v0) * s["frac"] / tot
                s = dict(s, t0=round(t, 3), t1=round(t + d, 3), line=lid)
                s.pop("frac")
                shots.append(s)
                t += d
        elif shots:  # no new picture: the last shot runs on
            shots[-1]["t1"] = round(v1, 3)
        else:
            raise SystemExit("the first line needs at least one shot")
        for b in bns:
            t0 = (shot_t0[b["on"]] + b["at"]) if "on" in b else (starts[lid] + b["at"])
            if b.get("hold_to_end"):
                t1 = total
            elif "end_on" in b:
                t1 = shot_t0[b["end_on"]] + 0.1
            elif b.get("dur"):
                t1 = t0 + b["dur"]
            else:
                t1 = v1
            bb = {k: v for k, v in b.items() if k not in ("at", "dur", "hold_to_end", "on", "end_on")}
            banners.append(dict(bb, t0=round(max(0.0, t0), 3), t1=round(t1, 3)))
        if captions:
            line = tm[i]
            chunks = caption_chunks(line["text"])
            span, total_chars = line["end"] - line["start"], sum(len(c) for c in chunks)
            t = line["start"]
            for c in chunks:
                d = span * len(c) / total_chars
                banners.append({"kind": "caption", "lines": [c], "size": 46, "y": round(CAPTION_Y * size[1] / 1920),
                                "t0": round(t, 3), "t1": round(t + d, 3), "shine": False, "enter": 0.01})
                t += d
        if flashes and lid in flashes:
            flash_list.append({"t": round(starts[lid] - 0.08, 3), "dur": 0.5, "peak": flashes[lid]})

    # each shot runs on through the dissolve into the next one
    for s, nxt in zip(shots, shots[1:]):
        s["t1"] = round(nxt["t0"] + nxt.get("fade", 0.5), 3)
    shots[-1]["t1"] = total

    plan = {"width": size[0], "height": size[1], "fps": fps, "duration": total, "fade_in": 0.0, "fade_out": fade_out,
            "scenes": scenes, "theme": theme, "shots": shots, "banners": banners, "flashes": flash_list}
    (work / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    lens = [nxt["t0"] - s["t0"] for s, nxt in zip(shots, shots[1:])] or [total]
    print(f"plan.json: {total}s, {len(shots)} shots (on screen {min(lens):.1f} to {max(lens):.1f}s, "
          f"mean {sum(lens) / len(lens):.1f}s), {len(banners)} banners, {len(flash_list)} flashes")
    if check_banners:
        if theme:
            gfx.set_theme(theme)
        for msg in check(plan, work):
            print("  WARN", msg)
    return plan

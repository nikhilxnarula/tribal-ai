"""Shot-plan helpers. A video's work/plan.py imports this, defines SEQ and calls build().

    import sys; sys.path.insert(0, r"D:/tribal-ai/.claude/skills/brew-video/scripts")
    from planlib import S, MAP, B, UP, LOW, MID, build
    SEQ = {"L01": ([S("0352", a=(0.5, 0.52, 1.0), b=(0.5, 0.44, 1.16), fade=0)],
                   [B("maroon", ["लगभग 1,000 साल पहले"], 70, LOW, at=0.35, dur=3.2)]), ...}
    build(__file__, SEQ, flashes={"L04": 0.45})

Timing model: each narration line owns the screen from just before it starts (LEAD) until just before the next
line starts. Its shots split that span by their `frac` weights; each shot dissolves in over its `fade` seconds
on top of the one before. Banners are timed from the line start (`at`), or from one of the line's shots (`on`).
See ../references/plan-format.md for every parameter and ../examples/shravanabelagola_plan.py for a full plan.
"""
import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):  # Windows consoles default to cp1252, which cannot print Devanagari
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

LEAD = 0.12   # cut a little before the line starts
TAIL = 2.6    # hold on the last card after the final line
# banner centre heights inside the Shorts safe area (1080x1920): upper third, lower third, middle
UP, LOW, MID = 400, 1330, 860
SAFE_TOP, SAFE_BOTTOM = 160, 1500  # Shorts puts search/camera above, title/channel/subscribe below
SIDE_BUTTONS_FROM_Y, SIDE_BUTTONS_X = 950, 980  # like/comment/share column on the right


def S(key, frac=1.0, a=(0.5, 0.5, 1.0), b=(0.5, 0.5, 1.12), fade=0.5, dust=0.5, glow=None, glow_amt=0.35,
      overlay=None, **kw):
    """A photo shot on images/graded/<key>.jpg. a and b are [centre x, centre y, zoom] at start and end:
    centres as fractions of the image, zoom 1 = the largest 9:16 window that fits the image.
    overlay=(name, {params}): an animation from scenes.py drawn on the photo in its own coordinates."""
    d = {"type": "photo", "src": f"images/graded/{key}.jpg", "frac": frac, "a": list(a), "b": list(b),
         "fade": fade, "dust": dust}
    if overlay:
        d["overlay"], d["op"] = overlay[0], overlay[1]
    if glow:
        d["glow"], d["glow_amt"] = glow, glow_amt
    d.update(kw)
    return d


def SC(scene, frac=1.0, fade=0.5, dust=0.4, glow=None, glow_amt=0.35, **p):
    """An animated scene drawn in code (scenes.py scene_<scene>); extra keyword arguments go to the scene."""
    d = {"type": "scene", "scene": scene, "frac": frac, "fade": fade, "dust": dust, "p": p}
    if glow:
        d["glow"], d["glow_amt"] = glow, glow_amt
    return d


def CLIP(key, frac=1.0, start=0.0, speed=1.0, fade=0.5, dust=0.3, glow=None, glow_amt=0.3):
    """Real video footage prepared by prepare_clip.py into clips/<key>/; start: seconds into the prepared clip."""
    d = {"type": "clip", "src": f"clips/{key}", "frac": frac, "start": start, "speed": speed, "fade": fade, "dust": dust}
    if glow:
        d["glow"], d["glow_amt"] = glow, glow_amt
    return d


def MAP(frac=1.15, a=(0.55, 0.5, 1.0), b=None, pin=None, pin_t=1.3, zoom_dur=2.2, fade=0.45, dust=0.2):
    """The styled locator map from styled_map.py. b (end view) and pin default to images/map.json."""
    return {"type": "map", "src": "images/graded/map.png", "frac": frac, "a": list(a), "b": b and list(b),
            "pin": pin and list(pin), "pin_t": pin_t, "zoom_dur": zoom_dur, "fade": fade, "dust": dust}


def B(kind, lines, size, y, at=0.25, dur=None, on=None, end_on=None, hold_to_end=False, **kw):
    """A banner. kind: maroon | parchment | tag | gold. lines: list of text lines (headline extracts of the
    script, nothing new). y: centre height (UP, LOW, MID or a number). at: seconds after the line starts, or
    after shot `on` of the line appears. Ends after `dur` s, when shot `end_on` appears, at the end of the
    video (hold_to_end), or by default when the line's span ends. Extra: x (centre), display (Yatra One font),
    shine (False to skip the gold sweep), enter (pop-in seconds)."""
    d = {"kind": kind, "lines": list(lines), "size": size, "y": y, "at": at, "dur": dur, "hold_to_end": hold_to_end}
    if on is not None:
        d["on"] = on
    if end_on is not None:
        d["end_on"] = end_on
    d.update(kw)
    return d


def _banner_extent(bn):
    """Visible (opaque) width of a banner, without its soft shadow margin."""
    import gfx  # imported late: it sets up Devanagari shaping
    kind, lines, size = bn["kind"], bn["lines"], bn["size"]
    if kind == "maroon":
        im = gfx.maroon_banner(lines, size, display=bn.get("display", False))
    elif kind == "parchment":
        im = gfx.parchment_banner(lines, size, display=bn.get("display", False))
    elif kind == "tag":
        im = gfx.tag(lines, size)
    else:
        im = gfx.gold_text(lines, size, display=bn.get("display", False), outline=5)
    box = im.getchannel("A").point(lambda v: 255 if v > 160 else 0).getbbox()
    return (box[2] - box[0]) if box else im.width


def check(plan, work):
    """Warnings a person would otherwise find only in the stills: missing images, banners off the safe area."""
    warn = []
    shots = plan["shots"]
    for i, s in enumerate(shots):
        if s["type"] == "clip" and not any((work / s["src"]).glob("*.jpg")):
            warn.append(f"missing clip frames {s['src']} (run prepare_clip.py)")
        elif s["type"] == "clip":
            have = len(list((work / s["src"]).glob("*.jpg"))) / 30
            need = s.get("start", 0) + (s["t1"] - s["t0"]) * s.get("speed", 1.0)
            if need > have + 0.05:
                warn.append(f"clip {s['src']} has {have:.1f}s of frames, the shot needs {need:.1f}s: it will freeze")
        elif s["type"] in ("photo", "map") and not (work / s["src"]).exists():
            warn.append(f"missing image {s['src']}")
        on_screen = (shots[i + 1]["t0"] if i + 1 < len(shots) else s["t1"]) - s["t0"]
        if on_screen < 2.0:
            warn.append(f"short shot {s.get('scene') or Path(s['src']).stem} ({on_screen:.1f}s on screen) at {s['t0']:.1f}s")
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    for bn in plan["banners"]:
        w = _banner_extent(bn)
        x = bn.get("x", 540)
        left, right = x - w / 2, x + w / 2
        text = " / ".join(bn["lines"])
        if left < 10 or right > 1070:
            warn.append(f"banner wider than the frame ({w}px): {text}")
        if not SAFE_TOP <= bn["y"] <= SAFE_BOTTOM:
            warn.append(f"banner at y={bn['y']} outside {SAFE_TOP}-{SAFE_BOTTOM}: {text}")
        if bn["y"] > SIDE_BUTTONS_FROM_Y and right > SIDE_BUTTONS_X:
            warn.append(f"banner reaches x={right:.0f} under the Shorts side buttons (y={bn['y']}): {text}")
    return warn


def build(plan_py, seq, flashes=None, lead=LEAD, tail=TAIL, fade_out=0.6, check_banners=True):
    """Write plan.json beside plan_py from timings.json and SEQ; print a summary and warnings."""
    work = Path(plan_py).resolve().parent
    tm = json.loads((work / "timings.json").read_text(encoding="utf-8"))
    ids = [t["id"] for t in tm]
    missing = [i for i in ids if i not in seq]
    if missing:
        raise SystemExit(f"SEQ has no entry for {missing}")
    starts = {t["id"]: t["start"] for t in tm}
    total = round(tm[-1]["end"] + tail, 2)
    map_info = work / "images" / "map.json"
    map_info = json.loads(map_info.read_text(encoding="utf-8")) if map_info.exists() else {}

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
                if s["type"] == "map":
                    s["pin"] = s["pin"] or map_info["pin"]
                    s["b"] = s["b"] or map_info["end_view"]
                shots.append(s)
                t += d
        else:  # no new picture: the last shot runs on
            shots[-1]["t1"] = round(v1, 3)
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
        if flashes and lid in flashes:
            flash_list.append({"t": round(starts[lid] - 0.08, 3), "dur": 0.5, "peak": flashes[lid]})

    # each shot runs on through the dissolve into the next one
    for s, nxt in zip(shots, shots[1:]):
        s["t1"] = round(nxt["t0"] + nxt.get("fade", 0.5), 3)
    shots[-1]["t1"] = total

    plan = {"duration": total, "fade_in": 0.0, "fade_out": fade_out, "shots": shots, "banners": banners,
            "flashes": flash_list}
    (work / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    lens = [nxt["t0"] - s["t0"] for s, nxt in zip(shots, shots[1:])]
    print(f"plan.json: {total}s, {len(shots)} shots (on screen {min(lens):.1f} to {max(lens):.1f}s, "
          f"mean {sum(lens) / len(lens):.1f}s), {len(banners)} banners, {len(flash_list)} flashes")
    if check_banners:
        for w in check(plan, work):
            print("  WARN", w)
    return plan

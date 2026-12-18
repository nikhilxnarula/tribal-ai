# Shot plan format (plan.py -> plan.json)

A video's `work/plan.py` holds the creative decisions: which picture each narration line shows, how the
camera moves on it, and which headline banners appear. `planlib.build()` turns it into `plan.json` using
`timings.json`, and `render_video.py` renders that. A complete, approved example:
`../examples/shravanabelagola_mixed_plan.py` (22 lines, 42 shots: photos, footage, drawn scenes and overlays, 148 s).
`../examples/shravanabelagola_plan.py` is the earlier photos-only cut of the same script.

```python
import sys
sys.path.insert(0, r"D:/tribal-ai/.claude/skills/brew-video/scripts")
from planlib import B, LOW, MAP, MID, S, UP, build

SEQ = {
    "L01": ([S("0352", a=(0.5, 0.52, 1.0), b=(0.5, 0.44, 1.16), fade=0, dust=0.8, glow="tr"),
             S("0293", a=(0.5, 0.3, 1.78), b=(0.5, 0.3, 1.6), glow="tl", glow_amt=0.3)],
            [B("maroon", ["लगभग 1,000 साल पहले"], 70, LOW, at=0.35, dur=3.2),
             B("maroon", ["एक ही विशाल चट्टान"], 74, LOW, on=1, at=0.3)]),
    ...
}
if __name__ == "__main__":
    build(__file__, SEQ, flashes={"L04": 0.45, "L14": 0.55, "L18": 0.5})
```

Every line id in `timings.json` needs an entry: `(shots, banners)`. An empty shot list lets the previous
shot run on under that line.

## Timing

A line owns the screen from 0.12 s before it starts until 0.12 s before the next line starts (the last line
until the end, plus a 2.6 s hold). Its shots share that span by their `frac` weights. Each shot dissolves in
over its own `fade` seconds on top of the previous one (0 = hard cut), and keeps moving through the dissolve.
Aim for 3 to 5 s on screen per shot: 1 shot for a line under 4 s, 2 for 5 to 8 s, 3 or 4 for longer lines.
The build prints the shortest and longest shot.

## S(key, frac=1.0, a, b, fade=0.5, dust=0.5, glow=None, glow_amt=0.35)

- `key`: `images/graded/<key>.jpg`.
- `a`, `b`: `(centre x, centre y, zoom)` at the start and end. Centres are fractions of the picture; zoom 1 is
  the largest 9:16 window that fits it, 1.2 is 20% closer. Motion is linear in position and geometric in zoom.
  - push in: `a=(.5,.5,1.0), b=(.5,.45,1.15)`; pull back: the reverse
  - tilt up a tall statue: same x and zoom >= 1.2, `a` y 0.6 -> `b` y 0.4 (a window as tall as the picture
    cannot move vertically, so zoom in first)
  - pan across a landscape: zoom 1.0, x 0.3 -> 0.6 (the 9:16 window is about 0.38 of a 3:2 picture's width)
- The window is clamped inside the picture, so asking for a centre near an edge has less effect than it looks.
- `dust`: golden motes 0..1 (0.8 to 0.9 on mystical or closing shots, 0.2 to 0.3 on maps, documents, old photos).
- `glow`: a warm sun glow from `"tl"`, `"tr"` or `"tc"` (top-left, top-right, top-centre), `glow_amt` 0.25 to 0.45.
- `linear=False` eases the motion in and out instead.

Read the centres off a gridded contact sheet (`contact.py --grid`): the red lines are the centre, others every 10%.

## SC(scene, frac=1.0, fade=0.5, dust=0.4, glow=None, glow_amt=0.35, **params)

An animated scene from `scripts/scenes.py` (`scene_<scene>`). Extra keyword arguments go to the scene:
`SC("penance", fig_h=380, vines_from=0.05, vines_to=0.9)`, `SC("scroll", photo="images/graded/0134.jpg")`,
`SC("crowndust", dissolve_at=0.3)`. Scenes time themselves to the shot's length, so `frac` sets their speed.

## CLIP(name, frac=1.0, start=0.0, speed=1.0, fade=0.5, dust=0.3, glow=None, glow_amt=0.3)

Footage prepared by `scripts/prepare_clip.py` into `clips/<name>/`. `start` is seconds into the prepared clip.
The build warns when the clip is shorter than the shot.

## Overlays: S(..., overlay=(name, {params}))

An animation drawn on the photo, in the photo's own coordinates (fractions), so it follows the zoom or pan.

- `ruler`: `{"x": 0.13, "base": 0.785, "top": 0.115, "feet": 58, "start": 0.15, "grow": 1.5}` - ruler at `x`, from
  the statue's `base` to the `top` of its head.
- `vines`: `{"legs": [[0.24, 0.17], [0.72, 0.18]], "y0": 0.74, "y1": 0.02, "turns": 2.0, "start": 0.15, "grow": 3.3}` -
  `legs` are (centre x, half-width); creepers climb from `y0` to `y1`.
- `carve`: `{"from": 0.13, "to": 0.58}` - a rock covers the photo below a line that sinks from y `from` to y `to`.
- `abhishek`: `{"mask": "images/masks/0352.png", "head": [0.484, 0.255], "half": 0.128, "chin": 0.617,
  "starts": [0.82, 1.28, 1.96, 2.70]}` - `head` is the top of the head, `starts` are seconds into the shot for
  milk, curd, saffron and sandal.

## MAP(frac=1.15, a=(0.55, 0.5, 1.0), b=None, pin=None, pin_t=1.3, zoom_dur=2.2)

The styled map from `styled_map.py`: starts on the whole state (`a`), zooms to `b` over `zoom_dur` seconds,
drops the pin `pin_t` seconds into the shot, then rings pulse under it. `b` and `pin` default to
`images/map.json`. Put the place-name tag under the pin once the zoom settles:
`B("tag", ["श्रवणबेलगोला"], 54, <pin y + 120>, x=<pin x>, at=2.15, dur=1.4, shine=False)` with the pin's screen
position from `map.json` (`pin_screen_end`). Put the state and district on a maroon banner at the top.

## B(kind, lines, size, y, at=0.25, dur=None, on=None, end_on=None, hold_to_end=False, x=540, display=False, shine=True)

- `kind`:
  - `maroon`: gold text on a deep maroon plate with a gold border and lotus crest. Place names, numbers,
    headlines. Size 60 to 104, 150 for a one-word number card ("58 फीट").
  - `parchment`: dark maroon text on a parchment scroll. Dates and "history says" beats ("981 ईस्वी",
    "जैन मान्यता के अनुसार").
  - `tag`: small cream-on-maroon pill. Secondary facts, names, the comment prompt. Size 50 to 62; below 50 is
    hard to read on a phone.
  - `gold`: free-standing gold text, with `display=True` (Yatra One) for "लेकिन..." and "जय जिनेंद्र".
- `lines`: 1 or 2 lines. Only words or facts from the script: headline extracts, never new claims.
- `y`: centre height. `UP`=400 (upper third), `LOW`=1330 (lower third), `MID`=860. Keep inside 160..1500:
  Shorts covers the top with search and camera icons and the bottom with the title, channel and subscribe
  button. Below y 950, keep the visible plate's right edge left of x 980 (the like/comment/share column).
- Timing: `at` seconds after the line starts; with `on=k`, after the line's k-th shot appears (keeps a
  banner on its picture when shot lengths change). Ends after `dur`, when shot `end_on` appears, at the very
  end (`hold_to_end`), or by default when the line's span ends.
- Pop-in: 0.45 s scale-and-fade, a gold shine sweep at 0.3 to 1.3 s (`shine=False` for small labels),
  0.3 s fade out.

The build checks banner widths and positions and prints a WARN for anything off the safe area.

## Flashes

`flashes={"L04": 0.45, ...}`: a warm white flash (peak 0.45 to 0.55) just before those lines start. Use them
on the turns: the hook question, "लेकिन...", "और अब...".

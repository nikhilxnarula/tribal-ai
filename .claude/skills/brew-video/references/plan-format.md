# Shot plan format (plan.py -> plan.json)

A video's `work/plan.py` holds the creative decisions: which scene each narration line shows, how the camera
moves over it, and which banners appear. `planlib.build()` turns it into `plan.json` using `timings.json`, and
`render_video.py` renders that with the functions in `work/scenes.py`. A complete example: `../examples/dawn/`.

```python
from planlib import B, LOW, MID, S, UP, build   # after adding brew-video/scripts to sys.path

SEQ = {
    "L01": ([S("dawn", a=(0.5, 0.56, 1.0), b=(0.5, 0.54, 1.15), fade=0, dust=0.4, glow="tl")],
            [B("plate", ["Over the old hills"], 76, UP, at=0.2)]),
    "L02": ([S("dawn", a=(0.3, 0.4, 1.3), b=(0.7, 0.4, 1.3))], []),
    ...
}
if __name__ == "__main__":
    build(__file__, SEQ, flashes={"L03": 0.45}, captions=False)
```

Every line id in `timings.json` needs an entry, `(shots, banners)`. An empty shot list lets the previous shot run
on under that line.

## build(plan_py, seq, scenes="scenes.py", size=(1080, 1920), fps=30, theme=None, flashes=None, captions=False, timings=None)

- `timings`: a stand-in list of `{"id", "start", "end", "text"}` to try a plan before the narration exists.
- `captions=True`: short subtitle chunks of each line, burned in near the bottom.
- `theme`: overrides for `gfx.DEFAULT_THEME` (plate and tag colours, gradient text, rim, parchment ink, dust).
- `flashes={"L04": 0.45}`: a warm white flash (peak 0.45 to 0.55) just before a line starts; use it on turns.

## Timing

A line owns the screen from 0.12 s before it starts until 0.12 s before the next line starts (the last line
until the end, plus a 2.6 s hold). Its shots share that span by their `frac` weights. Each shot dissolves in over
its `fade` seconds on top of the previous one (0 = hard cut) and keeps moving through the dissolve. The build
prints the shortest and longest shot and warns about shots under 2 s.

## S(scene, frac=1.0, a=(0.5, 0.5, 1.0), b=(0.5, 0.5, 1.08), fade=0.5, dust=0.0, glow=None, glow_amt=0.35, **params)

- `scene`: the name of a function in `scenes.py`, called as `scene(t, u, size, **params)`: `t` seconds since
  the shot began, `u` from 0 to 1, `size` the picture to return (up to 1.5x the frame, so zooms stay sharp).
- `a`, `b`: camera `(centre x, centre y, zoom)` at start and end, as fractions of the scene image; zoom 1 shows
  all of it. Motion is linear in position and geometric in zoom (`linear=False` eases it).
  - push in: `a=(.5,.5,1.0), b=(.5,.45,1.15)`; pull back: the reverse
  - pan: zoom 1.3, x 0.3 -> 0.7
- `dust`: drifting motes, 0..1. `glow`: warm light leak from `"tl"`, `"tr"` or `"tc"`.
- Other keywords go to the scene as `params`, so one scene can serve several shots.

## B(kind, lines, size, y, at=0.25, dur=None, on=None, end_on=None, hold_to_end=False, x=540, display=False, shine=True)

- `kind`: `plate`, `parchment`, `tag`, `title` or `caption`. `size` in pixels: plates 60 to 104 (150 for a
  one-word number card), tags 50 to 62, titles 90 to 140.
- `y`: centre height; `UP`=400, `LOW`=1330, `MID`=860.
- `at`: seconds after the line starts, or after the line's shot `on` appears. Ends after `dur`, when shot
  `end_on` appears, at the very end (`hold_to_end`), or when the line's span ends.
- Banners pop in over 0.45 s, a light sweep crosses them, and they fade out in 0.3 s.

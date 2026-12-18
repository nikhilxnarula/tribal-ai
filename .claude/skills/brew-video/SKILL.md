---
name: brew-video
description: Draw and render the silent video in code (Pillow and ffmpeg, no photographs) - scene functions with layered depth and camera moves, headline banners and captions with correct Devanagari text, QA stills, and parallel rendering to 9:16 MP4. Use it for any video visuals, animation, scenes, banners, stills or re-renders of a video under videos/<slug>, usually as part of orchestrator-leader.
---

# Pictures drawn in code

Every frame is drawn by code. Do not use photographs or downloaded pictures: if a video needs real places or
people, tell the user that this skill cannot show them.

Scripts are in `scripts/` and run with the system Python. `make_office_video.py` is only a sample of the Pillow to
ffmpeg plumbing: a flat black-and-white cartoon reads as naive, so don't base a video's look on it.

## Setup (once)

```powershell
pip install pillow numpy imageio-ffmpeg
```

- Devanagari and other Indic scripts need Pillow's raqm layout, which needs a FriBiDi DLL on Windows.
  `scripts/gfx.py` copies Strawberry Perl's `C:\Strawberry\c\bin\libfribidi-0__.dll` (or MSYS2's) to
  `.cache/fribidi/fribidi.dll` and registers it; elsewhere set `FRIBIDI_DIR` to a folder holding `fribidi.dll`.
  `gfx` must be imported before anything else that imports PIL. Without it, matras and conjuncts come out broken.
- Fonts in `assets/fonts` (SIL Open Font License): Laila Bold for banners and captions, Yatra One for big display
  words (`display=True`).

## Flow

Start from `examples/dawn/`: copy `plan.py` and `scenes.py` into `videos/<slug>/work/`.

1. **Choose a picture for every narration line** before writing code: what the line says, what the viewer sees,
   what moves. One idea per shot.
2. **Draw the scenes** in `work/scenes.py`, one function each: `scene(t, u, size, **params) -> RGB image`.
   `scripts/scenelib.py` has cached gradients, soft glows, parallax hill layers, stars and birds.
3. **Plan the shots** in `work/plan.py` with `planlib` and run it (`references/plan-format.md`). It reads
   `timings.json` from the narration; fix every WARN it prints.
4. **Stills until they all read well:**
   ```
   python scripts/render_video.py --plan <work>/plan.json --stills mid      # one still per shot + labelled sheet
   python scripts/render_video.py --plan <work>/plan.json --stills edges    # each shot's first and last moment
   ```
   Read `<work>/frames/stills/sheet.jpg`. A zoom or pan moves the window, so check `edges` for moving shots.
5. **Render:**
   ```
   python scripts/render_video.py --plan <work>/plan.json                    # -> <work>/video.mp4
   python scripts/render_video.py --plan <work>/plan.json --segments 0,1     # redo part of it, keep the rest
   ```
   The video is cut into 6 segments and rendered by 3 workers. `--segments` refuses if the cut differs from the
   last full render (that would splice old frames into the new video): render everything instead.

## Scenes that look good

- **Depth, not flat shapes:** a gradient sky, a light source with a soft glow, two or three layers that drift at
  different speeds (parallax), a silhouette in front.
- **Something always moves** beyond the camera: clouds, birds, light, particles. A still frame reads as frozen.
- **Ease the motion** (`scenelib.ease`), and draw edges larger then shrink them (supersample) so they stay smooth.
- **Scenes depend only on `t`, `u` and `size`.** Each render worker starts at a different frame, so anything
  remembered between frames breaks at the segment joins. Seed random numbers inside the function.
- **Draw what stays still once** and cache it; redraw only what moves. A scene runs thousands of times. Keep
  frames as 8-bit Pillow images: float maths across a full frame is several times slower.
- **The camera** (`a` and `b` in a shot) zooms and pans; scenes are drawn up to 1.5x the frame so zooms stay
  sharp. A window as tall as the picture cannot tilt: zoom to 1.2 or more first.
- **One shot every 3 to 5 s.** A line under 4 s gets one shot, 5 to 8 s two, longer three or four.

## Banners and captions

- Banner text is a headline extract of the narration (a place, a number, a turn). Never add a fact the script
  does not say.
- Kinds: `plate` (headline), `parchment` (dates, "history says"), `tag` (small facts, the comment prompt),
  `title` (big free text), `caption` (made by `captions=True`). Tags under 50 px are hard to read on a phone.
- Never cover the subject of the scene with a banner.
- Shorts safe area: centre y between 160 and 1500. Below y 950 keep the right edge left of x 980, under the
  like, comment and share buttons. With captions on, banners belong at the upper or middle height.
- `build(..., captions=True)` burns in short chunks of each narration line. `captions.srt` (from the narration)
  is there to upload as closed captions either way.
- Colours come from a theme: `build(theme={"plate_top": [120, 20, 30], ...})`; keys are in `gfx.DEFAULT_THEME`.

## Speed

About 9 frames a second with 2 workers on an 8 GB i5 laptop, so plan on 5 to 10 minutes for a 150 s video.
Each worker needs about 0.6 GB; use `--workers 2` when memory is short.

## Preferences

Keep this section up to date with what the user likes.

- Current brand: Infer (infer.so), a 30 s English B2B pitch (`orchestrator-leader/channel.md` has the palette and
  story). These are proposed defaults taken from the site, not measured from uploaded videos.
- Frame: 16:9, 1920x1080, 30 fps, for the website, LinkedIn and sales emails. Pass `size=(1920, 1080)` to `build`.
  `render_video.py` reads the size from the plan, but check the first stills: `gfx.W, gfx.H` still default to
  1080x1920, and the safe-area numbers under Banners are for Shorts, not for this frame. A 9:16 cut is a later
  extra, only when the user asks.
- Look: light, calm and editorial, drawn in code with no photographs. Background `#fdfbf9`, ink `#2b1e28`, panel
  `#34252f`, accent peach `#ffb597`, deep teal `#0b2b2e`. Set them through `theme=` (the default plate is maroon and
  gold, for the Jain channel; override every key you use). Headlines in Source Serif 4, body in Instrument Sans, system
  labels in DM Mono (OFL; download them into `assets/fonts/` with their licences, the repo has only Laila and Yatra One).
- Pictures: drawn product UI, not stock footage: a call transcript panel with a timer, a record card that fills in,
  a checklist that ticks itself off, system chips (AgencyZoom, Applied Epic, PolicyCenter, BillingCenter, "No API ·
  working the screen"). The three-step story is Engage, Execute, Return.
- Pacing: a 30 s pitch is 6 to 8 shots, one every 3 to 5 s, confident camera moves, hard cuts or quick wipes.
- Text: headline banners and one proof-point card, never running captions on the pitch. English, sentence case, no
  emoji. Last frame: "See it work" with infer.so.
- Do not put the Infer logo or a customer logo on screen until the user has confirmed they may be used.

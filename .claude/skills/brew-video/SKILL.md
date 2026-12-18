---
name: brew-video
description: Build the picture side of a narrated short - real photos and footage from Wikimedia Commons (commercial-use licences), mixed with animated scenes drawn in code and animations on top of photos for the story beats no photograph shows, plus Devanagari headline banners and a locator map with a pin, rendered as a silent 1080x1920 video. Use it for any video visuals, stills, animations, banners, maps, picture credits or re-renders of a video under videos/<slug>, usually as part of orchestrator-leader.
---

# Pictures for a narrated short

The picture should show what the narrator is saying. Real photographs and footage carry the place, the idols
and the festival; a line about something no camera saw (a legend, a king, a duel, a journey, how a statue was
carved) gets an animated scene drawn in code or an animation on top of a real photo. A photos-only cut of the
Shravanabelagola short looked good but kept showing the same statue while the story moved on, and the user sent
it back for that. Everything gets the same warm golden grade, dust, dissolves and maroon-gold banners.

All scripts are in `scripts/` and run with the system Python. Each takes the video's work folder
(`d:\tribal-ai\videos\<slug>\work`). `make_office_video.py` is an old cartoon sample: the user found it too
naive, so don't base a video on it.

## Setup (once)

```powershell
pip install pillow numpy scipy imageio-ffmpeg
```

- Devanagari needs Pillow's raqm layout, which needs a FriBiDi DLL on Windows. `scripts/gfx.py` copies
  Strawberry Perl's `C:\Strawberry\c\bin\libfribidi-0__.dll` (or MSYS2's) to `.cache/fribidi/fribidi.dll` and
  registers it; elsewhere set `FRIBIDI_DIR` to a folder holding `fribidi.dll`. Every script imports `gfx`
  before PIL, because the DLL must be registered before `PIL.ImageFont` loads. Without it, matras and
  conjuncts break: श्रवणबेलगोला comes out as श्‍रवणबेलगोला with a loose halant.
- Fonts in `assets/fonts` (SIL Open Font License): Laila Bold for banners (bold, lining numerals) and Yatra
  One for big display words. Rozha One and Kurale render ई and ि wrongly: avoid them.

## Flow

### 0. Choose the visual for each line

Read the script and write down, line by line, what the viewer should see. Then pick the cheapest thing that
shows it:

| The line is about | Use | From Shravanabelagola |
| --- | --- | --- |
| the place, an idol, a festival | a real photo or footage | hill, basadis, abhishek crowds |
| a number or a part of something real | an animation on the photo | a ruler rising to 58 feet; creepers climbing the legs |
| something done to the real thing | an animation on the photo | rock carved away from the statue; milk and saffron running over it |
| who is who | a diagram scene | `family`: Rishabhdev and two sons as gold medallions |
| an event in the legend | a silhouette scene, wide | `chakra`, `penance`, `journey` |
| an idea | an object scene | `crowndust` for impermanence, `renounce` for giving up the throne |
| reach, travel, crowds from far away | a map or globe scene | `globe` |

### 1. Find pictures

```
python scripts/commons.py list <work> "Category:Shravanabelagola"     # + direct subcategories
python scripts/commons.py search "Bharata Bahubali painting"           # titles for what the categories lack
python scripts/commons.py list <work> --titles "File:..." "File:..." --out images/cand_extra.json --prefix L
```

- `list` writes `images/candidates.json` and a greppable `.txt` (key, size, licence ok/NO, title). The place
  category and its subcategories (statue, hills, temples, inscriptions, paintings, historical images) gave
  1,197 pictures for Shravanabelagola. Grep the `.txt` by beat: abhishek, crowd, inscription, cave, basadi,
  painting, aerial, sunset.
- Search separately for what a place category lacks:
  - legend scenes: temple paintings, museum dioramas;
  - manuscripts: Kalpasutra folios from LACMA, the Met and Wellcome are public domain or CC BY;
  - 19th-century photographs: public domain, good for dates;
  - the map (step 5).
- Licences: CC0, public domain, CC BY, CC BY-SA and GODL-India allow commercial use. The scripts skip NC and
  ND. Every download's credit goes to `images/credits.json`.

### 2. Preview and pick

```
python scripts/commons.py thumbs <work> --idx 14 135 238 ...            # 330 px previews, about 3 s each
python scripts/contact.py <work>/images/sheets/s01.jpg <work>/images/thumbs --first 0 --count 36
```

Read each sheet with the Read tool. Pick about two pictures per narration line (45 for 22 lines) and note the
beat each one serves. Prefer:
- the real place, golden or warm light, and portrait pictures or at least 2,500 px tall;
- variety: a face close-up, the full figure with people for scale, details (feet, creepers, inscriptions),
  the hill and the town, crowds and rituals for festival lines;
- for legends, paintings and dioramas from Jain temples and museums, and statues of the figures named.

Avoid:
- panoramas, which give a thin slice in 9:16 unless you pan;
- pictures under about 1,500 px tall, unless shown framed;
- pictures with watermarks or with people looking at the camera.

### 3. Download, in the background

```
python scripts/commons.py get <work> 352 293 135 ...          # portrait 1920 px wide, landscape 3840 px wide
python scripts/commons.py get <work> 4 10 --list images/cand_extra.json
```

Requests are paced 1.5 s apart, and a 429 waits its Retry-After (it has been 600 s). Use only standard
thumbnail widths (330, 960, 1280, 1920, 3840); other widths get throttled harder.

### 4. Grade

```
python scripts/prepare_images.py <work>          # options per picture in <work>/images/grade.json
python scripts/contact.py <work>/images/sheets/graded.jpg <work>/images/graded --grid --cols 5
```

The default grade is warm golden: levels, a red-brown and gold split-tone, a tamed blue sky, +18% saturation
and a highlight bloom. Use `"mode": "sepia"` for old photographs, `"mode": "framed"` for paintings and folios
too small or too wide to fill 9:16 (they get a gold frame on a blurred copy of themselves), and `"crop"` to cut
off a museum label. The grid sheet shows the 10% lines you read shot centres from.

### 5. Map

```
python scripts/styled_map.py <work> --map "File:Hassan in Karnataka (India).svg" --module "India Karnataka" \
    --lat 12.8586 --lon 76.4870 --inset 0.262 0.215
```

Use the district map `<District> in <State> (India).svg` (search "<District> in <State>") and the module
`India <State>`. The script:
- downloads a 3840 px render (the 1280 px one looked stair-stepped at a 2.5x zoom);
- places the pin from latitude and longitude and checks it lands in the highlighted district;
- writes `images/graded/map.png`, `images/map.json` (pin, end framing, pin position on screen) and
  `images/map_preview.jpg`. Look at the preview.

`--inset` blanks the small India map in the corner. India-wide maps carry disputed-border shading that viewers
in India object to, so the intro shows only the state.

### 6. Animated scenes, overlays and footage

`scripts/scenes.py` holds them; `references/plan-format.md` has the plan syntax.

- **Scenes** (`SC("penance")`): `family`, `chakra`, `crowndust`, `renounce`, `penance`, `chamundaraya`,
  `twohills`, `journey`, `globe`, `scroll`. `penance`, `journey`, `globe`, `scroll` and `crowndust` suit other
  Jain stories as they are. For a new beat, add a `scene_<name>(t, dur, p)` function beside them and look at it
  with `python scripts/scenes.py <name> 0 2 4 --dur 4 --out <scratch folder>` before putting it in a plan.
- **Overlays on a photo** (`S(key, overlay=(name, {...}))`): `ruler`, `vines`, `carve`, `abhishek`. Coordinates
  are fractions of the photo, so read them off a gridded view. `abhishek` needs a silhouette of the statue:
  `python scripts/scenes.py mask <work> <key>`, then look at the preview it writes.
- **Footage** (`CLIP(name)`): search Commons with `filetype:video <place>`, then
  `python scripts/prepare_clip.py <work> <name> <raw.webm> --start 13.5 --dur 7`. Cut it longer than its shot, or
  it freezes (the plan build warns).

What made them look right, each learned from a still that didn't:

- Drawn people close up look like clip-art. Keep figures as backlit silhouettes, small in a wide shot, or tell
  the beat with an object (a crown, a chakra, a banner).
- An effect on a statue must be clipped to the statue and shaded by the photo's own light. Without the mask,
  poured milk looked like translucent boxes over the face.
- Liquid whose speed changes sharply from column to column looks like icicles. Keep the front gentle.
- Start effects on the spoken word: get word times with faster-whisper (`word_timestamps=True`) and use them for
  overlay `starts` and for labels that pop on (दूध, दही, केसर, चंदन).
- A still from the middle of a shot hides most problems in an animation. Check three or more times per shot
  with `--stills 61.6,63.0,64.6`.
- Scenes cost 0.5 to 2 s a frame on this laptop. Render with `--workers 2`.

### 7. Shot plan

Copy `examples/shravanabelagola_plan.py` to `<work>/plan.py`, replace SEQ, and run `python <work>/plan.py`.
`references/plan-format.md` explains every parameter. The build checks that each picture exists and each
banner stays inside the Shorts safe area, and prints shot lengths. Fix every WARN.

### 8. Stills, until they all read well

```
python scripts/render_video.py --plan <work>/plan.json --stills mid      # one still per shot + labelled sheet
python scripts/render_video.py --plan <work>/plan.json --stills edges    # each shot's first and last moment
```

Read `<work>/frames/stills/sheet.jpg`; each still is labelled with its time, shot number, picture and line.
A zoom or pan moves the window, so a shot that looks fine in the middle can end on the wrong spot: check
`edges` for moving shots. Fix and repeat; Shravanabelagola took four rounds.

### 9. Render

```
python scripts/render_video.py --plan <work>/plan.json                  # -> <work>/video.mp4, about 8 min for 150 s
python scripts/render_video.py --plan <work>/plan.json --segments 0,1   # redo part of it, keep the rest
```

The video is cut into 6 segments (`--chunks`), rendered by 3 workers (about 0.6 GB each), then joined.
`--segments` re-renders some and re-joins all. `segments/layout.json` records the cut, and the renderer
refuses a partial re-render with a different cut: changing the worker count once changed the cut and
spliced old frames into the new video. If the plan's length changed, render everything.

### 10. Credits

`python scripts/credits.py <work>` writes `<work>/credits.md` and prints the short credit line for the
description, grouped by licence.

## Rules for framing

These came from fixing the Shravanabelagola stills; each one cost a re-render to find.

- **No banner over a face.** Put upper banners (`UP`) on pictures whose subject sits low and lower banners
  (`LOW`) on faces and tall statues. On a full statue, the base and the people around it are the safe place.
- **Digambara idols are shown unclothed.** That is normal and respectful in Jain tradition, and full-figure
  views are fine. But don't let a crop or tilt centre the frame on the groin: lead with the face and upper
  body (zoom 1.6 to 1.8 on a tall statue, or a feet-and-creepers detail), or show the whole figure.
- **No children as scale figures, and no identifiable people as the subject.** Crowds at a festival are fine.
- **A zoom or tilt needs room.** A window as tall as the picture can't tilt; zoom in first (1.2 or more).
  Check where the window starts and ends, not only the middle.
- **One idea per shot, 3 to 5 s on screen.** Two shots on a short line feel rushed; one 6 s shot on a busy line
  drags.
- **Paintings and folios:** use `framed` mode and push in slowly toward the painted panel (zoom up to 1.5).
- **Keep pictures true to the line.** A Bhadrabahu cave banner must sit on the cave photo: time banners with
  `on=<shot>` so they follow their picture.

## Banners

- Text is a headline extract of the narration: place names, numbers, dates, the turn. Never add a fact the
  script doesn't say: a test banner "दुनिया की सबसे ऊँची एकाश्म प्रतिमाओं में" was not in the script.
- One to three banners per line, 50 px or more (tags under 50 px are hard to read on a phone).
- A maroon number card at 150 px ("58 फीट"), parchment for dates ("981 ईस्वी") and "जैन मान्यता के अनुसार",
  gold display text for "लेकिन..." and "जय जिनेंद्र", the comment prompt as a tag held to the end.
- Safe area: centre y between 160 and 1500. Below y 950, keep the plate's right edge left of x 980, under the
  like, comment and share buttons. `planlib` warns about both.
- Warm flashes on the turns: the hook question, "लेकिन...", "और अब...".

## Look

- The grade, vignette, golden dust (0.2 on maps and documents, 0.8 to 0.9 on mystical and closing shots) and
  corner light leaks give the warm, cinematic feel of the channel's AI-style stills.
- 9:16 1080x1920 at 30 fps, H.264 CRF 17, about 13 Mbit/s (a 148 s video is about 245 MB, fine to upload).

## Preferences

Keep this section up to date with what the user likes.

- Frame: 9:16 vertical, 1080x1920, 30 fps.
- Mix real pictures with visuals drawn in code (user, 2026-12-16): photos and footage for the place, animated scenes and overlays for what the story says and no photo shows. Don't hold a story on repeated shots of the same statue or temple.
- Real pictures come from the user, or from Wikimedia Commons with a licence that allows commercial use (CC0, public domain, CC BY, CC BY-SA), with credits in `info.md`. Drawn frames match the warm, realistic grade; flat cartoon frames are still out.
- Pictures: photoreal, cinematic, golden-hour stills, warm saturated oranges and golds. Glowing white-marble Tirthankar idols, temple exteriors and aerial views, crowds in period dress, old manuscripts for "history says" beats. Use the user's reference images first.
- Pacing: one image every 4 to 6 s, each with a slow zoom or pan, joined with cross-dissolves.
- Banners: Devanagari headline text in gold or cream on a deep maroon plate with an ornate gold border, or dark-maroon text on a parchment scroll. Use them for the place name, key numbers and dates ("1491 ईस्वी", "84 फीट") and the turning point.
- Place intro: a map with a pin on the place (the state map with the district highlighted; leave out India-wide maps and their disputed borders).
- Last frame: the CTA question on a maroon banner, e.g. "क्या आपने ... के दर्शन किए हैं? कमेंट में जरूर बताइए".
- No running subtitles on narrated shorts.

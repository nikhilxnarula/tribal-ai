---
name: brew-video
description: Use this skill to create videos for a script, without audio, music or captions
---

## Setup (once)

```powershell
pip install pillow imageio-ffmpeg
```

## Generate

`make_office_video.py` is a sample (12 s black-and-white cartoon, Pillow frames encoded by ffmpeg). Use it as a starting point: write a new script for each video rather than editing the sample. The sample itself is kept at `assets/office_sample.mp4`.

`--out` is required. Pass an absolute path in the project's `videos/<slug>/` folder, e.g. `d:\tribal-ai\videos\<slug>\video.mp4`.

```powershell
python make_office_video.py --out d:\tribal-ai\videos\<slug>\video.mp4
```

## Preferences

Keep this section up to date with what the user likes.

- Frame: 9:16 vertical, 1080x1920, 30 fps.
- Pictures: photoreal, cinematic, golden-hour stills, warm saturated oranges and golds. Glowing white-marble Tirthankar idols, temple exteriors and aerial views, crowds in period dress, old manuscripts for "history says" beats. Use the user's reference images first.
- Pacing: one image every 4 to 6 s, each with a slow zoom or pan, joined with cross-dissolves.
- Banners: Devanagari headline text in gold or cream on a deep maroon plate with an ornate gold border, or dark-maroon text on a parchment scroll. Use them for the place name, key numbers and dates ("1491 ईस्वी", "84 फीट") and the turning point. Use a font that renders Devanagari, e.g. Nirmala UI (`C:\Windows\Fonts\Nirmala.ttc`, which also holds the bold face).
- Place intro: an India map with a pin on the state and place.
- Last frame: the CTA question on a maroon banner, e.g. "क्या आपने ... के दर्शन किए हैं? कमेंट में जरूर बताइए".
- No running subtitles on narrated shorts.

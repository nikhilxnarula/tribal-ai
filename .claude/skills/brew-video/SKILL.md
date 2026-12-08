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

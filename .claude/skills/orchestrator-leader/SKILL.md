---
name: orchestrator-leader
description: Use this skill to make videos with audio, music and captions
---

Use one directory per video, `d:\tribal-ai\videos\<slug>\`, at the project root. Pass absolute paths to the brew scripts. Never write output into a skill folder.

Keep only the deliverables at the top of the folder:

- `final.mp4`: the final cut (one per language when there are several, e.g. `final_te.mp4`)
- `info.md`: title, description, length and script

Put every other file in `d:\tribal-ai\videos\<slug>\work\`: the video-only render, narration, music, captions, scripts, text parts, logs and stills. For example, pass `--out d:\tribal-ai\videos\<slug>\work\narration.wav` for narration and `--out-dir d:\tribal-ai\videos\<slug>\work` for music.

From the user's material and preferences, produce:

1. Title
2. Description for the video
3. Length
4. Script (captions)
5. Video, with `brew-video`
6. Narration, with `brew-audio`
7. Music, with `brew-music`
8. Final cut: combine video, narration, music and captions with ffmpeg

## Preferences

Keep this section up to date with what the user likes. Save tool-specific preferences in that brew skill instead.

---
name: orchestrator-leader
description: Use this skill to make videos with audio, music and captions
---

Use one directory per video, `d:\tribal-ai\videos\<slug>\`, at the project root, for every file. Pass absolute paths to the brew scripts. Never write output into a skill folder.

For narration, pass `--out d:\tribal-ai\videos\<slug>\narration.wav`.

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

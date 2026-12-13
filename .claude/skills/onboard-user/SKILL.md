---
name: onboard-user
description: Use this skill to populate user preferences in the brew skills
---

Take the user's YouTube channel name and preferences, explore the channel using tools, and update the `## Preferences` section of `brew-audio`, `brew-video`, `brew-music` and `orchestrator-leader`.

Save the channel's figures and findings in `orchestrator-leader/channel.md`, and point to it from that skill's Preferences.

## How

Work in the session scratchpad, not in the repo. `yt-dlp` in a throwaway venv covers everything; a browser isn't needed.

1. List uploads: `yt-dlp --flat-playlist -J <channel>/shorts`, and `/videos` too.
2. Download each one with `--write-info-json` for views, likes, comments, tags, description and dates. Add `--ffmpeg-location` with the path from `imageio_ffmpeg.get_ffmpeg_exe()`.
3. Fetch auto-captions in a separate pass with `--skip-download --write-auto-subs --sub-langs "<lang>-orig"` (e.g. `hi-orig`), in the channel's own language: asking for translated English subtitles gets HTTP 429 and stops the downloads. They give the script, the pace in words a minute, and music markers show where music plays.
4. Use `--write-comments` to see what viewers respond to.
5. Run ffmpeg `fps=12/duration,tile=6x2` for a contact sheet per video, and a 2 fps strip to see pacing and transitions. Look at the top performers first.
6. Analyse the audio with librosa: median pitch for the narrator's voice, the level of the pauses (digital silence means no music bed), and the spectrum and chroma of the pauses for the music style.

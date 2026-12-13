# tribal-ai

Claude Code skills that turn a video idea or script into a finished video with narration, music and captions.

## Usage

1. Run `/onboard-user <YouTube channel name> <your preferences>`.
2. Give your video idea or script and any reference material (images, text in any language).

## Skills

| Skill | Does |
| --- | --- |
| `onboard-user` | Saves your preferences into the skills below |
| `orchestrator-leader` | Runs the whole flow: script lines, narration, pictures, music, final mix, checks, `info.md` |
| `brew-video` | Realistic silent video from real photos (Wikimedia Commons, Pillow + ffmpeg): grade, banners, map, zooms |
| `brew-audio` | Narration (Indic Parler-TTS), checked against the script with Whisper (faster-whisper) |
| `brew-music` | Background bed (ACE-Step 1.5, or a synthesised tanpura drone), checked for percussion |

Each skill's `SKILL.md` has its setup steps, its flow and the checks to pass. Each video lives in
`videos/<slug>/` (git-ignored): `final.mp4` and `info.md` at the top, everything else in `work/`.

Every tool here is open source and permits commercial use. The photos come from Wikimedia Commons under
licences that allow commercial use; CC BY and CC BY-SA photos need the credit line `brew-video` writes for
each video's description.

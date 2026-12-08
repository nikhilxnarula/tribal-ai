# tribal-ai

Claude Code skills that turn a video idea into a finished video with narration, music and captions.

## Usage

1. Run `/onboard-user <YouTube channel name> <your preferences>`.
2. Give your video idea and reference material (images, text in any language).

## Skills

| Skill | Does |
| --- | --- |
| `onboard-user` | Saves your preferences into the skills below |
| `orchestrator-leader` | Plans the video and combines all the parts |
| `brew-video` | Silent video (Pillow + ffmpeg) |
| `brew-audio` | Narration (Indic Parler-TTS) |
| `brew-music` | Background music (ACE-Step 1.5) |

Each skill's `SKILL.md` has its setup steps. 

Every tool here is open source and permits commercial use, so the finished videos are free to publish commercially.

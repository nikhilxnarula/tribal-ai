---
name: brew-music
description: Use this skill to create background music for videos from a caption
---

Uses [ACE-Step 1.5](https://github.com/ACE-Step/ACE-Step-1.5).

## Setup (once)

From this directory:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"  # skip if uv is installed
git clone https://github.com/ACE-Step/ACE-Step-1.5.git
uv sync --project ACE-Step-1.5
```

Models download into `ACE-Step-1.5/checkpoints` on first run.

## Generate

```powershell
uv run --project ACE-Step-1.5 python ace-step-1o5.py "<caption>" --duration <seconds> --out-dir <dir>
```

`--out-dir` is required. Pass an absolute path in the project's `videos/<slug>/` folder, e.g. `d:\tribal-ai\videos\<slug>`.

Prints the path of the WAV file. On CPU it is slow: a 60 s track takes a few minutes.

## Preferences

Keep this section up to date with what the user likes.

- Style under narration: soft meditative Indian devotional ambient, tanpura drone and warm low pad, very sparse, slow, no percussion, no melody that competes with speech
- The channel's top two shorts have almost no music, and the rest carry a quiet low drone. Mix it about 20 dB under the narration, and fade it out under the closing CTA.
- Bhajan beds (when asked): gentle Jain devotional, harmonium, bansuri flute, soft tabla, about 76 to 80 BPM, peaceful

---
name: orchestrator-leader
description: Make a finished narrated video (usually a YouTube Short) from a script or an idea - narration (brew-audio), pictures drawn in code with banners and captions (brew-video), a music bed (brew-music), the final mix, checks, and info.md with title, description, tags and length. Use it whenever the user asks to create, make or produce a short, reel or video, pastes a script or a topic for one, or wants a video under videos/<slug> redone, fixed or re-rendered, even if they don't name this skill.
---

# Making a video, end to end

Narration comes first because its timings drive everything else: the cuts, the banners, the captions and the
music fade. The slow steps (voice model, Whisper, music model, render) each need most of a small machine's memory,
so they run one at a time in the background while you do the light work (designing scenes, planning shots).

## Folder layout

Use one directory per video, `d:\tribal-ai\videos\<slug>\`, at the project root. Only the deliverables sit at the
top:

- `final.mp4`: the final cut (one per language when there are several, e.g. `final_te.mp4`)
- `info.md`: title, description, length and script (template: `references/info-template.md`)

Everything else goes in `work\`; `scripts/new_video.py` creates it:

```
work/script.txt, lines.json        the script word for word, and its narration lines
work/narration/raw/L03_t2.wav      voice takes;  narration/asr.json  Whisper scores
work/picks.json                    chosen take per line
work/narration.wav, timings.json, captions.srt
work/scenes.py, plan.py -> plan.json   the code-drawn pictures and the shot plan
work/frames/  QA stills;  segments/  render pieces;  video.mp4  silent render;  music/;  mixwork/;  logs/
```

Pass absolute paths to the brew scripts. Never write video output into a skill folder.

From the user's material and preferences, produce a title, a description, the length, the script and captions,
the video (`brew-video`), narration (`brew-audio`), music (`brew-music`) and the final cut.

## Which Python runs what

| Scripts | Python |
| --- | --- |
| everything in orchestrator-leader, brew-video, brew-music, and brew-audio's `assemble_narration.py` | the system `python` (Pillow, numpy, scipy, imageio-ffmpeg) |
| brew-audio `narrate.py` | `brew-audio\.venv\Scripts\python.exe` (torch, parler-tts) |
| brew-audio `verify_narration.py` | `brew-audio\.venv-asr\Scripts\python.exe` (faster-whisper) |
| brew-music `ace-step-1o5.py` | `uv run --project ACE-Step-1.5 python ...` from the brew-music folder |

On Windows, Python prints Devanagari only with UTF-8 output; the scripts set it themselves. For your own one-off
commands, set `PYTHONIOENCODING=utf-8`. In Git Bash, `/d/...` paths work as arguments but not inside `python -c`
code: write `D:/...` there.

## Flow

### 1. Script and lines

- When the user gives a script, narrate it word for word. Only what the voice model reads may differ (numbers as
  words, respellings); on-screen text and `info.md` keep the original. A stray character that is not a word is
  dropped; say so.
- Run `python scripts/new_video.py <slug> --script <file>` (or `--text "..."`). It saves the script, splits it
  into lines, sets pauses and, for Hindi, converts digits for the voice model. Check the printed conversions and
  that the word-for-word check says OK.
- It prints the expected length. If that is far from what the user wants (Shorts allow up to 3 minutes), tell them
  now; their own script stays as it is.

### 2. Narration takes (brew-audio; background)

Start this first: 2 takes of every line. While it runs, design the scenes (step 3).

### 3. Scenes (brew-video)

Decide a picture for every line, then write `work/scenes.py` from the example in `brew-video/examples/dawn/`.

### 4. Check the takes with Whisper (brew-audio)

`verify_narration.py takes` scores every take. Read the transcripts, redo or respell lines that fail in every take,
and write `work/picks.json`.

### 5. Assemble the narration (brew-audio)

`assemble_narration.py <work>` writes `narration.wav`, `timings.json` and `captions.srt` and prints the length.

### 6. Shot plan and stills (brew-video)

Write `work/plan.py` with `captions=True` unless the user wants none, run it, fix every WARN, render `--stills mid`
and `--stills edges`, and read the sheets. Fix framing, banners and scenes and repeat until every still reads well.
This loop is where the video's quality comes from.

### 7. Music (brew-music; alone)

Generate 60 s, run `check_music.py`, then loop it, loop just its calm part, or synthesise a drone. No music is
also an acceptable answer.

### 8. Render (brew-video; alone)

`render_video.py --plan <work>/plan.json`. To fix a few seconds later, re-render only the segments that hold them
with `--segments`.

### 9. Mix and final checks

```
python scripts/mix.py <work> --music <work>/music/<bed>.wav --out <video folder>/final.mp4
python scripts/check_final.py <work> <video folder>/final.mp4
<brew-audio>/.venv-asr/Scripts/python.exe <brew-audio>/scripts/verify_narration.py final <work> <final.mp4>
```

`mix.py` takes its length from `plan.json` and starts the music fade at the closing line. `check_final.py` checks
format, frame count, loudness and speech in every line, and writes `frames/final_sheet.jpg` and
`frames/seams.jpg`; look at both. The Whisper pass must hear every line.

### 10. info.md

Fill `info.md` from `references/info-template.md`, then tell the user the paths, the length, any pronunciation
changes, the music choice and anything you could not check.

## Running on a small machine (measured on an i5-1335U, 8 GB RAM, no GPU)

| Step | Memory | Time |
| --- | --- | --- |
| Voice model, batch of about 30 s of speech | about 4 to 6 GB | 2 to 4 min per batch, about 30 min for 44 takes |
| Whisper large-v3-turbo int8 | about 1.5 GB (4 GB committed) | about 3 min per set of takes, 3 to 5 min for a final check |
| ACE-Step, 60 s of music | over 17 GB committed, heavy paging | about 7 min; 150 s stalled |
| Render | about 0.6 GB per worker | 5 to 10 min for 150 s with 2 to 3 workers |
| Planning, stills, mix, checks | light | minutes |

- Run at most one of the first four at a time: two at once pushed the machine into paging that more than doubled a
  batch.
- Start long steps in the background and wait for the completion notice.
- If something stalls, check free memory and page faults
  (`Get-Counter '\Memory\Available MBytes','\Memory\Pages/sec'`), and stop only processes you started.

## Before handing over

- [ ] `final.mp4` and `info.md` are the only files at the top of the video folder
- [ ] the narration is the script word for word, and Whisper heard every line of the final cut
- [ ] `check_final.py` passed; the final sheet and the seam frames look right
- [ ] no banner covers the subject; banner text only repeats the script; nothing sits under the Shorts buttons
- [ ] `info.md` has the title, description, length and script

## Preferences

Keep this section up to date with what the user likes. Save tool-specific preferences in that brew skill instead.

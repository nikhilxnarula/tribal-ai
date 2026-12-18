---
name: orchestrator-leader
description: Make a finished narrated video, usually a YouTube Short for the Jain Dharohar channel, from a script or an idea - narration (brew-audio), real-photo visuals with banners and a map (brew-video), a music bed (brew-music), the final mix, checks, and info.md with title, description, tags and picture credits. Use it whenever the user asks to create, make or produce a short, reel or video, pastes a Hindi script or a topic for one, or wants a video under videos/<slug> redone, fixed or re-rendered, even if they don't name this skill.
---

# Making a video, end to end

The reference the user approved is `videos/shravanabelagola-bahubali/` (2026-12-08): a 148 s Short, 22 narration
lines, 45 real photos with slow zooms and maroon-gold banners, a map with a pin, a tanpura drone 20 dB under the
voice. Follow the same flow. Each step names its script and the check to pass before moving on.

Narration comes first because its timings drive everything else: the cuts, the banners and the music fade.
The slow steps (voice model, Whisper, music model, render) each need most of this laptop's memory, so they run
one at a time in the background while you do the light work (finding pictures, planning shots).

## Folder layout

One folder per video, `d:\tribal-ai\videos\<slug>\`. Only the deliverables sit at the top:

- `final.mp4`: the final cut (one per language when there are several, e.g. `final_te.mp4`)
- `info.md`: title, description, tags, length, script, notes (template: `references/info-template.md`)

Everything else goes in `work\`; `scripts/new_video.py` creates it:

```
work/script.txt, lines.json        the script word for word, and its narration lines
work/narration/raw/L03_t2.wav      voice takes;  narration/asr.json  Whisper scores
work/picks.json                    chosen take per line
work/narration.wav, timings.json, captions.srt
work/images/candidates.json (.txt), thumbs/, sheets/, raw/, graded/, credits.json, grade.json, map.json
work/plan.py -> plan.json          the shot plan;  frames/  QA stills;  segments/  render pieces
work/video.mp4                     the silent render;  music/  beds;  mixwork/  mix stages;  logs/
work/credits.md                    picture credits
```

Pass absolute paths to the brew scripts. Never write video output into a skill folder.

## Which Python runs what

| Scripts | Python |
| --- | --- |
| everything in orchestrator-leader, brew-video, brew-music, and brew-audio's `assemble_narration.py` | the system `python` (Pillow, numpy, scipy, imageio-ffmpeg) |
| brew-audio `narrate.py` | `brew-audio\.venv\Scripts\python.exe` (torch, parler-tts) |
| brew-audio `verify_narration.py` | `brew-audio\.venv-asr\Scripts\python.exe` (faster-whisper) |
| brew-music `ace-step-1o5.py` | `uv run --project ACE-Step-1.5 python ...` from the brew-music folder |

On Windows, Python prints Devanagari only with UTF-8 output; the scripts set it themselves. For your own
one-off commands, set `PYTHONIOENCODING=utf-8`. In Git Bash, `/d/...` paths work as arguments but not inside
`python -c` code: write `D:/...` there.

## Flow

### 1. Script and lines (about 5 minutes)

- When the user gives a script, narrate it word for word: they asked for exactly that on the Shravanabelagola
  short. Only what the voice model reads may differ (numbers as words, respellings); on-screen text and
  `info.md` keep the original. A stray character that is not a word (a trailing `|`) is dropped; say so.
- When you write the script, follow the Preferences below and the pattern in `channel.md`.
- Run `python scripts/new_video.py <slug> --script <file>` (or `--text "..."`). It saves the script, splits it
  into lines, sets pauses and converts digits for the voice model. Check every printed number conversion and
  that the word-for-word check says OK.
- It prints the expected length at 147 words a minute. If it falls outside 70 to 140 s, tell the user now. Their
  own script stays as it is; the Shravanabelagola script ran 148 s, which Shorts allows (up to 3 minutes).

### 2. Narration takes (brew-audio; about 30 minutes, background)

Start this first. Generate 2 takes of every line with `narrate.py` (see brew-audio). While it runs, do step 3.

### 3. Pictures (brew-video; network-bound, alongside step 2)

Search Wikimedia Commons by category, preview, pick about 2 pictures per line, download, grade, and build the map.
Commons throttles: previews take about 3 s each, full-size downloads about 30 s, and a 429 can pause for 10
minutes, so run listings and downloads in the background. Details and rules: brew-video.

### 4. Check the takes with Whisper (brew-audio; after step 2 finishes)

`verify_narration.py takes` scores every take. Read the transcripts as well as the scores: Whisper misspells
names it does not know, so look for missing or garbled words. When every take of a line is flagged, make more
takes, or respell the hard word in that line's `tts` (महामस्तकाभिषेक came out slurred in 5 takes and clearly as
"महामस्तक अभिषेक"). Write the chosen takes to `work/picks.json`.

### 5. Assemble the narration (brew-audio)

`assemble_narration.py <work> --target-wpm 147` writes `narration.wav`, `timings.json` and `captions.srt` and
prints the final length.

### 6. Shot plan and stills (brew-video)

Write `work/plan.py` (format: brew-video `references/plan-format.md`), run it, fix every WARN, then render
`--stills mid` and read `frames/stills/sheet.jpg`. Fix framing and banners and repeat until every still reads
well. This loop is where the video's quality comes from; on Shravanabelagola it took four rounds. The things
that needed fixing are listed in brew-video under "Rules for framing" and "Banners".

### 7. Music (brew-music; alone, about 7 minutes)

Generate 60 s with ACE-Step, run `check_music.py`, then loop it, loop just its calm part, or use
`tanpura_drone.py`. The channel's top two shorts have no music at all, so no music is also an acceptable answer.

### 8. Render (brew-video; alone, about 8 minutes for 150 s)

`render_video.py --plan <work>/plan.json`. To fix a few seconds later, re-render only the segments that hold
them with `--segments`. The renderer refuses if the cut changed, which once spliced the wrong frames together.

### 9. Mix and final checks (about 5 minutes)

```
python scripts/mix.py <work> --music <work>/music/<bed>.wav --out <video folder>/final.mp4
python scripts/check_final.py <work> <video folder>/final.mp4
<brew-audio>/.venv-asr/Scripts/python.exe <brew-audio>/scripts/verify_narration.py final <work> <final.mp4>
```

`mix.py` takes its length from `plan.json` and starts the music fade at the closing question.
`check_final.py` checks format, frame count, loudness and speech in every line, and writes
`frames/final_sheet.jpg` and `frames/seams.jpg`; look at both. The Whisper pass must hear every line.

### 10. info.md and credits

Run brew-video `credits.py <work>` and fill `info.md` from `references/info-template.md`. Then tell the user:
- the paths;
- the length and why;
- pronunciation changes;
- the licence note: CC BY-SA photos need the credit line and ask for share-alike;
- the music choice;
- anything you could not check.

## Running on this laptop (i5-1335U, 8 GB RAM, no GPU)

| Step | Memory | Time measured |
| --- | --- | --- |
| Voice model, batch of about 30 s of speech | about 4 to 6 GB | 2 to 4 min per batch, about 30 min for 44 takes |
| Whisper large-v3-turbo int8 | about 1.5 GB (4 GB committed) | about 3 min per set of takes, 3 to 5 min for a final check |
| ACE-Step, 60 s of music | over 17 GB committed, heavy paging | about 7 min; 150 s stalled |
| Render, 3 workers | about 0.6 GB per worker | about 8 min for 148 s (about 10 fps) |
| Commons listing, previews, downloads, grading, plan, mix | light | minutes |

- Run at most one of the first four at a time. Two at once pushed the machine into paging that made a
  4-minute batch take more than 10.
- Start long steps with `run_in_background` and wait for the completion notice; use a `Monitor` until-loop
  when you need to wait for a file. Plain `sleep` waits are blocked.
- If something stalls, check free memory and page faults (`Get-Counter '\Memory\Available MBytes','\Memory\Pages/sec'`),
  and stop only processes you started.

## Before handing over

- [ ] `final.mp4` and `info.md` are the only files at the top of the video folder
- [ ] the narration is the script word for word, and Whisper heard every line of the final cut
- [ ] `check_final.py` passed; the final sheet and the seam frames look right
- [ ] no banner covers a face; banner text only repeats the script; nothing sits under the Shorts buttons
- [ ] every picture's licence allows commercial use, and `credits.md` lists them all
- [ ] `info.md` follows the template, with the length, the notes and the credit line

## Preferences

Keep this section up to date with what the user likes. Save tool-specific preferences in that brew skill instead.

The channel is Jain Dharohar, a Hindi Jain-heritage channel. `channel.md` beside this file has the figures, look and sound; read it before planning a video.

- Format: YouTube Shorts, 9:16, 70 to 140 s (sweet spot 110 to 140 s). A narrated history short unless the user asks for a bhajan.
- When the user gives a script, narrate it word for word; check the narration against it with Whisper.
- Reference video: `videos/shravanabelagola-bahubali/` for look, pacing, banners and mix. Its first cut (2026-12-08) was photos only; on 2026-12-16 the user asked for real photos mixed with visuals drawn in code, because the photos kept repeating and never showed the story. Plan a visual for what each line says (brew-video, step 0).
- Script: shuddh Hindi in Devanagari, about 145 words a minute (about 270 words for 2 minutes). Follow the pattern in `channel.md`: hook question, place, story with numbers and dates, "लेकिन ... अभी बाकी है" turn, payoff, comment CTA.
- Hook: tie the subject to something famous (a landmark, a festival, Mahabharat, Kashi) and reveal its lesser-known Jain story. Time festival videos to the festival.
- Hedge every legend or uncertain date: "जैन परंपरा के अनुसार", "मान्यता है", "कहा जाता है". Never state a legend as fact.
- CTA: end with "क्या आपने ... के दर्शन किए हैं? कमेंट में जरूर बताइए" or "जय जिनेंद्र कमेंट में जरूर लिखें".
- Title: Hinglish or Hindi, curiosity words (Rahasya, Adbhut Kahani, Bahut Kam Log Jaante Hain), one or two emojis (🙏 🪔 ❤️ ✨), and `#jainism` plus a place hashtag in the title.
- Description: an opening question, 3 to 5 short lines (Hinglish or Hindi), an "इस वीडियो में जानिए:" list with 📍 or 🔸 bullets, "Jai Jinendra! 🙏", then hashtags (#jainism #jaintemple #jaijinendra #<place> #<state>). In `info.md` also list tags: the place name in several spellings (pawapuri, pavapuri, pabapuri).
- Captions: no running subtitles on narrated shorts. Show only headline banners (see `brew-video`).
- Mix: narration on top and clear. Music very low, about 20 dB under the voice, or none.

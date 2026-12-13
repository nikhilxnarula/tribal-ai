---
name: brew-audio
description: Hindi (and other Indian language) narration with Indic Parler-TTS - generate several takes of every script line, check each take against the script with Whisper speech recognition, pick the best, and assemble the narration with pauses, an even level and the channel's pace, plus line timings and closed captions. Use it for any narration or voice-over, to fix a mispronounced, slurred or missing word in a video's narration, or to check that a finished video says the script word for word.
---

# Narration

Uses [Indic Parler-TTS](https://huggingface.co/ai4bharat/indic-parler-tts) from AI4Bharat (free, 20+ Indian
languages, voice set by a text description, commercial use allowed) and faster-whisper `large-v3-turbo` to
check what it said. The model sometimes slurs a word or reads a number oddly, and nobody can listen here, so
every take is checked by speech recognition before it is used.

## Setup (once)

From this directory. Voice model:

```powershell
python -m venv .venv
.venv/Scripts/Activate.ps1
pip install torch soundfile protobuf sentencepiece
pip install git+https://github.com/huggingface/parler-tts.git
```

The model is gated, so the user has to do this part:

1. Log in or sign up at huggingface.co.
2. Accept the terms at https://huggingface.co/ai4bharat/indic-parler-tts
3. Create a token with the Read role at https://huggingface.co/settings/tokens
4. Run `hf auth login` (don't add the token as a git credential).

Whisper, in its own venv so it can't upset the voice model's pinned packages (`.venv-asr/` is git-ignored):

```powershell
uv venv .venv-asr --python 3.13
uv pip install --python .venv-asr/Scripts/python.exe faster-whisper scipy imageio-ffmpeg
```

The Whisper model (about 1.6 GB) downloads on first use. The scripts feed it numpy audio, because the PyAV
release that faster-whisper 1.2.1 pulls in fails on file paths (`unexpected keyword argument 'metadata_errors'`).

## Flow

`lines.json` comes from orchestrator-leader's `new_video.py`: one entry per line with `text` (the script,
untouched), `tts` (what the model reads) and `pause`.

### 1. Takes (about 30 minutes for 22 lines, in the background)

```
.venv/Scripts/python.exe scripts/narrate.py --lines <work>/lines.json --out-dir <work>/narration/raw --takes 2
```

The model loads once and lines are batched by length. Memory grows with batch size times line length: eight
7 to 9 s lines in one batch reached 9 GB and stalled this 8 GB machine. So batches are capped at 6 lines and
about 32 s of speech (`--batch-seconds`; lower it if the machine starts paging). Each batch takes 2 to 4
minutes. Don't run anything heavy alongside.

### 2. Stats and Whisper check

```
python scripts/assemble_narration.py <work> --stats
.venv-asr/Scripts/python.exe scripts/verify_narration.py takes <work> --takes 1 2
```

`--stats` shows each take's trimmed length, pace, longest internal gap and level. It flags a gap over 0.6 s
(a dropped word or a glitch) and a pace outside 110 to 185 words a minute (one take read 176 wpm because it
skipped words).

`verify_narration.py` transcribes takes in 12 s chunks and scores each against its line (character error rate,
CER), flags a line when CER > 0.2 or fewer than 75% of its words were heard, and suggests the best take per
line in `picks_asr.json`. How to read it:
- Whisper misspells what it doesn't know: श्रवणबेलगोला comes back as "श्रमण बेल गोला", स्थित as "इस्थित".
  A CER of 0.05 to 0.15 with every word present is a good take.
- A missing word, or a key word garbled the same way in every take, is the real problem.
- Choose by reading the transcripts, then write `<work>/picks.json`, e.g. `{"L03": 8, "L07": 2}`.

### 3. Fix lines that fail in every take

- More takes with a new seed: `narrate.py ... --ids L03 --takes 3 --first-take 3 --seed 2024`.
- Respell the hard word in that line's `tts`: copy `lines.json` to `lines_alt.json`, edit that line, and run
  with `--lines lines_alt.json --ids L03 --first-take 6`. महामस्तकाभिषेक came out slurred in five takes; written
  "महामस्तक अभिषेक", the common Hindi two-word spelling, it was clear. Keep `text` unchanged: only `tts`
  changes what is said.
- Then check only the new takes: `verify_narration.py takes <work> --takes 6 7 8`.

### 4. Assemble

```
python scripts/assemble_narration.py <work> --target-wpm 147
```

This trims each chosen take, speeds it up without changing pitch (ffmpeg `atempo`), levels every line to the
same speech level and joins the lines with their pauses. The model reads at about 140 words a minute;
`--target-wpm 147` picked a tempo of about 1.05, the channel's pace. It writes `narration.wav`,
`timings.json` (each line's start and end, which the shot plan uses) and `captions.srt` (closed captions to
upload, never burned in).

### 5. After the final mix

```
.venv-asr/Scripts/python.exe scripts/verify_narration.py final <work> <video folder>/final.mp4
```

Every line must be heard in the mix. A flagged line is re-checked on its own before it is reported. One long
Whisper call once skipped several clearly audible lines, which is why it works in short chunks.

## What to give the model (`tts`)

- Numbers as Hindi words: 58 → अट्ठावन, 1,000 → एक हज़ार, 981 → नौ सौ इक्यासी, 1491 → चौदह सौ इक्यानबे
  (`new_video.py` does this and prints each one). On-screen text keeps the digits.
- A sentence of 4 words or fewer joins the one before it: very short takes come out with odd prosody.
- Respell a hard compound when every take slurs it (above).
- Pauses: 0.30 s inside a paragraph, 0.45 s at its end, 0.55 s after a question or before "लेकिन" or "और अब".

The single-file `indic-parler-tts.py` still works for a quick one-off line:
`.venv/Scripts/python.exe indic-parler-tts.py --text-file <txt> --description "<voice>" --out <wav>`.

## Preferences

Keep this section up to date with what the user likes; pass the voice as `--description`.

- Voice: Rohit speaks with a deep, warm and confident Hindi storytelling voice, like a documentary narrator, at a moderate pace, slightly expressive, with very clear, close-sounding audio and no background noise.
- The channel uses the same deep male narrator in every narrated short (pitch about 100 to 119 Hz, about 145 words a minute). Use the same voice description every time so videos sound alike.
- Leave a short pause between sentences; the channel's narration has clean silence between lines.
- Bhajans have a female singer. This model speaks and does not sing, so tell the user when a video needs a sung bhajan.

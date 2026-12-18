---
name: brew-audio
description: Hindi and other Indian language narration with Indic Parler-TTS - generate takes of every script line, check each take against the script with Whisper speech recognition, pick the best, and assemble the narration with pauses and an even level, plus line timings and closed captions. Use it for any narration or voice-over, to fix a mispronounced, slurred or missing word, or to check that a finished video says the script word for word.
---

# Narration

Uses [Indic Parler-TTS](https://huggingface.co/ai4bharat/indic-parler-tts) from AI4Bharat (free, 20+ Indian
languages, voice set by a text description, commercial use allowed) and faster-whisper `large-v3-turbo` to check
what it said. The model sometimes slurs a word or reads a number oddly, and nobody can listen here, so every take
is checked by speech recognition before it is used.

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

The Whisper model (about 1.6 GB) downloads on first use. The scripts feed it numpy audio, because the PyAV release
that faster-whisper 1.2.1 pulls in fails on file paths (`unexpected keyword argument 'metadata_errors'`).

## Flow

`lines.json` comes from orchestrator-leader's `new_video.py`: one entry per line with `text` (the script,
untouched), `tts` (what the model reads) and `pause`.

### 1. Takes (in the background)

```
.venv/Scripts/python.exe scripts/narrate.py --lines <work>/lines.json --out-dir <work>/narration/raw --takes 2
```

The model loads once and lines are batched by length. Memory grows with batch size times line length: eight 7 to
9 s lines in one batch reached 9 GB and stalled an 8 GB machine. So batches are capped at 6 lines and about 32 s
of speech (`--batch-seconds`; lower it if the machine starts paging). A batch takes 2 to 4 minutes; 44 takes took
about 30. Don't run anything heavy alongside.

### 2. Stats and Whisper check

```
python scripts/assemble_narration.py <work> --stats
.venv-asr/Scripts/python.exe scripts/verify_narration.py takes <work> --takes 1 2
```

`--stats` flags a take with a gap over 0.6 s (a dropped word or a glitch) or a pace outside 110 to 185 words a
minute. `verify_narration.py` scores each take against its line (character error rate, CER), flags it when CER >
0.2 or fewer than 75% of the words were heard, and suggests the best take per line in `picks_asr.json`. Use
`--language` before the subcommand for a script that is not Hindi (e.g. `--language en takes <work>`).

- Whisper misspells names it does not know, so a CER of 0.05 to 0.15 with every word present is a good take.
- A missing word, or a key word garbled the same way in every take, is the real problem.
- Read the transcripts, then write `<work>/picks.json`, e.g. `{"L03": 2}`.

### 3. Fix lines that fail in every take

- More takes with a new seed: `narrate.py ... --ids L03 --takes 3 --first-take 3 --seed 2024`.
- Respell the hard word in that line's `tts`: copy `lines.json` to `lines_alt.json`, edit that line, and run with
  `--lines lines_alt.json --ids L03 --first-take 6`. A long compound that came out slurred in five takes was clear
  when written as two words (महामस्तकाभिषेक → महामस्तक अभिषेक). Keep `text` unchanged: only `tts` changes what is said.
- Check only the new takes: `verify_narration.py takes <work> --takes 6 7 8`.

### 4. Assemble

```
python scripts/assemble_narration.py <work> --target-wpm 145
```

Trims each chosen take, optionally speeds it up without changing pitch (ffmpeg `atempo`, clamped to 0.95 to 1.10;
`--target-wpm` picks it; the model reads about 140 words a minute), levels every line to the same speech level and
joins them with their pauses. Writes `narration.wav`, `timings.json` (each line's start and end, which the shot
plan uses) and `captions.srt`.

### 5. After the final mix

```
.venv-asr/Scripts/python.exe scripts/verify_narration.py final <work> <video folder>/final.mp4
```

Every line must be heard. It transcribes in short chunks and re-checks a flagged line on its own before reporting
it: one long Whisper call once skipped several clearly audible lines.

## What to give the model (`tts`)

- Numbers as words in the script's language: 58 → अट्ठावन, 981 → नौ सौ इक्यासी (`new_video.py` does this for Hindi
  and prints each one). On-screen text keeps the digits.
- A sentence of 4 words or fewer joins the one before it: very short takes come out with odd prosody.
- Respell a hard compound when every take slurs it (above).

The single-file `indic-parler-tts.py` still works for a quick one-off line:
`.venv/Scripts/python.exe indic-parler-tts.py --text-file <txt> --description "<voice>" --out <wav>`.

## Preferences

Keep this section up to date with what the user likes; pass the voice as `--description` (and keep the default in
`scripts/narrate.py` in step).

- Current brand: Infer (infer.so), English B2B pitch videos (`orchestrator-leader/channel.md`). The voice below is a
  proposed default, not measured from an existing channel; adjust it after the user hears the first video.
- Voice: A female speaker delivers a confident, clear and warm English product narration at a steady, moderate pace, professional and friendly, with very clean audio.
- The model supports English, so no new model is needed. Run `verify_narration.py --language en ...`.
  `new_video.py` only converts digits to words for Devanagari scripts, so for English write numbers as words in the
  `tts` text ("twenty-seven percent") yourself and keep the digits on screen.
- Pace: about 140 words a minute, so a 30 s pitch is about 62 to 68 spoken words including pauses. Short pauses between lines.
- Pick one named speaker on the first video and keep it, so every Infer video sounds alike.
- Say product names as the site does: "Infer", "AgencyZoom", "Applied Epic", "SOC 2 Type II", "ISO 27001", "FNOL" (say
  "first notice of loss"). Respell with a `tts` value if a take slurs one.

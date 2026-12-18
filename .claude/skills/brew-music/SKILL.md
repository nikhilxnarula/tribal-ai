---
name: brew-music
description: Background music bed for a narrated video - generate it with ACE-Step 1.5 (60 s at a time on an 8 GB machine), check it for percussion, pulses and level jumps, loop it to length, or synthesise a calm drone instead. Use it whenever a video needs music, a drone or a bed, or the music under a narration needs changing, quieting or replacing.
---

# Music bed

Under narration, music is texture, not a tune: a calm, steady bed about 20 dB below the voice, with no
percussion under speech. So the check matters more than the generator.

## Setup (once)

From this directory:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"  # skip if uv is installed
git clone https://github.com/ACE-Step/ACE-Step-1.5.git
uv sync --project ACE-Step-1.5
```

Models download into `ACE-Step-1.5/checkpoints` on first run. The scripts in `scripts/` run with the system Python
(numpy, scipy, imageio-ffmpeg).

## Flow

### 1. Generate with ACE-Step (alone)

```powershell
uv run --project ACE-Step-1.5 python ace-step-1o5.py "<caption>" --duration 60 --out-dir <dir>
```

`--out-dir` is required: pass an absolute path in the project's `videos/<slug>/work/music` folder. It prints the
WAV path. On an 8 GB CPU-only laptop, 60 s is the limit: a 150 s request grew past 17 GB and stalled, and even
60 s takes about 7 minutes and pages heavily.

### 2. Check it

```
python scripts/check_music.py <bed.wav>
```

It reports level over time, brightness, key notes, percussive share, attacks and pulses, then a verdict: not a bed
when percussive share is over 8%, a fast pulse repeats strongly, or the level moves more than 15 dB inside the
track. Captions don't guarantee calm: a "drone" caption once gave a 20 dB build and a plucked pattern from 20 s,
though its first 8 to 21 s were fine.

### 3. Make it as long as the video

- Loop a good track: `python scripts/music_loop.py <bed.wav> <out.wav> <seconds>`.
- Loop only the calm part of a track that turns busy: `... --start 8 --end 21 --xfade 3`.
- Or synthesise a drone: `python scripts/tanpura_drone.py <out.wav> <seconds>` (a soft Sa-Pa tanpura with a warm
  pad; suits Indian devotional and documentary narration).

Check the result again with `check_music.py`.

### 4. Mixing

orchestrator-leader's `mix.py` puts the bed 20 LU under the voice (`--music-db -20`), low-passes it at 3 kHz so it
stays clear of speech, fades it in, and fades it out from the closing line. Leaving out `--music` means no bed.

## Preferences

Keep this section up to date with what the user likes.

- Current brand: Infer (infer.so), a 30 s English B2B pitch (`orchestrator-leader/channel.md`). Proposed defaults, not
  measured from an existing channel.
- Style under narration: modern, minimal, light and optimistic; soft piano or a gentle pulse with warm synth pad; 90 to
  105 BPM; no vocals; no busy percussion competing with speech. Calm, confident, trustworthy, not hype or "AI sci-fi".
- Shape: quiet under the voice, a small lift under the closing line, a clean end on the last frame. Mix about 20 LU
  under the voice as `mix.py` does.
- A 30 s pitch needs only one 30 to 40 s take: generate 60 s, run `check_music.py`, and use the part without a
  pulse jump. No `tanpura_drone.py` (that is for the Jain channel); no music is acceptable if every take fails the check.

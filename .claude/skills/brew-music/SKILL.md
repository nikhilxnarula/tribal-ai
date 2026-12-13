---
name: brew-music
description: Background music bed for a narrated video - generate it with ACE-Step 1.5 (60 s at a time on this laptop), check it for percussion, pulses and level jumps, loop it to length, or synthesise a soft tanpura drone instead. Use it whenever a video needs music, a drone or a bed, or the music under a narration needs changing, quieting or replacing.
---

# Music bed

The channel's narrated shorts carry either no music (the two most-watched) or a soft tonal drone on Sa-Pa
fifths, about 20 dB under the voice, with no percussion under speech. Under narration, music is texture, not a
tune. So the job is a calm, steady bed, and the check matters more than the generator.

## Setup (once)

From this directory:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"  # skip if uv is installed
git clone https://github.com/ACE-Step/ACE-Step-1.5.git
uv sync --project ACE-Step-1.5
```

Models download into `ACE-Step-1.5/checkpoints` on first run. The scripts in `scripts/` run with the system
Python (numpy, scipy, imageio-ffmpeg).

## Flow

### 1. Generate 60 s with ACE-Step (alone, about 7 minutes)

```powershell
uv run --project ACE-Step-1.5 python ace-step-1o5.py "soft meditative Indian devotional ambient, tanpura drone and warm low pad, very sparse, slow, no percussion, no melody that competes with speech" --duration 60 --out-dir d:\tribal-ai\videos\<slug>\work\music
```

It prints the WAV path; rename the file to something readable. On this 8 GB laptop, 60 s is the limit: a 150 s
request grew past 17 GB and stalled, and even 60 s pages heavily. So nothing else heavy can run at the same time.

### 2. Check it

```
python scripts/check_music.py <bed.wav>
```

It reports the level every 5 s, brightness, key notes, percussive share, attacks per second and pulses, then a
verdict. A track is not a bed when:
- its percussive share is over 8%;
- a fast pulse (every 0.15 to 0.8 s) repeats strongly;
- its level moves more than 15 dB inside the track.

A tanpura's pluck every 1.3 s is a slow pulse and is fine. Captions don't guarantee calm: the "tanpura drone"
caption above gave a 20 dB build at 20 s, then a plucked pattern (23% percussive, a pulse every 0.67 s).
Its first 8 to 21 s were calm, though.

### 3. Make it as long as the video

- Loop a good track to the video length plus a few seconds:
  `python scripts/music_loop.py <bed.wav> <work>/music/bed_loop.wav 152`
- Loop only the calm part of a track that turns busy:
  `... --start 8 --end 21 --xfade 3` (it passed the check).
- Or synthesise the drone: `python scripts/tanpura_drone.py <work>/music/tanpura_drone.wav 152`. It plucks
  Pa-Sa'-Sa'-Sa every 1.3 s with a warm pad and reverb, on E2 by default; use `--sa 138.59` for C#3, the
  usual male-voice tanpura. This is the bed the approved Shravanabelagola short used.

Check the result again with `check_music.py`.

### 4. Mixing

orchestrator-leader's `mix.py` mixes the bed:
- 20 LU under the voice (`--music-db -20`);
- low-passed at 3 kHz, so it stays warm and clear of the voice;
- a 2.5 s fade in, and a fade out from the closing question to the end.

No `--music` means no bed, which is a fine choice for this channel.

## Preferences

Keep this section up to date with what the user likes.

- Style under narration: soft meditative Indian devotional ambient, tanpura drone and warm low pad, very sparse, slow, no percussion, no melody that competes with speech
- The channel's top two shorts have almost no music, and the rest carry a quiet low drone. Mix it about 20 dB under the narration, and fade it out under the closing CTA.
- The approved Shravanabelagola short used the synthesised tanpura drone on E-B (`scripts/tanpura_drone.py`).
- Bhajan beds (when asked): gentle Jain devotional, harmonium, bansuri flute, soft tabla, about 76 to 80 BPM, peaceful

// The film's sound: effects from the cue sheet and the music, locked to picture (30 fps, 900 frames).
// Source of every frame number: ../../../../script/beats.md, "## Sound" (cue sheet, music note, mix).
//
// Files (never committed; fetch them on your machine from work/film/):
//   effects:  node scripts/sfx.mjs get <id>                                  -> public/sfx/<id><ext>
//   music:    node scripts/sfx.mjs music mixkit-silver-lining-1191 --as silver -> public/music/silver.mp3
//   hold mix: the diegetic hold music is the same track, band-limited to a phone line, mono, with a slight wobble:
//     ffmpeg -i public/music/silver.mp3 -af "highpass=f=300,lowpass=f=3400,vibrato=f=5:d=0.08,volume=0.6" -ac 1 public/music/silver-hold.mp3
import React from 'react';
import { Audio, Sequence, interpolate, staticFile, useVideoConfig } from 'remotion';
import { Cues, Music, beats, db, type Cue } from '../../kit';

/** Master switch: false renders no sound at all (picture-only checks). */
export const SOUND_ON = true;

/**
 * The phone trill at f0. Open question for the user: the brief asks for one, the cinetic kit bans ringing sounds.
 * There is no ring in scripts/sfx-catalogue.json, so nothing plays while this is false. If it is ever turned on,
 * RING_SRC must be a short (<= 230 ms), muffled, band-limited trill that the f8 answer click cuts off.
 */
export const RING = false;
const RING_SRC = 'sfx/ring.wav'; // placeholder: no such file in the catalogue

/**
 * Seconds into silver.mp3 where the bed starts, so that a downbeat lands on f222.
 * TODO (user): run
 *   node scripts/sfx.mjs analyze public/music/silver.mp3
 *   node scripts/sfx.mjs fit public/music/silver.mp3 --hit 366 --len 900 --enter 222
 * and set this to the fitted start. With the right value the bar lines fall on 222, 294, 366 ... 870.
 */
export const BED_START_S = 0;

/** Seconds into silver-hold.mp3 for the hold music (f66). Pick a point where the 4-note hook plays. TODO (user). */
export const HOLD_START_S = BED_START_S;

/** The track's grid: 100 BPM, first downbeat f222. GRID.bar(n) = 222 + 72n. */
export const GRID = beats(100, 222);

/** Bed level (linear) at full; the sections below scale it. */
const BED = 0.5;

// ---------------------------------------------------------------------------------------------------------------
// Effects. Each transient lands on its frame (leadMs from scripts/sfx-catalogue.json). Nothing after f726.
// Levels: clicks/ticks ~ -14 dB, keys -18 dB, the f366 hit kept within ~12 dB of the bed.
// ---------------------------------------------------------------------------------------------------------------
const SFX = {
  click: { src: 'sfx/mixkit-3124.wav', leadMs: 0 },
  keys: { src: 'sfx/mixkit-1125.wav', leadMs: 6 },
  slap: { src: 'sfx/kenney-rpg-cloth4.ogg', leadMs: 31 },
  peel: { src: 'sfx/mixkit-1530.wav', leadMs: 280 },
  tick: { src: 'sfx/kenney-interface-tick_001.ogg', leadMs: 0 },
  hit: { src: 'sfx/kenney-interface-bong_001.ogg', leadMs: 0 },
  done: { src: 'sfx/kenney-interface-click_001.ogg', leadMs: 0 },
  swish: { src: 'sfx/kenney-rpg-cloth1.ogg', leadMs: 131 },
} as const;

/** Key taps on every second character (S4 and S5 get one each); rate varies 0.95-1.05 so repeats don't machine-gun. */
const KEY_FRAMES = [75, 79, 96, 100, 113, 117, 127, 139];
const KEY_RATES = [1.0, 0.97, 1.03, 0.95, 1.05, 0.98, 1.02, 0.96];

export const CUES: Cue[] = [
  ...(RING ? [{ at: 0, src: RING_SRC, volume: db(-18), maxS: 0.23 }] : []), // ring (gated, see RING)
  { at: 8, ...SFX.click, volume: db(-14) }, // call answered
  ...KEY_FRAMES.map((at, i) => ({ at, ...SFX.keys, volume: db(-18), rate: KEY_RATES[i] })), // typing
  { at: 154, ...SFX.slap, volume: db(-14) }, // sticky note slaps onto the pile
  { at: 326, ...SFX.tick, volume: db(-14) }, // "me" becomes "Dana"
  { at: 366, ...SFX.hit, volume: db(-10) }, // one muted tap: all five screens land (with the bed's lift)
  { at: 456, ...SFX.click, volume: db(-14) }, // submit vehicle add
  { at: 500, ...SFX.swish, volume: db(-18), maxS: 0.8 }, // cloth swish under the fold (not an air whoosh)
  { at: 510, ...SFX.tick, volume: db(-14) }, // row 1 ticked
  { at: 518, ...SFX.tick, volume: db(-15), rate: 1.04 }, // row 3 ticked (follow-up set)
  { at: 523, ...SFX.peel, volume: db(-16), maxS: 1.0 }, // sticky note peels off
  { at: 546, ...SFX.done, volume: db(-14) }, // dry confirm tap as the Return card seats (not a chime)
];

// ---------------------------------------------------------------------------------------------------------------
// Music. One stereo file, so the arrangement notes (bass joins, drums drop) are approximated with gain.
// ---------------------------------------------------------------------------------------------------------------
const M = {
  holdIn: 66, // tinny hold music from the corner call card
  holdOut: 200, // stops dead; silence under the rewind
  bedIn: 222, // bar 1: the bed enters (the turn gets no effect)
  lift: 366, // bar 3: main lift
  drop: 562, // bed cuts out for "Nothing to do." (f564)
  pad: 582, // only the pad returns, under "Notified for awareness."
  back: 636, // full bed on the hard cut to the proof
  thin: 726, // drums drop under the claim; music only from here
  final: 870, // bar 10: one clean final hit
  out: 892, // rung out, last frames near silent
};

/** Bed gain (0..1 of BED) at film frame f. */
export const bedGain = (f: number): number =>
  interpolate(
    f,
    [M.bedIn, M.bedIn + 1, M.lift - 1, M.lift, M.drop - 2, M.drop, M.pad, M.pad + 6, M.back - 1, M.back, M.thin, M.thin + 12, M.final - 1, M.final, M.out],
    [0, 0.8, 0.8, 1, 1, 0, 0, 0.28, 0.28, 1, 1, 0.6, 0.6, 0.75, 0],
    { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' },
  );

/** The bed, f222 to the end, with the time-varying gain above (same pattern as the kit's Music). */
const Bed: React.FC = () => {
  const { fps, durationInFrames } = useVideoConfig();
  return (
    <Sequence from={M.bedIn} durationInFrames={Math.max(1, durationInFrames - M.bedIn)} layout="none" name="music bed">
      <Audio src={staticFile('music/silver.mp3')} startFrom={Math.round(BED_START_S * fps)} volume={(local) => BED * bedGain(local + M.bedIn)} />
    </Sequence>
  );
};

export const FilmSound: React.FC = () => {
  if (!SOUND_ON) return null;
  return (
    <>
      {/* Diegetic hold music: low, band-limited, cut dead at f200 (2-frame ramps avoid clicks). */}
      <Music src="music/silver-hold.mp3" startFrom={HOLD_START_S} volume={db(-20)} enterAt={M.holdIn} endAt={M.holdOut} fadeIn={2} fadeOut={2} />
      <Bed />
      <Cues cues={CUES} />
    </>
  );
};

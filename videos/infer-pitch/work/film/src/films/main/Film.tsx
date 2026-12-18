// Infer pitch film, "Typed 6 times". 1920x1080, 30 fps, 900 frames (30 s). Beat sheet: work/script/beats.md.
// One timeline T in frames; one component per beat group: Desk (b01-b06), Stage (b07-b15), Proof (b16), Page (b17-b18).
import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { at, clamp, ease, logMix, mix, Odometer } from '../../kit';
import { C, CALL_H, CALL_W, CallCard, Chip, DigitSlot, Mark, MONO, mmss, Note, Pos, SANS, SERIF, Screen, SHADOW, Tabs, Tick, Typed, textW } from './parts';
import { FilmSound } from './sound';

// ---- Open decisions for Nikhil (see the report). Defaults chosen so nothing is claimed that he has not confirmed. ----
/** Infer logo above the button. Off: no logo file is in the repo, and whether to show it is his call. */
export const SHOW_LOGO = false;
/** Name SG Benefit Providers in type (no logo) on the proof card. */
export const NAME_SG = true;
/** Framing lines in Source Serif 4 (true) or Instrument Sans 500 (false). */
export const FRAMING_SERIF = true;

const FRAME_FONT: React.CSSProperties = FRAMING_SERIF
  ? { fontFamily: SERIF, fontWeight: 400, fontVariationSettings: "'opsz' 60" }
  : { fontFamily: SANS, fontWeight: 500 };

export const T = {
  open: 0,
  answer: 8,
  line1: 28,
  shrink: 63,
  pile: 70,
  typed2: 101,
  note: 154,
  six: 161,
  rewind: 202,
  turn: 222,
  bubble: 280,
  record: 294,
  lift: 306,
  spread: 350,
  hit: 366,
  poster: 372,
  macro: 421,
  press: 456,
  submitted: 458,
  fold: 495,
  ret: 536,
  seat: 546,
  joke: 564,
  shrug: 582,
  proof: 636,
  page: 726,
  claim: 733,
  lockup: 825,
  noteLift: 816,
  button: 852,
  url: 852,
  end: 900,
} as const;
export const LOCKUP = T.lockup;
export const duration = T.end;

export const JOINS: ({ at: number; len: number } | number)[] = [
  { at: 63, len: 12 },
  { at: 202, len: 20 },
  { at: 280, len: 30 },
  { at: 350, len: 16 },
  { at: 421, len: 15 },
  { at: 495, len: 12 },
  { at: 536, len: 10 },
  636,
  { at: 726, len: 14 },
  { at: 816, len: 36 },
];

const P = (f: number, s: number, d: number, c = ease.out) => at(f, s, d, c);

/** Masked line: content rises from below its baseline (p 0..1 in), and leaves upward (q 0..1 out). */
const Masked: React.FC<{ p: number; q?: number; children: React.ReactNode; h: number }> = ({ p, q = 0, children, h }) => (
  <div style={{ overflow: 'hidden', height: h * 1.3, display: 'flex', alignItems: 'center' }}>
    <div style={{ transform: `translateY(${(1 - p) * 110 - q * 110}%)`, whiteSpace: 'nowrap' }}>{children}</div>
  </div>
);

// =====================================================================================================================
// DESK: b01-b06 (f0-221). Beige ground, the call card, the pile of screens, the sticky note, the rewind.
// =====================================================================================================================

type PileScreen = { x: number; y: number; r: number; land: number; title: string; rows: { label: string; pre?: string; typed?: string; t0?: number; t1?: number; value?: string }[] };
const PILE: PileScreen[] = [
  { x: 780, y: 600, r: -2, land: 70, title: 'Applied Epic · Policy AU-88213', rows: [{ label: 'Insured', value: 'Dana Whitfield' }, { label: 'VIN', pre: '…', typed: '4471', t0: 73, t1: 81 }] },
  { x: 1130, y: 620, r: 3, land: 91, title: 'Carrier portal · Vehicle add', rows: [{ label: 'Vehicle', value: '2024 RAV4' }, { label: 'VIN', pre: '…', typed: '4471', t0: 94, t1: 101 }] },
  { x: 860, y: 700, r: -3, land: 109, title: 'Carrier portal · Lienholder', rows: [{ label: 'Lienholder', value: 'Harbor Lending' }, { label: 'VIN', pre: '…', typed: '4471', t0: 111, t1: 118 }] },
  { x: 1150, y: 760, r: 2, land: 124, title: 'Applied Epic · Activity', rows: [{ label: 'Note', pre: 'Vehicle add · …44', typed: '71', t0: 125, t1: 129 }] },
  { x: 930, y: 830, r: -1, land: 136, title: 'Outlook · To Dana Whitfield', rows: [{ label: 'Subject', pre: '2024 RAV4 · …44', typed: '71', t0: 137, t1: 141 }] },
];
// Where each pile screen leaves to (and came from): a direction, so the rewind sends it back out the way it came.
const PILE_FROM = [
  [-1, 0.6],
  [1, 0.4],
  [-1, 1],
  [1, 1],
  [0.2, 1],
];

const holdSeconds = (f: number) => {
  if (f < 75) return 0;
  if (f < 151) return mix(at(f, 75, 76, ease.linear), 9, 401);
  if (f < 202) return mix(at(f, 151, 49, ease.linear), 401, 407);
  return mix(at(f, 202, 18, ease.expoIn), 407, 0);
};

const Desk: React.FC = () => {
  const f = useCurrentFrame();

  // --- the call card's pose (screen space) ---
  const push = logMix(at(f, 0, 63, ease.linear), 1, 1.04);
  const toCorner = P(f, T.shrink, 12, ease.inOut);
  const back = P(f, T.rewind, 18, ease.inOut);
  const k = toCorner * (1 - back);
  const cx = mix(k, 960, 1613);
  const cy = mix(k, 626, 194);
  const cs = logMix(k, push * (1 - back) + 1 * back, 0.42);

  const live = false;
  const callSecs = f < T.answer ? 0 : (f - T.answer) / 30;
  const hold = f >= T.shrink + 3;
  const timer = hold ? mmss(holdSeconds(f)) : mmss(callSecs);

  // Dana's bubble words cut on: VIN 9, ending 12, 4471 15; marker 18-22.
  const bubble = (
    <span>
      <span style={{ opacity: f >= 9 ? 1 : 0 }}>VIN </span>
      <span style={{ opacity: f >= 12 ? 1 : 0 }}>ending </span>
      <span style={{ opacity: f >= 15 ? 1 : 0 }}>
        <Mark p={P(f, 18, 5)}>4471</Mark>
      </span>
    </span>
  );

  // --- the framing line: "Dana said it once" -> push-replace -> "Typed 2 times" with digit swaps ---
  const words1 = ['Dana', 'said', 'it', 'once'];
  const w1t = [28, 31, 34, 37];
  const swap = P(f, T.typed2, 6, ease.inOut);
  const digits: [number, string, string][] = [
    [118, '2', '3'],
    [129, '3', '4'],
    [141, '4', '5'],
    [161, '5', '6'],
  ];
  let dFrom = '2';
  let dTo = '2';
  let dP = 1;
  for (const [fr, a, b] of digits) {
    if (f >= fr) {
      dFrom = a;
      dTo = b;
      dP = P(f, fr, 3, ease.inOut);
    }
  }
  const lineOut = P(f, 206, 6, ease.expoIn);

  // --- pile camera (pile layer only) ---
  const driftX = f >= T.pile ? -(Math.min(f, T.rewind) - T.pile) * 0.8 : 0;
  const driftY = f >= T.pile ? -(Math.min(f, T.rewind) - T.pile) * 0.6 : 0;
  const creepS = logMix(P(f, 101, 50, ease.out), 1, 1.03);
  const nudge = logMix(P(f, T.note, 26, ease.inOut) * (1 - P(f, T.rewind, 8, ease.expoIn)), 1, 1.1);
  const pileS = creepS * nudge;
  const NX = 1400;
  const NY = 650;

  // --- the aubergine panel spreads from the card over 204-220 ---
  const spread = P(f, 204, 16, ease.inOut);
  const panelS = logMix(spread, (CALL_W * cs) / 1920, 1.08);
  const panelOn = f >= 204;

  return (
    <AbsoluteFill style={{ background: C.beige, overflow: 'hidden' }}>
      {/* the pile */}
      <AbsoluteFill style={{ transform: `translate(${NX}px, ${NY}px) scale(${pileS}) translate(${-NX + driftX}px, ${-NY + driftY}px)` }}>
        {PILE.map((s, i) => {
          if (f < s.land - 8) return null;
          const inP = P(f, s.land - 8, 8, ease.expoOut);
          const outStart = T.rewind + (PILE.length - 1 - i) * 3;
          const outP = P(f, outStart, 6, ease.expoIn);
          if (outP >= 1) return null;
          const [dx, dy] = PILE_FROM[i];
          const off = (1 - inP) + outP;
          const x = s.x + dx * 1300 * off;
          const y = s.y + dy * 900 * off;
          const r = s.r + (1 - inP) * dx * 8;
          // the rewind deletes the typed digits right to left before the screen leaves
          const del = P(f, outStart - 2, 3, ease.linear);
          const rows = s.rows.map((row) => {
            if (row.value) return { label: row.label, value: row.value };
            const n = row.typed ? (row.typed.length * at(f, row.t0!, row.t1! - row.t0!, ease.linear)) * (1 - del) : 0;
            const typing = f >= row.t0! && f < row.t1! + 2;
            return {
              label: row.label,
              value: (
                <span>
                  {row.pre}
                  <Typed text={row.typed ?? ''} n={n} caret={typing} />
                </span>
              ),
            };
          });
          const isS4 = i === 3;
          const noteIn = P(f, 148, 6, ease.expoIn);
          return (
            <Pos key={i} x={x} y={y} r={r} z={i}>
              <div style={{ position: 'relative' }}>
                <Screen w={620} labelW={160} rowH={60} title={s.title} rows={rows} shadow={'0 2px 0 rgba(43,30,40,.04), 0 18px 44px rgba(43,30,40,.18)'} />
                {isS4 && f >= 148 ? (
                  <div style={{ position: 'absolute', right: -60, top: -110, transform: `translateY(${(1 - noteIn) * -260}px) rotate(${-4 + (1 - noteIn) * -10}deg) scale(${1 + (1 - noteIn) * 0.15})` }}>
                    <Note size={230} lift={1 - noteIn} />
                  </div>
                ) : null}
              </div>
            </Pos>
          );
        })}
      </AbsoluteFill>

      {/* the framing line, screen space */}
      {f >= T.line1 && f < 212 ? (
        <Pos x={960} y={238}>
          <div style={{ ...FRAME_FONT, fontSize: 72, color: C.ink, lineHeight: 1 }}>
            <Masked p={1} q={lineOut} h={72}>
              <div style={{ position: 'relative' }}>
                <div style={{ transform: `translateY(${-swap * 120}%)`, display: 'flex', gap: '0.25em', justifyContent: 'center' }}>
                  {words1.map((w, i) => (
                    <span key={w} style={{ opacity: f >= w1t[i] ? 1 : 0 }}>
                      {w}
                    </span>
                  ))}
                </div>
                <div style={{ position: 'absolute', left: '50%', top: 0, transform: `translate(-50%, ${(1 - swap) * 120}%)`, whiteSpace: 'nowrap' }}>
                  Typed <DigitSlot from={dFrom} to={dTo} p={dP} /> times
                </div>
              </div>
            </Masked>
          </div>
        </Pos>
      ) : null}

      {/* the aubergine panel spreading out of the card's shadow */}
      {panelOn ? (
        <Pos x={mix(spread, cx, 960)} y={mix(spread, cy, 540)} s={panelS}>
          <div style={{ width: 1920, height: 1080, background: C.panel, borderRadius: mix(spread, 14 / Math.max(0.2, panelS), 0) }} />
        </Pos>
      ) : null}

      {/* the call card */}
      <Pos x={cx} y={cy} s={cs} z={20}>
        <CallCard f={f} live={live} timer={timer} ringing={f < T.answer ? 1 : 0} wave={f < T.answer ? 0.15 : 1} speaker="Dana" line={bubble} />
      </Pos>

      {/* the corner badge: legible hold timer while the card is small */}
      {hold && f < T.rewind + 4 ? (
        <Pos x={1613} y={322} s={P(f, T.shrink + 6, 6, ease.snap) * (1 - P(f, T.rewind, 4, ease.expoIn))} z={21}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 14, padding: '12px 22px', borderRadius: 100, background: C.page, boxShadow: SHADOW, fontFamily: MONO, fontWeight: 500, fontSize: 32, color: C.ink, whiteSpace: 'nowrap', fontVariantNumeric: 'tabular-nums' }}>
            <span style={{ color: C.muted }}>On hold</span>
            {mmss(holdSeconds(f))}
          </div>
        </Pos>
      ) : null}
    </AbsoluteFill>
  );
};

// =====================================================================================================================
// STAGE: b07-b15 (f222-635). The aubergine stage; one world in b10 units, seen through cam(f).
// =====================================================================================================================

const CALL = { x: 420, y: 560, s: 0.62 };
const ZC = 1 / CALL.s;

// The record card (world)
const REC = { x: 960, y: 590, w: 500, h: 400 };
const REC_LEFT = REC.x - REC.w / 2;
const REC_TOP = REC.y - REC.h / 2;
const REC_VAL_X = REC_LEFT + 214;
const recRowY = (i: number) => REC_TOP + 95 + 50 * i;
const REC_ROWS = ['Caller', 'Vehicle', 'VIN', 'Driver', 'Lienholder', 'Effective'];

// The five screens (world), upright in a ring around the record card.
type RingRow = { label: string; key?: 'vehicle' | 'vin' | 'driver' | 'lien' | 'note' | 'subject' };
type RingScreen = { x: number; y: number; title: string; rows: RingRow[]; strip?: boolean; button?: boolean; rowH?: number; from: [number, number] };
const RING_W = 560;
const RING_LABEL = 180;
const RING_ROW = 52;
const RING: RingScreen[] = [
  { x: 422, y: 310, title: 'Applied Epic · Policy AU-88213', rows: [{ label: 'Vehicle', key: 'vehicle' }, { label: 'VIN', key: 'vin' }, { label: 'Driver', key: 'driver' }], from: [-1, -0.4] },
  { x: 960, y: 225, title: 'Carrier portal · Vehicle add', rows: [{ label: 'Vehicle', key: 'vehicle' }, { label: 'VIN', key: 'vin' }, { label: 'Driver', key: 'driver' }], strip: true, button: true, rowH: 48, from: [0, -1] },
  { x: 1498, y: 310, title: 'Carrier portal · Lienholder', rows: [{ label: 'VIN', key: 'vin' }, { label: 'Lienholder', key: 'lien' }], from: [1, -0.4] },
  { x: 422, y: 810, title: 'Applied Epic · Activity', rows: [{ label: 'Note', key: 'note' }], from: [-1, 0.5] },
  { x: 1498, y: 810, title: 'Outlook · To Dana Whitfield', rows: [{ label: 'Subject', key: 'subject' }], from: [1, 0.5] },
];
const STRIP_H = 30;
const BTN_H = 60;
const rowHOf = (s: RingScreen) => s.rowH ?? RING_ROW;
const ringH = (s: RingScreen) => 52 + (s.strip ? STRIP_H : 0) + 24 + s.rows.length * rowHOf(s) + (s.button ? BTN_H : 0);
const ringTop = (s: RingScreen) => s.y - ringH(s) / 2;
const ringRowY = (s: RingScreen, i: number) => ringTop(s) + 52 + (s.strip ? STRIP_H : 0) + 12 + rowHOf(s) * i + rowHOf(s) / 2;
const ringValX = (s: RingScreen) => s.x - RING_W / 2 + 20 + RING_LABEL + 12;

// The task card (world) and the return card.
const TASK = { x: 960, y: 560, w: 1240, h: 540 };
const TASK_TOP = TASK.y - TASK.h / 2;
const taskRowY = (i: number) => TASK_TOP + 206 + 84 * i;
const RET = { x: 960, y: 560, w: 1240, h: 680 };
const RET_TOP = RET.y - RET.h / 2;
const RET_LEFT = RET.x - RET.w / 2;
const retRowY = (i: number) => RET_TOP + 150 + 128 * i;
const RET_VAL_X = RET_LEFT + 300;
// The producer macro: the row's label and value both in view at 2.4x.
// Window at 2.4x is 800 x 450 world px: from the Agency record row's top to the Producer row's foot, label to value.
const RET_VAL_W = 540;
const PROD = { x: RET_LEFT + 56 + 384, y: retRowY(2) - 56 + 225, z: 2.4 };

type Cam = { x: number; y: number; z: number };
const lerpCam = (p: number, a: Cam, b: Cam): Cam => ({ x: mix(p, a.x, b.x), y: mix(p, a.y, b.y), z: logMix(p, a.z, b.z) });

const cam = (f: number): Cam => {
  const c0: Cam = { x: CALL.x, y: CALL.y - 86 / ZC, z: ZC };
  let c: Cam = { ...c0, z: c0.z * logMix(at(f, T.turn, 58, ease.linear), 1, 1.03) };
  const c1: Cam = { x: 700, y: 560, z: 1.3 };
  if (f >= T.bubble) c = lerpCam(P(f, T.bubble, 30, ease.inOut), c, c1);
  if (f >= 310) c = lerpCam(at(f, 310, 40, ease.linear), c1, { x: 712, y: 560, z: 1.33 });
  const c2: Cam = { x: 960, y: 575, z: 1.0 };
  if (f >= T.spread) c = lerpCam(P(f, T.spread, 15, ease.inOut), { x: 712, y: 560, z: 1.33 }, c2);
  if (f >= T.spread + 15) c = { ...c2, z: logMix(at(f, 365, 56, ease.linear), 1, 1.02) };
  const c3: Cam = { x: 960, y: RING[1].y, z: 2.6 };
  if (f >= T.macro) {
    const from = { ...c2, z: 1.02 };
    c = lerpCam(P(f, T.macro, 15, ease.inOut), from, c3);
    if (f >= 436) c = { x: 960 - ((f - 436) * 0.5) / 2.6, y: RING[1].y, z: 2.6 * logMix(at(f, 436, 59, ease.linear), 1, 1.02) };
  }
  if (f >= T.fold) {
    const from: Cam = { x: 960 - ((T.fold - 436) * 0.5) / 2.6, y: RING[1].y, z: 2.6 * logMix(at(T.fold, 436, 59, ease.linear), 1, 1.02) };
    c = lerpCam(P(f, T.fold, 12, ease.inOut), from, { x: 960, y: 560, z: 1.0 });
    if (f >= 507) c = { x: 960, y: 560, z: logMix(at(f, 507, 39, ease.linear), 1, 1.02) };
  }
  if (f >= T.seat) {
    c = lerpCam(P(f, T.seat, 16, ease.inOut), { x: 960, y: 560, z: 1.0 }, PROD);
    if (f >= 562) c = { ...PROD, z: logMix(at(f, 562, 74, ease.linear), PROD.z, 2.46) };
  }
  return c;
};

/** Dana's sentence, laid out on three fixed lines inside the call card. */
const SENT: { text: string; key?: string }[][] = [
  [{ text: 'A ' }, { text: '2024 RAV4', key: 'vehicle' }, { text: ', VIN ending ' }, { text: '4471', key: 'vin' }, { text: '.' }],
  [{ text: 'Mostly ' }, { text: 'me', key: 'driver' }, { text: ', and the loan is' }],
  [{ text: 'with ' }, { text: 'Harbor Lending', key: 'lien' }, { text: '.' }],
];
const MARK_AT: Record<string, number> = { vehicle: 288, vin: 292, driver: 296, lien: 300 };
const LAND_AT: Record<string, number> = { vehicle: 315, vin: 318, driver: 321, lien: 324 };
const REC_ROW_OF: Record<string, number> = { vehicle: 1, vin: 2, driver: 3, lien: 4 };
const SANS40 = `400 40px "Instrument Sans"`;

/** World position (centre) of a marked word in the call card's transcript. */
const wordWorld = (key: string) => {
  for (let li = 0; li < SENT.length; li++) {
    let pre = '';
    for (const seg of SENT[li]) {
      if (seg.key === key) {
        const lx = 34 + textW(pre, SANS40) + textW(seg.text, SANS40) / 2;
        const ly = 214 + 28 + 12 + 51.2 * li + 25.6;
        return { x: CALL.x + (lx - CALL_W / 2) * CALL.s, y: CALL.y + (ly - CALL_H / 2) * CALL.s, text: seg.text };
      }
      pre += seg.text;
    }
  }
  return { x: CALL.x, y: CALL.y, text: '' };
};

const VALUE: Record<string, string> = { vehicle: '2024 RAV4', vin: '…4471', driver: 'Dana', lien: 'Harbor Lending', note: 'Vehicle add · …4471', subject: '2024 RAV4 · …4471' };

/** The ten flights: from a record row to a ring field, all landing at T.hit. */
const FLIGHTS: { s: number; r: number; key: string; launch: number }[] = (() => {
  const out: { s: number; r: number; key: string; launch: number }[] = [];
  RING.forEach((s, si) => s.rows.forEach((row, ri) => out.push({ s: si, r: ri, key: row.key!, launch: 0 })));
  // longest first
  const dist = (fl: { s: number; r: number; key: string }) => {
    const src = REC_ROW_OF[fl.key] ?? 2;
    return Math.hypot(ringValX(RING[fl.s]) - REC_VAL_X, ringRowY(RING[fl.s], fl.r) - recRowY(src));
  };
  const sorted = [...out].sort((a, b) => dist(b) - dist(a));
  sorted.forEach((fl, i) => (fl.launch = 356 + Math.round((i / (sorted.length - 1)) * 3)));
  return out;
})();

/** A word rolled to another in place, masked on its baseline; the box keeps the wider word's width. */
const Swap: React.FC<{ from: string; to: string; p: number }> = ({ from, to, p }) => (
  <span style={{ display: 'inline-block', position: 'relative', overflow: 'hidden', verticalAlign: 'bottom', height: '1.2em', lineHeight: '1.2em' }}>
    <span style={{ visibility: 'hidden' }}>{to.length > from.length ? to : from}</span>
    <span style={{ position: 'absolute', left: 0, top: 0, transform: `translateY(${-100 * p}%)` }}>{from}</span>
    <span style={{ position: 'absolute', left: 0, top: 0, transform: `translateY(${100 - 100 * p}%)` }}>{to}</span>
  </span>
);

const Value4471: React.FC<{ text: string; mark: number }> = ({ text, mark }) => {
  const i = text.indexOf('…4471');
  if (i < 0) return <>{text}</>;
  return (
    <>
      {text.slice(0, i)}
      <Mark p={mark}>…4471</Mark>
      {text.slice(i + 5)}
    </>
  );
};

const Stage: React.FC = () => {
  const f = useCurrentFrame();
  const c = cam(f);
  const world: React.CSSProperties = { position: 'absolute', left: 0, top: 0, width: 1920, height: 1080, transform: `translate(960px, 540px) scale(${c.z}) translate(${-c.x}px, ${-c.y}px)`, transformOrigin: '0 0' };

  const mark4471 = P(f, T.hit, 4);

  // --- call card (world) ---
  const callOut = P(f, T.spread, 12, ease.expoIn);
  const callSecs = (f - T.turn) / 30;
  const sentence = (
    <span>
      {SENT.map((line, li) => (
        <span key={li} style={{ display: 'block', whiteSpace: 'nowrap' }}>
          {line.map((seg, si) =>
            seg.key ? (
              <span key={si} style={{ opacity: f >= LAND_AT[seg.key] - 9 ? 0.3 : 1 }}>
                <Mark p={P(f, MARK_AT[seg.key], 5)}>{seg.text}</Mark>
              </span>
            ) : (
              <span key={si}>{seg.text}</span>
            ),
          )}
        </span>
      ))}
    </span>
  );

  // --- record card (world) ---
  const recIn = P(f, T.record, 12, ease.expoOut);
  const recX = REC.x + (1 - recIn) * 1100;
  const foldP = P(f, T.fold, 12, ease.expoIn);
  const recVal = (i: number): React.ReactNode => {
    if (i === 0) return f >= 302 ? 'Verified' : '';
    if (i === 5) return f >= 330 ? 'Today' : '';
    const key = ['', 'vehicle', 'vin', 'driver', 'lien'][i];
    if (f < LAND_AT[key]) return '';
    if (key === 'driver') return <Swap from="me" to="Dana" p={P(f, 321, 5, ease.inOut)} />;
    return VALUE[key];
  };

  // --- ring screens (world) ---
  const ringIn = (si: number) => P(f, T.spread + si, 15 - si, ease.expoOut);
  const strip = P(f, 430, 4);
  const focusRow = f >= 444 && f < 454 ? (f < 448 ? 0 : f < 451 ? 1 : 2) : -1;
  const pressed = f >= T.press && f < T.press + 3;
  const done = f >= T.submitted;

  // fold: ring screens shrink into the task card's rows
  const foldTarget = (si: number) => {
    const row = si === 0 ? 0 : si <= 2 ? 1 : si === 3 ? 2 : 3;
    return { x: TASK.x, y: row < 3 ? taskRowY(row) : TASK_TOP + 465 };
  };

  // --- task card and return card ---
  const taskIn = P(f, 501, 8, ease.expoOut);
  const taskOut = P(f, T.ret, 10, ease.expoIn);
  const retIn = P(f, T.ret, 10, ease.expoOut);

  // the sticky note: rides S4 until the fold, then on the task card's row 3 until it peels and falls.
  const s4 = RING[3];
  const noteOnRing = { x: s4.x - RING_W / 2 + 60, y: ringTop(s4) + ringH(s4) + 96 };
  const noteOnTask = { x: TASK.x + TASK.w / 2 - 150, y: taskRowY(2) - 10 };
  const peel = P(f, 518, 3, ease.out);
  const fall = P(f, 521, 12, ease.expoIn);

  // --- screen-space overlays ---
  const line3In = P(f, 226, 5, ease.out);
  const line3Wipe = P(f, T.bubble, 6, ease.inOut);
  const tab = f >= 544 ? 2 : f >= 352 ? 1 : 0;

  return (
    <AbsoluteFill style={{ background: C.panel, overflow: 'hidden' }}>
      <div style={world}>
        {/* ring screens, b10-b12 */}
        {f >= T.spread && f < 507
          ? RING.map((s, si) => {
              const p = ringIn(si);
              const t = foldTarget(si);
              const fx = mix(foldP, s.x, t.x);
              const fy = mix(foldP, s.y, t.y);
              const x = fx + s.from[0] * 1400 * (1 - p);
              const y = fy + s.from[1] * 1000 * (1 - p);
              const sc = logMix(foldP, 1, 0.22);
              const rows = s.rows.map((row, ri) => {
                const landed = f >= T.hit;
                const v = landed ? <Value4471 text={VALUE[row.key!]} mark={mark4471} /> : '';
                return { label: row.label, value: v, focus: si === 1 && focusRow === ri ? 1 : 0 };
              });
              return (
                <Pos key={si} x={x} y={y} s={sc} z={2}>
                  <Screen
                    w={RING_W}
                    labelW={RING_LABEL}
                    rowH={rowHOf(s)}
                    title={s.title}
                    rows={rows}
                    strip={s.strip ? <div style={{ fontFamily: MONO, fontWeight: 500, fontSize: 20, color: C.muted, opacity: strip, transform: `translateY(${(1 - strip) * 8}px)` }}>No API · working the screen</div> : undefined}
                    button={
                      s.button ? (
                        <div style={{ height: BTN_H, display: 'flex', alignItems: 'center', justifyContent: 'flex-end' }}>
                          <div style={{ display: 'flex', alignItems: 'center', gap: 10, height: 48, padding: '0 22px', borderRadius: 100, background: done ? C.row : C.ink, color: done ? C.ink : C.page, fontFamily: MONO, fontWeight: 500, fontSize: 28, transform: `scale(${pressed ? 0.94 : 1})`, border: done ? `2px solid ${C.rule}` : 'none' }}>
                            {done ? <Tick p={P(f, T.submitted, 4)} size={30} /> : null}
                            {done ? 'Submitted' : 'Submit vehicle add'}
                          </div>
                        </div>
                      ) : undefined
                    }
                  />
                </Pos>
              );
            })
          : null}

        {/* the flights, f356-366 */}
        {f >= 356 && f < T.hit
          ? FLIGHTS.map((fl, i) => {
              if (f < fl.launch) return null;
              const s = RING[fl.s];
              const src = REC_ROW_OF[fl.key] ?? 2;
              const p = P(f, fl.launch, T.hit - fl.launch, ease.inOut);
              const x0 = REC_VAL_X;
              const y0 = recRowY(src);
              const x1 = ringValX(s) + 12;
              const y1 = ringRowY(s, fl.r);
              const lift = Math.sin(Math.PI * p) * -60;
              const txt = fl.key === 'note' || fl.key === 'subject' ? '…4471' : VALUE[fl.key];
              return (
                <div key={i} style={{ position: 'absolute', left: mix(p, x0, x1), top: mix(p, y0, y1) + lift, transform: 'translateY(-50%)', fontFamily: SANS, fontSize: 32, color: C.ink, whiteSpace: 'nowrap', background: C.peach, padding: '2px 8px', borderRadius: 4, zIndex: 6 }}>
                  {txt}
                </div>
              );
            })
          : null}

        {/* the call card (world) */}
        {f < T.spread + 12 ? (
          <Pos x={CALL.x - callOut * 1500} y={CALL.y} s={CALL.s} z={3}>
            <CallCard f={f} live timer={mmss(callSecs)} ringing={0} wave={1} speaker="Dana" line={sentence} lineY={(1 - P(f, T.bubble, 5)) * 40} lineO={f >= T.bubble ? 1 : 0} />
          </Pos>
        ) : null}

        {/* the record card */}
        {f >= T.record - 1 && f < 503 ? (
          <div style={{ position: 'absolute', left: recX - REC.w / 2, top: REC_TOP, width: REC.w, height: REC.h, boxSizing: 'border-box', background: C.page, borderRadius: 14, boxShadow: SHADOW, color: C.ink, zIndex: 4 }}>
            <div style={{ position: 'absolute', left: 24, top: 22, fontFamily: MONO, fontWeight: 500, fontSize: 28, color: C.muted }}>Vehicle add</div>
            {REC_ROWS.map((lab, i) => (
              <div key={lab} style={{ position: 'absolute', left: 0, right: 0, top: recRowY(i) - REC_TOP - 22, height: 44, display: 'flex', alignItems: 'center', borderTop: i === 0 ? `2px solid ${C.rule}` : undefined }}>
                <div style={{ width: REC_VAL_X - REC_LEFT, paddingLeft: 24, boxSizing: 'border-box', fontFamily: MONO, fontSize: 28, color: C.muted }}>{lab}</div>
                <div style={{ fontFamily: SANS, fontSize: 32, whiteSpace: 'nowrap' }}>{i === 2 ? <Value4471 text={f >= LAND_AT.vin ? '…4471' : ''} mark={mark4471} /> : recVal(i)}</div>
              </div>
            ))}
          </div>
        ) : null}

        {/* the lifted words, f306-324 */}
        {f >= T.lift - 1 && f < 325
          ? Object.keys(LAND_AT).map((key) => {
              const land = LAND_AT[key];
              const start = land - 9;
              if (f < start || f >= land) return null;
              const w = wordWorld(key);
              const p = P(f, start, 9, ease.inOut);
              const x1 = REC_VAL_X;
              const y1 = recRowY(REC_ROW_OF[key]);
              const size = mix(p, 40 * CALL.s, 32);
              const x0 = w.x - textW(w.text, SANS40) * CALL.s / 2;
              return (
                <div key={key} style={{ position: 'absolute', left: mix(p, x0, x1), top: mix(p, w.y, y1) + Math.sin(Math.PI * p) * -50, transform: 'translateY(-50%)', fontFamily: SANS, fontSize: size, color: C.ink, whiteSpace: 'nowrap', zIndex: 8 }}>
                  <Mark p={1}>{key === 'vin' ? '…4471' : w.text}</Mark>
                </div>
              );
            })
          : null}

        {/* "Once is enough", built out of the record card's lower edge */}
        {f >= T.poster - 4 && f < 440 ? (
          <Pos x={960} y={965} z={5}>
            <div style={{ ...FRAME_FONT, fontSize: 72, color: C.page }}>
              <Masked p={P(f, T.poster - 4, 7)} h={72}>
                Once is enough
              </Masked>
            </div>
          </Pos>
        ) : null}

        {/* the task card, b13 */}
        {f >= 501 && taskOut < 1 ? (
          <Pos x={TASK.x} y={TASK.y - taskOut * 1200} s={mix(taskIn, 0.92, 1)} z={1}>
            <div style={{ width: TASK.w, height: TASK.h, boxSizing: 'border-box', background: C.page, borderRadius: 14, boxShadow: SHADOW, padding: '40px 56px', color: C.ink, position: 'relative' }}>
              <div style={{ fontFamily: MONO, fontWeight: 500, fontSize: 28, color: C.muted }}>Policy AU-88213 · change request</div>
              <div style={{ fontFamily: SERIF, fontSize: 44, lineHeight: 1.2, marginTop: 14, fontVariationSettings: "'opsz' 32" }}>Add a 2024 RAV4 and its lienholder for Dana Whitfield</div>
              {['Open the auto policy in Applied Epic', 'Submit the vehicle add in the carrier portal', 'Log the request and set the follow-up in Applied Epic'].map((t, i) => (
                <div key={t} style={{ position: 'absolute', left: 56, right: 56, top: taskRowY(i) - TASK_TOP - 32, height: 64, display: 'flex', alignItems: 'center', gap: 22, borderTop: `2px solid ${C.rule}`, paddingTop: 8 }}>
                  <Tick p={P(f, [510, 515, 518][i], 5, ease.snap)} size={40} />
                  <div style={{ fontFamily: SANS, fontSize: 34 }}>{t}</div>
                </div>
              ))}
              <div style={{ position: 'absolute', left: 56, top: 465 - 26, display: 'flex', gap: 14 }}>
                <Chip>Applied Epic</Chip>
                <Chip>Carrier portal</Chip>
                <Chip>Outlook</Chip>
              </div>
            </div>
          </Pos>
        ) : null}

        {/* the sticky note on S4 / the task card, then falling */}
        {f >= T.spread && f < 534 ? (() => {
          const p = ringIn(3);
          let x = noteOnRing.x + s4.from[0] * 1400 * (1 - p);
          let y = noteOnRing.y + s4.from[1] * 1000 * (1 - p);
          let s = 1;
          let r = -4;
          if (f >= T.fold) {
            const q = P(f, T.fold, 12, ease.inOut);
            x = mix(q, noteOnRing.x, noteOnTask.x);
            y = mix(q, noteOnRing.y, noteOnTask.y);
            s = mix(q, 1, 0.8);
          }
          if (f >= 518) {
            r = -4 - 14 * peel - 200 * fall;
            y += -12 * peel + 900 * fall;
            x += 120 * fall;
          }
          return (
            <Pos x={x} y={y} s={s} r={r} z={7} origin="80% 10%">
              <Note size={230} lift={peel} />
            </Pos>
          );
        })() : null}

        {/* the return card, b14-b15 */}
        {f >= T.ret ? (
          <Pos x={RET.x} y={RET.y + (1 - retIn) * 1200} z={2}>
            <div style={{ width: RET.w, height: RET.h, boxSizing: 'border-box', background: C.page, borderRadius: 14, boxShadow: SHADOW, padding: '40px 56px', color: C.ink, position: 'relative' }}>
              <div style={{ fontFamily: MONO, fontWeight: 500, fontSize: 28, color: C.muted }}>Service confirmation · Dana Whitfield</div>
              {[
                { l: 'Endorsement', v: 'Returned by the carrier, effective today', at: 546 },
                { l: 'ID cards', v: 'New card sent to Dana by email and text', at: 550 },
                { l: 'Agency record', v: 'Request, paperwork, and call logged in Applied Epic', at: 552 },
                { l: 'Producer', v: '', at: 554 },
              ].map((row, i) => (
                <div key={row.l} style={{ position: 'absolute', left: 56, right: 56, top: retRowY(i) - RET_TOP - 44, minHeight: 80, display: 'flex', alignItems: 'flex-start', borderTop: `2px solid ${C.rule}`, paddingTop: 18, opacity: f >= row.at ? 1 : 0, transform: `translateY(${(1 - P(f, row.at, 6)) * 16}px)` }}>
                  <div style={{ width: RET_VAL_X - RET_LEFT - 56, flex: 'none', fontFamily: MONO, fontSize: 28, color: C.muted, paddingTop: 6 }}>{row.l}</div>
                  <div style={{ fontFamily: SANS, fontSize: 34, lineHeight: 1.25, width: RET_VAL_W, flex: 'none' }}>
                    {row.l === 'Producer' ? (
                      <>
                        <div style={{ opacity: f >= T.joke ? 1 : 0 }}>Nothing to do.</div>
                        <div style={{ opacity: f >= T.shrug ? 1 : 0, fontStyle: 'italic', color: C.muted, fontSize: 30, marginTop: 6 }}>Notified for awareness.</div>
                      </>
                    ) : (
                      row.v
                    )}
                  </div>
                  {row.l === 'ID cards' ? (
                    <div style={{ marginLeft: 'auto', flex: 'none', padding: '10px 16px', borderRadius: 10, background: C.row, border: `2px solid ${C.rule}`, fontFamily: MONO, fontSize: 28, color: C.body, whiteSpace: 'nowrap' }}>2024 RAV4 · …4471</div>
                  ) : null}
                </div>
              ))}
            </div>
          </Pos>
        ) : null}
      </div>

      {/* "Infer takes the call": focus pull in, wiped out */}
      {f >= 226 && f < 287 ? (
        <Pos x={960} y={200}>
          <div style={{ ...FRAME_FONT, fontSize: 72, color: C.page, whiteSpace: 'nowrap', filter: `blur(${(1 - line3In) * 6}px)`, transform: `scale(${mix(line3In, 1.04, 1)})`, clipPath: `inset(0 0 0 ${line3Wipe * 100}%)` }}>Infer takes the call</div>
        </Pos>
      ) : null}

      {/* tabs */}
      {f >= 230 ? (
        <div style={{ position: 'absolute', left: 72, top: 60, transform: `translateY(${(1 - P(f, 230, 6)) * -30 - P(f, 554, 8, ease.expoIn) * 200}px)`, opacity: P(f, 230, 3, ease.linear) }}>
          <Tabs active={tab} />
        </div>
      ) : null}

      {/* the pill cursor, b11 */}
      {f >= 438 && f < 495 ? (() => {
        const s2 = RING[1];
        const btnX = s2.x + RING_W / 2 - 150;
        const btnY = ringTop(s2) + ringH(s2) - 12 - BTN_H / 2;
        const p = P(f, 438, 16, ease.inOut);
        const wx = mix(p, s2.x + 420, btnX);
        const wy = mix(p, s2.y + 260, btnY) + Math.sin(Math.PI * p) * -40;
        const sx = 960 + (wx - c.x) * c.z;
        const sy = 540 + (wy - c.y) * c.z;
        return (
          <div style={{ position: 'absolute', left: sx, top: sy, transform: `translate(-10px, -6px) scale(${pressed ? 0.9 : 1})`, transformOrigin: '0 0', zIndex: 30 }}>
            <svg width={34} height={40} viewBox="0 0 34 40" style={{ display: 'block' }}>
              <path d="M2 2 L2 32 L10 25 L16 38 L22 35 L16 23 L27 23 Z" fill={C.ink} stroke={C.page} strokeWidth={2.5} strokeLinejoin="round" />
            </svg>
            <div style={{ marginLeft: 26, marginTop: -6, display: 'inline-flex', alignItems: 'center', gap: 10, padding: '8px 18px', borderRadius: 100, background: C.peach, color: C.ink, fontFamily: MONO, fontWeight: 500, fontSize: 30 }}>
              <span style={{ width: 10, height: 10, borderRadius: '50%', background: C.ink }} />
              Infer
            </div>
          </div>
        );
      })() : null}
    </AbsoluteFill>
  );
};

// =====================================================================================================================
// PROOF: b16 (f636-738).
// =====================================================================================================================

const Proof: React.FC = () => {
  const f = useCurrentFrame();
  const push = logMix(at(f, T.proof, 90, ease.linear), 1, 1.04);
  const pull = logMix(P(f, T.page, 7, ease.inOut), 1, 0.6);
  const slide = P(f, 730, 8, ease.expoIn);
  const s = push * pull;
  const radius = P(f, T.page, 4) * 40;
  return (
    <AbsoluteFill style={{ transform: `translateY(${slide * 1100}px) scale(${s})`, transformOrigin: '50% 50%' }}>
      <AbsoluteFill style={{ background: C.panel, borderRadius: radius / s, justifyContent: 'center', alignItems: 'center' }}>
        <div style={{ width: 1400, boxSizing: 'border-box', padding: '64px 80px', background: C.page, borderRadius: 14, boxShadow: SHADOW, textAlign: 'center', color: C.ink }}>
          <div style={{ fontFamily: SERIF, fontSize: 60, lineHeight: 1.2, fontVariationSettings: "'opsz' 60" }}>{NAME_SG ? 'SG Benefit Providers cut fronter costs by' : 'Fronter costs cut by'}</div>
          <div style={{ fontFamily: SERIF, fontSize: 160, lineHeight: 1.1, marginTop: 16, fontVariantNumeric: 'tabular-nums', display: 'flex', justifyContent: 'center', fontVariationSettings: "'opsz' 60" }}>
            <Odometer value={27} from={0} start={637} dur={10} suffix="%" />
          </div>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// =====================================================================================================================
// PAGE: b17-b18 (f726-899). The cream page, the claim, the sticky note becomes the button.
// =====================================================================================================================

const Page: React.FC = () => {
  const f = useCurrentFrame();
  const creepS = logMix(at(f, T.page, 174, ease.linear), 1, 1.03);
  const h1 = P(f, T.claim, 7);

  // the note: lying at the lower right, corner lift at 798, lifts at 816, slides to (960, 713) by 834
  const move = P(f, T.noteLift, 18, ease.inOut);
  const x = mix(move, 1498, 960);
  const y = mix(move, 864, 713) - Math.sin(Math.PI * move) * 40;
  const antic = P(f, 798, 6) * (1 - move);
  const r = mix(move, -12, 0) - antic * 2;
  const lift = Math.max(antic * 0.5, Math.sin(Math.PI * move) * 1);

  // morph into the pill 825-852
  const m = P(f, T.lockup, 27, ease.inOut);
  const W = mix(m, 230, 460);
  const H = mix(m, 230, 104);
  const R = mix(m, 7, 52);
  const oldOut = P(f, 834, 12, ease.inOut);
  const newIn = P(f, 840, 12, ease.out);
  const dot = P(f, 846, 5, ease.snap);
  const url = 'infer.so';
  const urlN = url.length * at(f, T.url, 16, ease.linear);

  return (
    <AbsoluteFill style={{ background: C.page, overflow: 'hidden' }}>
      <AbsoluteFill style={{ transform: `scale(${creepS})` }}>
        {f >= T.claim ? (
          <Pos x={960} y={497}>
            <div style={{ fontFamily: SERIF, fontWeight: 400, fontSize: 84, color: C.ink, fontVariationSettings: "'opsz' 60", letterSpacing: '-0.01em' }}>
              <Masked p={h1} h={84}>
                From first request to finished
              </Masked>
            </div>
          </Pos>
        ) : null}

        {SHOW_LOGO ? null /* logo goes here at (960, 216), 64 px tall, settling f834-846, once a logo file is supplied */ : null}

        <Pos x={x} y={y} r={r} s={1 + lift * 0.04} origin={antic > 0 && move === 0 ? '90% 90%' : '50% 50%'}>
          <div style={{ position: 'relative', width: W, height: H, filter: `drop-shadow(0 ${4 + 10 * lift}px ${8 + 14 * lift}px rgba(43,30,40,${0.18 + 0.08 * lift}))` }}>
            <div style={{ position: 'absolute', inset: 0, background: C.peach, borderRadius: R }} />
            {/* the note's text slides up and out */}
            {oldOut < 1 ? (
              <div style={{ position: 'absolute', inset: 0, overflow: 'hidden', borderRadius: R }}>
                <div style={{ position: 'absolute', left: 230 * 0.11, top: 230 * 0.11, transform: `translateY(${-oldOut * 260}px)`, fontFamily: SANS, fontWeight: 500, fontSize: 40, lineHeight: 1.15, color: C.ink }}>
                  Follow up
                  <br />
                  4471
                </div>
              </div>
            ) : null}
            {/* the button label slides in */}
            {f >= 840 ? (
              <div style={{ position: 'absolute', inset: 0, overflow: 'hidden', borderRadius: R, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 16 }}>
                <span style={{ width: 16, height: 16, borderRadius: '50%', background: C.ink, transform: `scale(${dot})`, flex: 'none' }} />
                <span style={{ fontFamily: MONO, fontWeight: 500, fontSize: 40, color: C.ink, transform: `translateY(${(1 - newIn) * 90}px)`, whiteSpace: 'nowrap' }}>See it work</span>
              </div>
            ) : null}
          </div>
        </Pos>

        {f >= T.url ? (
          <Pos x={960} y={830}>
            <div style={{ fontFamily: MONO, fontSize: 36, color: C.muted, minWidth: textW(url, '400 36px "DM Mono"') + 8 }}>
              <Typed text={url} n={urlN} caret={f < T.url + 18} />
            </div>
          </Pos>
        ) : null}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// =====================================================================================================================

export const Film: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ background: C.panel }}>
      {f < T.turn ? <Desk /> : null}
      {f >= T.turn && f < T.proof ? <Stage /> : null}
      {f >= T.page ? <Page /> : null}
      {f >= T.proof && f < 739 ? <Proof /> : null}
      <FilmSound />
    </AbsoluteFill>
  );
};

export default Film;
void clamp;

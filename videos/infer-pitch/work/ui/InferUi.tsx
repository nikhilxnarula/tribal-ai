// Infer UI for Remotion: the cards, pills, chips and tabs of https://infer.so, rebuilt as
// frame-driven React components for a 1920x1080 film. Every animation is a pure function of
// useCurrentFrame() / useVideoConfig(); there are no CSS transitions, timers or unseeded randomness.
//
// Timing props are FRAMES relative to the enclosing <Sequence> (or the composition). `at` is when a
// component starts to appear; `exitAt` (optional) is when it starts to leave. Defaults copy the
// site's own GSAP timeline (app.js), converted from seconds with the composition's fps.
// Size props (`width`, `minHeight`, `x`, `y`) are output pixels unless a prop says "stage units".

import type {CSSProperties, ReactNode} from 'react';
import {AbsoluteFill, interpolate, interpolateColors, random, useCurrentFrame, useVideoConfig} from 'remotion';
import {MONO, SANS, SERIF, serifOpsz} from './fonts';
import {COLOR, EASE, HAIR, PAGE, SHADOW, STAGE, T} from './tokens';

/* ------------------------------------------------------------------ */
/* Animation helpers                                                   */
/* ------------------------------------------------------------------ */

type Ease = (t: number) => number;
const CLAMP = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

/** 0 -> 1 progress of a tween that starts at frame `start` and lasts `dur` frames. */
export const tween = (frame: number, start: number, dur: number, easing: Ease = EASE.out): number =>
  dur <= 0 ? (frame >= start ? 1 : 0) : interpolate(frame, [start, start + dur], [0, 1], {...CLAMP, easing});

/** Seconds -> whole frames. */
const toFrames = (fps: number) => (s: number) => Math.round(s * fps);

const hairline = (scale: number) => Math.max(1, Math.round(HAIR * scale));
const pad2 = (n: number) => (n < 10 ? '0' : '') + n;
const mix = (p: number, a: string, b: string) => interpolateColors(p, [0, 1], [a, b]);
const balance = {textWrap: 'balance'} as unknown as CSSProperties;

interface Mo {
  o: number;
  x: number;
  y: number;
  s: number;
}
const STILL: Mo = {o: 1, x: 0, y: 0, s: 1};

/** Entrance: opacity 0 -> 1 while x/y/scale settle from `from` to rest. */
const enter = (frame: number, at: number, dur: number, from: {x?: number; y?: number; s?: number} = {}, easing: Ease = EASE.out): Mo => {
  const p = tween(frame, at, dur, easing);
  const k = 1 - p;
  return {o: p, x: (from.x || 0) * k, y: (from.y || 0) * k, s: 1 + ((from.s === undefined ? 1 : from.s) - 1) * k};
};

/** Exit: fades out (power2.in), optionally drifting by `toY`. */
const leave = (m: Mo, frame: number, exitAt: number | undefined, dur: number, toY = 0): Mo => {
  if (exitAt === undefined) return m;
  const q = tween(frame, exitAt, dur, EASE.in);
  return {o: m.o * (1 - q), x: m.x, y: m.y + toY * q, s: m.s};
};

const moStyle = (m: Mo): CSSProperties => ({
  opacity: m.o,
  transform: `translate(${m.x}px, ${m.y}px) scale(${m.s})`,
});

/** Typing reveal that never reflows: the untyped rest is laid out but invisible. */
const Typed = ({text, shown}: {text: string; shown: number}) => {
  const n = Math.max(0, Math.min(text.length, Math.floor(shown)));
  if (n >= text.length) return <>{text}</>;
  return (
    <>
      <span>{text.slice(0, n)}</span>
      <span style={{opacity: 0}}>{text.slice(n)}</span>
    </>
  );
};

/* ------------------------------------------------------------------ */
/* Shared styles                                                       */
/* ------------------------------------------------------------------ */

/** Where a scene card sits: 'panel' = on the site's dark panel (the site's look), 'page' = on a light ground. */
export type Surface = 'panel' | 'page';

const cardStyle = (u: number, scale: number, on: Surface): CSSProperties => ({
  position: 'relative',
  boxSizing: 'border-box',
  background: COLOR.white,
  borderRadius: 6 * u,
  padding: `${12 * u}px ${14 * u}px`,
  boxShadow: on === 'page' ? SHADOW.cardOnPage(u, hairline(scale)) : SHADOW.card(u),
  color: COLOR.olive,
  fontFamily: SANS,
  fontWeight: 400,
  fontSize: 9 * u,
  lineHeight: 1.4,
  textAlign: 'left',
});

/** .stage .eb */
const ebStyle = (u: number, color: string = COLOR.textMuted): CSSProperties => ({
  fontFamily: MONO,
  fontWeight: 400,
  fontSize: 7 * u,
  lineHeight: 1,
  letterSpacing: '0.1em',
  textTransform: 'uppercase',
  color,
  marginBottom: 6 * u,
});

/** .stage .ti */
const tiStyle = (u: number, size = 13): CSSProperties => ({
  fontFamily: SERIF,
  fontWeight: 400,
  fontSize: size * u,
  lineHeight: 1.25,
  color: COLOR.olive,
  ...serifOpsz(size),
});

/** .stage .me */
const meStyle = (u: number): CSSProperties => ({marginTop: 4 * u, color: COLOR.textMuted, fontSize: 8.5 * u});

/** DM Mono advance width (em). The font is monospaced, so label widths are exact. */
const MONO_ADV = 0.6;
const monoWidth = (chars: number, size: number, tracking: number) => chars * (MONO_ADV + tracking) * size;

/** The site's ↗ falls back to a system font (DM Mono has no arrows), so it is drawn here. One mono cell wide. */
const ArrowNE = ({size}: {size: number}) => (
  <svg
    width={size * MONO_ADV}
    height={size * MONO_ADV}
    viewBox="0 0 10 10"
    fill="none"
    stroke="currentColor"
    strokeWidth={1.3}
    strokeLinecap="round"
    strokeLinejoin="round"
    style={{display: 'inline-block', verticalAlign: '-0.02em', overflow: 'visible'}}
  >
    <path d="M1.5 8.5 L8.5 1.5 M3 1.5 H8.5 V7" />
  </svg>
);

/** The site's arrow cursor (.arrow in scenes 2 and 3). Tip at (3, 2) of a 16-unit box. */
const ArrowCursorSvg = ({size, k}: {size: number; k: number}) => (
  <svg width={size} height={size} viewBox="0 0 16 16" style={{display: 'block', overflow: 'visible', filter: SHADOW.cursor(k)}}>
    <path d="M3 2l10 6-4.3 1.2 2.4 4.3-1.9.9-2.3-4.3L3 13z" fill={COLOR.white} stroke={COLOR.olive} strokeWidth={1} />
  </svg>
);

/* ------------------------------------------------------------------ */
/* Page, panel, stage                                                  */
/* ------------------------------------------------------------------ */

export type Tone = 'white' | 'beige' | 'card' | 'panel' | 'olive';
const TONE: Record<Tone, string> = {
  white: COLOR.white,
  beige: COLOR.beige,
  card: COLOR.card,
  panel: COLOR.panel,
  olive: COLOR.olive,
};

export interface PageProps {
  /** Ground colour. 'white' #fdfbf9 is the site's page; 'beige' is the body colour after the hero. */
  tone?: Tone;
  /** Cross-fade the ground to this tone (the site's body.beige transition, .7 s ease). */
  toTone?: Tone;
  toneAt?: number;
  /** Horizontal 1 px --line rules (the site's <hr class="rule">), as y positions in px. */
  rules?: number[];
  children?: ReactNode;
  style?: CSSProperties;
}

/** The site's page ground. The site uses no texture or grid; flat #fdfbf9 with hairline rules. */
export const Page = ({tone = 'white', toTone, toneAt = 0, rules = [], children, style}: PageProps) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const p = toTone === undefined ? 0 : tween(frame, toneAt, toFrames(fps)(0.7), EASE.css);
  const bg = toTone === undefined ? TONE[tone] : mix(p, TONE[tone], TONE[toTone]);
  const dark = (toTone !== undefined && p > 0.5 ? toTone : tone) === 'panel' || (toTone !== undefined && p > 0.5 ? toTone : tone) === 'olive';
  return (
    <AbsoluteFill style={{background: bg, color: dark ? COLOR.white : COLOR.olive, fontFamily: SANS, ...style}}>
      {rules.map((y, i) => (
        <div key={i} style={{position: 'absolute', left: 0, right: 0, top: y, height: 0, borderTop: `${hairline(1)}px solid ${COLOR.line}`}} />
      ))}
      {children}
    </AbsoluteFill>
  );
};

export interface ScenePanelProps {
  width?: number;
  height?: number;
  /** Fade in (.scene opacity .45 s ease). Omit to show at once. */
  at?: number;
  exitAt?: number;
  /** Example chip at the top centre, like "1 / 3  NEW LEAD". */
  caseChip?: {n: string; label?: string};
  scale?: number;
  children?: ReactNode;
  style?: CSSProperties;
}

/** The dark rounded panel (#34252f, radius 8) the site draws its vignettes on. */
export const ScenePanel = ({width = 1920, height = 1080, at, exitAt, caseChip, scale = 1, children, style}: ScenePanelProps) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const F = toFrames(fps);
  const o = (at === undefined ? 1 : tween(frame, at, F(T.sceneFade), EASE.css)) * (exitAt === undefined ? 1 : 1 - tween(frame, exitAt, F(T.sceneFade), EASE.css));
  return (
    <div style={{position: 'relative', width, height, overflow: 'hidden', borderRadius: 8 * PAGE * scale, background: COLOR.panel, opacity: o, ...style}}>
      {caseChip ? (
        <div style={{position: 'absolute', left: '50%', top: 16 * STAGE * scale, transform: 'translateX(-50%)'}}>
          <CaseChip n={caseChip.n} label={caseChip.label} scale={scale} />
        </div>
      ) : null}
      {children}
    </div>
  );
};

export interface StageProps {
  scale?: number;
  children?: ReactNode;
  style?: CSSProperties;
}

/** The site's 500 x 400 vignette stage at video size (1350 x 1080 at scale 1). Place children with <Place>. */
export const Stage = ({scale = 1, children, style}: StageProps) => (
  <div style={{position: 'relative', width: 500 * STAGE * scale, height: 400 * STAGE * scale, ...style}}>{children}</div>
);

export interface PlaceProps {
  /** Position in STAGE UNITS (the site's own coordinates, e.g. the call card is at x 30, y 56). */
  x: number;
  y: number;
  /** Centre horizontally on x (the status pill uses left 50% + translateX(-50%)). */
  centerX?: boolean;
  scale?: number;
  children?: ReactNode;
}

export const Place = ({x, y, centerX = false, scale = 1, children}: PlaceProps) => (
  <div style={{position: 'absolute', left: x * STAGE * scale, top: y * STAGE * scale, transform: centerX ? 'translateX(-50%)' : undefined}}>{children}</div>
);

/* ------------------------------------------------------------------ */
/* Type: eyebrow, headline, lede                                       */
/* ------------------------------------------------------------------ */

export interface EyebrowProps {
  children: ReactNode;
  /** 'muted' #72656a on light grounds, 'light' #ab9fa1 on the dark CTA. */
  tone?: 'muted' | 'light';
  dot?: boolean;
  at?: number;
  exitAt?: number;
  scale?: number;
}

/** .eyebrow: DM Mono 11 px uppercase with an 8 px dot (22 px / 16 px at 1080p). */
export const Eyebrow = ({children, tone = 'muted', dot = true, at = 0, exitAt, scale = 1}: EyebrowProps) => {
  const frame = useCurrentFrame();
  const F = toFrames(useVideoConfig().fps);
  const p = PAGE * scale;
  const m = leave(enter(frame, at, F(T.reveal), {y: 20 * p}, EASE.spring), frame, exitAt, F(T.tween));
  return (
    <div
      style={{
        ...moStyle(m),
        display: 'flex',
        alignItems: 'center',
        gap: 8 * p,
        fontFamily: MONO,
        fontWeight: 400,
        fontSize: 11 * p,
        lineHeight: 1,
        letterSpacing: '0.08em',
        textTransform: 'uppercase',
        color: tone === 'light' ? COLOR.muted : COLOR.textMuted,
      }}
    >
      {dot ? <span style={{width: 8 * p, height: 8 * p, borderRadius: '50%', background: 'currentColor', flex: 'none'}} /> : null}
      <span>{children}</span>
    </div>
  );
};

export interface HeadlineProps {
  children: string;
  /** Site px: 46 for section .h1, 44 for the hero. Rendered at size x PAGE x scale (92 px by default). */
  size?: number;
  color?: 'ink' | 'cream';
  /** 'block' reveals the whole line like the site's .reveal; 'word' staggers word by word. */
  by?: 'block' | 'word';
  at?: number;
  /** Frames between words when by = 'word'. Default 0.06 s. */
  stagger?: number;
  /** Rise distance in site px (.reveal uses 20; the hero headline drops from -30). */
  rise?: number;
  exitAt?: number;
  maxWidth?: number | string;
  align?: 'left' | 'center';
  scale?: number;
  style?: CSSProperties;
}

/** .h1: Source Serif 4 400, line-height 1.12, -.01em, balanced wrapping. */
export const Headline = ({children, size = 46, color = 'ink', by = 'block', at = 0, stagger, rise = 20, exitAt, maxWidth, align = 'left', scale = 1, style}: HeadlineProps) => {
  const frame = useCurrentFrame();
  const F = toFrames(useVideoConfig().fps);
  const p = PAGE * scale;
  const gap = stagger === undefined ? F(0.06) : stagger;
  const base: CSSProperties = {
    margin: 0,
    fontFamily: SERIF,
    fontWeight: 400,
    fontSize: size * p,
    lineHeight: 1.12,
    letterSpacing: '-0.01em',
    color: color === 'cream' ? COLOR.white : COLOR.olive,
    textAlign: align,
    maxWidth,
    ...balance,
    ...serifOpsz(size),
    ...style,
  };
  const out = exitAt === undefined ? 1 : 1 - tween(frame, exitAt, F(T.tween), EASE.in);
  if (by === 'block') {
    const m = enter(frame, at, F(T.reveal), {y: rise * p}, EASE.spring);
    return <h1 style={{...base, ...moStyle({...m, o: m.o * out})}}>{children}</h1>;
  }
  const words = children.split(' ');
  return (
    <h1 style={{...base, opacity: out}}>
      {words.map((w, i) => {
        const m = enter(frame, at + i * gap, F(T.reveal), {y: rise * p * 0.6}, EASE.spring);
        return (
          <span key={i}>
            <span style={{display: 'inline-block', ...moStyle(m)}}>{w}</span>
            {i < words.length - 1 ? ' ' : null}
          </span>
        );
      })}
    </h1>
  );
};

export interface LedeProps {
  children: ReactNode;
  at?: number;
  exitAt?: number;
  maxWidth?: number | string;
  align?: 'left' | 'center';
  scale?: number;
}

/** .lede: Instrument Sans 17 px / 1.5, #72656a (34 px at 1080p). */
export const Lede = ({children, at = 0, exitAt, maxWidth = '60ch', align = 'left', scale = 1}: LedeProps) => {
  const frame = useCurrentFrame();
  const F = toFrames(useVideoConfig().fps);
  const p = PAGE * scale;
  const m = leave(enter(frame, at, F(T.reveal), {y: 20 * p}, EASE.spring), frame, exitAt, F(T.tween));
  return (
    <p style={{...moStyle(m), margin: 0, fontFamily: SANS, fontWeight: 400, fontSize: 17 * p, lineHeight: 1.5, color: COLOR.textMuted, maxWidth, textAlign: align}}>
      {children}
    </p>
  );
};

/* ------------------------------------------------------------------ */
/* Wordmark and nav                                                    */
/* ------------------------------------------------------------------ */

// From the site's own assets/brand/infer-logo.svg (viewBox 0 0 424 102). The mark is three arches.
const ARCHES = [
  'M0 100V50A50 50 0 0 1 100 50V100H89V49.45A39 39 0 0 0 11 49.45V100Z',
  'M17 84.7V51.7A33 33 0 0 1 83 51.7V84.7H75.74V51.337A25.74 25.74 0 0 0 24.26 51.337V84.7Z',
  'M28.22 74.602V52.822A21.78 21.78 0 0 1 71.78 52.822V74.602H66.988V52.582A16.988 16.988 0 0 0 33.012 52.582V74.602Z',
];
const LETTERS =
  'M141.69 100v-8.35h9.64c1.19 0 1.96-.47 2.34-1.58c.04-.13 .17-.29 .17-.43V26.96c0-.12-.13-.32-.17-.44c-.27-.72-.91-1.52-1.78-1.52h-10.2v-8.36h37.45V25H169c-.82 0-1.93 1.17-1.93 1.98V89.6c0 1.31 1.41 2.05 2.54 2.05h9.53V100h-37.45ZM223.51 100v-7.7h8.01c.11 0 .31-.11 .44-.14c1.38-.34 2.15-1.25 2.15-2.72v-29.5c0-.03 0-.05 0-.07l-.12-3.74c0-.01-.49-2.65-.52-2.77c-.05-.17-.13-.32-.19-.48c-.29-.79-.52-1.55-.97-2.27c-1.12-1.78-3.05-2.97-5.09-3.41c-.34-.08-.7-.07-1.04-.13c-5.29-.83-10.5 1.32-14.41 4.84c-1.49 1.35-2.92 2.76-4.2 4.32c-.25 .29-1.17 1.23-1.17 1.57v32c0 .84 .64 1.82 1.4 2.16c.24 .11 .5 .14 .76 .2c.12 .03 .31 .14 .44 .14h7.94v7.7h-33.6v-7.7h7.95c.15 0 .41-.14 .57-.17c1.18-.27 1.68-.8 1.99-1.96c.07-.24 .18-.52 .18-.77V50.43c0-.18-.1-.4-.14-.57c-.29-1.16-1.15-2.24-2.46-2.24h-8.09v-7.8h23.06v9.96l1.11-.02c1.09-1.34 2.19-2.65 3.44-3.83c4.31-4.08 9.98-6.73 15.85-7.41c.87-.09 1.76-.07 2.63-.07c6.45 .01 12.02 2.37 15.11 8.27c.34 .65 .66 1.33 .88 2.03c.66 2.14 1.11 4.37 1.11 6.61v34.57c0 .3 .18 .66 .32 .91c.44 .8 .97 1.1 1.83 1.3c.18 .04 .4 .16 .57 .16h7.9v7.7h-33.64ZM261.06 100v-7.7h8.05c.16 0 .41-.13 .58-.17c.96-.21 1.51-.69 1.75-1.66c.06-.24 .18-.53 .18-.77V47.62H259.8v-7.8h11.82v-9.29c0-.25 .16-.58 .2-.84c.05-.34 .03-.7 .06-1.05c.08-.92 .26-1.8 .48-2.7c.08-.29 .08-.6 .16-.9c.57-2.3 1.48-4.58 2.73-6.6c4.57-7.45 12.61-10.37 21.05-9.98c5.87 .27 12.8 2.17 15.5 7.98c1.12 2.41 1.28 5.48 .01 7.87c-1.4 2.65-3.75 3.96-6.72 3.96c-1.44 0-2.75-.34-3.93-1.19c-1.74-1.26-2.75-3.87-2.09-5.95c.64-2 3.04-3.35 2.3-4.71c-.25-.45-.67-.82-1.14-1.05c-.38-.18-.81-.35-1.21-.48c-.86-.29-1.82-.32-2.71-.44c-1.17-.17-2.23-.09-3.39 .07c-5.85 .79-8.2 5.68-8.71 11.01c-.05 .56-.23 1.13-.23 1.69v12.59h15.45v7.81h-15.45v42.04c0 .16 .15 .4 .2 .56c.37 1.17 .84 1.64 2.04 1.92c.14 .04 .37 .16 .5 .16h10.15v7.7h-35.81ZM363.34 69.88h-46.25c.04 .59 .12 1.18 .18 1.77c.08 .83 .03 1.67 .14 2.49c.09 .74 .26 1.47 .4 2.19c.06 .34 .05 .7 .12 1.04c.98 4.63 2.86 9.21 6.49 12.4c2.44 2.14 5.61 3.32 8.77 3.81c.69 .11 1.4 .08 2.1 .13c5.12 .36 10.52-.86 14.28-4.57c2.04-2.01 3.34-4.59 4.29-7.25c.37-1.04 .55-2.17 .83-3.24h8.66c-1.4 8.67-5.98 15.61-13.85 19.72c-1.09 .57-2.24 .95-3.38 1.39c-1.12 .43-4.79 1.4-5.89 1.45l-3.68 .19c-2.28 .11-5.51-.2-7.77-.61c-1.13-.2-3.04-.5-4.1-.86c-1.43-.5-2.9-.94-4.27-1.6c-4.17-2-7.94-4.9-10.61-8.72c-1.9-2.7-3.2-5.68-4.23-8.79c-.15-.46-.18-.95-.31-1.41c-.07-.21-.17-.4-.23-.61c-.22-.89-.82-4.95-.82-5.83v-5.38c0-2.02 .88-6.34 1.57-8.26c.29-.82 .52-1.65 .85-2.47c1.83-4.55 4.91-8.69 8.73-11.77c7.01-5.64 16.49-7.76 25.31-6.14c3.38 .62 6.7 1.65 9.65 3.49c5.72 3.57 8.86 8.38 11.14 14.59c.22 .6 .4 1.27 .56 1.88c.16 .54 .18 1.13 .33 1.67c.05 .17 .14 .31 .19 .48c.21 .84 .21 1.75 .35 2.6c.05 .3 .16 .59 .2 .9c.21 1.76 .21 3.55 .25 5.32ZM317.34 63.8h32.87c.06-4.64-.97-9.48-3.84-13.23c-3.3-4.32-8.67-5.69-13.86-5.08c-3.14 .38-6.03 1.39-8.47 3.48c-3.3 2.83-5.01 6.78-6.08 10.89c-.09 .34-.08 .69-.14 1.04c-.18 .97-.4 1.92-.48 2.9ZM368.17 100v-7.7h8.01c.12 0 .32-.11 .45-.14c1.11-.25 1.65-.66 2.02-1.77c.08-.23 .2-.52 .2-.76V49.87c0-.18-.12-.4-.18-.57c-.3-.86-1.04-1.68-2.04-1.68h-8.46v-7.8h22.56v10.04c.35-.01 .53 0 .88 .08c3.44-5.39 8.09-9.43 14.5-10.67c1.07-.2 2.18-.24 3.27-.24c2.23 .01 4.6 .32 6.65 1.26c5.68 2.62 8.75 8.08 7.73 14.31c-.5 3.01-2.32 5.74-5.13 7c-.32 .15-.66 .2-1 .3c-3.52 1.05-7.14-.25-8.55-3.77c-.25-.61-.43-1.22-.47-1.89c-.32-4.53 2.12-4.72 3.63-7.49c-.13-.33-.24-.69-.45-.97c-1.31-1.78-4.88-1.92-6.87-1.72c-.62 .06-1.17 .26-1.76 .47c-4.03 1.46-7.41 5.21-9.7 8.72c-.37 .57-2.24 3.49-2.24 3.98v30.62c0 1.24 .94 2.04 2.05 2.29c.17 .04 .4 .16 .57 .16h9.75v7.7h-35.42Z';

export interface WordmarkProps {
  /** Height in px. The site's nav logo is 20 px tall (40 at 1080p). */
  height?: number;
  color?: string;
  /** 'full' = arches + "Infer"; 'mark' = the three arches only. */
  variant?: 'full' | 'mark';
  /** Animate in: the arches rise one by one (outer to inner), then the letters slide in. Omit for a still logo. */
  at?: number;
  /** Frames between arches. Default 0.09 s. */
  stagger?: number;
  exitAt?: number;
}

/** The Infer logo, from the site's SVG (fill --brand #0b2b2e). */
export const Wordmark = ({height = 20 * PAGE, color = COLOR.brand, variant = 'full', at, stagger, exitAt}: WordmarkProps) => {
  const frame = useCurrentFrame();
  const F = toFrames(useVideoConfig().fps);
  const vbW = variant === 'mark' ? 100 : 424;
  const gap = stagger === undefined ? F(0.09) : stagger;
  const out = exitAt === undefined ? 1 : 1 - tween(frame, exitAt, F(T.tween), EASE.in);
  const arch = (i: number) => (at === undefined ? STILL : enter(frame, at + i * gap, F(T.reveal), {y: 18}, EASE.spring));
  const letters = at === undefined ? STILL : enter(frame, at + 3 * gap, F(T.reveal), {x: -10}, EASE.spring);
  return (
    <svg width={(height * vbW) / 102} height={height} viewBox={`0 0 ${vbW} 102`} style={{display: 'block', overflow: 'visible', opacity: out}} fill={color}>
      {ARCHES.map((d, i) => {
        const m = arch(i);
        return <path key={i} d={d} opacity={m.o} transform={`translate(0 ${m.y})`} />;
      })}
      {variant === 'full' ? <path d={LETTERS} fillRule="evenodd" opacity={letters.o} transform={`translate(${letters.x} 0)`} /> : null}
    </svg>
  );
};

export interface NavBarProps {
  width?: number;
  at?: number;
  exitAt?: number;
  /** Pass CtaButton props through to the right-hand "See it work" pill. */
  cta?: Omit<CtaButtonProps, 'variant' | 'scale'>;
  scale?: number;
}

/** .nav: logo pill + menu pill on the left, the yellow "See it work" pill on the right. */
export const NavBar = ({width = 1920 - 2 * 30 * PAGE, at = 0, exitAt, cta, scale = 1}: NavBarProps) => {
  const frame = useCurrentFrame();
  const F = toFrames(useVideoConfig().fps);
  const p = PAGE * scale;
  const m = leave(enter(frame, at, F(0.45), {y: -20 * p}, EASE.spring), frame, exitAt, F(0.45), -20 * p);
  const pill: CSSProperties = {
    display: 'inline-flex',
    alignItems: 'center',
    height: 45 * p,
    padding: `0 ${15 * p}px`,
    borderRadius: 8 * p,
    background: COLOR.card,
    color: COLOR.olive,
    boxSizing: 'border-box',
  };
  return (
    <div style={{...moStyle(m), width, display: 'flex', justifyContent: 'space-between', alignItems: 'center'}}>
      <div style={{display: 'flex', gap: 8 * p}}>
        <div style={pill}>
          <Wordmark height={20 * p} />
        </div>
        <div style={{...pill, width: 45 * p, padding: 0, justifyContent: 'center'}}>
          <svg viewBox="0 0 16 16" width={16 * p} height={16 * p} fill="none" stroke="currentColor" strokeWidth={1.4} strokeLinecap="round">
            <path d="M2 4.5h12M2 8h12M2 11.5h12" />
          </svg>
        </div>
      </div>
      <CtaButton {...cta} at={cta && cta.at !== undefined ? cta.at : -1} scale={scale} />
    </div>
  );
};

/* ------------------------------------------------------------------ */
/* CTA button and cursor                                               */
/* ------------------------------------------------------------------ */

export interface CtaButtonProps {
  label?: string;
  /** The site's hover label (".btn-morph": "Pick a time ↗"). */
  hoverLabel?: string;
  /** 'pill' = nav/hero .btn; 'big' = the CTA section's wide .btn-big with the ↗ on the right. */
  variant?: 'pill' | 'big';
  at?: number;
  exitAt?: number;
  /** Frame the hover state starts (pill: morphs to hoverLabel ↗; big: scale 1.01, opacity .95). */
  hoverAt?: number;
  /** Frame of the click: scales to .94 over 0.12 s and back. */
  pressAt?: number;
  /** Show the arrow cursor gliding in from this offset (px from the button's centre) to the centre. */
  cursorFrom?: {x: number; y: number};
  /** Frame the glide starts. Default: so the pointer lands 0.1 s before pressAt (or at hoverAt). */
  cursorAt?: number;
  /** Width of the big variant in px (site: up to 440 px; 880 at 1080p). */
  width?: number;
  scale?: number;
}

/** The yellow "See it work" pill (or the big CTA bar), with hover morph, press-in and an optional cursor. */
export const CtaButton = ({
  label = 'See it work',
  hoverLabel = 'Pick a time',
  variant = 'pill',
  at = 0,
  exitAt,
  hoverAt,
  pressAt,
  cursorFrom,
  cursorAt,
  width,
  scale = 1,
}: CtaButtonProps) => {
  const frame = useCurrentFrame();
  const F = toFrames(useVideoConfig().fps);
  const p = PAGE * scale;
  const m = leave(enter(frame, at, F(T.reveal), {y: 20 * p}, EASE.spring), frame, exitAt, F(T.tween));
  const press = pressAt === undefined ? 0 : tween(frame, pressAt, F(T.press)) - tween(frame, pressAt + F(T.press), F(T.press), EASE.in);
  const h = hoverAt === undefined ? 0 : 1;

  let body: ReactNode;
  let box: CSSProperties;
  if (variant === 'big') {
    const hv = hoverAt === undefined ? 0 : tween(frame, hoverAt, F(0.25), EASE.spring);
    box = {
      display: 'flex',
      justifyContent: 'space-between',
      alignItems: 'center',
      width: width === undefined ? 440 * p : width,
      boxSizing: 'border-box',
      padding: `${22 * p}px ${24 * p}px ${20 * p}px`,
      borderRadius: 8 * p,
      background: COLOR.yellow,
      color: COLOR.olive,
      fontFamily: MONO,
      fontWeight: 500,
      fontSize: 14 * p,
      lineHeight: 1,
      letterSpacing: '0.06em',
      textTransform: 'uppercase',
      whiteSpace: 'nowrap',
      opacity: 1 - 0.05 * hv,
      transform: `scale(${(1 + 0.01 * hv) * (1 - 0.06 * press)})`,
    };
    body = (
      <>
        <span style={{display: 'inline-flex', alignItems: 'center', gap: 12 * p}}>
          <span style={{width: 9 * p, height: 9 * p, borderRadius: '50%', background: COLOR.olive, flex: 'none'}} />
          {label}
        </span>
        <ArrowNE size={14 * p * 1.25} />
      </>
    );
  } else {
    const size = 11 * p;
    const padX = 15 * p;
    const dot = 9 * p;
    const wa = 2 * padX + dot + 9 * p + monoWidth(label.length, size, 0.06);
    const wb = 2 * padX + monoWidth(hoverLabel.length + 2, size, 0.06);
    const morph = h ? tween(frame, hoverAt as number, F(T.btnMorph), EASE.spring) : 0;
    const dotP = h ? tween(frame, hoverAt as number, F(0.3), EASE.spring) : 0;
    const dotO = h ? 1 - tween(frame, hoverAt as number, F(0.2), EASE.css) : 1;
    const fadeA = h ? tween(frame, hoverAt as number, F(0.25), EASE.css) : 0;
    box = {
      position: 'relative',
      display: 'inline-flex',
      alignItems: 'center',
      justifyContent: 'flex-start',
      gap: 9 * p,
      width: h ? wa + (wb - wa) * morph : undefined,
      boxSizing: 'border-box',
      padding: `${11 * p}px ${padX}px ${9 * p}px`,
      borderRadius: 100 * p,
      background: COLOR.yellow,
      color: COLOR.olive,
      fontFamily: MONO,
      fontWeight: 500,
      fontSize: size,
      lineHeight: 1,
      letterSpacing: '0.06em',
      textTransform: 'uppercase',
      whiteSpace: 'nowrap',
      transform: `scale(${1 - 0.06 * press})`,
    };
    body = (
      <>
        <span style={{width: dot * (1 - dotP), marginRight: -dot * dotP, height: dot, borderRadius: '50%', background: COLOR.olive, flex: 'none', opacity: dotO}} />
        <span style={{display: 'inline-block', opacity: 1 - fadeA, transform: `translateY(${-6 * p * morph}px)`}}>{label}</span>
        {h ? (
          <span
            style={{
              position: 'absolute',
              left: padX,
              top: `calc(50% + ${p}px)`,
              opacity: fadeA,
              transform: `translateY(calc(-50% + ${6 * p * (1 - morph)}px))`,
            }}
          >
            {hoverLabel} <ArrowNE size={size} />
          </span>
        ) : null}
      </>
    );
  }

  // Cursor: glides in, presses, then fades 0.4 s after the click (scene 3 of the site).
  let cursor: ReactNode = null;
  if (cursorFrom) {
    const glide = F(T.cursorGlide);
    const land = pressAt !== undefined ? pressAt - F(0.1) : hoverAt !== undefined ? hoverAt : at + F(1);
    const start = cursorAt === undefined ? land - glide : cursorAt;
    const g = tween(frame, start, glide, EASE.inOut);
    const show = tween(frame, start - F(0.15), F(0.15), EASE.css) * (pressAt === undefined ? 1 : 1 - tween(frame, pressAt + F(0.4), F(0.2), EASE.css));
    const size = 14 * STAGE * scale;
    cursor = (
      <div
        style={{
          position: 'absolute',
          left: '50%',
          top: '50%',
          opacity: show * m.o,
          transform: `translate(${cursorFrom.x * (1 - g) - (3 / 16) * size}px, ${cursorFrom.y * (1 - g) - (2 / 16) * size}px) scale(${1 - 0.1 * press})`,
          transformOrigin: `${(3 / 16) * size}px ${(2 / 16) * size}px`,
          zIndex: 5,
        }}
      >
        <ArrowCursorSvg size={size} k={STAGE * scale} />
      </div>
    );
  }

  return (
    <div style={{position: 'relative', display: 'inline-block', ...moStyle(m)}}>
      <div style={box}>{body}</div>
      {cursor}
    </div>
  );
};

export interface CursorPoint {
  x: number;
  y: number;
  /** Frame the pointer reaches this point. */
  at: number;
}

export interface CursorProps {
  /** Keyframes in px (relative to the parent). Moves between them with power2.inOut. */
  path: CursorPoint[];
  /** Click frames: the pointer dips to 90 % for 0.24 s. */
  pressAt?: number[];
  /** Fade in from this frame (default: 0.15 s before the first point). */
  at?: number;
  exitAt?: number;
  /** 'arrow' = the site's scene pointer; 'label' = the site's custom cursor pill (e.g. "Open in Mail"). */
  variant?: 'arrow' | 'label';
  label?: string;
  /** Label colours: 'dark' olive pill (default), 'light' white pill (.cursor.light). */
  labelTone?: 'dark' | 'light';
  scale?: number;
}

/** A pointer that follows keyframes: the site's arrow (.arrow) or its label cursor (.cursor-in). */
export const Cursor = ({path, pressAt = [], at, exitAt, variant = 'arrow', label = '', labelTone = 'dark', scale = 1}: CursorProps) => {
  const frame = useCurrentFrame();
  const F = toFrames(useVideoConfig().fps);
  if (path.length === 0) return null;
  let x = path[0].x;
  let y = path[0].y;
  for (let i = 1; i < path.length; i++) {
    const a = path[i - 1];
    const b = path[i];
    if (frame >= a.at) {
      const g = tween(frame, a.at, Math.max(1, b.at - a.at), EASE.inOut);
      x = a.x + (b.x - a.x) * g;
      y = a.y + (b.y - a.y) * g;
    }
  }
  const start = at === undefined ? path[0].at - F(0.15) : at;
  const o = tween(frame, start, F(0.15), EASE.css) * (exitAt === undefined ? 1 : 1 - tween(frame, exitAt, F(T.dotFade), EASE.css));
  let press = 0;
  pressAt.forEach((pf) => {
    press = Math.max(press, tween(frame, pf, F(T.press)) - tween(frame, pf + F(T.press), F(T.press), EASE.in));
  });
  if (variant === 'label') {
    const p = PAGE * scale;
    const pop = tween(frame, start, F(0.22), EASE.spring);
    return (
      <div style={{position: 'absolute', left: x, top: y, transform: `translate(-50%, -50%) scale(${pop * (1 - 0.06 * press)})`, opacity: o, zIndex: 20}}>
        <span
          style={{
            display: 'block',
            padding: `${8 * p}px ${12 * p}px ${7 * p}px`,
            borderRadius: 100 * p,
            background: labelTone === 'light' ? COLOR.white : COLOR.olive,
            color: labelTone === 'light' ? COLOR.olive : COLOR.card,
            fontFamily: MONO,
            fontWeight: 500,
            fontSize: 11 * p,
            lineHeight: 1,
            letterSpacing: '0.06em',
            textTransform: 'uppercase',
            whiteSpace: 'nowrap',
            boxShadow: SHADOW.cursorLabel(p),
          }}
        >
          {label}
        </span>
      </div>
    );
  }
  const size = 14 * STAGE * scale;
  return (
    <div
      style={{
        position: 'absolute',
        left: x - (3 / 16) * size,
        top: y - (2 / 16) * size,
        opacity: o,
        transform: `scale(${1 - 0.1 * press})`,
        transformOrigin: `${(3 / 16) * size}px ${(2 / 16) * size}px`,
        zIndex: 20,
      }}
    >
      <ArrowCursorSvg size={size} k={STAGE * scale} />
    </div>
  );
};

/* ------------------------------------------------------------------ */
/* Transcript: Bubble + CallCard                                       */
/* ------------------------------------------------------------------ */

export type Speaker = 'infer' | 'caller';

export interface BubbleProps {
  /** The mono label above the line ("Infer", "Dana", "Policyholder"). */
  speaker: string;
  text: string;
  /** 'infer' label in ink #2b1e28; 'caller' label in #72656a (the site's .cu). */
  who?: Speaker;
  at?: number;
  exitAt?: number;
  /** 'type' reveals the text letter by letter; 'fade' is the site's whole-line fade. */
  reveal?: 'type' | 'fade';
  /** Typing speed, characters per second. */
  cps?: number;
  /** Not on the site: a soft box behind the line (Infer on #f6f1ef, caller outlined). */
  boxed?: boolean;
  width?: number;
  scale?: number;
}

/** One transcript line, as the site's call card draws it: mono speaker label, sans text in #4c3742. */
export const Bubble = ({speaker, text, who = 'infer', at = 0, exitAt, reveal = 'type', cps = 50, boxed = false, width, scale = 1}: BubbleProps) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const F = toFrames(fps);
  const u = STAGE * scale;
  const m = leave(enter(frame, at, F(T.tween), {y: 6 * u}), frame, exitAt, F(T.tween));
  const shown = reveal === 'type' ? ((frame - at) / fps) * cps : text.length;
  const box: CSSProperties = boxed
    ? {
        padding: `${6 * u}px ${8 * u}px`,
        borderRadius: 5 * u,
        background: who === 'infer' ? COLOR.card : 'transparent',
        boxShadow: who === 'infer' ? undefined : `inset 0 0 0 ${hairline(scale)}px ${COLOR.line}`,
      }
    : {};
  return (
    <div style={{...moStyle(m), width, boxSizing: 'border-box', fontFamily: SANS, fontSize: 8.5 * u, lineHeight: 1.35, color: COLOR.olive2, ...box}}>
      <b
        style={{
          display: 'block',
          fontFamily: MONO,
          fontWeight: 500,
          fontSize: 6.5 * u,
          lineHeight: 1,
          letterSpacing: '0.1em',
          textTransform: 'uppercase',
          color: who === 'infer' ? COLOR.olive : COLOR.textMuted,
          marginBottom: 2 * u,
        }}
      >
        {speaker}
      </b>
      <Typed text={text} shown={shown} />
    </div>
  );
};

export interface TranscriptLine {
  speaker: string;
  text: string;
  who?: Speaker;
  /** Frame this line appears (overrides the default schedule). */
  at?: number;
}

export interface CallCardProps {
  /** Header eyebrow: "Outbound call · voice" / "Inbound call · voice". */
  channel?: string;
  lines: TranscriptLine[];
  at?: number;
  exitAt?: number;
  /** Frames for each line. Default: the site's +0.6 / +1.9 / +3.4 s, stretched so typing never overlaps. */
  lineAt?: number[];
  reveal?: 'type' | 'fade';
  cps?: number;
  /** Seconds already on the clock at `at` (the site starts at 00:00). */
  timerFrom?: number;
  /** Call ends: the clock stops and the wave flattens over 0.3 s. */
  hangUpAt?: number;
  wave?: boolean;
  /** Seed for the wave's deterministic randomness. */
  seed?: string;
  boxed?: boolean;
  width?: number;
  minHeight?: number;
  on?: Surface;
  scale?: number;
}

const waveScale = (i: number, t: number, seed: string): number => {
  const local = t - i * T.wave.stagger;
  if (local <= 0) return 1;
  // GSAP: scaleY 'random(0.12, 1)', 0.22 s, yoyo, repeatRefresh -> full, random, full, new random...
  const k = Math.floor(local / T.wave.period);
  const f = local / T.wave.period - k;
  const r = T.wave.min + (1 - T.wave.min) * random(`${seed}-${i}-${Math.floor(k / 2)}`);
  const e = EASE.sineInOut(f);
  return k % 2 === 0 ? 1 + (r - 1) * e : r + (1 - r) * e;
};

/** Default line schedule: the site's offsets, pushed later when a typed line needs longer. */
export const callLineTimes = (lines: TranscriptLine[], at: number, fps: number, reveal: 'type' | 'fade' = 'type', cps = 50): number[] => {
  const out: number[] = [];
  let t = at + Math.round(T.call.lines[0] * fps);
  lines.forEach((l, i) => {
    if (l.at !== undefined) t = l.at;
    out.push(t);
    const siteGap = i + 1 < T.call.lines.length ? T.call.lines[i + 1] - T.call.lines[i] : T.call.nextGap;
    const typeDur = reveal === 'type' ? l.text.length / cps + 0.35 : 0;
    t += Math.round(Math.max(siteGap, typeDur) * fps);
  });
  return out;
};

/** The site's live call card: channel + running timer, the voice wave, transcript lines one by one. */
export const CallCard = ({
  channel = 'Outbound call · voice',
  lines,
  at = 0,
  exitAt,
  lineAt,
  reveal = 'type',
  cps = 50,
  timerFrom = 0,
  hangUpAt,
  wave = true,
  seed = 'infer-call',
  boxed = false,
  width,
  minHeight,
  on = 'panel',
  scale = 1,
}: CallCardProps) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const F = toFrames(fps);
  const u = STAGE * scale;
  const times = lineAt || callLineTimes(lines, at, fps, reveal, cps);
  const m = leave(enter(frame, at, F(T.tween), {y: 10 * u}), frame, exitAt, F(T.tween));
  const clockEnd = hangUpAt === undefined ? frame : Math.min(frame, hangUpAt);
  const clock = timerFrom + Math.max(0, clockEnd - at) / fps;
  const level = hangUpAt === undefined ? 1 : 1 - tween(frame, hangUpAt, F(0.3), EASE.out);
  const t = (frame - at) / fps;
  const eb = ebStyle(u);
  return (
    <div style={{...cardStyle(u, scale, on), ...moStyle(m), width: width === undefined ? 270 * u : width, minHeight: minHeight === undefined ? 280 * u : minHeight}}>
      <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center'}}>
        <span style={{...eb, marginBottom: 0}}>{channel}</span>
        <span style={{...eb, marginBottom: 0}}>{pad2(Math.floor(clock / 60)) + ':' + pad2(Math.floor(clock % 60))}</span>
      </div>
      {wave ? (
        <div style={{display: 'flex', alignItems: 'center', gap: 2 * u, height: 22 * u, margin: `${8 * u}px 0 ${10 * u}px`}}>
          {Array.from({length: T.wave.bars}, (_, i) => {
            const s = waveScale(i, t, seed);
            return (
              <span
                key={i}
                style={{
                  display: 'block',
                  width: 3 * u,
                  height: '100%',
                  borderRadius: 2 * u,
                  background: COLOR.olive,
                  opacity: 0.85,
                  transform: `scaleY(${T.wave.min + (s - T.wave.min) * level})`,
                }}
              />
            );
          })}
        </div>
      ) : null}
      <div style={{display: 'flex', flexDirection: 'column', gap: 6 * u, marginTop: wave ? 0 : 8 * u}}>
        {lines.map((l, i) => (
          <Bubble key={i} speaker={l.speaker} text={l.text} who={l.who || 'infer'} at={times[i]} reveal={reveal} cps={cps} boxed={boxed} scale={scale} />
        ))}
      </div>
    </div>
  );
};

/* ------------------------------------------------------------------ */
/* Lead card, status pill                                              */
/* ------------------------------------------------------------------ */

export interface LeadCardProps {
  eyebrow?: string;
  title?: string;
  meta?: string;
  at?: number;
  exitAt?: number;
  /** The site parks the lead card behind the call card: x -150, y -120 (stage units), scale .58, opacity .75. */
  parkAt?: number;
  park?: {x: number; y: number; scale: number; opacity: number};
  width?: number;
  on?: Surface;
  scale?: number;
}

/** .s1-lead: "New lead · web form" / "Auto + home quote request" / name · city · risks. */
export const LeadCard = ({
  eyebrow = 'New lead · web form',
  title = 'Auto + home quote request',
  meta = 'Dana Whitfield · Austin, TX · 2 vehicles, 1 home',
  at = 0,
  exitAt,
  parkAt,
  park = {x: -150, y: -120, scale: 0.58, opacity: 0.75},
  width,
  on = 'panel',
  scale = 1,
}: LeadCardProps) => {
  const frame = useCurrentFrame();
  const F = toFrames(useVideoConfig().fps);
  const u = STAGE * scale;
  const m = leave(enter(frame, at, F(T.tween), {y: 10 * u, s: 0.97}), frame, exitAt, F(T.tween));
  const k = parkAt === undefined ? 0 : tween(frame, parkAt, F(0.5), EASE.inOut);
  const style: CSSProperties = {
    ...cardStyle(u, scale, on),
    width: width === undefined ? 300 * u : width,
    opacity: m.o * (1 + (park.opacity - 1) * k),
    transform: `translate(${m.x + park.x * u * k}px, ${m.y + park.y * u * k}px) scale(${m.s * (1 + (park.scale - 1) * k)})`,
  };
  return (
    <div style={style}>
      <div style={ebStyle(u)}>{eyebrow}</div>
      <div style={tiStyle(u)}>{title}</div>
      {meta ? <div style={meStyle(u)}>{meta}</div> : null}
    </div>
  );
};

export interface StatusPillProps {
  /** Grey (white) state: "Checking licensed producer availability". */
  pending?: string;
  /** Yellow state after doneAt: "Maya R. available · bridging the call". */
  done?: string;
  at?: number;
  doneAt?: number;
  exitAt?: number;
  scale?: number;
}

/** .pill-s: the status pill under scene 1. White/grey while working, yellow when done. */
export const StatusPill = ({
  pending = 'Checking licensed producer availability',
  done = 'Maya R. available · bridging the call',
  at = 0,
  doneAt,
  exitAt,
  scale = 1,
}: StatusPillProps) => {
  const frame = useCurrentFrame();
  const F = toFrames(useVideoConfig().fps);
  const u = STAGE * scale;
  const m = leave(enter(frame, at, F(T.tween), {y: 8 * u}), frame, exitAt, F(T.tween));
  const isDone = doneAt !== undefined && frame >= doneAt;
  const pop = isDone ? 0.95 + 0.05 * tween(frame, doneAt as number, F(0.3)) : 1;
  return (
    <div
      style={{
        ...moStyle({...m, s: m.s * pop}),
        display: 'inline-flex',
        alignItems: 'center',
        gap: 6 * u,
        padding: `${7 * u}px ${10 * u}px ${6 * u}px`,
        borderRadius: 100 * u,
        background: isDone ? COLOR.yellow : COLOR.white,
        color: isDone ? COLOR.olive : COLOR.textMuted,
        fontFamily: MONO,
        fontWeight: 500,
        fontSize: 7.5 * u,
        lineHeight: 1,
        letterSpacing: '0.08em',
        textTransform: 'uppercase',
        whiteSpace: 'nowrap',
      }}
    >
      <span style={{width: 6 * u, height: 6 * u, borderRadius: '50%', background: 'currentColor', flex: 'none'}} />
      {isDone ? done : pending}
    </div>
  );
};

/* ------------------------------------------------------------------ */
/* FieldCard (intake)                                                  */
/* ------------------------------------------------------------------ */

export interface FieldRow {
  label: string;
  value: string;
  /** Count up to this number instead of typing (value is ignored while counting; the end text is prefix+number+suffix). */
  countTo?: number;
  decimals?: number;
  prefix?: string;
  suffix?: string;
  /** Frame this row fills (overrides the schedule). */
  at?: number;
}

export interface FieldCardProps {
  /** Header eyebrow: "Quote intake", "Change request", "Lead #4471 · intake complete". */
  eyebrow?: string;
  /** Optional serif title and meta line under the eyebrow (the lead card's header style). */
  title?: string;
  meta?: string;
  rows: FieldRow[];
  at?: number;
  exitAt?: number;
  /** First row fills at this frame (default at + 0.6 s); then one row every rowGap (default 0.35 s). */
  firstRowAt?: number;
  rowGap?: number;
  /** 'type' types each value (numbers with countTo count up); 'fade' is the site's value fade-in. */
  fill?: 'type' | 'fade';
  cps?: number;
  countDur?: number;
  /** The site's yellow dot: flies from this point (px, relative to the card's top-left) into each row, 0.55 s, before it fills. */
  dotFrom?: {x: number; y: number};
  width?: number;
  on?: Surface;
  scale?: number;
}

/** .s1-intake: a data card whose label/value rows fill in one at a time. */
export const FieldCard = ({
  eyebrow = 'Quote intake',
  title,
  meta,
  rows,
  at = 0,
  exitAt,
  firstRowAt,
  rowGap,
  fill = 'type',
  cps = 30,
  countDur,
  dotFrom,
  width,
  on = 'panel',
  scale = 1,
}: FieldCardProps) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const F = toFrames(fps);
  const u = STAGE * scale;
  const h = hairline(scale);
  const W = width === undefined ? 160 * u : width;
  const first = firstRowAt === undefined ? at + F(0.6) : firstRowAt;
  const gap = rowGap === undefined ? F(0.35) : rowGap;
  const times = rows.map((r, i) => (r.at === undefined ? first + i * gap : r.at));
  const m = leave(enter(frame, at, F(T.tween), {y: 10 * u}), frame, exitAt, F(T.tween));
  // Geometry for the dot's landing point (site: row's right edge - 12, row top + 5).
  const headH = 12 * u + (eyebrow ? 13 * u : 0) + (title ? 13 * u * 1.25 : 0) + (meta ? 4 * u + 8.5 * u * 1.4 : 0);
  const rowH = 10 * u + 8 * u * 1.4 + h;
  const flight = F(T.dotFlight);
  return (
    <div style={{...cardStyle(u, scale, on), ...moStyle(m), width: W}}>
      {eyebrow ? <div style={ebStyle(u)}>{eyebrow}</div> : null}
      {title ? <div style={tiStyle(u)}>{title}</div> : null}
      {meta ? <div style={meStyle(u)}>{meta}</div> : null}
      <div>
        {rows.map((r, i) => {
          const t0 = times[i];
          const on01 = tween(frame, t0, F(T.valueFade), EASE.css);
          let value: ReactNode;
          let valueOpacity = 1;
          if (r.countTo !== undefined && fill === 'type') {
            const c = tween(frame, t0, countDur === undefined ? F(0.6) : countDur, EASE.out);
            const final = (r.prefix || '') + r.countTo.toFixed(r.decimals || 0) + (r.suffix || '');
            const now = (r.prefix || '') + (r.countTo * c).toFixed(r.decimals || 0) + (r.suffix || '');
            valueOpacity = frame >= t0 ? 1 : 0;
            value = (
              <span style={{display: 'inline-grid', fontVariantNumeric: 'tabular-nums'}}>
                <span style={{gridArea: '1 / 1', visibility: 'hidden'}}>{final}</span>
                <span style={{gridArea: '1 / 1'}}>{now}</span>
              </span>
            );
          } else if (fill === 'type') {
            valueOpacity = frame >= t0 ? 1 : 0;
            value = <Typed text={r.value} shown={((frame - t0) / fps) * cps + 1} />;
          } else {
            valueOpacity = on01;
            value = r.value;
          }
          return (
            <div
              key={i}
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                gap: 8 * u,
                padding: `${5 * u}px 0`,
                borderBottom: i === rows.length - 1 ? 'none' : `${h}px solid ${COLOR.line}`,
                fontSize: 8 * u,
                color: mix(on01, COLOR.muted, COLOR.textMuted),
              }}
            >
              <span style={{whiteSpace: 'nowrap'}}>{r.label}</span>
              <span style={{color: COLOR.olive, textAlign: 'right', opacity: valueOpacity}}>{value}</span>
            </div>
          );
        })}
      </div>
      {dotFrom
        ? times.map((t0, i) => {
            const dep = t0 - flight;
            if (frame < dep) return null;
            const g = tween(frame, dep, flight, EASE.inOut);
            const tx = W - 14 * u - 12 * u;
            const ty = headH + i * rowH + 5 * u;
            const o = 1 - tween(frame, t0, F(T.dotFade), EASE.css);
            if (o <= 0) return null;
            return (
              <div
                key={`dot-${i}`}
                style={{
                  position: 'absolute',
                  left: 0,
                  top: 0,
                  width: 10 * u,
                  height: 10 * u,
                  borderRadius: 3 * u,
                  background: COLOR.yellow,
                  boxShadow: SHADOW.dot(u),
                  opacity: o,
                  transform: `translate(${dotFrom.x + (tx - dotFrom.x) * g}px, ${dotFrom.y + (ty - dotFrom.y) * g}px)`,
                }}
              />
            );
          })
        : null}
    </div>
  );
};

/* ------------------------------------------------------------------ */
/* Tags, result card, step list                                        */
/* ------------------------------------------------------------------ */

const tagStyle = (u: number, lit: number): CSSProperties => ({
  display: 'inline-block',
  padding: `${4 * u}px ${7 * u}px ${3 * u}px`,
  borderRadius: 100 * u,
  background: mix(lit, COLOR.card, COLOR.yellow),
  fontFamily: MONO,
  fontWeight: 400,
  fontSize: 6.5 * u,
  lineHeight: 1,
  letterSpacing: '0.08em',
  textTransform: 'uppercase',
  color: mix(lit, COLOR.textMuted, COLOR.olive),
  whiteSpace: 'nowrap',
});

export interface ResultCardProps {
  /** "Rated quote ready" */
  eyebrow?: string;
  text?: string;
  /** The small system tags under the text. */
  chips?: string[];
  at?: number;
  exitAt?: number;
  width?: number;
  minHeight?: number;
  on?: Surface;
  scale?: number;
}

const ResultBody = ({eyebrow, text, chips, u}: {eyebrow: string; text: string; chips: string[]; u: number}) => (
  <>
    <div style={ebStyle(u)}>{eyebrow}</div>
    <div style={tiStyle(u)}>{text}</div>
    {chips.length ? (
      <div style={{display: 'flex', gap: 4 * u, flexWrap: 'wrap', marginTop: 10 * u}}>
        {chips.map((c, i) => (
          <span key={i} style={tagStyle(u, 0)}>
            {c}
          </span>
        ))}
      </div>
    ) : null}
  </>
);

/** .s2-sum as its own card: "Rated quote ready" + the outcome + system tags. */
export const ResultCard = ({
  eyebrow = 'Rated quote ready',
  text = "Three carrier options, with Dana's current coverage attached for a like-for-like comparison.",
  chips = ['AgencyZoom', 'Dec page', 'PL Rating', 'Carrier portal'],
  at = 0,
  exitAt,
  width,
  minHeight,
  on = 'panel',
  scale = 1,
}: ResultCardProps) => {
  const frame = useCurrentFrame();
  const F = toFrames(useVideoConfig().fps);
  const u = STAGE * scale;
  const m = leave(enter(frame, at, F(T.tween), {y: 6 * u}), frame, exitAt, F(T.tween));
  return (
    <div style={{...cardStyle(u, scale, on), ...moStyle(m), width: width === undefined ? 244 * u : width, minHeight}}>
      <ResultBody eyebrow={eyebrow} text={text} chips={chips} u={u} />
    </div>
  );
};

export interface StepItem {
  text: string;
  /** The system this step works in (for your own chip sync; not drawn in the list). */
  system?: string;
  /** Marks a step done through the UI, with no API (the site's data-noapi). */
  noApi?: boolean;
}

export interface StepListProps {
  /** "Lead #4471 · intake complete" */
  eyebrow?: string;
  /** "Rate an auto + home bundle for Dana Whitfield" */
  title?: string;
  items: Array<string | StepItem>;
  /** End card. 'replace' covers the list like the site; 'below' adds it under the ticked list. */
  result?: {eyebrow: string; text: string; chips?: string[]};
  resultMode?: 'replace' | 'below';
  at?: number;
  exitAt?: number;
  /** Rows appear (default at + 0.8 s, 0.1 s apart). */
  itemsAt?: number;
  /** First step turns active (default at + 1.7 s). */
  firstStepAt?: number;
  /** Frames each step stays active before it ticks (default 1.55 s). */
  stepDur?: number;
  /** Result appears (default 0.3 s after the last tick). */
  resultAt?: number;
  width?: number;
  minHeight?: number;
  on?: Surface;
  scale?: number;
}

/** Frame schedule of a StepList, for syncing chips, screens or sound to its ticks. */
export const stepListTiming = (
  count: number,
  fps: number,
  o: {at?: number; firstStepAt?: number; stepDur?: number; resultAt?: number} = {},
): {act: number[]; done: number[]; end: number; resultAt: number} => {
  const at = o.at === undefined ? 0 : o.at;
  const first = o.firstStepAt === undefined ? at + Math.round(T.todo.firstStep * fps) : o.firstStepAt;
  const step = o.stepDur === undefined ? Math.round(T.todo.step * fps) : o.stepDur;
  const act = Array.from({length: count}, (_, i) => first + i * step);
  const done = act.map((a) => a + step);
  const end = first + count * step;
  const resultAt = o.resultAt === undefined ? end + Math.round(T.todo.resultGap * fps) : o.resultAt;
  return {act, done, end, resultAt};
};

/** .s2-task: the checklist that ticks off step by step, then the result card. */
export const StepList = ({
  eyebrow = 'Lead #4471 · intake complete',
  title = 'Rate an auto + home bundle for Dana Whitfield',
  items,
  result,
  resultMode = 'replace',
  at = 0,
  exitAt,
  itemsAt,
  firstStepAt,
  stepDur,
  resultAt,
  width,
  minHeight,
  on = 'panel',
  scale = 1,
}: StepListProps) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const F = toFrames(fps);
  const u = STAGE * scale;
  const h = hairline(scale);
  const list = items.map((it) => (typeof it === 'string' ? {text: it} : it));
  const tm = stepListTiming(list.length, fps, {at, firstStepAt, stepDur, resultAt});
  const appear = itemsAt === undefined ? at + F(T.todo.itemsAt) : itemsAt;
  const m = leave(enter(frame, at, F(T.tween), {y: 10 * u, s: 0.97}), frame, exitAt, F(T.tween));
  const replace = result !== undefined && resultMode === 'replace';
  const listOut = replace ? 1 - tween(frame, tm.end, F(T.todo.itemsOut), EASE.out) : 1;
  const r = result === undefined ? STILL : enter(frame, tm.resultAt, F(T.tween), {y: 6 * u});
  const showResult = result !== undefined && frame >= tm.resultAt;
  return (
    <div style={{...cardStyle(u, scale, on), ...moStyle(m), width: width === undefined ? 244 * u : width, minHeight: minHeight === undefined ? 216 * u : minHeight}}>
      <div style={ebStyle(u)}>{eyebrow}</div>
      <div style={tiStyle(u)}>{title}</div>
      <div style={{display: 'flex', flexDirection: 'column', gap: 4 * u, marginTop: 10 * u, opacity: listOut}}>
        {list.map((it, i) => {
          const im = enter(frame, appear + i * F(T.todo.itemStagger), F(T.tween), {y: 6 * u});
          const A = tm.act[i];
          const D = tm.done[i];
          const pa = tween(frame, A, F(T.valueFade), EASE.css);
          const pd = tween(frame, D, F(T.valueFade), EASE.css);
          const bg = frame < D ? mix(pa, COLOR.card, COLOR.yellow) : mix(pd, COLOR.yellow, COLOR.card);
          const ink = mix(pa, COLOR.textMuted, COLOR.olive);
          const ring = mix(tween(frame, A, F(0.15), EASE.css), COLOR.muted, COLOR.olive);
          const fillP = tween(frame, D, F(0.15), EASE.css);
          const check = tween(frame, D, F(0.25), EASE.out);
          const dot = 9 * u;
          return (
            <div
              key={i}
              style={{
                ...moStyle(im),
                display: 'flex',
                alignItems: 'center',
                gap: 7 * u,
                padding: `${6 * u}px ${8 * u}px`,
                borderRadius: 5 * u,
                background: bg,
                color: ink,
                fontSize: 8.5 * u,
                lineHeight: 1.2,
              }}
            >
              <span
                style={{
                  position: 'relative',
                  width: dot,
                  height: dot,
                  boxSizing: 'border-box',
                  borderRadius: '50%',
                  border: `${h}px solid ${ring}`,
                  background: fillP > 0 ? mix(fillP, 'rgba(43,30,40,0)', COLOR.olive) : 'transparent',
                  flex: 'none',
                }}
              >
                {check > 0 ? (
                  <svg viewBox="0 0 10 10" width={dot} height={dot} style={{position: 'absolute', left: -h, top: -h, overflow: 'visible'}}>
                    <path
                      d="M2.9 5.2 L4.4 6.7 L7.2 3.6"
                      fill="none"
                      stroke={COLOR.white}
                      strokeWidth={1.3}
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      pathLength={1}
                      strokeDasharray={1}
                      strokeDashoffset={1 - check}
                    />
                  </svg>
                ) : null}
              </span>
              <span>{it.text}</span>
            </div>
          );
        })}
      </div>
      {result !== undefined && showResult && replace ? (
        <div
          style={{
            position: 'absolute',
            left: 0,
            top: 0,
            right: 0,
            bottom: 0,
            padding: `${12 * u}px ${14 * u}px`,
            borderRadius: 6 * u,
            background: COLOR.white,
            ...moStyle(r),
          }}
        >
          <ResultBody eyebrow={result.eyebrow} text={result.text} chips={result.chips || []} u={u} />
        </div>
      ) : null}
      {result !== undefined && !replace ? (
        <div style={{marginTop: 10 * u, paddingTop: 10 * u, borderTop: `${h}px solid ${COLOR.line}`, ...moStyle(showResult ? r : {...r, o: 0})}}>
          <ResultBody eyebrow={result.eyebrow} text={result.text} chips={result.chips || []} u={u} />
        </div>
      ) : null}
    </div>
  );
};

/* ------------------------------------------------------------------ */
/* System chips                                                        */
/* ------------------------------------------------------------------ */

export const NO_API_TEXT = 'No API · working the screen';

export interface SystemChipProps {
  label: string;
  /**
   * 'tile'   = scene 2's system tile on the dark panel (lights peach while visited);
   * 'ledger' = the workflows diagram chip on a light ground (ring pulse + check badge, stays lit);
   * 'tag'    = the small pill tag from the result card (turns peach when visited).
   */
  variant?: 'tile' | 'ledger' | 'tag';
  /** Fade in at this frame. Omit to be visible from the start. */
  at?: number;
  exitAt?: number;
  /** Frame the system is visited. */
  visitAt?: number;
  /** Frames it stays lit. Default: 'tile' 1.15 s (the site's visit), others stay lit. */
  visitFor?: number;
  /** Keep the tile lit after its visit. */
  stay?: boolean;
  /** Adds the "No API · working the screen" line. */
  noApi?: boolean;
  /** 'ledger' only: the small white note under the chip ("Lead created"). noApi uses NO_API_TEXT. */
  note?: string;
  width?: number;
  scale?: number;
}

/** A system the agent works in: AgencyZoom, Applied Epic, PL Rating, Carrier portal, PolicyCenter, BillingCenter... */
export const SystemChip = ({label, variant = 'tile', at, exitAt, visitAt, visitFor, stay = false, noApi = false, note, width, scale = 1}: SystemChipProps) => {
  const frame = useCurrentFrame();
  const F = toFrames(useVideoConfig().fps);
  const appear = (at === undefined ? 1 : tween(frame, at, F(T.tween), EASE.out)) * (exitAt === undefined ? 1 : 1 - tween(frame, exitAt, F(T.tween), EASE.in));
  const lift = at === undefined ? 0 : (1 - tween(frame, at, F(T.tween), EASE.out)) * 6;

  if (variant === 'ledger') {
    const p = PAGE * scale;
    const on = visitAt === undefined ? 0 : tween(frame, visitAt, F(0.35), EASE.expoOut);
    const ringP = visitAt === undefined ? 0 : tween(frame, visitAt, F(T.ring), EASE.out);
    const ringR = 14 + 22 * ringP;
    const ringO = visitAt === undefined || frame < visitAt ? 0 : 0.9 * (1 - ringP);
    const badge = visitAt === undefined ? 0 : tween(frame, visitAt + F(0.15), F(T.badgePop), EASE.expoOut);
    const noteText = noApi ? NO_API_TEXT : note;
    const noteP = visitAt === undefined ? 0 : tween(frame, visitAt + F(0.1), F(T.tween), EASE.expoOut);
    const chipH = 30 * p;
    return (
      <div style={{position: 'relative', display: 'inline-flex', flexDirection: 'column', alignItems: 'center', opacity: appear, transform: `translateY(${lift * p}px)`}}>
        <div style={{position: 'relative', opacity: 0.4 + 0.6 * on}}>
          <div
            style={{
              position: 'absolute',
              left: '50%',
              top: '50%',
              width: 2 * ringR * p,
              height: 2 * ringR * p,
              marginLeft: -ringR * p,
              marginTop: -ringR * p,
              borderRadius: '50%',
              boxSizing: 'border-box',
              border: `${3 * p}px solid ${COLOR.yellow}`,
              opacity: ringO,
            }}
          />
          <div
            style={{
              position: 'relative',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              height: chipH,
              minWidth: 84 * p,
              width,
              boxSizing: 'border-box',
              padding: `0 ${13 * p}px`,
              borderRadius: 7 * p,
              background: COLOR.white,
              boxShadow: `inset 0 0 0 ${1.4 * p}px ${COLOR.olive}`,
              fontFamily: MONO,
              fontWeight: 500,
              fontSize: 9.5 * p,
              lineHeight: 1,
              letterSpacing: '0.06em',
              textTransform: 'uppercase',
              color: COLOR.olive,
              whiteSpace: 'nowrap',
            }}
          >
            {label}
          </div>
          <svg
            width={13 * p}
            height={13 * p}
            viewBox="-6.5 -6.5 13 13"
            style={{position: 'absolute', right: -4.5 * p, top: -6.5 * p, overflow: 'visible', opacity: badge, transform: `scale(${0.4 + 0.6 * badge})`}}
          >
            <circle r={6.5} fill={COLOR.olive} />
            <path d="m-3 0 2.2 2.2L3.2-2.4" fill="none" stroke={COLOR.yellow} strokeWidth={1.5} strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </div>
        {noteText ? (
          <div
            style={{
              marginTop: 9 * p,
              padding: `${3 * p}px ${8 * p}px`,
              borderRadius: 8.5 * p,
              background: COLOR.white,
              boxShadow: `inset 0 0 0 ${hairline(scale)}px ${COLOR.wfRule}`,
              fontFamily: SANS,
              fontWeight: 500,
              fontSize: 10.5 * p,
              lineHeight: `${11 * p}px`,
              color: COLOR.olive2,
              whiteSpace: 'nowrap',
              opacity: noteP,
              transform: `translateY(${5 * p * (1 - noteP)}px)`,
            }}
          >
            {noteText}
          </div>
        ) : null}
      </div>
    );
  }

  const u = STAGE * scale;
  const hold = visitFor === undefined ? F(1.15) : visitFor;
  const lit =
    visitAt === undefined
      ? 0
      : tween(frame, visitAt, F(T.valueFade), EASE.css) * (stay || variant === 'tag' ? 1 : 1 - tween(frame, visitAt + hold, F(T.valueFade), EASE.css));

  if (variant === 'tag') {
    return (
      <span style={{display: 'inline-flex', flexDirection: 'column', alignItems: 'flex-start', gap: 3 * u, opacity: appear, transform: `translateY(${lift * u}px)`}}>
        <span style={tagStyle(u, lit)}>{label}</span>
        {noApi ? (
          <span style={{fontFamily: MONO, fontWeight: 500, fontSize: 6.5 * u, lineHeight: 1, letterSpacing: '0.08em', textTransform: 'uppercase', color: COLOR.textMuted, whiteSpace: 'nowrap'}}>
            {NO_API_TEXT}
          </span>
        ) : null}
      </span>
    );
  }

  // 'tile'
  return (
    <div style={{display: 'inline-flex', flexDirection: 'column', alignItems: 'center', gap: 6 * u, opacity: appear, transform: `translateY(${lift * u}px)`}}>
      <div
        style={{
          display: 'grid',
          placeItems: 'center',
          width: width === undefined ? 98 * u : width,
          height: 44 * u,
          boxSizing: 'border-box',
          borderRadius: 6 * u,
          border: `${hairline(scale)}px solid ${mix(lit, COLOR.onDark14, COLOR.yellow)}`,
          background: mix(lit, COLOR.onDark05, COLOR.yellowTint),
          color: mix(lit, COLOR.onDark55, COLOR.yellow),
          fontFamily: MONO,
          fontWeight: 500,
          fontSize: 7 * u,
          lineHeight: 1,
          letterSpacing: '0.1em',
          textTransform: 'uppercase',
          whiteSpace: 'nowrap',
        }}
      >
        {label}
      </div>
      {noApi ? (
        <div style={{fontFamily: MONO, fontWeight: 500, fontSize: 6.5 * u, lineHeight: 1, letterSpacing: '0.08em', textTransform: 'uppercase', color: mix(lit, COLOR.onDark55, COLOR.yellow), whiteSpace: 'nowrap'}}>
          {NO_API_TEXT}
        </div>
      ) : null}
    </div>
  );
};

export interface ChipRowProps {
  chips: Array<string | {label: string; noApi?: boolean; note?: string}>;
  variant?: 'tile' | 'ledger' | 'tag';
  /** Chips fade in from this frame, `stagger` frames apart (default 0.1 s). Omit to show at once. */
  at?: number;
  stagger?: number;
  exitAt?: number;
  /** Visit frame per chip. Or use firstVisitAt + visitEvery. */
  visitAt?: number[];
  firstVisitAt?: number;
  visitEvery?: number;
  visitFor?: number;
  stay?: boolean;
  /** Gap in px (default 8 stage units for tiles/tags, 16 page px for ledger chips). */
  gap?: number;
  direction?: 'row' | 'column';
  wrap?: boolean;
  scale?: number;
}

/** A row of SystemChips that light up in turn. */
export const ChipRow = ({chips, variant = 'tile', at, stagger, exitAt, visitAt, firstVisitAt, visitEvery, visitFor, stay, gap, direction = 'row', wrap = false, scale = 1}: ChipRowProps) => {
  const F = toFrames(useVideoConfig().fps);
  const st = stagger === undefined ? F(0.1) : stagger;
  const every = visitEvery === undefined ? F(T.todo.step) : visitEvery;
  const g = gap === undefined ? (variant === 'ledger' ? 16 * PAGE * scale : 8 * STAGE * scale) : gap;
  return (
    <div style={{display: 'flex', flexDirection: direction, flexWrap: wrap ? 'wrap' : 'nowrap', gap: g, alignItems: direction === 'row' ? 'flex-start' : 'center'}}>
      {chips.map((c, i) => {
        const chip = typeof c === 'string' ? {label: c} : c;
        const v = visitAt ? visitAt[i] : firstVisitAt === undefined ? undefined : firstVisitAt + i * every;
        return (
          <SystemChip
            key={i}
            label={chip.label}
            noApi={chip.noApi}
            note={chip.note}
            variant={variant}
            at={at === undefined ? undefined : at + i * st}
            exitAt={exitAt}
            visitAt={v}
            visitFor={visitFor}
            stay={stay}
            scale={scale}
          />
        );
      })}
    </div>
  );
};

/* ------------------------------------------------------------------ */
/* Screen card (no-API work), flights                                  */
/* ------------------------------------------------------------------ */

export interface ScreenCardProps {
  /** The system name on the mini window ("PL Rating", "Carrier portal"). */
  system?: string;
  /** Shows "No API · working the screen" and an arrow cursor working the fields. */
  noApi?: boolean;
  at?: number;
  exitAt?: number;
  /** Fill bars start (default at + 0.1 s), 0.18 s apart, 0.22 s each. */
  fillAt?: number;
  width?: number;
  scale?: number;
}

/** .screen: the small window that pops next to a system while the agent fills its fields. */
export const ScreenCard = ({system = 'Carrier portal', noApi = true, at = 0, exitAt, fillAt, width, scale = 1}: ScreenCardProps) => {
  const frame = useCurrentFrame();
  const F = toFrames(useVideoConfig().fps);
  const u = STAGE * scale;
  // The site's window is 132 stage px, where the no-API line wraps; here it stays on one line and the card grows to fit.
  const W = width === undefined ? (noApi ? 20 * u + monoWidth(NO_API_TEXT.length, 6.5 * u, 0.08) + 2 : 132 * u) : width;
  const m = leave(enter(frame, at, F(T.tween), {s: 0.96}), frame, exitAt, F(0.2));
  const f0 = fillAt === undefined ? at + F(T.screen.fillAt) : fillAt;
  const noApiO = noApi ? tween(frame, at + F(0.05), F(T.tween), EASE.out) : 0;
  // Arrow: (18,16) -> (96,32) in 0.4 s, then -> (62,50) in 0.35 s (site scene 2); scaled to this card's width.
  const kx = W / (132 * u);
  const a1 = tween(frame, at + F(0.1), F(0.4), EASE.inOut);
  const a2 = tween(frame, at + F(0.55), F(0.35), EASE.inOut);
  const ax = (18 + 78 * a1 - 34 * a2) * u * kx;
  const ay = (16 + 16 * a1 + 18 * a2) * u;
  const arrowO = noApi ? tween(frame, at + F(0.1), F(0.1), EASE.css) * (1 - tween(frame, at + F(0.9), F(0.2), EASE.css)) : 0;
  const size = 14 * u;
  return (
    <div
      style={{
        position: 'relative',
        width: W,
        boxSizing: 'border-box',
        padding: `${9 * u}px ${10 * u}px ${10 * u}px`,
        borderRadius: 6 * u,
        background: COLOR.white,
        boxShadow: SHADOW.screen(u),
        fontFamily: SANS,
        ...moStyle(m),
      }}
    >
      <div style={{...ebStyle(u), marginBottom: 2 * u}}>{system}</div>
      {[0, 1, 2].map((i) => (
        <div key={i} style={{height: 7 * u, marginTop: 6 * u, borderRadius: 3 * u, background: COLOR.line, overflow: 'hidden'}}>
          <div style={{height: '100%', width: `${100 * tween(frame, f0 + i * F(T.screen.fillStagger), F(T.screen.fillDur), EASE.quadInOut)}%`, background: COLOR.olive2, borderRadius: 3 * u}} />
        </div>
      ))}
      {noApi ? (
        <div style={{marginTop: 8 * u, fontFamily: MONO, fontWeight: 500, fontSize: 6.5 * u, lineHeight: 1, letterSpacing: '0.08em', textTransform: 'uppercase', color: COLOR.textMuted, whiteSpace: 'nowrap', opacity: noApiO}}>
          {NO_API_TEXT}
        </div>
      ) : null}
      {noApi ? (
        <div style={{position: 'absolute', left: ax, top: ay, opacity: arrowO}}>
          <ArrowCursorSvg size={size} k={u} />
        </div>
      ) : null}
    </div>
  );
};

export interface FlightProps {
  /** Start and end, px in the parent's coordinates (top-left of the dot / pill). */
  from: {x: number; y: number};
  to: {x: number; y: number};
  at: number;
  /** Flight frames (default 0.55 s for the dot, 0.4 s for the pill). */
  dur?: number;
  /** 'dot' = the yellow square dot (.ydot); 'pill' = the yellow step label that flies to a system (.fly). */
  kind?: 'dot' | 'pill';
  label?: string;
  /** Frames to stay after landing before fading (default 0). */
  hold?: number;
  scale?: number;
}

/** A yellow dot or label pill that carries data from one component to another. */
export const Flight = ({from, to, at, dur, kind = 'dot', label = '', hold = 0, scale = 1}: FlightProps) => {
  const frame = useCurrentFrame();
  const F = toFrames(useVideoConfig().fps);
  const u = STAGE * scale;
  const d = dur === undefined ? F(kind === 'dot' ? T.dotFlight : 0.4) : dur;
  if (frame < at) return null;
  const g = tween(frame, at, d, EASE.inOut);
  const o = 1 - tween(frame, at + d + hold, F(T.dotFade), EASE.css);
  if (o <= 0) return null;
  const pos: CSSProperties = {position: 'absolute', left: 0, top: 0, opacity: o, transform: `translate(${from.x + (to.x - from.x) * g}px, ${from.y + (to.y - from.y) * g}px)`};
  if (kind === 'dot') {
    return <div style={{...pos, width: 10 * u, height: 10 * u, borderRadius: 3 * u, background: COLOR.yellow, boxShadow: SHADOW.dot(u)}} />;
  }
  return (
    <div
      style={{
        ...pos,
        padding: `${7 * u}px ${10 * u}px ${6 * u}px`,
        borderRadius: 100 * u,
        background: COLOR.yellow,
        color: COLOR.olive,
        fontFamily: MONO,
        fontWeight: 500,
        fontSize: 8 * u,
        lineHeight: 1,
        whiteSpace: 'nowrap',
        boxShadow: SHADOW.fly(u),
      }}
    >
      {label}
    </div>
  );
};

/* ------------------------------------------------------------------ */
/* Handoff, stat                                                       */
/* ------------------------------------------------------------------ */

export interface HandoffCardProps {
  /** "Prepared handoff · Maya R., licensed producer" */
  eyebrow?: string;
  rows?: Array<{label: string; value: string}>;
  /** "Confirmation sent to Dana by email" (with the yellow dot). */
  footer?: string;
  at?: number;
  exitAt?: number;
  /** Rows slide in from this frame (default at + 0.7 s), 0.55 s apart. */
  rowsAt?: number;
  rowStagger?: number;
  /** Footer fades in (default at + 3.2 s). */
  footerAt?: number;
  /** Label column, in stage units (site: 78). */
  labelWidth?: number;
  width?: number;
  on?: Surface;
  scale?: number;
}

/** .s3-hand: the prepared handoff card the producer receives. */
export const HandoffCard = ({
  eyebrow = 'Prepared handoff · Maya R., licensed producer',
  rows = [
    {label: 'CRM record', value: 'Created in AgencyZoom, intake attached'},
    {label: 'Current coverage', value: '100/300/100 · $500 comp and collision'},
    {label: 'Rated quote', value: '3 carrier options, bundle discount applied'},
    {label: 'Appointment', value: "Tuesday 2:30 PM, on Maya's calendar"},
  ],
  footer = 'Confirmation sent to Dana by email',
  at = 0,
  exitAt,
  rowsAt,
  rowStagger,
  footerAt,
  labelWidth = 78,
  width,
  on = 'panel',
  scale = 1,
}: HandoffCardProps) => {
  const frame = useCurrentFrame();
  const F = toFrames(useVideoConfig().fps);
  const u = STAGE * scale;
  const h = hairline(scale);
  const m = leave(enter(frame, at, F(T.tween), {y: 10 * u, s: 0.97}), frame, exitAt, F(0.35), -8 * u);
  const r0 = rowsAt === undefined ? at + F(T.handoff.rowsAt) : rowsAt;
  const rs = rowStagger === undefined ? F(T.handoff.rowStagger) : rowStagger;
  const fo = tween(frame, footerAt === undefined ? at + F(T.handoff.footerAt) : footerAt, F(T.tween), EASE.out);
  return (
    <div style={{...cardStyle(u, scale, on), ...moStyle(m), width: width === undefined ? 310 * u : width}}>
      <div style={ebStyle(u)}>{eyebrow}</div>
      <div style={{marginTop: 6 * u}}>
        {rows.map((row, i) => {
          const rm = enter(frame, r0 + i * rs, F(T.handoff.rowDur), {x: -4 * u});
          return (
            <div
              key={i}
              style={{
                ...moStyle(rm),
                display: 'grid',
                gridTemplateColumns: `${labelWidth * u}px 1fr`,
                gap: 8 * u,
                padding: `${6 * u}px 0`,
                borderBottom: `${h}px solid ${COLOR.line}`,
                fontSize: 8.5 * u,
                color: COLOR.olive,
              }}
            >
              <span style={{color: COLOR.textMuted}}>{row.label}</span>
              <span>{row.value}</span>
            </div>
          );
        })}
      </div>
      {footer ? (
        <div
          style={{
            marginTop: 10 * u,
            display: 'flex',
            gap: 6 * u,
            alignItems: 'center',
            fontFamily: MONO,
            fontWeight: 400,
            fontSize: 7 * u,
            lineHeight: 1,
            letterSpacing: '0.08em',
            textTransform: 'uppercase',
            color: COLOR.textMuted,
            opacity: fo,
          }}
        >
          <span style={{width: 6 * u, height: 6 * u, borderRadius: '50%', background: COLOR.yellow, flex: 'none'}} />
          {footer}
        </div>
      ) : null}
    </div>
  );
};

export interface StatCardProps {
  eyebrow?: string;
  text?: string;
  value?: number;
  suffix?: string;
  at?: number;
  exitAt?: number;
  /** Count starts (default at + 0.15 s) and runs countDur (default 0.9 s, power2.out). */
  countAt?: number;
  countDur?: number;
  width?: number;
  on?: Surface;
  scale?: number;
}

/** .s3-stat: "Where the time goes" with a big serif number that counts up. */
export const StatCard = ({
  eyebrow = 'Where the time goes',
  text = 'Customer service is roughly 20% of agency payroll. Infer takes the repetitive part.',
  value = 20,
  suffix = '%',
  at = 0,
  exitAt,
  countAt,
  countDur,
  width,
  on = 'panel',
  scale = 1,
}: StatCardProps) => {
  const frame = useCurrentFrame();
  const F = toFrames(useVideoConfig().fps);
  const u = STAGE * scale;
  const m = leave(enter(frame, at, F(0.3), {s: 0.97}), frame, exitAt, F(T.tween));
  const c = tween(frame, countAt === undefined ? at + F(T.stat.countAt) : countAt, countDur === undefined ? F(T.stat.countDur) : countDur, EASE.out);
  return (
    <div style={{...cardStyle(u, scale, on), ...moStyle(m), width: width === undefined ? 260 * u : width, padding: `${14 * u}px ${16 * u}px ${16 * u}px`}}>
      <div style={ebStyle(u)}>{eyebrow}</div>
      <p style={{margin: 0, fontFamily: SERIF, fontWeight: 400, fontSize: 11 * u, lineHeight: 1.3, color: COLOR.olive, ...serifOpsz(11)}}>{text}</p>
      <div style={{marginTop: 10 * u, fontFamily: SERIF, fontWeight: 400, fontSize: 34 * u, lineHeight: 1, color: COLOR.olive, letterSpacing: '-0.02em', fontVariantNumeric: 'tabular-nums', ...serifOpsz(34)}}>
        {Math.round(value * c)}
        {suffix}
      </div>
    </div>
  );
};

/* ------------------------------------------------------------------ */
/* Tabs, case chip                                                     */
/* ------------------------------------------------------------------ */

export interface CaseChipProps {
  /** "1 / 3" */
  n: string;
  /** "New lead" (peach on the panel, ink on a light ground). */
  label?: string;
  /** 'panel' = on the dark scene panel (site); 'page' = on a light ground. */
  tone?: 'panel' | 'page';
  /** Frame the content last changed: the new value slides up into place over 0.25 s. */
  changeAt?: number;
  /** Font size in px (default 7 stage px = 18.9 px). */
  size?: number;
  scale?: number;
}

/** .case: the example counter chip, "1 / 3  NEW LEAD". */
export const CaseChip = ({n, label, tone = 'panel', changeAt, size, scale = 1}: CaseChipProps) => {
  const frame = useCurrentFrame();
  const F = toFrames(useVideoConfig().fps);
  const fs = size === undefined ? 7 * STAGE * scale : size;
  const k = fs / 7;
  const c = changeAt === undefined ? 1 : tween(frame, changeAt, F(0.25), EASE.out);
  const dark = tone === 'panel';
  return (
    <div
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: 7 * k,
        fontFamily: MONO,
        fontWeight: 500,
        fontSize: fs,
        lineHeight: 1,
        letterSpacing: '0.1em',
        textTransform: 'uppercase',
        color: dark ? COLOR.onDark55 : COLOR.textMuted,
        whiteSpace: 'nowrap',
      }}
    >
      <span style={{padding: `${4 * k}px ${6 * k}px ${3 * k}px`, borderRadius: 100 * k, border: `${hairline(scale)}px solid ${dark ? COLOR.onDark22 : COLOR.wfRule}`}}>
        <span style={{display: 'inline-block', opacity: c, transform: `translateY(${4 * k * (1 - c)}px)`}}>{n}</span>
      </span>
      {label ? <span style={{color: dark ? COLOR.yellow : COLOR.olive, opacity: c, transform: `translateY(${4 * k * (1 - c)}px)`, display: 'inline-block'}}>{label}</span> : null}
    </div>
  );
};

export interface StepTabsProps {
  tabs?: string[];
  /** Static active tab (ignored when activeAt is given). */
  active?: number;
  /** Frame each tab becomes active, ascending: [0, 120, 240] -> Engage, then Execute, then Return. */
  activeAt?: number[];
  /** Show the "1 / 3" counter after the tabs; pass labels to add a word ("New lead"). */
  counter?: boolean;
  counterLabels?: string[];
  at?: number;
  exitAt?: number;
  scale?: number;
}

/** .tabs: "Engage / Execute / Return" pills; the active one is peach with a growing ink dot. */
export const StepTabs = ({tabs = ['Engage', 'Execute', 'Return'], active = 0, activeAt, counter = false, counterLabels, at = 0, exitAt, scale = 1}: StepTabsProps) => {
  const frame = useCurrentFrame();
  const F = toFrames(useVideoConfig().fps);
  const p = PAGE * scale;
  const D = F(T.pill);
  const m = leave(enter(frame, at, F(T.reveal), {y: 20 * p}, EASE.spring), frame, exitAt, F(T.tween));
  const onOf = (i: number, ease: Ease) => {
    if (!activeAt) return i === active ? 1 : 0;
    const start = activeAt[i];
    if (start === undefined) return 0;
    const next = activeAt[i + 1];
    return tween(frame, start, D, ease) - (next === undefined ? 0 : tween(frame, next, D, ease));
  };
  let current = active;
  let changedAt: number | undefined;
  if (activeAt) {
    current = -1;
    activeAt.forEach((a, i) => {
      if (frame >= a) {
        current = i;
        changedAt = a;
      }
    });
  }
  return (
    <div style={{...moStyle(m), display: 'flex', alignItems: 'center', gap: 6 * p}}>
      {tabs.map((t, i) => {
        const c = onOf(i, EASE.css);
        const d = onOf(i, EASE.spring);
        return (
          <div
            key={i}
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: 8 * p,
              padding: `${9 * p}px ${12 * p}px ${7 * p}px`,
              borderRadius: 100 * p,
              background: mix(c, COLOR.card, COLOR.yellow),
              color: mix(c, COLOR.textMuted, COLOR.olive),
              fontFamily: MONO,
              fontWeight: 500,
              fontSize: 11 * p,
              lineHeight: 1,
              letterSpacing: '0.06em',
              textTransform: 'uppercase',
              whiteSpace: 'nowrap',
            }}
          >
            <span style={{width: 9 * p * d, height: 9 * p, marginRight: -8 * p * (1 - d), borderRadius: '50%', background: COLOR.olive, flex: 'none'}} />
            {t}
          </div>
        );
      })}
      {counter && current >= 0 ? (
        <div style={{marginLeft: 8 * p}}>
          <CaseChip
            n={`${current + 1} / ${tabs.length}`}
            label={counterLabels ? counterLabels[current] : undefined}
            tone="page"
            size={11 * p}
            changeAt={changedAt}
            scale={scale}
          />
        </div>
      ) : null}
    </div>
  );
};

/* ------------------------------------------------------------------ */
/* Badges                                                              */
/* ------------------------------------------------------------------ */

export interface BadgeProps {
  kind?: 'soc2' | 'iso27001';
  /** Custom two-line text (overrides kind). */
  lines?: [string, string];
  /** 'card' = the Certified logo card on the page; 'stamp' = the round stamp on the dark CTA. */
  variant?: 'card' | 'stamp';
  /** Card width in px (default 164 site px x 2 = 328). Stamps use 88 site px (176). */
  width?: number;
  at?: number;
  exitAt?: number;
  scale?: number;
}

/** SOC 2 Type II / ISO 27001, as the site draws them. */
export const Badge = ({kind = 'soc2', lines, variant = 'card', width, at = 0, exitAt, scale = 1}: BadgeProps) => {
  const frame = useCurrentFrame();
  const F = toFrames(useVideoConfig().fps);
  const p = PAGE * scale;
  const [a, b] = lines || (kind === 'soc2' ? ['SOC 2', 'Type II'] : ['ISO', '27001']);
  if (variant === 'stamp') {
    const m = leave(enter(frame, at, F(0.35), {s: 1.12}, EASE.spring), frame, exitAt, F(T.tween));
    const d = width === undefined ? 88 * p : width;
    const k = d / 88;
    return (
      <div
        style={{
          ...moStyle(m),
          position: 'relative',
          width: d,
          height: d,
          boxSizing: 'border-box',
          borderRadius: '50%',
          border: `${1.5 * k}px solid ${COLOR.muted}`,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          gap: 4 * k,
          fontFamily: MONO,
          fontWeight: 400,
          fontSize: 10 * k,
          lineHeight: 1,
          letterSpacing: '0.08em',
          textTransform: 'uppercase',
          color: COLOR.card,
        }}
      >
        <div style={{position: 'absolute', left: 5 * k, top: 5 * k, right: 5 * k, bottom: 5 * k, borderRadius: '50%', border: `${k}px solid ${COLOR.muted}`}} />
        <span style={{paddingBottom: 5 * k, borderBottom: `${k}px solid ${COLOR.muted}`}}>{a}</span>
        <span>{b}</span>
      </div>
    );
  }
  const m = leave(enter(frame, at, F(T.reveal), {y: 20 * p}, EASE.spring), frame, exitAt, F(T.tween));
  const w = width === undefined ? 164 * p : width;
  const k = w / (164 * p);
  return (
    <div
      style={{
        ...moStyle(m),
        width: w,
        height: (w * 7) / 8,
        boxSizing: 'border-box',
        display: 'grid',
        placeItems: 'center',
        textAlign: 'center',
        padding: 10 * p * k,
        borderRadius: 8 * p,
        background: COLOR.card,
        color: COLOR.textMuted,
        fontFamily: MONO,
        fontWeight: 500,
        fontSize: 11 * p * k,
        lineHeight: 1.4,
        letterSpacing: '0.08em',
        textTransform: 'uppercase',
      }}
    >
      <div>
        {a}
        <br />
        {b}
      </div>
    </div>
  );
};

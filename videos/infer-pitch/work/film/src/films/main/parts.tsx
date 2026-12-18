// Drawn product UI for the Infer film, in the site's style (tokens from work/ui/tokens.ts, fonts from work/ui/fonts.ts).
// Every size here is the size on screen at camera zoom 1: UI values >= 32 px, labels >= 28 px.
// Motion is transform-only (translate, scale, rotate) plus opacity for things that appear in place.
import React from 'react';
import { COLOR } from '../../brand/tokens';
import { MONO, SANS, SERIF } from '../../brand/fonts';

export const C = {
  page: COLOR.white, // #fdfbf9
  beige: COLOR.beige, // #efeae8
  row: COLOR.card, // #f6f1ef
  rule: COLOR.line, // #e4dbd7
  muted: COLOR.textMuted, // #72656a
  body: COLOR.olive2, // #4c3742
  ink: COLOR.olive, // #2b1e28
  panel: COLOR.panel, // #34252f
  peach: COLOR.yellow, // #ffb597
  teal: COLOR.brand, // #0b2b2e
};
export { MONO, SANS, SERIF };

export const SHADOW = '0 16px 56px rgba(0,0,0,.22)';
export const SHADOW_DESK = '0 2px 0 rgba(43,30,40,.04), 0 14px 40px rgba(43,30,40,.16)';

/** A box centred on (x, y) in its parent's coordinates. */
export const Pos: React.FC<{ x: number; y: number; s?: number; r?: number; o?: number; z?: number; origin?: string; children: React.ReactNode }> = ({ x, y, s = 1, r = 0, o = 1, z, origin, children }) => (
  <div style={{ position: 'absolute', left: x, top: y, width: 0, height: 0, opacity: o, zIndex: z }}>
    <div style={{ position: 'absolute', left: 0, top: 0, transform: `translate(-50%, -50%) rotate(${r}deg) scale(${s})`, transformOrigin: origin ?? '50% 50%' }}>{children}</div>
  </div>
);

/** Peach marker under a run of text, swept left to right (p 0..1). */
export const Mark: React.FC<{ p: number; children: React.ReactNode; color?: string }> = ({ p, children, color = C.peach }) => (
  <span style={{ position: 'relative', display: 'inline-block' }}>
    <span style={{ position: 'absolute', left: -4, right: -4, bottom: '0.06em', height: '0.42em', background: color, borderRadius: 3, transform: `scaleX(${Math.max(0, Math.min(1, p))})`, transformOrigin: '0 50%' }} />
    <span style={{ position: 'relative' }}>{children}</span>
  </span>
);

/** Text typed so far, with the untyped rest laid out but invisible (no reflow), and a caret while typing. */
export const Typed: React.FC<{ text: string; n: number; caret?: boolean }> = ({ text, n, caret }) => {
  const k = Math.max(0, Math.min(text.length, Math.floor(n)));
  return (
    <span style={{ position: 'relative', whiteSpace: 'pre' }}>
      {text.slice(0, k)}
      {caret ? <span style={{ display: 'inline-block', width: 3, height: '1em', background: C.ink, verticalAlign: '-0.12em', marginLeft: 1 }} /> : null}
      <span style={{ opacity: 0 }}>{text.slice(k)}</span>
    </span>
  );
};

export const Pill: React.FC<{ live: boolean; size?: number }> = ({ live, size = 28 }) => (
  <div
    style={{
      display: 'inline-flex', alignItems: 'center', gap: 12, padding: `${size * 0.32}px ${size * 0.7}px`, borderRadius: 100,
      background: live ? C.peach : C.row, color: live ? C.ink : C.muted, fontFamily: MONO, fontWeight: 500, fontSize: size, lineHeight: 1, whiteSpace: 'nowrap',
    }}
  >
    <span style={{ width: size * 0.36, height: size * 0.36, borderRadius: '50%', background: live ? C.ink : '#b9adb0' }} />
    {live ? 'Infer · live' : 'Infer · off'}
  </div>
);

/** The voice wave: 24 bars breathing (scaleY only). */
export const Wave: React.FC<{ f: number; on: number; color?: string }> = ({ f, on, color = C.body }) => (
  <div style={{ display: 'flex', alignItems: 'center', gap: 7, height: 44 }}>
    {Array.from({ length: 24 }, (_, i) => {
      const t = f / 30;
      const a = 0.5 + 0.5 * Math.sin(t * 9 + i * 0.8) * Math.sin(t * 3.7 + i * 1.9);
      const h = 0.14 + (0.86 * on + 0.1) * Math.abs(a);
      return <div key={i} style={{ width: 6, height: 44, borderRadius: 3, background: color, opacity: 0.8, transform: `scaleY(${Math.min(1, h)})` }} />;
    })}
  </div>
);

export const mmss = (s: number) => {
  const v = Math.max(0, Math.floor(s));
  return `${String(Math.floor(v / 60)).padStart(2, '0')}:${String(v % 60).padStart(2, '0')}`;
};

export const CALL_W = 760;
export const CALL_H = 430;

/** The site's hero call card (.s1-call), 760 x 430. */
export const CallCard: React.FC<{
  f: number; live: boolean; timer: string; timerLabel?: string; ringing: number; wave: number; speaker: string; line: React.ReactNode; lineY?: number; lineO?: number;
}> = ({ f, live, timer, timerLabel, ringing, wave, speaker, line, lineY = 0, lineO = 1 }) => {
  const ring = (f % 14) / 14;
  return (
    <div style={{ width: CALL_W, height: CALL_H, boxSizing: 'border-box', padding: '30px 34px', background: C.page, borderRadius: 14, boxShadow: live ? SHADOW : SHADOW_DESK, color: C.ink, position: 'relative', overflow: 'hidden' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 22 }}>
        <div style={{ position: 'relative', width: 60, height: 60, flex: 'none' }}>
          <div style={{ position: 'absolute', inset: 0, borderRadius: '50%', border: `3px solid ${C.peach}`, transform: `scale(${1 + 0.7 * ring})`, opacity: ringing * (1 - ring) }} />
          <div style={{ position: 'absolute', inset: 0, borderRadius: '50%', background: C.row, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: MONO, fontWeight: 500, fontSize: 24, color: C.body }}>DW</div>
        </div>
        <div style={{ flex: 1 }}>
          <div style={{ fontFamily: MONO, fontSize: 28, color: C.muted, lineHeight: 1, whiteSpace: 'nowrap' }}>Inbound call · voice</div>
          <div style={{ fontFamily: SERIF, fontSize: 44, lineHeight: 1.15, marginTop: 8, fontVariationSettings: "'opsz' 32" }}>Dana Whitfield</div>
        </div>
        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end', gap: 12 }}>
          <Pill live={live} size={26} />
          <div style={{ fontFamily: MONO, fontWeight: 500, fontSize: 32, fontVariantNumeric: 'tabular-nums', color: C.body, lineHeight: 1 }}>
            {timerLabel ? <span style={{ color: C.muted, marginRight: 12 }}>{timerLabel}</span> : null}
            {timer}
          </div>
        </div>
      </div>
      <div style={{ marginTop: 22 }}>
        <Wave f={f} on={wave} />
      </div>
      <div style={{ position: 'absolute', left: 34, right: 34, top: 214, opacity: lineO, transform: `translateY(${lineY}px)` }}>
        <div style={{ fontFamily: MONO, fontWeight: 500, fontSize: 28, color: C.muted, lineHeight: 1 }}>{speaker}</div>
        <div style={{ fontFamily: SANS, fontSize: 40, lineHeight: 1.28, marginTop: 12, color: C.ink }}>{line}</div>
      </div>
    </div>
  );
};

export type Row = { label: string; value?: React.ReactNode; focus?: number };

/** A system "screen" in the site's .screen style: a cream card, a mono label and labelled fields. */
export const Screen: React.FC<{
  w: number; title: string; rows: Row[]; strip?: React.ReactNode; button?: React.ReactNode; tilt?: number; shadow?: string; labelW?: number; rowH?: number;
}> = ({ w, title, rows, strip, button, shadow = SHADOW, labelW = 150, rowH = 52 }) => (
  <div style={{ width: w, boxSizing: 'border-box', background: C.page, borderRadius: 14, boxShadow: shadow, overflow: 'hidden', color: C.ink }}>
    <div style={{ height: 52, display: 'flex', alignItems: 'center', gap: 12, padding: '0 20px', background: C.row, borderBottom: `2px solid ${C.rule}`, fontFamily: MONO, fontSize: 28, color: C.muted, whiteSpace: 'nowrap' }}>{title}</div>
    {strip !== undefined ? <div style={{ height: 30, padding: '0 20px', display: 'flex', alignItems: 'center' }}>{strip}</div> : null}
    <div style={{ padding: '12px 20px 12px' }}>
      {rows.map((r, i) => (
        <div key={i} style={{ height: rowH, display: 'flex', alignItems: 'center' }}>
          <div style={{ width: labelW, flex: 'none', fontFamily: MONO, fontSize: 28, color: C.muted }}>{r.label}</div>
          <div
            style={{
              flex: 1, height: rowH - 10, display: 'flex', alignItems: 'center', padding: '0 12px', borderRadius: 6, background: C.row,
              fontFamily: SANS, fontSize: 32, whiteSpace: 'nowrap', boxShadow: r.focus ? `0 0 0 ${3 * r.focus}px ${C.peach}` : undefined,
            }}
          >
            {r.value}
          </div>
        </div>
      ))}
      {button}
    </div>
  </div>
);

export const Note: React.FC<{ size: number; text?: React.ReactNode; lift?: number }> = ({ size, text, lift = 0 }) => (
  <div
    style={{
      width: size, height: size, background: C.peach, borderRadius: size * 0.03, boxSizing: 'border-box', padding: size * 0.11,
      boxShadow: `0 ${4 + 10 * lift}px ${10 + 24 * lift}px rgba(43,30,40,${0.18 + 0.1 * lift}), inset 0 -${size * 0.05}px ${size * 0.08}px rgba(43,30,40,.06)`,
      fontFamily: SANS, fontWeight: 500, fontSize: size * 0.174, lineHeight: 1.15, color: C.ink,
    }}
  >
    {text ?? (
      <>
        Follow up
        <br />
        4471
      </>
    )}
  </div>
);

export const Tick: React.FC<{ p: number; size?: number }> = ({ p, size = 40 }) => (
  <div style={{ position: 'relative', width: size, height: size, flex: 'none' }}>
    <div style={{ position: 'absolute', inset: 0, borderRadius: '50%', border: `3px solid ${C.rule}`, boxSizing: 'border-box' }} />
    <div style={{ position: 'absolute', inset: 0, borderRadius: '50%', background: C.ink, transform: `scale(${p})` }}>
      <svg viewBox="0 0 40 40" width={size} height={size} style={{ display: 'block' }}>
        <path d="M12 20.5l5.5 5.5L28 15" fill="none" stroke={C.page} strokeWidth={3.5} strokeLinecap="round" strokeLinejoin="round" strokeDasharray={30} strokeDashoffset={30 * (1 - Math.min(1, p * 1.4))} />
      </svg>
    </div>
  </div>
);

export const Chip: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <div style={{ display: 'inline-flex', alignItems: 'center', padding: '10px 18px', borderRadius: 100, background: C.row, border: `2px solid ${C.rule}`, fontFamily: MONO, fontSize: 28, color: C.body, whiteSpace: 'nowrap' }}>{children}</div>
);

/** The site's tab row: Engage · Execute · Return, the active tab peach with its dot. */
export const Tabs: React.FC<{ active: number }> = ({ active }) => (
  <div style={{ display: 'flex', gap: 12 }}>
    {['Engage', 'Execute', 'Return'].map((t, i) => (
      <div
        key={t}
        style={{
          display: 'flex', alignItems: 'center', gap: 12, padding: '12px 22px', borderRadius: 100, fontFamily: MONO, fontWeight: 500, fontSize: 30, lineHeight: 1,
          background: i === active ? C.peach : 'rgba(253,251,249,0.08)', color: i === active ? C.ink : 'rgba(253,251,249,0.7)', border: i === active ? 'none' : '2px solid rgba(253,251,249,0.16)',
        }}
      >
        {i === active ? <span style={{ width: 11, height: 11, borderRadius: '50%', background: C.ink }} /> : null}
        {t}
      </div>
    ))}
  </div>
);

/** A one-digit slot that rolls whole digits (from -> to over p 0..1), masked on its baseline. */
export const DigitSlot: React.FC<{ from: string; to: string; p: number }> = ({ from, to, p }) => (
  <span style={{ display: 'inline-block', position: 'relative', overflow: 'hidden', verticalAlign: 'bottom', height: '1.2em', lineHeight: '1.2em' }}>
    <span style={{ display: 'block', transform: `translateY(${-100 * p}%)` }}>{from}</span>
    <span style={{ position: 'absolute', left: 0, top: 0, transform: `translateY(${100 - 100 * p}%)` }}>{to}</span>
  </span>
);

/** Width of a string in a font (fonts are loaded before any frame renders). */
let ctx: CanvasRenderingContext2D | null = null;
export const textW = (s: string, font: string) => {
  if (typeof document === 'undefined') return s.length * 18;
  if (!ctx) ctx = document.createElement('canvas').getContext('2d');
  if (!ctx) return s.length * 18;
  ctx.font = font;
  return ctx.measureText(s).width;
};

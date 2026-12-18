// Infer design tokens, copied from https://infer.so (styles.css, hero/insurance-hero.css,
// workflows/workflows.css, app.js timings) and scaled for a 1920x1080 frame.
//
// Two scale factors keep the site's proportions:
//   STAGE: the site draws its "How Infer works" vignettes (call card, intake card, task card,
//          handoff card, system tiles) on a 500x400 px stage that it scales to fit its dark panel.
//          Stage px x 3.6 = video px. That puts the site's 8.5 px card text at 30.6 px.
//   PAGE:  page-level UI (nav pills, buttons, tabs, eyebrows, headings, badges) is sized in real
//          CSS px on the site; x 2.2 puts its 11 px mono labels at 24.2 px.
// On top of that every text size has a floor (MIN_TEXT): primary UI text 30 px, secondary 24 px.
// Every component also takes `scale` (default 1), which multiplies geometry; text keeps its floors.

/** Site palette (styles.css :root). The names are the site's: --olive is the ink, --yellow the peach accent. */
export const COLOR = {
  white: '#fdfbf9', // --white: page ground, cards
  beige: '#efeae8', // --beige: body.beige ground (after the hero)
  card: '#f6f1ef', // --card: pills, tabs, todo rows, chips
  line: '#e4dbd7', // --line: hairlines, pill hover
  muted: '#ab9fa1', // --muted
  textMuted: '#72656a', // --text-muted: eyebrows, lede, secondary text
  olive2: '#4c3742', // --olive-2: transcript text, screen fill bars
  olive: '#2b1e28', // --olive: the ink
  panel: '#34252f', // --panel: the dark scene panel behind the vignettes
  yellow: '#ffb597', // --yellow: the peach accent
  brand: '#0b2b2e', // --brand: the logo's deep teal (only the logo uses it)
  // values the site uses inline
  wfDim: '#6a5e63', // workflows.css --wf-dim
  wfRule: 'rgba(43,30,40,0.16)', // workflows.css --wf-rule
  stepInk: '#52414b', // .wf-step text
  yellowRing: 'rgba(255,181,151,0.3)', // .ydot glow ring
  yellowTint: 'rgba(255,181,151,0.12)', // .tile.hot background
  onDark55: 'rgba(253,251,249,0.55)', // .case / .tile text on the panel
  onDark22: 'rgba(253,251,249,0.22)', // .case .n border
  onDark14: 'rgba(253,251,249,0.14)', // .tile border
  onDark05: 'rgba(253,251,249,0.05)', // .tile background
} as const;

/** Stage px -> 1080p px (vignette cards). */
export const STAGE = 3.6;
/** Page px -> 1080p px (nav, buttons, tabs, headings, badges). */
export const PAGE = 2.2;
/** Hairline width at 1080p (the site's 1 px rules). */
export const HAIR = 2;
/** Text floors at 1080p (the film's UI rule): primary UI text, secondary lines and labels. */
export const MIN_TEXT = {main: 30, secondary: 24} as const;
/** Pass as `at` to show a component already settled (no entrance). */
export const SETTLED = -100000;
/** --r: the site's one radius, 8 px (page px). Stage cards use 6 stage px, todo rows 5, buttons in cards 4. */
export const RADIUS = {page: 8, card: 6, row: 5, small: 4, bar: 3, pill: 100} as const;

/** Font sizes in SITE px. Multiply by STAGE (stage) or PAGE (page), then apply MIN_TEXT; README has the 1080p table. */
export const TYPE = {
  stage: {
    body: 9, // .stage base, Instrument Sans 400, line-height 1.4
    eyebrow: 7, // .stage .eb, DM Mono 400, .1em, uppercase
    title: 13, // .stage .ti, Source Serif 4 400, line-height 1.25
    meta: 8.5, // .stage .me
    transcript: 8.5, // .tx, line-height 1.35
    speaker: 6.5, // .tx b, DM Mono 500, .1em
    row: 8, // .kv li
    todo: 8.5, // .todo li, line-height 1.2
    tag: 6.5, // .chips span, DM Mono 400, .08em
    tile: 7, // .tile, DM Mono 500, .1em
    status: 7.5, // .pill-s, DM Mono 500, .08em
    caseChip: 7, // .case, DM Mono 500, .1em
    fly: 8, // .fly, DM Mono 500
    noApi: 6.5, // .noapi, DM Mono 500, .08em
    foot: 7, // .s3-foot, DM Mono 400, .08em
    statBody: 11, // .s3-stat p, serif
    stat: 34, // .big, serif, -.02em
  },
  page: {
    h1: 46, // .h1 max, Source Serif 4 400, line-height 1.12, -.01em
    heroH1: 44, // .hero .h1 max
    lede: 17, // .lede, Instrument Sans 400, line-height 1.5
    eyebrow: 11, // .eyebrow, DM Mono 400, .08em
    btn: 11, // .btn, DM Mono 500, .06em
    btnBig: 14, // .btn-big
    tab: 11, // .tab, DM Mono 500, .06em
    navPill: 16, // .pill, DM Mono 500, -.01em
    badge: 11, // .logo-card.mono, DM Mono 500, line-height 1.4, .08em
    stamp: 10, // .stamp, DM Mono 400, .08em
    ledgerChip: 9.5, // .wf-chip, DM Mono 500, .06em
    ledgerNote: 10.5, // .wf-note-text, Instrument Sans 500
    cursorLabel: 11, // .cursor-in, DM Mono 500, .06em
  },
} as const;

/* Easing. The film's rule is exponential curves with no overshoot, so every MOVE and FADE uses the
   exponential family below (normalized so it starts at exactly 0 and lands at exactly 1). The site's
   own curves are kept for reference: its GSAP power2 tweens map to these expo curves, and --spring /
   --wf-ease are themselves expo-like ease-outs with no overshoot. */
const E10 = Math.pow(2, -10);
const expoOut = (t: number): number => (t <= 0 ? 0 : t >= 1 ? 1 : (1 - Math.pow(2, -10 * t)) / (1 - E10));
const expoIn = (t: number): number => (t <= 0 ? 0 : t >= 1 ? 1 : (Math.pow(2, 10 * (t - 1)) - E10) / (1 - E10));
const expoInOut = (t: number): number => (t <= 0 ? 0 : t >= 1 ? 1 : t < 0.5 ? expoIn(2 * t) / 2 : (1 + expoOut(2 * t - 1)) / 2);
const bezier = (x1: number, y1: number, x2: number, y2: number) => {
  // Cubic bezier easing (CSS semantics), solved with Newton + bisection.
  const cx = 3 * x1;
  const bx = 3 * (x2 - x1) - cx;
  const ax = 1 - cx - bx;
  const cy = 3 * y1;
  const by = 3 * (y2 - y1) - cy;
  const ay = 1 - cy - by;
  const sx = (s: number) => ((ax * s + bx) * s + cx) * s;
  const sy = (s: number) => ((ay * s + by) * s + cy) * s;
  const dx = (s: number) => (3 * ax * s + 2 * bx) * s + cx;
  return (t: number): number => {
    if (t <= 0) return 0;
    if (t >= 1) return 1;
    let s = t;
    for (let i = 0; i < 8; i++) {
      const e = sx(s) - t;
      const d = dx(s);
      if (Math.abs(e) < 1e-6) return sy(s);
      if (Math.abs(d) < 1e-6) break;
      s -= e / d;
    }
    let lo = 0;
    let hi = 1;
    s = t;
    for (let i = 0; i < 30; i++) {
      const v = sx(s);
      if (Math.abs(v - t) < 1e-6) break;
      if (v < t) lo = s;
      else hi = s;
      s = (lo + hi) / 2;
    }
    return sy(s);
  };
};

export const EASE = {
  /** Entrances, reveals, settles (site: GSAP power2.out, .reveal --spring). Exponential out. */
  out: expoOut,
  /** Exits (site: power2.in). Exponential in. */
  in: expoIn,
  /** Moves from rest: flights, cursor glides, parking (site: power2.inOut). Exponential in-out. */
  inOut: expoInOut,
  /** Colour and background changes (site: CSS transitions with the default `ease`). Not used for motion. */
  css: bezier(0.25, 0.1, 0.25, 1),
  /** The voice wave's oscillation (site: sine.inOut yoyo). */
  sineInOut: (t: number): number => (t <= 0 ? 0 : t >= 1 ? 1 : -(Math.cos(Math.PI * t) - 1) / 2),
  /** Reference: --spring, cubic-bezier(.2,.8,.2,1). */
  spring: bezier(0.2, 0.8, 0.2, 1),
  /** Reference: --wf-ease, cubic-bezier(.16,1,.3,1) (the common easeOutExpo curve). */
  wf: bezier(0.16, 1, 0.3, 1),
};

/** Durations and offsets in SECONDS (components convert with the composition's fps, e.g. 30). */
export const T = {
  tween: 0.4, // the site's GSAP default duration
  enter: 0.6, // entrances: the site's 0.4 s, lengthened so the expo landing has a tail
  exit: 0.4, // exits
  reveal: 0.7, // .reveal on the page (site: 0.55 s)
  sceneFade: 0.45, // .scene opacity
  valueFade: 0.3, // .kv .v opacity, row colours, todo background
  pill: 0.3, // tab / pill background and colour
  dot: 0.45, // tab / button dot (site 0.3 s), expo
  btnMorph: 0.5, // .btn-morph label swap (site 0.35 s)
  dotFlight: 0.55, // yellow dot from transcript line to intake row
  dotFade: 0.2,
  press: 0.12, // button press-in (scale .94), then back over the same time
  cursorGlide: 0.9, // arrow cursor glide to a button
  ring: 0.75, // workflows node ring pulse
  badgePop: 0.35, // workflows check badge
  typeEdge: 0.1, // the typing reveal's soft leading edge
  call: {lines: [0.6, 1.9, 3.4], nextGap: 1.45},
  todo: {itemsAt: 0.8, itemStagger: 0.1, firstStep: 1.7, step: 1.55, itemsOut: 0.3, resultGap: 0.3},
  handoff: {rowsAt: 0.7, rowStagger: 0.55, rowDur: 0.5, footerAt: 3.2},
  screen: {fillAt: 0.1, fillStagger: 0.18, fillDur: 0.3},
  wave: {bars: 24, period: 0.22, stagger: 0.02, min: 0.12},
  stat: {countAt: 0.15, countDur: 0.9},
} as const;

/** Shadows, as functions of the scale factor in use (k = STAGE * scale or PAGE * scale). */
export const SHADOW = {
  /** .stage .c: scene cards on the dark panel. */
  card: (k: number) => `0 ${8 * k}px ${28 * k}px rgba(0,0,0,0.22)`,
  /** Not on the site: the same card on a light ground (soft shadow + 1 px --line ring). */
  cardOnPage: (k: number, hair: number) => `0 0 0 ${hair}px ${COLOR.line}, 0 ${4 * k}px ${18 * k}px rgba(43,30,40,0.08)`,
  /** .screen popup. */
  screen: (k: number) => `0 ${8 * k}px ${24 * k}px rgba(0,0,0,0.25)`,
  /** .fly pill. */
  fly: (k: number) => `0 ${6 * k}px ${18 * k}px rgba(0,0,0,0.25)`,
  /** .ydot glow ring. */
  dot: (k: number) => `0 0 0 ${3 * k}px ${COLOR.yellowRing}`,
  /** .arrow cursor (a CSS filter). */
  cursor: (k: number) => `drop-shadow(0 ${2 * k}px ${3 * k}px rgba(0,0,0,0.35))`,
  /** .cursor-in label cursor. */
  cursorLabel: (k: number) => `0 0 ${4 * k}px rgba(0,0,0,0.15)`,
};

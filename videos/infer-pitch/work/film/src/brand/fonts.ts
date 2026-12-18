/// <reference lib="dom" />
// Loads the three Google Fonts the Infer site uses (all SIL Open Font License 1.1) from the
// film's public/ folder. Copy ui/fonts/*.ttf to <film>/public/fonts/ (keep the OFL-*.txt files with them).
//
//   Source Serif 4  (variable: wght 200-900, opsz 8-60)   headlines, card titles
//   Instrument Sans (variable: wght 400-700, wdth 75-100)  body text
//   DM Mono         (Regular 400, Medium 500)               eyebrows, pills, chips, timers
//
// Importing this module starts loading and holds the render (delayRender) until all four faces are in.

import {cancelRender, continueRender, delayRender, staticFile} from 'remotion';

/** Font stacks, exactly as styles.css declares them. */
export const SERIF = '"Source Serif 4", Georgia, "Times New Roman", serif';
export const SANS = '"Instrument Sans", system-ui, -apple-system, "Segoe UI", sans-serif';
export const MONO = '"DM Mono", ui-monospace, SFMono-Regular, Menlo, monospace';

interface Face {
  family: string;
  file: string;
  weight: string;
  stretch?: string;
}

const FACES: Face[] = [
  {family: 'Source Serif 4', file: 'fonts/SourceSerif4-Variable.ttf', weight: '200 900'},
  {family: 'Instrument Sans', file: 'fonts/InstrumentSans-Variable.ttf', weight: '400 700', stretch: '75% 100%'},
  {family: 'DM Mono', file: 'fonts/DMMono-Regular.ttf', weight: '400'},
  {family: 'DM Mono', file: 'fonts/DMMono-Medium.ttf', weight: '500'},
];

let loading: Promise<void> | null = null;

/** Starts loading the fonts once; safe to call many times. Resolves when all faces are ready. */
export const loadInferFonts = (): Promise<void> => {
  if (loading) return loading;
  if (typeof document === 'undefined' || typeof FontFace === 'undefined') {
    loading = Promise.resolve();
    return loading;
  }
  const handle = delayRender('Loading Infer fonts (Source Serif 4, Instrument Sans, DM Mono)');
  loading = Promise.all(
    FACES.map((f) => {
      const descriptors: FontFaceDescriptors = {weight: f.weight, style: 'normal'};
      if (f.stretch) descriptors.stretch = f.stretch;
      const face = new FontFace(f.family, `url('${staticFile(f.file)}') format('truetype')`, descriptors);
      return face.load().then((loaded) => {
        (document.fonts as unknown as { add: (f: FontFace) => void }).add(loaded);
      });
    }),
  )
    .then(() => {
      continueRender(handle);
    })
    .catch((err: unknown) => {
      cancelRender(err instanceof Error ? err : new Error(String(err)));
    });
  return loading;
};

loadInferFonts();

/**
 * Source Serif 4 picks its optical size from the CSS font size (font-optical-sizing: auto).
 * The site renders card titles at 13 px and headlines at 46 px, so to look the same at video size
 * the components pin the optical size to the SITE size: serifOpsz(13) for a stage title.
 */
export const serifOpsz = (sitePx: number): {fontVariationSettings: string} => ({
  fontVariationSettings: `'opsz' ${Math.max(8, Math.min(60, sitePx))}`,
});

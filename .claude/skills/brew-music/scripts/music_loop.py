"""Loop a short ambient bed to a target length with equal-power crossfades (system Python: numpy, scipy).

  python music_loop.py <in.wav> <out.wav> <seconds> [--xfade 5] [--skip 2] [--start 0] [--end 0]

--skip drops that many seconds at both ends (generators fade in and out there). --start/--end pick a section
of the source to loop instead, e.g. only the calm drone part before something busier comes in. Check the
result with check_music.py.
"""
import argparse
import warnings

import numpy as np
from scipy.io import wavfile


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("seconds", type=float)
    ap.add_argument("--xfade", type=float, default=5.0)
    ap.add_argument("--skip", type=float, default=2.0)
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=0.0)
    a = ap.parse_args()
    with warnings.catch_warnings():  # generators add chunks scipy does not know
        warnings.simplefilter("ignore")
        sr, x = wavfile.read(a.src)
    if x.dtype == np.int16:
        x = x.astype(np.float32) / 32768
    elif x.dtype == np.int32:
        x = x.astype(np.float32) / 2147483648
    x = x.astype(np.float32)
    if x.ndim == 1:
        x = x[:, None]
    if a.start or a.end:
        x = x[int(a.start * sr): int(a.end * sr) if a.end else None]
    else:
        x = x[int(a.skip * sr): len(x) - int(a.skip * sr)]
    n_xf, need = int(a.xfade * sr), int(a.seconds * sr)
    if len(x) < 2 * n_xf:
        raise SystemExit("source section is shorter than two crossfades")
    fade_in = np.sin(np.linspace(0, np.pi / 2, n_xf))[:, None]
    fade_out = np.cos(np.linspace(0, np.pi / 2, n_xf))[:, None]
    out = x.copy()
    while len(out) < need:
        out = np.concatenate([out[:-n_xf], out[-n_xf:] * fade_out + x[:n_xf] * fade_in, x[n_xf:]])
    wavfile.write(a.dst, sr, out[:need].astype(np.float32))
    print(f"{a.dst}: {need / sr:.1f}s from a {len(x) / sr:.1f}s section")


if __name__ == "__main__":
    main()

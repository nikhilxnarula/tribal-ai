"""Is this track usable as a bed under narration? python check_music.py <audio> [<audio> ...]

Prints the level every 5 s, brightness, key notes, and three rhythm measures, then a verdict:
- percussive share: energy in the percussive part of a median-filter split of the spectrogram
- onset peaks/s: sharp attacks per second (plucks, hits)
- pulse: how strongly the attack pattern repeats at a steady rate (autocorrelation peak, 0..1), searched
  separately for fast rates (every 0.15 to 0.8 s: strumming, drums) and slow ones (0.8 to 2 s: a tanpura's
  pluck cycle, which is fine)
Verdict: NOT a bed when percussive > 8%, a fast pulse > 0.35, or the level jumps > 15 dB inside the track.
Measured: the synthesised tanpura drone 5% percussive, slow pulse 0.59 at 1.3 s -> OK; the ACE-Step
"tanpura drone" track 23% percussive, a busy pluck pattern and a 20 dB build at 20 s -> not a bed.
Only numpy, scipy and imageio-ffmpeg are needed (system Python).
"""
import subprocess
import sys

import imageio_ffmpeg
import numpy as np
from scipy.ndimage import median_filter
from scipy.signal import find_peaks, stft

SR = 22050
NAMES = "C C# D D# E F F# G G# A A# B".split()


def load(path):
    raw = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR),
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def analyse(path):
    x = load(path)
    dur = len(x) / SR
    f, t, Z = stft(x, SR, nperseg=2048, noverlap=1536)
    S = np.abs(Z)
    hop = t[1] - t[0]
    # level per 5 s
    frame_db = 20 * np.log10(np.sqrt((S ** 2).mean(0)) + 1e-9)
    per5 = [round(float(frame_db[(t >= a) & (t < a + 5)].mean()), 1) for a in np.arange(0, dur - 0.5, 5)]
    # percussive share: median filter across time keeps sustained tones, across frequency keeps hits
    harm = median_filter(S, size=(1, 17))
    perc = median_filter(S, size=(17, 1))
    mask_p = perc ** 2 / (harm ** 2 + perc ** 2 + 1e-12)
    perc_share = float((mask_p * S ** 2).sum() / ((S ** 2).sum() + 1e-12))
    # onsets: positive spectral flux on a log magnitude
    L = np.log1p(100 * S)
    flux = np.maximum(L[:, 1:] - L[:, :-1], 0).sum(0)
    flux = (flux - np.median(flux)) / (np.std(flux) + 1e-9)
    peaks, _ = find_peaks(flux, height=4, distance=max(1, int(0.08 / hop)))
    loud = frame_db[1:] > frame_db.max() - 30  # ignore attacks in near-silence
    rate = float(np.sum(loud[peaks]) / dur)
    # pulse: autocorrelation of the onset curve, fast (0.15-0.8 s) and slow (0.8-2 s) lags
    fl = np.clip(flux, 0, None)
    fl = fl - fl.mean()
    ac = np.correlate(fl, fl, "full")[len(fl) - 1:]
    ac /= ac[0] + 1e-9
    def peak(a_s, b_s):
        lo, hi = int(a_s / hop), int(b_s / hop)
        k = lo + int(np.argmax(ac[lo:hi]))
        return float(ac[k]), k * hop
    fast, fast_lag = peak(0.15, 0.8)
    slow, slow_lag = peak(0.8, 2.0)
    # key notes: pitch classes of a fine (2.7 Hz) spectrum between 60 Hz and 2 kHz
    f2, _, Z2 = stft(x, SR, nperseg=8192, noverlap=4096)
    spec = (np.abs(Z2) ** 2).mean(1)
    chroma = np.zeros(12)
    for fi, p in zip(f2, spec):
        if 60 < fi < 2000:
            chroma[int(round(12 * np.log2(fi / 440) + 9)) % 12] += p
    top = [NAMES[i] for i in np.argsort(chroma)[::-1][:3]]
    centroid = float((f[:, None] * S).sum() / (S.sum() + 1e-9))
    problems = []
    if perc_share > 0.08:
        problems.append(f"percussive share {perc_share:.1%}")
    if fast > 0.35:
        problems.append(f"fast pulse every {fast_lag:.2f}s ({fast:.2f})")
    inner = per5[1:-1] or per5
    if max(inner) - min(inner) > 15:
        problems.append(f"level moves {max(inner) - min(inner):.0f} dB inside the track")
    print(f"{path}\n  {dur:.1f}s, level per 5 s {per5} dB\n  centroid {centroid:.0f} Hz, key notes {top}\n"
          f"  percussive {perc_share:.1%}, attacks {rate:.2f}/s, fast pulse {fast:.2f} at {fast_lag:.2f}s, "
          f"slow pulse {slow:.2f} at {slow_lag:.2f}s")
    print("  verdict: " + ("OK as a bed under narration" if not problems else "NOT a quiet bed: " + "; ".join(problems)))
    return not problems


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    ok = [analyse(p) for p in sys.argv[1:]]
    sys.exit(0 if all(ok) else 1)

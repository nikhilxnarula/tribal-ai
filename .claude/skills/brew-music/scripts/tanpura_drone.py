"""Synthesised tanpura drone with a warm low pad: the channel's bed when ACE-Step's output is not calm enough.

  python tanpura_drone.py <out.wav> <seconds> [--sa 82.41] [--seed 11]

Four strings plucked in turn every 1.3 s, Pa - Sa' - Sa' - Sa (the channel's drones sit on Sa-Pa fifths such
as E-B, so the default Sa is E2 = 82.41 Hz; C#3 = 138.59 Hz is the usual male-voice tanpura). Each pluck has a
bright "jawari" band that slides down as it rings, then a soft Sa-Pa-Sa' pad, a synthetic 3.5 s reverb and a
45 Hz - 5 kHz band-pass. Written at 24 kHz (mix.py resamples). System Python: numpy and scipy.
Measured: steady level, 0.3% percussive, no pulse. The mix lowers it 20 LU under the voice and low-passes it
at 3 kHz, where it reads as warmth rather than as music.
"""
import argparse

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, oaconvolve, sosfilt

SR = 24000


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("seconds", type=float)
    ap.add_argument("--sa", type=float, default=82.41)
    ap.add_argument("--seed", type=int, default=11)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    sa, dur = a.sa, a.seconds
    n = int(dur * SR) + SR * 8
    mix = np.zeros((n, 2), np.float32)

    def pluck(f0, length=9.0):
        t = np.arange(int(length * SR)) / SR
        y = np.zeros_like(t)
        sweep = 1800 * np.exp(-t / 2.2) + 500  # jawari: a bright band sliding down as the note rings
        for k in range(1, 36):
            fk = f0 * k * (1 + 0.0004 * k)
            if fk > 6000:
                break
            band = np.exp(-((fk - sweep) / 650) ** 2)
            amp = (0.6 / k ** 0.9 + 0.5 * band / k ** 0.4) * np.exp(-t / (6.5 / (1 + 0.05 * k)))
            y += amp * np.sin(2 * np.pi * fk * t + rng.uniform(0, 6.28))
        y *= np.minimum(1, t / 0.01)
        return (y / np.abs(y).max()).astype(np.float32)

    notes = [sa * 1.5, sa * 2, sa * 2, sa]  # Pa, Sa', Sa', Sa
    cache = {f: pluck(f) for f in set(notes)}
    t, i = 0.0, 0
    while t < dur + 2:
        f = notes[i % 4]
        y = cache[f] * (0.85 if f == sa else 0.6) * rng.uniform(0.9, 1.0)
        pan = [0.35, 0.6, 0.45, 0.5][i % 4]
        s = int(t * SR)
        e = min(n, s + len(y))
        mix[s:e, 0] += y[: e - s] * (1 - pan)
        mix[s:e, 1] += y[: e - s] * pan
        t += 1.3 + rng.uniform(-0.04, 0.04)
        i += 1

    tt = np.arange(n) / SR
    pad = sum(amp * np.sin(2 * np.pi * f * tt + ph) for f, amp, ph in ((sa, 0.5, 0), (sa * 1.5, 0.3, 1), (sa * 2, 0.25, 2)))
    pad *= 0.55 + 0.45 * np.sin(2 * np.pi * 0.04 * tt)
    mix += (0.18 * pad[:, None]).astype(np.float32)

    ir_t = np.arange(int(3.5 * SR)) / SR
    ir = rng.standard_normal((len(ir_t), 2)) * np.exp(-ir_t * 6.9 / 3.5)[:, None]
    ir = sosfilt(butter(2, 3500, "low", fs=SR, output="sos"), ir, axis=0).astype(np.float32)
    wet = np.stack([oaconvolve(mix[:, c], ir[:, c])[:n] for c in range(2)], 1)
    y = 0.6 * mix / np.abs(mix).max() + 0.5 * wet / np.abs(wet).max()
    y = sosfilt(butter(2, [45, 5000], "band", fs=SR, output="sos"), y, axis=0)[: int(dur * SR)]
    y *= 0.5 / np.abs(y).max()
    wavfile.write(a.out, SR, y.astype(np.float32))
    print(f"{a.out}: {len(y) / SR:.1f}s, Sa {sa} Hz")


if __name__ == "__main__":
    main()

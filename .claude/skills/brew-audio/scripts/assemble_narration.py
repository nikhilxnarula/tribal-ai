"""Trim, level, speed and join the chosen narration takes; write the line timings and closed captions.

Runs with the system Python (numpy, scipy, imageio-ffmpeg):
  python assemble_narration.py <work> --stats                      # every take: length, pace, gaps, level
  python assemble_narration.py <work> --target-wpm 145             # picks.json -> narration.wav, timings.json, captions.srt
  python assemble_narration.py <work> --tempo 1.06 --picks other.json

<work>/picks.json maps line id -> take number ({"L03": 8}); lines not in it use take 1.
Each take is trimmed to its speech (38 dB under its loudest 10 ms), faded at both ends, sped up with ffmpeg
atempo (pitch kept) and set to the same speech level (-20 dBFS RMS), so lines from different takes match.
Lines are joined with each line's "pause" from lines.json after a 0.3 s lead-in.
--target-wpm picks the tempo that brings the whole read to that pace (clamped to 0.95..1.10). The model reads
about 140 words a minute; a Hindi documentary narrator is closer to 145 to 150.
"""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from scipy.io import wavfile

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

LEAD = 0.30


def read(path):
    sr, x = wavfile.read(path)
    if x.dtype == np.int16:
        x = x.astype(np.float32) / 32768
    elif x.dtype == np.int32:
        x = x.astype(np.float32) / 2147483648
    x = x.astype(np.float32)
    return (x.mean(1) if x.ndim > 1 else x), sr


def frames_rms(x, sr, win=0.01):
    n = int(sr * win)
    m = len(x) // n
    return np.sqrt((x[: m * n].reshape(m, n) ** 2).mean(1) + 1e-12), n


def trim(x, sr):
    """Cut leading/trailing silence and breath-level noise, fade both ends; also return the longest inner gap."""
    rms, n = frames_rms(x, sr)
    db = 20 * np.log10(rms)
    thr = max(db.max() - 38, -52)
    on = np.where(db > thr)[0]
    if len(on) == 0:
        return x, 0.0
    a = max(0, on[0] * n - int(0.03 * sr))
    b = min(len(x), (on[-1] + 1) * n + int(0.09 * sr))
    y = x[a:b].copy()
    f1, f2 = int(0.012 * sr), int(0.04 * sr)
    y[:f1] *= np.linspace(0, 1, f1)
    y[-f2:] *= np.linspace(1, 0, f2)
    longest = run = 0
    for v in db[on[0]:on[-1] + 1] < thr:
        run = run + 1 if v else 0
        longest = max(longest, run)
    return y, longest * n / sr


def speech_db(y, sr):
    rms, _ = frames_rms(y, sr)
    act = rms[rms > rms.max() * 0.1]
    return 20 * np.log10(np.sqrt((act ** 2).mean()) + 1e-12)


def atempo(y, sr, tempo):
    with tempfile.TemporaryDirectory() as d:
        a, b = Path(d) / "a.wav", Path(d) / "b.wav"
        wavfile.write(a, sr, y.astype(np.float32))
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-i", str(a),
                        "-af", f"atempo={tempo}", "-c:a", "pcm_f32le", str(b)], check=True)
        return read(b)[0]


def ts(s):
    ms = int(round(s * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("work", type=Path)
    ap.add_argument("--stats", action="store_true")
    ap.add_argument("--picks", type=Path, help="default <work>/picks.json")
    ap.add_argument("--tempo", type=float, default=1.0)
    ap.add_argument("--target-wpm", type=float, help="choose the tempo for this pace instead of --tempo")
    a = ap.parse_args()
    work, raw = a.work, a.work / "narration" / "raw"
    lines = json.loads((work / "lines.json").read_text(encoding="utf-8"))

    if a.stats:
        for l in lines:
            words = len(l["tts"].split())
            for f in sorted(raw.glob(f"{l['id']}_t*.wav"), key=lambda p: int(p.stem.split("_t")[1])):
                x, sr = read(f)
                y, gap = trim(x, sr)
                dur = len(y) / sr
                flag = "  CHECK gap" if gap > 0.6 else ""
                flag += "  CHECK pace" if not 110 <= words / dur * 60 <= 185 else ""
                print(f"{f.stem:8s} raw {len(x) / sr:5.2f}s trimmed {dur:5.2f}s {words / dur * 60:4.0f} wpm "
                      f"longest gap {gap:4.2f}s level {speech_db(y, sr):6.1f} dB{flag}")
        return

    picks_path = a.picks or work / "picks.json"
    picks = json.loads(picks_path.read_text(encoding="utf-8")) if picks_path.exists() else {}
    takes = []
    for l in lines:
        x, sr = read(raw / f"{l['id']}_t{picks.get(l['id'], 1)}.wav")
        takes.append((l, trim(x, sr)[0], sr))
    tempo = a.tempo
    words = sum(len(l["text"].split()) for l, _, _ in takes)
    speech = sum(len(y) / sr for _, y, sr in takes)
    if a.target_wpm:
        tempo = float(np.clip(a.target_wpm / (words / speech * 60), 0.95, 1.10))
    print(f"read at {words / speech * 60:.0f} words a minute; tempo {tempo:.3f}")

    out, t, timings, sr = [], LEAD, [], takes[0][2]
    out.append(np.zeros(int(LEAD * sr), np.float32))
    for l, y, _ in takes:
        if abs(tempo - 1) > 1e-3:
            y = atempo(y, sr, tempo)
        y = y * 10 ** ((-20.0 - speech_db(y, sr)) / 20)  # same speech level on every line
        out.append(y.astype(np.float32))
        timings.append({"id": l["id"], "start": round(t, 3), "end": round(t + len(y) / sr, 3), "text": l["text"]})
        t += len(y) / sr + l["pause"]
        out.append(np.zeros(int(l["pause"] * sr), np.float32))
    x = np.concatenate(out)
    peak = np.abs(x).max()
    if peak > 10 ** (-1.5 / 20):
        x *= 10 ** (-1.5 / 20) / peak
    wavfile.write(work / "narration.wav", sr, x.astype(np.float32))
    (work / "timings.json").write_text(json.dumps(timings, ensure_ascii=False, indent=1), encoding="utf-8")
    srt = "".join(f"{i}\n{ts(c['start'])} --> {ts(c['end'] + 0.25)}\n{c['text']}\n\n" for i, c in enumerate(timings, 1))
    (work / "captions.srt").write_text(srt, encoding="utf-8")  # closed captions; burn them in only if wanted (planlib captions=True)
    spoken = sum(c["end"] - c["start"] for c in timings)
    print(f"narration.wav {len(x) / sr:.2f}s ({spoken:.1f}s of speech, {words / spoken * 60:.0f} wpm), "
          f"{len(timings)} lines -> timings.json, captions.srt")


if __name__ == "__main__":
    main()

"""Check narration against the script with Whisper (faster-whisper large-v3-turbo), line by line.

Run with the Whisper venv (see SKILL.md, Setup):
  .venv-asr/Scripts/python.exe scripts/verify_narration.py takes <work> [--takes 1 2]   # every take
  .venv-asr/Scripts/python.exe scripts/verify_narration.py final <work> <final.mp4>      # the finished mix
  .venv-asr/Scripts/python.exe scripts/verify_narration.py --language en takes <work>    # default is hi (Hindi)

takes: joins the takes of each take number into chunks of up to 12 s (with gaps), transcribes each chunk with
word timestamps, gives each line the words that fall in its span, scores them against the line, and writes
<work>/narration/asr.json plus <work>/picks_asr.json (lowest-error take per line).
final: cuts the final audio at the line timings into the same kind of chunks and scores every line, so a
dropped or garbled line in the mix shows up.
A flagged line is transcribed again on its own before it is reported; the better reading is kept.

Keep chunks short: one 2.5 min call skipped several clearly audible lines, and even a 25 s chunk dropped one
sentence that Whisper heard perfectly on its own.
Scores are character error rates (CER) on normalised text, the lower of the comparisons with "tts" (numbers
as words) and "text" (digits). Whisper misspells names it does not know, so judge by missing words, not by
CER alone: a line is flagged when CER > 0.2 or when it heard fewer than 75% of the words.
"""
import argparse
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

import numpy as np

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SR, GAP, CHUNK = 16000, 1.2, 12.0
LANG = "hi"


def norm(s):
    s = unicodedata.normalize("NFC", s).lower().replace("़", "").replace("ँ", "ं")  # nukta, chandrabindu
    s = re.sub(r"[।॥,!?.\-–—:;'\"“”‘’()|]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def lev(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def cer(hyp, ref):
    h, r = norm(hyp).replace(" ", ""), norm(ref).replace(" ", "")
    return lev(h, r) / max(1, len(r))


def score(hyp, line):
    c = min(cer(hyp, line["tts"]), cer(hyp, line["text"]))
    ratio = len(norm(hyp).split()) / max(1, len(norm(line["text"]).split()))
    flag = "CHECK" if c > 0.2 or ratio < 0.75 else "ok"
    return round(c, 3), round(ratio, 2), flag


def decode(path):
    """Any audio or video file -> mono 16 kHz float32, through ffmpeg."""
    import imageio_ffmpeg
    raw = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-i", str(path), "-ac", "1",
                          "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def transcribe(model, audio):
    segs, _ = model.transcribe(audio, language=LANG, beam_size=5, vad_filter=False, word_timestamps=True,
                               condition_on_previous_text=False)
    return [((w.start + w.end) / 2, w.word) for s in segs for w in (s.words or [])]


def model_():
    from faster_whisper import WhisperModel
    return WhisperModel("large-v3-turbo", device="cpu", compute_type="int8", cpu_threads=10)


def run_takes(work, takes):
    lines = json.loads((work / "lines.json").read_text(encoding="utf-8"))
    raw = work / "narration" / "raw"
    out_path = work / "narration" / "asr.json"
    results = json.loads(out_path.read_text(encoding="utf-8")) if out_path.exists() else {}
    model = model_()
    for k in takes:
        items = [(l, raw / f"{l['id']}_t{k}.wav") for l in lines if (raw / f"{l['id']}_t{k}.wav").exists()]
        chunk, length = [], 0.0
        for l, f in items + [(None, None)]:
            x = decode(f) if f else None
            if chunk and (x is None or length + len(x) / SR > CHUNK):
                audio = np.concatenate([np.concatenate([c[2], np.zeros(int(GAP * SR), np.float32)]) for c in chunk])
                words = transcribe(model, audio)
                for cl, cf, cx, a, b in chunk:
                    hyp = "".join(w for t, w in words if a <= t < b).strip()
                    c, ratio, flag = score(hyp, cl)
                    if flag == "CHECK" and len(chunk) > 1:  # second opinion: this take on its own
                        alone = "".join(w for _, w in transcribe(model, cx)).strip()
                        if score(alone, cl)[0] < c:
                            hyp = alone
                            c, ratio, flag = score(hyp, cl)
                    results[cf.stem] = {"hyp": hyp, "cer": c, "words": ratio, "flag": flag}
                    print(f"{cf.stem:8s} CER {c:.3f} words {ratio:.2f} {flag:5s} {hyp}", flush=True)
                chunk, length = [], 0.0
            if x is not None:
                chunk.append((l, f, x, length - GAP / 2, length + len(x) / SR + GAP / 2))
                length += len(x) / SR + GAP
    out_path.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    picks = {}
    for l in lines:
        cands = [(v["cer"] + (0.5 if v.get("flag") == "CHECK" else 0), int(s.split("_t")[1]))
                 for s, v in results.items() if s.split("_t")[0] == l["id"]]
        if cands:
            picks[l["id"]] = min(cands)[1]
    (work / "picks_asr.json").write_text(json.dumps(picks, indent=1), encoding="utf-8")
    print("lowest-error takes:", picks)
    bad = []
    for l in lines:
        mine = [v for s, v in results.items() if s.split("_t")[0] == l["id"]]
        if mine and all(v.get("flag") == "CHECK" for v in mine):
            bad.append(l["id"])
    if bad:
        print("every take flagged for:", bad, "-> more takes, or respell the word in that line's tts")


def run_final(work, media):
    lines = {l["id"]: l for l in json.loads((work / "lines.json").read_text(encoding="utf-8"))}
    timings = json.loads((work / "timings.json").read_text(encoding="utf-8"))
    audio = decode(media)
    model = model_()
    results, i = {}, 0
    while i < len(timings):
        j = i
        while j + 1 < len(timings) and timings[j + 1]["end"] - timings[i]["start"] <= CHUNK:
            j += 1
        a = max(0.0, timings[i]["start"] - 0.15)
        b = timings[j]["end"] + 0.15
        words = transcribe(model, audio[int(a * SR):int(b * SR)])
        for t in timings[i:j + 1]:
            hyp = "".join(w for m, w in words if t["start"] - 0.15 <= m + a < t["end"] + 0.15).strip()
            c, ratio, flag = score(hyp, lines[t["id"]])
            if flag == "CHECK" and j > i:  # second opinion: this line's span on its own
                seg = audio[int(max(0.0, t["start"] - 0.15) * SR):int((t["end"] + 0.2) * SR)]
                alone = "".join(w for _, w in transcribe(model, seg)).strip()
                if score(alone, lines[t["id"]])[0] < c:
                    hyp = alone
                    c, ratio, flag = score(hyp, lines[t["id"]])
            results[t["id"]] = {"hyp": hyp, "cer": c, "words": ratio, "flag": flag}
            print(f"{t['id']} {t['start']:6.2f}s CER {c:.3f} words {ratio:.2f} {flag:5s} {hyp}", flush=True)
        i = j + 1
    (work / "narration" / "asr_final.json").write_text(json.dumps(results, ensure_ascii=False, indent=1),
                                                       encoding="utf-8")
    flagged = [k for k, v in results.items() if v["flag"] == "CHECK"]
    print("all lines heard" if not flagged else f"CHECK {flagged}: listen, or test those spans on their own")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--language", default="hi", help="Whisper language code of the narration")
    sub = ap.add_subparsers(dest="mode", required=True)
    p = sub.add_parser("takes")
    p.add_argument("work", type=Path)
    p.add_argument("--takes", type=int, nargs="+", default=[1, 2])
    p = sub.add_parser("final")
    p.add_argument("work", type=Path)
    p.add_argument("media", type=Path)
    a = ap.parse_args()
    global LANG
    LANG = a.language
    if a.mode == "takes":
        run_takes(a.work, a.takes)
    else:
        run_final(a.work, a.media)


if __name__ == "__main__":
    main()

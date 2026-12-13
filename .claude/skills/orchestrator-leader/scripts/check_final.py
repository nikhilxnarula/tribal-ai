"""Checks on a finished cut before handing it over: python check_final.py <work> <final.mp4>

- format: the plan's size and fps (default 1080x1920, 30 fps), H.264 + AAC 48 kHz stereo
- length and frame count match plan.json (a bad splice of re-rendered segments shows up here)
- loudness about -14 LUFS integrated, true peak at most -1 dBTP
- speech present in every narration line's span (catches a line lost in the mix)
- writes <work>/frames/final_sheet.jpg (a frame every 3 s) and <work>/frames/seams.jpg (the frames either side
  of every segment boundary) for you to look at with the Read tool.
Then run brew-audio's verify_narration.py final on the same file to check the words.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
FF = imageio_ffmpeg.get_ffmpeg_exe()


def ff(*args, binary=False):
    p = subprocess.run([FF, "-hide_banner", *args], capture_output=True)
    return p.stdout if binary else p.stderr.decode("utf-8", "replace")


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    work, final = Path(sys.argv[1]), sys.argv[2]
    plan = json.loads((work / "plan.json").read_text(encoding="utf-8"))
    results = []

    def check(ok, what):
        results.append(ok)
        print(("PASS " if ok else "WARN ") + what)

    size = (str(plan.get("width", 1080)), str(plan.get("height", 1920)))
    fps = plan.get("fps", 30)
    info = ff("-i", final)
    v = re.search(r"Video: (\w+).*?, (\d+)x(\d+).*?, ([\d.]+) fps", info)
    au = re.search(r"Audio: (\w+).*?, (\d+) Hz, (\w+)", info)
    check(bool(v) and v.group(1) == "h264" and (v.group(2), v.group(3)) == size and float(v.group(4)) == fps,
          f"video {v.groups() if v else None}")
    check(bool(au) and au.group(1) == "aac" and au.group(2) == "48000" and au.group(3) == "stereo",
          f"audio {au.groups() if au else None}")
    frames = int(re.findall(r"frame=\s*(\d+)", ff("-i", final, "-map", "0:v:0", "-c", "copy", "-f", "null", "-"))[-1])
    want = int(round(plan["duration"] * fps))
    check(frames == want, f"{frames} frames, plan has {want} ({plan['duration']} s)")

    loud = ff("-i", final, "-map", "0:a:0", "-af", "ebur128=peak=true:framelog=quiet", "-f", "null", "-")
    i_lufs = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", loud)[-1])
    tp = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", loud)[-1])
    check(-15 <= i_lufs <= -13, f"loudness {i_lufs} LUFS")
    check(tp <= -1.0, f"true peak {tp} dBTP")

    tm = work / "timings.json"
    if tm.exists():
        raw = ff("-i", final, "-map", "0:a:0", "-ac", "1", "-ar", "16000", "-f", "f32le", "-", binary=True)
        x = np.frombuffer(raw, np.float32)
        levels = {}
        for t in json.loads(tm.read_text(encoding="utf-8")):
            seg = x[int(t["start"] * 16000):int(t["end"] * 16000)]
            levels[t["id"]] = 20 * np.log10(np.sqrt((seg ** 2).mean()) + 1e-9)
        med = float(np.median(list(levels.values())))
        quiet = [k for k, lv in levels.items() if lv < med - 6]
        check(not quiet, f"speech level in every line (median {med:.1f} dB)" + (f", quiet: {quiet}" if quiet else ""))

    frames_dir = work / "frames"
    frames_dir.mkdir(exist_ok=True)
    tmp = frames_dir / "final_sheet"
    tmp.mkdir(exist_ok=True)
    for f in tmp.glob("*.jpg"):
        f.unlink()
    ff("-i", final, "-vf", "fps=1/3,scale=216:-2", str(tmp / "f%03d.jpg"))
    shots = sorted(tmp.glob("*.jpg"))
    cols = 10
    cw, ch = Image.open(shots[0]).size
    sheet = Image.new("RGB", (cols * cw, ((len(shots) + cols - 1) // cols) * ch))
    for i, f in enumerate(shots):
        sheet.paste(Image.open(f), ((i % cols) * cw, (i // cols) * ch))
    sheet.save(frames_dir / "final_sheet.jpg", quality=85)

    layout = work / "segments" / "layout.json"
    if layout.exists():
        bounds = json.loads(layout.read_text())["bounds"][1:-1]
        pics = []
        for b in bounds:
            for n in (b - 1, b):
                out = frames_dir / f"seam_{n}.jpg"
                ff("-y", "-ss", f"{n / fps + 0.001:.3f}", "-i", final, "-frames:v", "1", "-vf", "scale=270:-2", str(out))
                pics.append(out)
        ch = next(Image.open(f).size[1] for f in pics if f.exists())
        seams = Image.new("RGB", (270 * len(pics), ch))
        for i, f in enumerate(pics):
            if f.exists():
                seams.paste(Image.open(f), (270 * i, 0))
        seams.save(frames_dir / "seams.jpg", quality=85)
        print(f"look at {frames_dir / 'seams.jpg'}: each pair should continue the same shot")
    print(f"look at {frames_dir / 'final_sheet.jpg'}")
    print("all checks passed" if all(results) else "some checks need a look")


if __name__ == "__main__":
    main()

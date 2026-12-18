"""Cut real video footage to 9:16 and grade it like the photos, as a frame sequence the renderer plays.

  python prepare_clip.py <work> <name> <raw video> --start 14 --dur 4.5 [--x 0.5] [--zoom 1.0]
Writes <work>/clips/<name>/0000.jpg ... at 30 fps (1080x1920), and source.json naming the raw file. Put the
footage's title, artist, license and page in <work>/clips/credits.json under the raw file's name without its
extension (e.g. "V01" for V01.webm), so credits.py can credit it. A 16:9 source gives a 608 px wide slice
upscaled to 1080, so keep clips short (3 to 5 s) and prefer shots that already move (pans, walks).
--x: centre of the 9:16 slice (fraction of the width); --zoom: crop tighter than the full height.
The overcast skies of handheld footage get the warm grade plus a golden wash at the top.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gfx  # noqa: E402  (first: FriBiDi before PIL's font module)

import imageio_ffmpeg  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("work")
    ap.add_argument("name")
    ap.add_argument("raw")
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--dur", type=float, default=4.0)
    ap.add_argument("--x", type=float, default=0.5)
    ap.add_argument("--zoom", type=float, default=1.0)
    ap.add_argument("--wash", type=float, default=0.28, help="golden wash over the top of the frame")
    a = ap.parse_args()
    out = Path(a.work) / "clips" / a.name
    out.mkdir(parents=True, exist_ok=True)
    for f in out.glob("*.jpg"):
        f.unlink()
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    # probe the size
    info = subprocess.run([ff, "-i", a.raw], capture_output=True, text=True, errors="replace").stderr
    import re
    m = re.search(r"Video:.*?(\d{3,5})x(\d{3,5})", info)
    sw, sh = int(m.group(1)), int(m.group(2))
    ch = int(sh / a.zoom) // 2 * 2
    cw = int(ch * 9 / 16) // 2 * 2
    cx = int(min(max(a.x * sw - cw / 2, 0), sw - cw))
    cy = (sh - ch) // 2
    vf = f"fps=30,crop={cw}:{ch}:{cx}:{cy},scale=1080:1920:flags=lanczos"
    cmd = [ff, "-v", "error", "-ss", str(a.start), "-t", str(a.dur), "-i", a.raw, "-vf", vf,
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    frames = np.frombuffer(raw, np.uint8).reshape(-1, 1920, 1080, 3)
    wash = np.linspace(1, 0, 1920, dtype=np.float32)[:, None, None] ** 1.6 * np.array([255, 170, 80], np.float32)
    for i, fr in enumerate(frames):
        g = np.asarray(gfx.grade(Image.fromarray(fr), warmth=1.25, sat=1.12, contrast=1.06, bloom=0.15), np.float32)
        g = g + wash * a.wash * (1 - g / 255)
        Image.fromarray(np.clip(g, 0, 255).astype(np.uint8)).save(out / f"{i:04d}.jpg", quality=92)
    (out / "source.json").write_text(json.dumps({"key": Path(a.raw).stem}), encoding="utf-8")
    print(f"{out}: {len(frames)} frames ({len(frames) / 30:.1f}s), slice {cw}x{ch} at x={cx}")


if __name__ == "__main__":
    main()

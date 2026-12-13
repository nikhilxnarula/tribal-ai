"""Example shot plan for the three scenes in scenes.py (four narration lines, about 14 s).

Copy plan.py and scenes.py into videos/<slug>/work/, replace SEQ and the scenes, and run
`python <work>/plan.py`. Until the narration exists, the timings below stand in for timings.json.
"""
import sys
from pathlib import Path

for _p in Path(__file__).resolve().parents:  # find brew-video/scripts from anywhere inside the repo
    if (_p / ".claude" / "skills" / "brew-video" / "scripts").is_dir():
        sys.path.insert(0, str(_p / ".claude" / "skills" / "brew-video" / "scripts"))
        break
from planlib import B, LOW, MID, S, UP, build  # noqa: E402

STAND_IN = [{"id": "L01", "start": 0.3, "end": 3.4, "text": "When the sun rose over the old hills, the village woke."},
            {"id": "L02", "start": 3.9, "end": 6.8, "text": "Birds left the trees and crossed the orange sky."},
            {"id": "L03", "start": 7.3, "end": 10.3, "text": "At night, the stars came out one by one."},
            {"id": "L04", "start": 10.8, "end": 12.6, "text": "Which was your favourite?"}]

SEQ = {
    "L01": ([S("dawn", a=(0.5, 0.56, 1.0), b=(0.5, 0.54, 1.15), fade=0, dust=0.4, glow="tl")],
            [B("plate", ["Over the old hills"], 76, UP, at=0.2)]),
    "L02": ([S("dawn", a=(0.3, 0.4, 1.3), b=(0.7, 0.4, 1.3), dust=0.3)],
            [B("tag", ["across the orange sky"], 54, LOW, at=0.6)]),
    "L03": ([S("night", a=(0.5, 0.5, 1.0), b=(0.6, 0.35, 1.2))],
            [B("parchment", ["One by one"], 90, LOW, at=0.5)]),
    "L04": ([S("card", a=(0.5, 0.5, 1.0), b=(0.5, 0.45, 1.08), dust=0.8)],
            [B("title", ["Which was yours?"], 96, MID, at=0.1, hold_to_end=True, display=True),
             B("tag", ["Tell us in the comments"], 54, MID + 210, at=0.7, hold_to_end=True)]),
}

FLASHES = {"L03": 0.45}

if __name__ == "__main__":
    work = Path(__file__).resolve().parent
    build(__file__, SEQ, flashes=FLASHES, timings=None if (work / "timings.json").exists() else STAND_IN)

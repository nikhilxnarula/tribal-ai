"""Sample black-and-white cartoon: a boy goes to the office and sits next to his colleague.

Pillow draws each frame, ffmpeg (from the imageio-ffmpeg package) encodes the MP4.
Run: python make_office_video.py --out <video.mp4>
"""
import argparse
import math
import subprocess
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, SS = 1280, 720, 24, 2  # SS = supersampling for smooth edges
DURATION = 12.0

INK, WHITE, LIGHT, MID, DARK = 20, 255, 225, 165, 85
FLOOR_Y = 600
BOY_SEAT_X, GIRL_X = 730, 970


class Pen:
    """Thin wrapper so all drawing uses 1280x720 coordinates."""

    def __init__(self):
        self.img = Image.new("L", (W * SS, H * SS), WHITE)
        self.d = ImageDraw.Draw(self.img)

    @staticmethod
    def _s(values):
        return [v * SS for v in values]

    def rect(self, box, fill=None, width=4, radius=0):
        self.d.rounded_rectangle(self._s(box), radius * SS, fill=fill, outline=INK, width=width * SS)

    def oval(self, box, fill=None, width=4):
        self.d.ellipse(self._s(box), fill=fill, outline=INK, width=width * SS)

    def poly(self, points, fill):
        self.d.polygon([(x * SS, y * SS) for x, y in points], fill=fill, outline=INK, width=4 * SS)

    def line(self, points, width=4, fill=INK):
        self.d.line([(x * SS, y * SS) for x, y in points], fill=fill, width=width * SS, joint="curve")
        r = width / 2
        for x, y in (points[0], points[-1]):
            self.d.ellipse(self._s((x - r, y - r, x + r, y + r)), fill=fill)

    def arc(self, box, start, end, width=3):
        self.d.arc(self._s(box), start, end, fill=INK, width=width * SS)

    def text(self, xy, content, size, fill=INK):
        try:
            font = ImageFont.truetype("comicbd.ttf", size * SS)
        except OSError:
            font = ImageFont.load_default(size * SS)
        self.d.text((xy[0] * SS, xy[1] * SS), content, font=font, fill=fill, anchor="mm")

    def frame(self):
        return self.img.resize((W, H), Image.LANCZOS)


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def person(p, x, hip_y, *, female, step=None, smile=False, wave=0.0, typing=0.0):
    """Front-facing cartoon person. step is the walk phase, None when not walking."""
    bob = abs(math.sin(step)) * 6 if step is not None else 0
    hip_y -= bob
    shoulder_y = hip_y - 110
    head_y = shoulder_y - 55

    # legs
    for side in (-1, 1):
        swing = math.sin(step) * side if step is not None else 0
        foot_x = x + side * 22 + swing * 28
        foot_y = hip_y + 120 - max(0, swing) * 20 + bob
        p.line([(x + side * 18, hip_y), (foot_x, foot_y)], width=18, fill=DARK)
        p.oval((foot_x - 20, foot_y - 8, foot_x + 20, foot_y + 12), fill=INK)

    if female:  # hair behind the head
        p.rect((x - 58, head_y - 52, x + 58, head_y + 70), fill=DARK, radius=45)

    # torso
    p.poly([(x - 45, shoulder_y), (x + 45, shoulder_y), (x + 36, hip_y + 8), (x - 36, hip_y + 8)],
           fill=MID if female else WHITE)
    if not female:  # tie
        p.poly([(x - 8, shoulder_y), (x + 8, shoulder_y), (x + 12, shoulder_y + 65),
                (x, shoulder_y + 80), (x - 12, shoulder_y + 65)], fill=DARK)

    # arms
    for side in (-1, 1):
        start = (x + side * 40, shoulder_y + 12)
        if side == -1 and wave > 0:
            hand = (x - 100 + math.sin(wave * 14) * 18, shoulder_y - 50)
            elbow = (x - 85, shoulder_y + 30)
        elif typing > 0:
            hand = (x + side * 22, shoulder_y + 82 + math.sin(typing * 16 + side) * 5)
            elbow = (x + side * 62, shoulder_y + 62)
        else:
            swing = math.sin(step) * side * 18 if step is not None else 0
            hand = (x + side * 62 + swing, hip_y + 5)
            elbow = (x + side * 58 + swing / 2, shoulder_y + 62)
        p.line([start, elbow, hand], width=14)
        p.oval((hand[0] - 11, hand[1] - 11, hand[0] + 11, hand[1] + 11), fill=LIGHT, width=3)

    # head and face
    p.oval((x - 46, head_y - 46, x + 46, head_y + 46), fill=LIGHT)
    if female:
        p.poly([(x - 46, head_y - 8), (x - 34, head_y - 40), (x, head_y - 52), (x + 34, head_y - 40),
                (x + 46, head_y - 8), (x + 8, head_y - 28)], fill=DARK)
    else:
        p.poly([(x - 46, head_y - 10), (x - 38, head_y - 40), (x - 8, head_y - 54), (x + 30, head_y - 46),
                (x + 46, head_y - 12), (x + 18, head_y - 28), (x - 20, head_y - 24)], fill=INK)
    for side in (-1, 1):
        p.oval((x + side * 17 - 5, head_y - 6, x + side * 17 + 5, head_y + 6), fill=INK)
    if smile:
        p.arc((x - 20, head_y + 2, x + 20, head_y + 30), 20, 160, width=4)
    else:
        p.line([(x - 10, head_y + 23), (x + 10, head_y + 23)], width=3)


def outside(p, t):
    p.rect((0, FLOOR_Y, W, H), fill=LIGHT)
    p.oval((90, 70, 190, 170), fill=WHITE)
    p.rect((700, 130, 1180, FLOOR_Y), fill=LIGHT)
    p.rect((830, 150, 1050, 215), fill=WHITE)
    p.text((940, 183), "OFFICE", 40)
    for row in range(2):
        for col in range(4):
            wx, wy = 735 + col * 110, 250 + row * 100
            p.rect((wx, wy, wx + 80, wy + 65), fill=MID)
    p.rect((885, 455, 995, FLOOR_Y), fill=DARK)
    walk = ease(t / 3.0)
    person(p, 100 + walk * 840, FLOOR_Y - 125, female=False, step=t * 8, smile=True)
    p.text((W / 2, 670), "Monday morning...", 36)


def chair(p, x):
    p.rect((x - 75, 330, x + 75, 520), fill=DARK, radius=30)
    p.line([(x, 520), (x, FLOOR_Y)], width=14)
    p.line([(x - 60, FLOOR_Y), (x + 60, FLOOR_Y)], width=12)


def monitor(p, x):
    """Seen from behind, since it faces the person at the desk."""
    p.rect((x - 6, 440, x + 6, 470), fill=INK)
    p.rect((x - 55, 385, x + 55, 450), fill=MID, radius=8)


def office(p, t):
    """t is seconds since entering the office."""
    p.rect((0, FLOOR_Y, W, H), fill=LIGHT)
    # window, clock, door
    p.rect((450, 80, 690, 240), fill=LIGHT)
    p.line([(570, 80), (570, 240)])
    p.line([(450, 160), (690, 160)])
    p.oval((850, 80, 950, 180), fill=WHITE)
    p.line([(900, 130), (900, 95)])
    p.line([(900, 130), (878, 143)])
    p.rect((60, 220, 220, FLOOR_Y), fill=MID)
    p.oval((190, 410, 206, 426), fill=INK)

    chair(p, BOY_SEAT_X)
    chair(p, GIRL_X)

    greeting = t >= 5.2
    person(p, GIRL_X, 480, female=True, smile=greeting, typing=0 if greeting else t + 0.1)

    walk_time, sit_time = 3.8, 0.9
    if t < walk_time:
        x = 140 + (BOY_SEAT_X - 140) * (t / walk_time)
        person(p, x, FLOOR_Y - 125, female=False, step=t * 8, smile=True)
    else:
        sit = ease((t - walk_time) / sit_time)
        person(p, BOY_SEAT_X, FLOOR_Y - 125 + sit * 5, female=False, smile=True,
               wave=t if 5.0 < t < 6.4 else 0, typing=t if t > 8.0 else 0)

    # desk goes in front of both people
    p.rect((610, 470, 1130, 500), fill=WHITE)
    p.rect((630, 500, 1110, FLOOR_Y), fill=LIGHT)
    monitor(p, BOY_SEAT_X - 75)
    monitor(p, GIRL_X + 75)

    if 5.2 <= t < 6.8:
        bubble(p, 520, "Good morning!", BOY_SEAT_X - 30)
    elif t >= 6.8:
        bubble(p, 1070, "Hi! Welcome!", GIRL_X + 30)


def bubble(p, cx, content, tail_x):
    p.poly([(cx - 25, 235), (cx + 25, 235), (tail_x, 285)], fill=WHITE)
    p.rect((cx - 150, 165, cx + 150, 240), fill=WHITE, radius=35)
    p.text((cx, 202), content, 32)


def render(t):
    p = Pen()
    if t < 3.0:
        outside(p, t)
    else:
        office(p, t - 3.0)
    return p.frame()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="MP4 to write, e.g. <project>/videos/<slug>/video.mp4")
    args = parser.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(args.out)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for i in range(int(DURATION * FPS)):
            proc.stdin.write(render(i / FPS).tobytes())
    if proc.returncode:
        raise SystemExit(f"ffmpeg failed with code {proc.returncode}")
    print(f"Saved {args.out}")


if __name__ == "__main__":
    main()

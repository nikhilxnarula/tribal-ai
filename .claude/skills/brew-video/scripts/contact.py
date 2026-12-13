"""Contact sheets for choosing and framing pictures.

  python contact.py <out.jpg> <images or folders...> [--cols 6] [--box 300] [--grid]
  python contact.py work/images/sheets/s01.jpg work/images/thumbs --first 0 --count 36

Each picture is labelled with its file name (its key). --grid draws 10% lines (red at the centre) so you can
read off the [centre x, centre y] values a shot's zoom or pan needs. Read the sheet with the Read tool: about
36 previews a sheet is easy to see.
"""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

EXTS = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp"}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--cols", type=int, default=6)
    ap.add_argument("--box", type=int, default=300)
    ap.add_argument("--grid", action="store_true")
    ap.add_argument("--first", type=int, default=0)
    ap.add_argument("--count", type=int, default=0, help="0 = all")
    a = ap.parse_args()
    files = []
    for i in a.inputs:
        p = Path(i)
        files += sorted(f for f in p.iterdir() if f.suffix.lower() in EXTS) if p.is_dir() else [p]
    files = files[a.first:a.first + a.count] if a.count else files[a.first:]
    if not files:
        raise SystemExit("no pictures")
    box, cols = a.box, a.cols
    rows = (len(files) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * box, rows * (box + 24)), (30, 30, 30))
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("arialbd.ttf", 18)
    except OSError:
        font = ImageFont.load_default()
    for i, f in enumerate(files):
        im = Image.open(f).convert("RGB")
        im.thumbnail((box - 8, box - 8))
        if a.grid:
            g = ImageDraw.Draw(im)
            for k in range(1, 10):
                c = (255, 80, 80) if k == 5 else (255, 255, 255)
                x, y = im.width * k / 10, im.height * k / 10
                g.line((x, 0, x, im.height), fill=c)
                g.line((0, y, im.width, y), fill=c)
        x, y = (i % cols) * box, (i // cols) * (box + 24)
        sheet.paste(im, (x + (box - im.width) // 2, y + 4 + (box - 8 - im.height) // 2))
        d.text((x + box // 2, y + box + 10), f.stem, font=font, fill=(255, 220, 120), anchor="mm")
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    sheet.save(a.out, quality=85)
    print(a.out, sheet.size, len(files), "pictures")


if __name__ == "__main__":
    main()

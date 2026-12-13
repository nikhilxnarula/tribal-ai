"""Start a video: make videos/<slug>/work, save the script word for word and split it into narration lines.

  python new_video.py <slug> --script <script.txt>        # or --text "<the script>"
  python new_video.py <slug> --script s.txt --root D:/tribal-ai

Writes work/script.txt and work/lines.json: one entry per line of narration,
  {"id": "L01", "text": <the script's words, untouched>, "tts": <what the voice model reads>, "pause": <s after>}
Splitting: each source line (newline) is split into sentences at । . ! ? ; a sentence of 4 words or fewer joins
the sentence before it on the same source line (very short takes come out with odd prosody), so
"...दर्शन किए हैं? कमेंट में जरूर बताइए!" stays one line and a closing "जय जिनेंद्र!" on its own line stays alone.
Pauses: 0.30 s inside a paragraph, 0.45 s at a paragraph end and before the sign-off, 0.55 s after a question
that ends a paragraph or before a turn ("लेकिन", "और अब", "But", "Now" and similar), nothing after the last line.
tts: in a Devanagari (Hindi) script, digits become Hindi words, because the model reads digits unreliably: 1,000 -> एक हज़ार, 981 -> नौ सौ
इक्यासी, and a bare 4-digit number from 1100 to 1999 is read the usual way, 1491 -> चौदह सौ इक्यानबे.
Other scripts keep their digits (--numbers hi forces conversion, --numbers keep turns it off): check how they
are read, and write them out in "tts" if needed. Every conversion is printed: check them, and edit "tts" by
hand for anything else the model should say differently. The script must not change: the check at the end compares its words with the lines' words.
"""
import argparse
import json
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ONES = ("शून्य एक दो तीन चार पाँच छह सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह अठारह उन्नीस बीस "
        "इक्कीस बाईस तेईस चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस उनतीस तीस इकतीस बत्तीस तैंतीस चौंतीस पैंतीस "
        "छत्तीस सैंतीस अड़तीस उनतालीस चालीस इकतालीस बयालीस तैंतालीस चवालीस पैंतालीस छियालीस सैंतालीस "
        "अड़तालीस उनचास पचास इक्यावन बावन तिरपन चौवन पचपन छप्पन सत्तावन अट्ठावन उनसठ साठ इकसठ बासठ "
        "तिरसठ चौंसठ पैंसठ छियासठ सड़सठ अड़सठ उनहत्तर सत्तर इकहत्तर बहत्तर तिहत्तर चौहत्तर पचहत्तर "
        "छिहत्तर सतहत्तर अठहत्तर उन्यासी अस्सी इक्यासी बयासी तिरासी चौरासी पचासी छियासी सत्तासी अट्ठासी "
        "नवासी नब्बे इक्यानबे बानबे तिरानबे चौरानबे पंचानबे छियानबे सत्तानबे अट्ठानबे निन्यानबे").split()
assert len(ONES) == 100
TURNS = ("लेकिन", "और अब", "तो क्या", "पर ", "परंतु", "किंतु", "But ", "However", "Now ", "So ")
ABBREV = r"(?<!\bDr\.)(?<!\bMr\.)(?<!\bMrs\.)(?<!\bSt\.)(?<!\bvs\.)"
DEV_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


def words_hi(n):
    if n < 100:
        return ONES[n]
    parts = []
    for size, name in ((10 ** 7, "करोड़"), (10 ** 5, "लाख"), (1000, "हज़ार"), (100, "सौ")):
        if n >= size:
            parts.append(f"{words_hi(n // size)} {name}")
            n %= size
    if n:
        parts.append(ONES[n])
    return " ".join(parts)


def number_to_words(tok):
    """'1,000' -> एक हज़ार; '1491' -> चौदह सौ इक्यानबे; '16.8' -> सोलह दशमलव आठ."""
    t = tok.translate(DEV_DIGITS)
    if "." in t:
        whole, frac = t.replace(",", "").split(".", 1)
        return f"{words_hi(int(whole))} दशमलव " + " ".join(ONES[int(d)] for d in frac)
    if "," not in t and len(t) == 4 and 1100 <= int(t) <= 1999 and int(t) % 100:
        return f"{ONES[int(t) // 100]} सौ {ONES[int(t) % 100]}"
    if "," not in t and len(t) == 4 and 1100 <= int(t) <= 1999:
        return f"{ONES[int(t) // 100]} सौ"
    return words_hi(int(t.replace(",", "")))


NUM = re.compile(r"[0-9०-९][0-9०-९,]*(?:\.[0-9०-९]+)?")


def to_tts(text, log):
    def sub(m):
        tok = m.group(0).rstrip(",")
        out = number_to_words(tok)
        log.append(f"{tok} -> {out}")
        return out + m.group(0)[len(tok):]
    return NUM.sub(sub, text)


def split(script):
    paragraphs = [p for p in re.split(r"\n\s*\n", script.strip()) if p.strip()]
    lines = []
    for pi, para in enumerate(paragraphs):
        for src_line in [s for s in para.split("\n") if s.strip()]:
            sents = [s for s in re.split(r"(?<=[।.!?])" + ABBREV + r"\s+", src_line.strip()) if s]
            merged = []
            for s in sents:
                if merged and len(s.split()) <= 4:
                    merged[-1] += " " + s
                else:
                    merged.append(s)
            lines += [(pi, s) for s in merged]
    out = []
    for i, (pi, s) in enumerate(lines):
        last = i == len(lines) - 1
        nxt = lines[i + 1] if not last else None
        if last:
            pause = 0.0
        elif i == len(lines) - 2:
            pause = 0.45  # a breath before the sign-off
        elif s.rstrip().endswith("?") and nxt[0] != pi or nxt[1].startswith(TURNS):
            pause = 0.55
        elif nxt[0] != pi:
            pause = 0.45
        else:
            pause = 0.30
        out.append({"id": f"L{i + 1:02d}", "text": s, "pause": pause})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug")
    ap.add_argument("--script", type=Path)
    ap.add_argument("--text")
    ap.add_argument("--numbers", choices=("auto", "hi", "keep"), default="auto",
                    help="turn digits into Hindi words: auto = only when the script is in Devanagari")
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[4])
    a = ap.parse_args()
    script = a.script.read_text(encoding="utf-8-sig") if a.script else a.text
    if not script:
        raise SystemExit("give --script or --text")
    work = a.root / "videos" / a.slug / "work"
    for d in ("narration/raw", "images/raw", "images/thumbs", "images/sheets", "images/graded", "music", "logs",
              "frames"):
        (work / d).mkdir(parents=True, exist_ok=True)
    (work / "script.txt").write_text(script.strip() + "\n", encoding="utf-8")
    lines = split(script)
    log = []
    hindi = a.numbers == "hi" or (a.numbers == "auto" and bool(re.search("[\u0900-\u097f]", script)))
    for l in lines:
        l["tts"] = to_tts(l["text"], log) if hindi else l["text"]
    (work / "lines.json").write_text(json.dumps(lines, ensure_ascii=False, indent=1), encoding="utf-8")

    same = script.split() == " ".join(l["text"] for l in lines).split()
    words = len(script.split())
    print(f"{work}\n{len(lines)} lines, {words} words: about {words / 145 * 60 + sum(l['pause'] for l in lines):.0f} s "
          f"of narration at 145 words a minute")
    for l in lines:
        print(f"  {l['id']} {l['pause']:.2f}s  {l['text']}")
    if log:
        print("numbers for the voice model (check them):")
        for x in log:
            print("  ", x)
    elif not hindi and re.search(r"\d", script):
        print("digits kept as written: check how the voice reads them, or spell them out in tts")
    print("word-for-word check:", "OK" if same else "FAILED, the lines do not add up to the script")
    if not same:
        sys.exit(1)


if __name__ == "__main__":
    main()

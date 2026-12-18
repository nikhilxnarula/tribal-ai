"""Credits for the pictures a plan uses: python credits.py <work>

Writes <work>/credits.md (one line per picture with author, licence and Commons page) and prints a short
credit line, grouped by licence, for the YouTube description. CC BY and CC BY-SA need that credit; CC BY-SA
also asks that adapted versions of the photo are shared under the same licence, so mention it to the user.
"""
import json
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def clean(artist):
    a = re.sub(r"\s+", " ", artist or "").strip()
    a = re.sub(r"^(Photo(graph)? by|Photographer:)\s*", "", a, flags=re.I)
    a = re.sub(r"\b(en|commons):User:", "", a)
    a = re.sub(r"^User:", "", a)
    a = re.sub(r"(?i)anonymous\s*unknown author|unknown author|anonymous", "unknown author", a)
    a = re.sub(r"\s*\(talk\)", "", a)
    return (a[:80].rstrip(" ,;") or "unknown author")


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    work = Path(sys.argv[1])
    plan = json.loads((work / "plan.json").read_text(encoding="utf-8"))
    credits = json.loads((work / "images" / "credits.json").read_text(encoding="utf-8"))
    used, clips = [], []
    for s in plan["shots"]:
        kind = s.get("type", "photo")
        if kind == "clip":
            src = work / s["src"] / "source.json"
            key = json.loads(src.read_text(encoding="utf-8"))["key"] if src.exists() else Path(s["src"]).name
            if key not in clips:
                clips.append(key)
            continue
        path = s.get("p", {}).get("photo") if kind == "scene" else s["src"]
        if not path:
            continue  # drawn in code, nothing to credit
        key = Path(path).stem
        if key not in used:
            used.append(key)
    rows, missing = [], []
    for key in used:
        c = credits.get(key)
        if not c:
            missing.append(key)
            continue
        title = c["title"][5:] if c["title"].startswith("File:") else c["title"]
        rows.append((key, title, clean(c["artist"]), c["license"], c["page"]))
    footage = []
    clip_file = work / "clips" / "credits.json"
    clip_credits = json.loads(clip_file.read_text(encoding="utf-8")) if clip_file.exists() else {}
    for key in clips:
        c = clip_credits.get(key)
        if not c:
            missing.append(key)
            continue
        footage.append((c["title"][5:] if c["title"].startswith("File:") else c["title"], clean(c["artist"]), c["license"], c["page"]))
    md = ["# Picture credits (Wikimedia Commons)", ""]
    md += [f"- {t} by {a}, {lic}: {p}" for _, t, a, lic, p in rows]
    md += [f"- Video: {t} by {a}, {lic}: {p}" for t, a, lic, p in footage]
    by_lic = {}
    for _, _, a, lic, _ in rows:
        by_lic.setdefault(lic, [])
        if a not in by_lic[lic]:
            by_lic[lic].append(a)
    line = "Photos: Wikimedia Commons, " + "; ".join(f"{', '.join(a)} ({lic})" for lic, a in by_lic.items()) + "."
    if footage:
        who = {}
        for _, a, lic, _ in footage:
            who.setdefault(f"{a} ({lic})", None)
        line += " Video footage: Wikimedia Commons, " + "; ".join(who) + "."
    md += ["", "## Short credit line for the description", "", line, ""]
    (work / "credits.md").write_text("\n".join(md), encoding="utf-8")
    print(line)
    if missing:
        print("WARN no credit recorded for", missing)
    sa = sum(1 for r in rows if "SA" in r[3].upper())
    print(f"{len(rows)} pictures, {sa} CC BY-SA -> {work / 'credits.md'}")


if __name__ == "__main__":
    main()

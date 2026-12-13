"""Find, preview and download Wikimedia Commons pictures whose licence allows commercial use, recording credits.

  python commons.py search "<words>" [--limit 20]                       # file titles matching words
  python commons.py list <work> "Category:Shravanabelagola" [...]       # -> images/candidates.json (+ .txt)
  python commons.py list <work> --titles "File:A.jpg" "File:B.jpg" --out images/cand_extra.json --prefix L
  python commons.py thumbs <work> [--list images/candidates.json] [--idx 3 17 52]   # 330 px previews
  python commons.py get <work> <idx> [<idx> ...] [--list images/candidates.json]    # working-size downloads

`list` takes each category and its direct subcategories. Every row gets an idx (its position) and a key
(prefix + idx, e.g. 0352 or L004) that names its preview, its download and its credit.
Downloads: portrait at 1920 px wide, landscape at 3840 px wide (or the original if smaller), into
images/raw/<key>.<ext>, with title, artist, licence and page added to images/credits.json.

Wikimedia throttles automated clients: requests are paced 1.5 s apart and a 429 waits its Retry-After
(it has been 600 s), so leave long downloads running in the background.
"""
import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "HeritageShortsBuilder/1.0 (generic client)"}  # no personal contact details
FREE = re.compile(r"^(cc0|public domain|pd|cc[- ]by(-sa)?[- ]?\d|cc by(-sa)? \d|attribution|gfdl|godl)", re.I)
STEPS = (330, 960, 1280, 1920, 3840)  # Commons' standard thumbnail widths; others get throttled harder


def polite_open(url, timeout=60, tries=8):
    """GET with pacing; Wikimedia answers 429 with Retry-After when a client goes too fast."""
    for attempt in range(tries):
        time.sleep(1.5)
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout)
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500:
                raise
            wait = int(e.headers.get("retry-after") or 5) + 2 + attempt * 3
            print(f"  HTTP {e.code}, waiting {wait}s", flush=True)
            time.sleep(wait)
        except Exception:  # noqa: BLE001  (timeouts, resets)
            time.sleep(5 + attempt * 3)
    raise SystemExit(f"giving up on {url}")


def call(params):
    params = {**params, "format": "json", "formatversion": "2"}
    with polite_open(API + "?" + urllib.parse.urlencode(params)) as r:
        return json.load(r)


def fetch(url, dest):
    with polite_open(url, timeout=180) as r:
        Path(dest).write_bytes(r.read())


def members(cat, kind):
    out, cont = [], {}
    while True:
        d = call({"action": "query", "list": "categorymembers", "cmtitle": cat, "cmtype": kind, "cmlimit": 500, **cont})
        out += [m["title"] for m in d["query"]["categorymembers"]]
        if "continue" not in d:
            return out
        cont = d["continue"]


def info(titles, width=330):
    rows = []
    for i in range(0, len(titles), 40):
        d = call({"action": "query", "titles": "|".join(titles[i:i + 40]), "prop": "imageinfo",
                  "iiprop": "url|size|extmetadata|mime", "iiurlwidth": width})
        for p in d["query"]["pages"]:
            if "imageinfo" not in p:
                continue
            ii = p["imageinfo"][0]
            md = ii.get("extmetadata", {})
            val = lambda k: re.sub(r"<[^>]+>", "", md.get(k, {}).get("value", "")).strip()  # noqa: E731
            rows.append({"title": p["title"], "w": ii["width"], "h": ii["height"], "mime": ii.get("mime"),
                         "url": ii["url"], "thumb": ii.get("thumburl"), "page": ii.get("descriptionurl"),
                         "license": val("LicenseShortName"), "artist": val("Artist"), "credit": val("Credit"),
                         "desc": val("ImageDescription")[:200], "date": val("DateTimeOriginal")[:40]})
    return rows


def is_free(lic):
    low = lic.lower()
    return bool(FREE.match(lic)) and "-nc" not in low and " nc" not in low and "-nd" not in low and " nd" not in low


def cmd_search(a):
    d = call({"action": "query", "list": "search", "srsearch": a.query, "srnamespace": "6", "srlimit": str(a.limit)})
    for m in d.get("query", {}).get("search", []):
        print(m["title"])


def cmd_list(a):
    work = Path(a.work)
    titles, seen = list(a.titles or []), set(a.titles or [])
    for cat in a.categories:
        for c in [cat] + members(cat, "subcat"):
            for t in members(c, "file"):
                if t not in seen:
                    seen.add(t)
                    titles.append(t)
    rows = [r for r in info(titles) if r["mime"] in ("image/jpeg", "image/png", "image/tiff", "image/webp")]
    width = 4 if not a.prefix else 3
    for i, r in enumerate(rows):
        r["idx"], r["key"], r["free"] = i, f"{a.prefix}{i:0{width}d}", is_free(r["license"])
    out = work / (a.out or "images/candidates.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    # a greppable one-line-per-picture index
    lines = [f"{r['key']} {r['w']}x{r['h']} {'ok ' if r['free'] else 'NO '}{r['license'][:14]:14s} {r['title'][5:][:110]}"
             for r in rows]
    out.with_suffix(".txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(rows)} pictures, {sum(r['free'] for r in rows)} with a commercial-use licence -> {out}")


def load_rows(work, lst):
    return json.loads((Path(work) / lst).read_text(encoding="utf-8"))


def cmd_thumbs(a):
    rows = load_rows(a.work, a.list)
    want = set(a.idx or [r["idx"] for r in rows])
    d = Path(a.work) / "images" / "thumbs"
    d.mkdir(parents=True, exist_ok=True)
    n = 0
    for r in rows:
        if r["idx"] in want and r["free"]:
            dest = d / f"{r['key']}.jpg"
            if not dest.exists():
                fetch(r["thumb"], dest)
                n += 1
    print(f"{n} new previews in {d}")


def cmd_get(a):
    work = Path(a.work)
    rows = {r["idx"]: r for r in load_rows(work, a.list)}
    cred_path = work / "images" / "credits.json"
    credits = json.loads(cred_path.read_text(encoding="utf-8")) if cred_path.exists() else {}
    raw = work / "images" / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    for i in a.idx:
        r = rows[i]
        if not r["free"]:
            print(f"skip {r['key']}: licence {r['license']!r} does not allow commercial use")
            continue
        if list(raw.glob(f"{r['key']}.*")) and r["key"] in credits:
            continue
        want = 1920 if r["h"] >= r["w"] else 3840
        url = info([r["title"]], want)[0]["thumb"] if r["w"] > want else r["url"]
        ext = Path(urllib.parse.urlparse(url).path).suffix.lower() or ".jpg"
        fetch(url, raw / f"{r['key']}{ext}")
        credits[r["key"]] = {k: r[k] for k in ("title", "artist", "license", "page", "w", "h")}
        cred_path.write_text(json.dumps(credits, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{r['key']} {r['w']}x{r['h']} {r['license']}  {r['title'][5:80]}", flush=True)
    print("done")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("search")
    p.add_argument("query")
    p.add_argument("--limit", type=int, default=20)
    p = sub.add_parser("list")
    p.add_argument("work")
    p.add_argument("categories", nargs="*")
    p.add_argument("--titles", nargs="*", help="exact File: titles to add (e.g. from search)")
    p.add_argument("--out", help="relative to work, default images/candidates.json")
    p.add_argument("--prefix", default="", help="key prefix for a second list, e.g. L")
    p = sub.add_parser("thumbs")
    p.add_argument("work")
    p.add_argument("--list", default="images/candidates.json")
    p.add_argument("--idx", type=int, nargs="*")
    p = sub.add_parser("get")
    p.add_argument("work")
    p.add_argument("idx", type=int, nargs="+")
    p.add_argument("--list", default="images/candidates.json")
    a = ap.parse_args()
    {"search": cmd_search, "list": cmd_list, "thumbs": cmd_thumbs, "get": cmd_get}[a.cmd](a)


if __name__ == "__main__":
    main()

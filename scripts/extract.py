"""Read the saved pages and note, for every place in a site's template, the text found there.

A "place" is a path of tags with their class and id, as a scraper's selector would use.
Writes data/places/<section>-<site>.json. usage: extract.py [section ...]
"""
import ast
import html
import json
import re
import sys
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

import lxml.html
import pyarrow.parquet as pq

DATA = Path(__file__).resolve().parent.parent / "data"
SKIP = {"script", "style", "noscript", "option"}


def norm(s):
    return " ".join(html.unescape(html.unescape(s)).split())


def step(el):
    name = el.tag
    for attr, mark in (("id", "#"), ("class", ".")):
        v = re.sub(r"\d+", "0", " ".join((el.get(attr) or "").split()))
        if v:
            name += mark + v[:60]
    return name


def places(raw):
    """First text found at each place on one page."""
    root = lxml.html.fromstring(raw, parser=lxml.html.HTMLParser(encoding="utf-8"))
    out = {}
    stack = [(root, "")]
    while stack:
        el, above = stack.pop()
        if not isinstance(el.tag, str) or el.tag in SKIP:
            continue
        here = above + "/" + step(el)
        if el.text and (t := norm(el.text)):
            out.setdefault(here, t[:300])
        for child in reversed(el):
            stack.append((child, here))
        for child in el:
            if child.tail and (t := norm(child.tail)):
                out.setdefault(here + "/after " + (child.tag if isinstance(child.tag, str) else "comment"), t[:300])
    return out


def site(job):
    section, folder, truth = job
    name = folder.name.split("-", 1)[1].split("(")[0]
    files = sorted(folder.glob("*.htm"))
    seen = Counter()
    pages = []
    for f in files:
        try:
            p = places(f.read_bytes())
        except Exception:  # an unreadable page is an empty page to a scraper too
            p = {}
        pages.append(p)
        seen.update(p.keys())
    keep = [k for k, n in seen.items() if n >= 0.5 * len(files)]
    table = {k: [p.get(k) for p in pages] for k in keep}
    answers = [truth.get(f"{name}_{f.stem}", {}) for f in files]
    fields = defaultdict(list)
    for a in answers:
        for k in truth["fields"]:
            fields[k].append([norm(v) for v in a.get(k, []) if v != "<NULL>"])
    out = DATA / "places" / f"{section}-{name}.json"
    out.write_text(json.dumps({"section": section, "site": name, "places": table, "truth": fields}))
    return f"{section}-{name}: {len(files)} pages, {len(keep)} places"


if __name__ == "__main__":
    (DATA / "places").mkdir(exist_ok=True)
    jobs = []
    for section in sys.argv[1:] or ["auto", "book", "camera", "job", "movie", "university"]:
        rows = pq.read_table(DATA / "gt" / f"{section}.parquet").to_pylist()
        truth = {r["website_id"]: ast.literal_eval(r["gt"]) for r in rows}
        truth["fields"] = sorted(truth[rows[0]["website_id"]])
        jobs += [(section, d, truth) for d in sorted((DATA / "pages" / section).iterdir()) if d.is_dir()]
    with Pool(3) as pool:
        for line in pool.imap_unordered(site, jobs, chunksize=1):
            print(line, flush=True)

"""Turn the saved pages into trials: a healthy scrape, then a scrape whose selector slipped.

For each site and field:
- the selector is the place that agrees best with the marked answers (at least 95% of answered pages)
- a "slip" is another real place on the same pages whose text passes the same loose type and length,
  and which disagrees with the answers. Nothing here looks at what the detector measures.
"""
import hashlib
import json
import random
import re
from pathlib import Path
from statistics import median

DATA = Path(__file__).resolve().parent.parent / "data"
KNOWN, BATCH = 150, 50          # pages in the trusted past, pages in each new batch
SLIPS = 6                       # at most this many slips per field: 3 nearest in the page, 3 at random


def half(section, site):
    """Five sites of each section for building, five kept aside, by hash of the name."""
    names = sorted((p.stem.split("-", 1)[1] for p in (DATA / "places").glob(f"{section}-*.json")),
                   key=lambda s: hashlib.sha256(f"{section}/{s}".encode()).hexdigest())
    return "dev" if names.index(site) < 5 else "test"


def loose_type(v):
    v = v.strip()
    if re.fullmatch(r"(?:from |price:? ?|msrp:? ?)?(?:US ?)?[$£€] ?\d[\d,]*(?:\.\d+)?", v, re.I):
        return "money"
    if re.fullmatch(r"[-+]?\d[\d,]*(?:\.\d+)?%?", v):
        return "number"
    if re.search(r"\b(?:19|20)\d\d\b", v) and re.search(
            r"\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)|\d[/-]\d", v, re.I) and len(v) < 40:
        return "date"
    if re.fullmatch(r"[^\d]{0,12}\(?\d{3}\)?[ .-]*\d{3}[ .-]\d{4}.*", v) and len(v) < 40:
        return "phone"
    if re.match(r"(?:https?://|www\.)\S+$", v, re.I):
        return "url"
    return "text"


def majority_type(vals):
    types = [loose_type(v) for v in vals]
    best = max(set(types), key=types.count)
    return best if types.count(best) >= 0.8 * len(types) else "text"


def agrees(value, answers):
    v = (value or "").casefold()
    return any(v == a.casefold() for a in answers)


def near(a, b):
    n = 0
    for x, y in zip(a.split("/"), b.split("/")):
        if x != y:
            break
        n += 1
    return n


def load(which):
    """Yield one dict per site: healthy columns, their selectors, and the slips for each field."""
    for path in sorted((DATA / "places").glob("*.json")):
        section, site = path.stem.split("-", 1)
        if half(section, site) != which:
            continue
        d = json.loads(path.read_text())
        places, healthy, slips = d["places"], {}, {}
        chosen = {}
        for field, truth in d["truth"].items():
            answered = [i for i, a in enumerate(truth) if a]
            if len(answered) < 0.5 * len(truth):
                continue
            score = {k: sum(agrees(v[i], truth[i]) for i in answered) / len(answered) for k, v in places.items()}
            best = max(sorted(score), key=score.get)
            if score[best] >= 0.95:
                chosen[field], healthy[field] = best, places[best]
        for field, best in chosen.items():
            truth = d["truth"][field]
            have = [v for v in healthy[field] if v]
            kind, size = majority_type(have), median(map(len, have))
            found, seen = [], set()
            for k, vals in sorted(places.items()):
                got = [v for v in vals if v]
                if k == best or len(got) < 0.7 * len(vals) or majority_type(got) != kind:
                    continue
                if not size / 3 <= median(map(len, got)) <= size * 3:
                    continue
                both = [i for i, a in enumerate(truth) if a and vals[i]]
                right = sum(agrees(vals[i], truth[i]) or vals[i].casefold() == (healthy[field][i] or "").casefold()
                            for i in both) / max(1, len(both))
                if right > 0.2 or tuple(vals) in seen:
                    continue
                seen.add(tuple(vals))
                found.append((k, vals))
            found.sort(key=lambda kv: (-near(kv[0], best), kv[0]))
            close, rest = found[:SLIPS // 2], found[SLIPS // 2:]
            random.Random(f"{section}/{site}/{field}").shuffle(rest)
            slips[field] = [{"place": k, "values": v,
                             "fixed": len(set(filter(None, v))) <= 3} for k, v in close + rest[:SLIPS // 2]]
        yield {"section": section, "site": site, "healthy": healthy, "slips": slips, "truth": d["truth"],
               "pages": len(next(iter(places.values())))}


if __name__ == "__main__":
    from collections import Counter
    c = Counter()
    for s in load("dev"):
        for f, sl in s["slips"].items():
            for x in sl:
                c["fixed" if x["fixed"] else "varying"] += 1
                if not x["fixed"]:
                    print(s["section"], s["site"], f, "|", *(f"{a} -> {b}" [:70] for a, b in zip(s["healthy"][f][:3], x["values"][:3])), sep=" | ")
        c["sites"] += 1; c["fields"] += len(s["healthy"])
    print(c)

"""Score scrapetruth and four simpler checks. usage: study.py dev | test

dev  : find the alarm level for every method, the lowest that keeps false alarms at 2% or less
test : use those levels, unchanged, on the sites kept aside
"""
import json
import random
import sys
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cases  # noqa: E402
from scrapetruth import detect as d  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "study"
ALLOWED = 0.02
SHARES = (1.0, 0.5, 0.2)        # share of the new pages on which the selector slipped


def simple(known, new):
    """Four checks that people already use. Each gives one number, larger is more suspicious."""
    k, n = d.Column(known), d.Column(new)
    kt = [cases.loose_type(v) for v in known if v]
    nt = [cases.loose_type(v) for v in new if v]
    main = max(set(kt), key=kt.count)
    type_drop = kt.count(main) / len(kt) - (nt.count(main) / len(nt) if nt else 0)

    def z(a, b):
        if len(a) < 10 or len(b) < 10:
            return 0.0
        ma, mb = sum(a) / len(a), sum(b) / len(b)
        sd = (sum((x - ma) ** 2 for x in a) / len(a)) ** 0.5
        return abs(ma - mb) / (sd + 1e-9 + 0.01 * abs(ma))
    return {"type and empty check": max(type_drop, n.gap - k.gap),
            "shift in the average": max(z(k.lengths, n.lengths), z(k.numbers, n.numbers)),
            "distribution test": max(d.ks(k.lengths, n.lengths), d.ks(k.numbers, n.numbers)),
            "unseen formats": d.unseen(n.shapes, k.shapes)}


def one_site(s):
    rows = []
    healthy, fields = s["healthy"], list(s["healthy"])
    if not fields:
        return rows
    recs = [{f: healthy[f][i] for f in fields} for i in range(s["pages"])]
    past = d.Past(recs[:cases.KNOWN], cases.BATCH, fields)
    known = {f: past.cols[f] for f in fields}

    def score(new, target, **info):
        with_pairs = {x.field: x for x in d.check(past, new)}
        alone = {x.field: x for x in d.check(past, new, pairs=False)}
        for f in [target] if target else fields:
            rows.append({"section": s["section"], "site": s["site"], "field": f, **info,
                         "why": with_pairs[f].reasons[0].measure if with_pairs[f].reasons else "",
                         "others": max((x.score for g, x in with_pairs.items() if g != f), default=-1.0) if target else None,
                         "scrapetruth": with_pairs[f].score, "without field rules": alone[f].score,
                         **{k: round(v, 4) for k, v in simple(known[f], [d.clean(r[f]) for r in new]).items()}})

    for start in range(cases.KNOWN, s["pages"] - cases.BATCH + 1, cases.BATCH):
        new = recs[start:start + cases.BATCH]
        score(new, None, kind="healthy", start=start)
        for f in fields:
            for n, slip in enumerate(s["slips"][f]):
                for share in SHARES:
                    rng = random.Random(f"{s['site']}/{f}/{n}/{start}/{share}")
                    hit = set(rng.sample(range(cases.BATCH), round(share * cases.BATCH)))
                    bad = [{**r, f: slip["values"][start + i]} if i in hit else r for i, r in enumerate(new)]
                    truth = s["truth"][f]
                    wrong = sum(1 for i, r in enumerate(bad) if truth[start + i] and not cases.agrees(r[f], truth[start + i]))
                    if wrong < 0.6 * share * cases.BATCH:      # confirmed against the marked answers
                        continue
                    score(bad, f, kind="fixed" if slip["fixed"] else "varying", share=share, slip=n, start=start,
                          type=cases.majority_type([v for v in healthy[f] if v]))
    return rows


METHODS = ["scrapetruth", "without field rules", "unseen formats", "distribution test",
           "shift in the average", "type and empty check"]


def level(rows, m):
    vals = sorted((r[m] for r in rows if r["kind"] == "healthy"), reverse=True)
    return vals[int(ALLOWED * len(vals))]


def rate(rows, m, lv):
    return sum(r[m] > lv for r in rows) / len(rows) if rows else None


def spread(rows, m, lv, times=1000):
    """95% range from resampling whole sites, because trials from one site are alike."""
    by = {}
    for r in rows:
        c = by.setdefault((r["section"], r["site"]), [0, 0])
        c[0] += r[m] > lv
        c[1] += 1
    by, rng, got = list(by.values()), random.Random(1), []
    for _ in range(times):
        pick = rng.choices(by, k=len(by))
        got.append(sum(a for a, _ in pick) / sum(b for _, b in pick))
    got.sort()
    return [round(got[int(times * .025)], 3), round(got[int(times * .975)], 3)]


def summary(rows, levels):
    out = {"sites": len({(r["section"], r["site"]) for r in rows}),
           "fields": len({(r["section"], r["site"], r["field"]) for r in rows}), "methods": {}}
    well = [r for r in rows if r["kind"] == "healthy"]
    out["healthy batches"] = len(well)
    for m in METHODS:
        e = {"level": levels[m], "false alarms": sum(r[m] > levels[m] for r in well),
             "false alarm rate": round(rate(well, m, levels[m]), 4)}
        for kind in ("varying", "fixed"):
            for sh in SHARES:
                sub = [r for r in rows if r["kind"] == kind and r["share"] == sh]
                e[f"{kind} {sh:.0%}"] = {"trials": len(sub), "found": sum(r[m] > levels[m] for r in sub),
                                         "rate": round(rate(sub, m, levels[m]), 3), "range": spread(sub, m, levels[m])}
        out["methods"][m] = e
    full = [r for r in rows if r["kind"] == "varying" and r["share"] == 1.0]
    out["by type"] = {t: {"trials": len(x := [r for r in full if r["type"] == t]),
                          **{m: sum(r[m] > levels[m] for r in x) for m in METHODS}}
                      for t in sorted({r["type"] for r in full})}
    lv = levels["scrapetruth"]
    out["another field also flagged"] = {"trials": len(full), "count": sum(r["others"] > lv for r in full)}
    return out


if __name__ == "__main__":
    which = sys.argv[1]
    with Pool(4) as pool:
        rows = [r for part in pool.imap(one_site, cases.load(which), chunksize=1) for r in part]
    OUT.mkdir(exist_ok=True)
    if which == "dev":
        levels = {m: round(level(rows, m), 4) for m in METHODS}
    else:
        levels = {m: e["level"] for m, e in json.loads((OUT / "dev.json").read_text())["methods"].items()}
    result = summary(rows, levels)
    (OUT / f"{which}.json").write_text(json.dumps(result, indent=1) + "\n")
    (cases.DATA / f"rows-{which}.json").write_text(json.dumps(rows))
    print({k: v for k, v in result.items() if k != "methods"})
    for m, e in result["methods"].items():
        print(f"{m:22} level {e['level']:<7} false {e['false alarms']:>3}",
              *(f"{k} {e[k]['rate']:.0%}" for k in e if "%" in k))

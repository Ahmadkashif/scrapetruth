"""Compare a new batch of scraped records with a trusted past batch from the same site.

Every measure is a distance between 0 and 1. The same distance is also taken between
slices of the trusted past, which shows how much this site changes when nothing is wrong.
Only the part above that counts. A field's score is the average of its five strongest signs.
"""
from __future__ import annotations

import re
from bisect import bisect_right
from collections import Counter
from dataclasses import dataclass, field

THRESHOLD = 0.2546       # set on the development sites, see scripts/study.py
TOP = 5               # how many of the strongest signs are averaged
GONE = 0.9             # a field this empty has simply stopped working
MIN_KNOWN, MIN_BATCH = 60, 20
_NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")
_WORD = re.compile(r"\w+")


def clean(v) -> str:
    return "" if v is None else " ".join(str(v).split())


def number(v: str):
    m = _NUM.search(v)
    return float(m.group().replace(",", "")) if m else None


def shape(v: str) -> str:
    """'$1,299.00' -> '$9,9.9', 'June 29, 2010' -> 'Aa 9, 9'. Long text keeps its first four words."""
    s = re.sub(r"\d+", "9", " ".join(v.split()[:4]))
    s = re.sub(r"[^\W\d_]+", lambda m: "A" if m[0].isupper() else "Aa" if m[0][0].isupper() else "a", s)
    return s


def ks(a: list[float], b: list[float]) -> float:
    """Largest gap between two cumulative distributions. Needs ten values on each side."""
    if len(a) < 10 or len(b) < 10:
        return 0.0
    a, b = sorted(a), sorted(b)
    return max(abs(bisect_right(a, x) / len(a) - bisect_right(b, x) / len(b)) for x in {*a, *b})


def mix(a: list[str], b: list[str]) -> float:
    """Share of values that would have to change for two lists to have the same make-up."""
    if not a or not b:
        return 0.0
    ca, cb = Counter(a), Counter(b)
    return sum(abs(ca[k] / len(a) - cb[k] / len(b)) for k in {*ca, *cb}) / 2


def unseen(new: list[str], old: list[str]) -> float:
    known = set(old)
    return sum(x not in known for x in new) / len(new) if new else 0.0


def _share(vals, test):
    return [sum(map(test, v)) / len(v) for v in vals]


FIELD_MEASURES = {
    "missing": ("the share of empty values", lambda n, o: abs(n.gap - o.gap)),
    "shape": ("formats never seen before", lambda n, o: unseen(n.shapes, o.shapes)),
    "format mix": ("the mix of formats", lambda n, o: mix(n.shapes, o.shapes)),
    "length": ("the length of the text", lambda n, o: ks(n.lengths, o.lengths)),
    "words": ("the number of words", lambda n, o: ks(n.words, o.words)),
    "digits": ("the share of digits", lambda n, o: ks(n.digits, o.digits)),
    "capitals": ("the share of capitals", lambda n, o: ks(n.capitals, o.capitals)),
    "size": ("the size of the numbers", lambda n, o: ks(n.numbers, o.numbers)),
    "ending": ("how the values end", lambda n, o: mix(n.endings, o.endings)),
    "opening": ("the first word", lambda n, o: mix(n.openings, o.openings)),
    "vocabulary": ("words never seen before", lambda n, o: unseen(n.vocab, o.vocab)),
    "repeats": ("how often values repeat", lambda n, o: abs(n.repeats - o.repeats)),
}

PAIR_MEASURES = {
    "same": ("is the same as", lambda a, b: a == b),
    "inside": ("appears inside", lambda a, b: a != b and a in b),
    "shares a word": ("shares a word with", lambda a, b: bool({*_WORD.findall(a)} & {*_WORD.findall(b)})),
    "not above": ("is not above", lambda a, b: None if (x := number(a)) is None or (y := number(b)) is None
                  else x <= y),
}


class Column:
    """Everything the measures need to know about one list of values."""

    def __init__(self, raw: list[str]):
        vals = [v for v in raw if v]
        self.gap = 1 - len(vals) / len(raw) if raw else 0.0
        self.shapes = [shape(v) for v in vals]
        self.lengths = [len(v) for v in vals]
        self.words = [len(v.split()) for v in vals]
        self.digits = _share(vals, str.isdigit)
        self.capitals = _share(vals, str.isupper)
        self.numbers = [x for v in vals if (x := number(v)) is not None]
        self.endings = [v[-2:] for v in vals]
        self.openings = [v.split()[0].casefold() for v in vals]
        self.vocab = [w for v in vals for w in {*_WORD.findall(v.casefold())}]
        # Repeats depend on how many values there are, so both sides use the same count.
        few = vals[:MIN_BATCH]
        self.repeats = 1 - len(set(few)) / len(few) if few else 0.0


@dataclass
class Reason:
    measure: str
    text: str
    now: float
    usual: float
    other: str | None = None      # the second field, for a rule between two fields

    @property
    def excess(self) -> float:
        return self.now - self.usual


@dataclass
class Finding:
    field: str
    status: str                   # "ok", "suspect" or "cannot tell"
    score: float = 0.0
    reasons: list[Reason] = field(default_factory=list)
    note: str = ""


def slices(n: int, size: int) -> list[range]:
    """Slices of the past, each as long as the new batch and overlapping by half."""
    size = min(size, n // 3)
    step = max(1, size // 2)
    return [range(i, i + size) for i in range(0, n - size + 1, step)]


class Past:
    """A trusted batch, with how much each measure moves inside it."""

    def __init__(self, records: list[dict], batch: int, fields: list[str] | None = None):
        self.n = len(records)
        self.fields = fields or list(dict.fromkeys(k for r in records for k in r))
        self.cols = {f: [clean(r.get(f)) for r in records] for f in self.fields}
        self.full = {f: Column(v) for f, v in self.cols.items()}
        cuts = slices(self.n, batch)
        self.usual = {}
        for f, v in self.cols.items():
            parts = [(Column([v[i] for i in cut]), Column([x for i, x in enumerate(v) if i not in cut])) for cut in cuts]
            for m, (_, dist) in FIELD_MEASURES.items():
                self.usual[f, m] = max(dist(a, b) for a, b in parts)
        self.rules = {}
        for a in self.fields:
            for b in self.fields:
                if a == b:
                    continue
                for m, (_, test) in PAIR_MEASURES.items():
                    if m in ("same", "shares a word") and a > b:
                        continue
                    hits = _hits(self.cols[a], self.cols[b], test)
                    rate = _rate(hits)
                    if rate is None:
                        continue
                    moves = [abs(r - rate) for cut in cuts if (r := _rate([hits[i] for i in cut])) is not None]
                    self.rules[a, b, m] = (rate, max(moves, default=1.0))


def _hits(a, b, test):
    return [test(x.casefold(), y.casefold()) if x and y else None for x, y in zip(a, b)]


def _rate(hits):
    known = [h for h in hits if h is not None]
    return sum(known) / len(known) if len(known) >= 10 else None


def check(known: list[dict] | Past, batch: list[dict], threshold: float = THRESHOLD,
          pairs: bool = True) -> list[Finding]:
    """One finding per field. `known` holds records you trust, `batch` holds the new ones."""
    past = known if isinstance(known, Past) else Past(known, len(batch))
    if past.n < MIN_KNOWN or len(batch) < MIN_BATCH:
        why = f"needs {MIN_KNOWN} trusted and {MIN_BATCH} new records, got {past.n} and {len(batch)}"
        return [Finding(f, "cannot tell", note=why) for f in past.fields]
    cols = {f: [clean(r.get(f)) for r in batch] for f in past.fields}
    reasons: dict[str, list[Reason]] = {}
    for f, v in cols.items():
        new = Column(v)
        reasons[f] = [Reason(m, text, dist(new, past.full[f]), past.usual[f, m])
                      for m, (text, dist) in FIELD_MEASURES.items()]
    own = {f: _score(rs) for f, rs in reasons.items()}
    if pairs:
        for (a, b, m), (rate, moved) in past.rules.items():
            now = _rate(_hits(cols[a], cols[b], PAIR_MEASURES[m][1]))
            if now is None:
                continue
            # A rule involves two fields. Blame the one that also changed on its own.
            r = Reason(m, f"{a} {PAIR_MEASURES[m][0]} {b}: {rate:.0%} before, {now:.0%} now", abs(rate - now), moved)
            for f, g in ((a, b), (b, a)):
                if own[f] >= own[g] or own[g] <= threshold:
                    reasons[f].append(Reason(m, r.text, r.now, r.usual, g))
    out = []
    for f, rs in reasons.items():
        rs.sort(key=lambda r: -r.excess)
        score = _score(rs)
        now_empty = sum(not v for v in cols[f]) / len(batch)
        if now_empty >= GONE and past.full[f].gap <= 0.5:
            gone = next(r for r in rs if r.measure == "missing")
            out.append(Finding(f, "suspect", 1.0, [gone]))      # plain failure, no averaging needed
            continue
        bad = score > threshold
        out.append(Finding(f, "suspect" if bad else "ok", round(score, 4),
                           [r for r in rs[:TOP] if r.excess > 0.1] if bad else []))
    return out


def _score(reasons: list[Reason]) -> float:
    return sum(sorted((max(0.0, r.excess) for r in reasons), reverse=True)[:TOP]) / TOP

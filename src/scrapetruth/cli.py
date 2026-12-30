import argparse
import json
import sys
from pathlib import Path

from . import detect, page
from .read import records


def say(findings, out=print):
    for f in sorted(findings, key=lambda f: -f.score):
        out(f"{f.status.upper():12} {f.field:16} score {f.score:.2f}" + (f"  {f.note}" if f.note else ""))
        for r in f.reasons[:3]:
            out(f"{'':13}{r.text} (moved {r.now:.2f}, usually up to {r.usual:.2f})")


def main(argv=None):
    p = argparse.ArgumentParser(prog="scrapetruth", description="Notice when a scraped field still looks right "
                                "but now holds the wrong thing.")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="compare a new batch with a batch you trust")
    c.add_argument("trusted")
    c.add_argument("new")
    c.add_argument("--fields", help="only these, separated by commas")
    c.add_argument("--level", type=float, default=detect.THRESHOLD, help="score needed to flag a field (default %(default)s)")
    c.add_argument("--json", action="store_true")
    demo = sub.add_parser("demo", help="run the made-up bookshop and write demo/index.html")
    demo.add_argument("--out", default="demo/index.html")
    a = p.parse_args(argv)
    if a.cmd == "demo":
        return page.demo(Path(a.out))
    try:
        old, new = records(a.trusted), records(a.new)
        fields = a.fields.split(",") if a.fields else None
        have = {k for r in old for k in r}
        if fields and (lost := [f for f in fields if f not in have]):
            raise ValueError(f"not in {a.trusted}: {', '.join(lost)}")
        found = detect.check(detect.Past(old, len(new), fields), new, a.level)
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps([{"field": f.field, "status": f.status, "score": f.score, "note": f.note,
                           "reasons": [{"sign": r.text, "moved": round(r.now, 4), "usual": round(r.usual, 4)}
                                       for r in f.reasons]} for f in found], indent=1))
    else:
        say(found)
    if any(f.status == "suspect" for f in found):
        return 1
    return 3 if any(f.status == "cannot tell" for f in found) else 0


if __name__ == "__main__":
    sys.exit(main())

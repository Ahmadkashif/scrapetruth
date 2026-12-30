"""The demo: six deliveries from a made-up bookshop, and the results on real pages."""
import json
import re
from html import escape
from pathlib import Path

from . import detect
from .read import records

ROOT = Path(__file__).resolve().parents[2]
SCENES = [
    ("1-nothing-wrong", "price", "Nothing broke", "Eighty new books, read correctly."),
    ("2-price-is-shipping", "price", "Price picked up the shipping fee", "Still dollars and cents."),
    ("3-price-is-list-price", "price", "Price picked up the crossed-out price", "The shop seems to have ended its sale."),
    ("4-published-is-updated", "published", "Published picked up the page's update date", "Still a valid date."),
    ("5-title-is-author", "title", "Title picked up the author", "Still a few capitalised words."),
    ("6-price-is-ebook-price", "price", "Price picked up the e-book price", "Five percent lower. The hardest one here."),
]


def kind(v):
    if re.fullmatch(r"\$\d[\d,]*\.\d\d", v):
        return "money"
    return "date" if re.fullmatch(r"[A-Z][a-z]{2} \d{1,2}, \d{4}", v) else "text"


def type_check(old, new):
    """What most pipelines do today: nothing empty, and the same type as before."""
    main = max(map(kind, old), key=[kind(v) for v in old].count)
    return all(v and kind(v) == main for v in new)


def bars(reasons):
    out = ""
    for r in reasons[:4]:
        out += (f'<li><span>{escape(r.text)}</span><i style="--now:{r.now:.0%};--usual:{r.usual:.0%}" role="img" '
                f'aria-label="moved {r.now:.2f}, usually up to {r.usual:.2f}"><b></b><u></u></i></li>')
    return f"<ul class=signs>{out}</ul>"


def scene(n, trusted, file, name, title, line):
    new = records(ROOT / "examples" / f"{file}.csv")
    findings = {f.field: f for f in detect.check(trusted, new)}
    f = findings[name]
    old_v, new_v = [r[name] for r in trusted], [r[name] for r in new]
    typed = "passes" if type_check(old_v, new_v) else "fails"
    also = [g for g, x in findings.items() if g != name and x.status == "suspect"]
    bad = f.status == "suspect"
    tags = lambda vs: "".join(f"<span>{escape(v)}</span>" for v in vs[:5])
    body = bars(f.reasons) if bad else "<p class=calm>No field moved more than this shop normally does.</p>"
    if also:
        body += f"<p class=calm>Also flagged, with a lower score: {escape(', '.join(also))}, because a rule links the two.</p>"
    html = f"""<article class="{'bad' if bad else 'good'}">
<header><h3>{escape(title)}</h3><p>{escape(line)}</p></header>
<dl><dt>{escape(name)}, trusted</dt><dd>{tags(old_v)}</dd><dt>{escape(name)}, new</dt><dd class=new>{tags(new_v)}</dd></dl>
<p class=verdict><span>Type check <b>{typed}</b></span><span class=ours>scrapetruth <b>{'flags ' + escape(name) if bad else 'stays quiet'}</b> <small>score {f.score:.2f}, flags above {detect.THRESHOLD:.2f}</small></span></p>
{body}</article>"""
    return html, (title, typed, f, also)


NAMES = {"scrapetruth": "scrapetruth", "unseen formats": "Formats never seen before",
         "distribution test": "Distribution test on length and size", "shift in the average": "Shift in the average",
         "type and empty check": "Type and empty check"}


def results(t):
    rows = ""
    for m, label in NAMES.items():
        e = t["methods"][m]
        full, part = e["varying 100%"], e["varying 50%"]
        rows += (f'<tr class="{"us" if m == "scrapetruth" else ""}"><th scope=row>{label}</th>'
                 f'<td><i style="--v:{full["rate"]}"></i>{full["rate"]:.0%}</td>'
                 f'<td><i style="--v:{part["rate"]}"></i>{part["rate"]:.0%}</td>'
                 f'<td class=n>{e["false alarms"]} of {t["healthy batches"]}</td></tr>')
    return rows


def demo(out: Path):
    trusted = records(ROOT / "examples/trusted.csv")
    test = json.loads((ROOT / "study/test.json").read_text())
    cards = ""
    print("Made-up bookshop, 300 trusted records, 80 new ones each time\n")
    for n, s in enumerate(SCENES, 1):
        html, (title, typed, f, also) = scene(n, trusted, *s)
        cards += html
        print(f"{title:44} type check {typed}   scrapetruth: {f.status} ({f.score:.2f})" + (f", also {', '.join(also)}" if also else ""))
    ours, simple = (test["methods"][m] for m in ("scrapetruth", "unseen formats"))
    a, b = ours["varying 100%"], simple["varying 100%"]
    print(f"\nReal pages, {test['sites']} sites kept aside: found {a['found']} of {a['trials']} slips "
          f"(best simple check {b['found']}), false alarms {ours['false alarms']} of {test['healthy batches']} "
          f"(best simple check {simple['false alarms']})")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(PAGE.replace("@CARDS", cards).replace("@ROWS", results(test)).replace("@SITES", str(test["sites"]))
                   .replace("@TRIALS", str(a["trials"])), encoding="utf-8")
    print(f"wrote {out}")
    return 0


PAGE = """<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>scrapetruth</title><style>
:root{--paper:#eef1ec;--card:#fbfcfa;--ink:#17231d;--soft:#5b6a61;--line:#cbd3cb;--bad:#b8400e;--good:#1f6b4a;--past:#9dafa3}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.5 "Avenir Next",Avenir,"Segoe UI",Ubuntu,sans-serif}
main{max-width:1080px;margin:auto;padding:48px 20px 64px}h1{font-size:clamp(30px,5vw,50px);line-height:1.08;letter-spacing:-.025em;margin:0 0 14px;max-width:17ch}
.lead{max-width:62ch;margin:0 0 36px;font-size:18px;color:var(--soft)}h2{font-size:24px;letter-spacing:-.01em;margin:52px 0 6px}h2+p{margin:0 0 18px;color:var(--soft);max-width:68ch}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}article{background:var(--card);border:1px solid var(--line);border-radius:6px;padding:20px;min-width:0}
h3{margin:0;font-size:18px;line-height:1.3}header p{margin:2px 0 14px;color:var(--soft);font-size:15px}
dl{margin:0;display:grid;gap:4px}dt{font-size:13px;color:var(--soft)}dd{margin:0 0 6px;display:flex;gap:6px;overflow:hidden;-webkit-mask:linear-gradient(90deg,#000 88%,#0000);mask:linear-gradient(90deg,#000 88%,#0000)}
dd span{font:13px/1.2 ui-monospace,"SF Mono",Menlo,"Ubuntu Mono",monospace;white-space:nowrap;padding:6px 9px 6px 16px;background:#e3e9e2;border-radius:3px;clip-path:polygon(8px 0,100% 0,100% 100%,8px 100%,0 50%)}
.bad .new span{background:#f6ddcf;color:#7c2a07}.good .new span{background:#d5e8dc}
.verdict{display:flex;flex-wrap:wrap;gap:4px 22px;margin:12px 0;padding:10px 0;border-block:1px solid var(--line);font-size:15px}.ours b{color:var(--good)}.bad .ours b{color:var(--bad)}small{color:var(--soft);font-size:13px}
.signs{list-style:none;margin:0;padding:0;display:grid;gap:9px;font-size:14px}.signs i{display:block;position:relative;height:9px;background:#e6ebe5;margin-top:3px}
.signs b,.signs u{position:absolute;left:0;top:0;bottom:0}.signs b{width:var(--now);background:var(--bad)}.signs u{width:var(--usual);background:var(--past);border-right:2px solid var(--card)}
.calm{margin:10px 0 0;font-size:14px;color:var(--soft)}.key{display:flex;gap:20px;flex-wrap:wrap;font-size:14px;margin:0 0 14px}.key span:before{content:"";display:inline-block;width:18px;height:9px;margin-right:7px;background:var(--past)}.key .k2:before{background:var(--bad)}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}th,td{text-align:left;padding:10px 14px 10px 0;border-bottom:1px solid var(--line);font-weight:400;vertical-align:middle}thead th{font-size:14px;color:var(--soft)}
td i{display:inline-block;height:12px;width:calc(var(--v)*130px);background:var(--past);margin-right:8px}td{white-space:nowrap}.us th{font-weight:700}.us i{background:var(--good)}
footer{margin-top:28px;color:var(--soft);font-size:14px;max-width:72ch}
@media(max-width:760px){main{padding-top:30px}.grid{grid-template-columns:1fr}.lead{font-size:17px}td i{display:block;margin:0 0 3px;width:calc(var(--v)*70px)}th,td{padding-right:10px;font-size:14px}}
</style><main>
<h1>The label says price. Is it still the price?</h1>
<p class=lead>When a website changes, a scraper can start copying the wrong thing. If the wrong thing has the right type, nothing complains. scrapetruth compares each new batch with one you trust, and with how much the site normally varies.</p>
<h2>Six deliveries from one shop</h2><p>The shop and its books are made up. Each card is a new batch of 80 records, checked against 300 trusted ones.</p>
<p class=key><span>as far as this measure usually moves</span><span class=k2>beyond that, in this batch</span></p>
<section class=grid>@CARDS</section>
<h2>On real pages</h2><p>Saved pages from @SITES websites that were not used while building it. A slip makes the scraper read another real spot on the same page, with a similar type and length. There were @TRIALS batches with a slip, checked against marked answers.</p>
<div class=scroll><table><thead><tr><th>Method<th>Found, every page wrong<th>Found, half the pages wrong<th>False alarms</tr></thead><tbody>@ROWS</tbody></table></div>
<footer>The pages and answers come from SWDE (Hao and others, 2011). None of its text is shown here. The slips are staged, because the saved pages do not include a redesign. When only one page in five is wrong, scrapetruth finds almost none of them.</footer>
</main></html>
"""

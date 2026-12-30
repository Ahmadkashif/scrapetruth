"""After the fact: how many full slips does each method find on the held-out sites
when every method is given the same number of false alarms? Needs data/rows-test.json."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
rows = json.loads((ROOT / "data/rows-test.json").read_text())
methods = json.loads((ROOT / "study/test.json").read_text())["methods"]
well = [r for r in rows if r["kind"] == "healthy"]
full = [r for r in rows if r["kind"] == "varying" and r["share"] == 1.0]
out = {"healthy batches": len(well), "trials": len(full),
       "different slips": len({(r["section"], r["site"], r["field"], r["slip"]) for r in full}), "found": {}}
for allowed in (1, 4, 8):
    out["found"][f"at most {allowed} false"] = {
        m: sum(r[m] > sorted((h[m] for h in well), reverse=True)[allowed] for r in full) for m in methods}
(ROOT / "study/same-alarms.json").write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps(out, indent=1))

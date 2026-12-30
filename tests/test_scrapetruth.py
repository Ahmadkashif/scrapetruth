import csv
import json
import random
from pathlib import Path

import pytest

from scrapetruth import cli, detect
from scrapetruth.read import records

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples"
TRUSTED = EX / "trusted.csv"


@pytest.fixture(scope="module")
def trusted():
    return records(TRUSTED)


def found(old, new, **kw):
    return {f.field: f for f in detect.check(old, new, **kw)}


def suspects(old, new, **kw):
    return {f for f, x in found(old, new, **kw).items() if x.status == "suspect"}


# 1. a wrong field with the right type is flagged, and the right field is named first
@pytest.mark.parametrize("file,field", [
    ("2-price-is-shipping", "price"), ("3-price-is-list-price", "price"), ("4-published-is-updated", "published"),
    ("5-title-is-author", "title"), ("6-price-is-ebook-price", "price")])
def test_wrong_meaning_is_flagged(trusted, file, field):
    got = found(trusted, records(EX / f"{file}.csv"))
    assert got[field].status == "suspect"
    assert max(got.values(), key=lambda f: f.score).field == field
    assert got[field].reasons and all(r.now > r.usual for r in got[field].reasons)


# 2. ordinary change stays quiet
def test_new_healthy_batch_is_quiet(trusted):
    assert suspects(trusted, records(EX / "1-nothing-wrong.csv")) == set()


def test_healthy_splits_are_quiet(trusted):
    noisy = 0
    for seed in range(20):
        rows = trusted[:]
        random.Random(seed).shuffle(rows)
        noisy += bool(suspects(rows[:220], rows[220:]))
    assert noisy == 0


def test_a_site_that_swings_is_given_more_room():
    """The same new batch is fine for a site that swings and wrong for a site that never does."""
    rng = random.Random(3)
    price = lambda lo, hi: {"price": f"${rng.randint(lo, hi)}.00"}
    steady = [price(10, 40) for _ in range(240)]
    swinging = [price(10, 40) if i // 40 % 2 else price(200, 900) for i in range(240)]
    new = [price(200, 900) for _ in range(40)]
    assert found(steady, new)["price"].score > 2 * found(swinging, new)["price"].score
    assert suspects(steady, new) == {"price"} and suspects(swinging, new) == set()


# 3. rules between fields catch what one field alone cannot
def test_swapped_fields_need_a_rule_between_fields():
    rng = random.Random(5)
    rows = []
    for _ in range(300):
        low = rng.randint(100, 900)
        rows.append({"low": str(low), "high": str(min(999, low + rng.randint(1, 60)))})
    new = [{"low": r["high"], "high": r["low"]} for r in rows[240:]]
    alone, both = found(rows[:240], new, pairs=False), found(rows[:240], new)
    assert all(f.score < 0.1 for f in alone.values())
    past = detect.Past(rows[:240], 60)
    rate, moved = past.rules["low", "high", "not above"]
    assert rate == 1 and moved == 0
    assert any(both[f].score > alone[f].score + 0.1 for f in both)


# 4. thin evidence gives "cannot tell", never "ok"
@pytest.mark.parametrize("old,new", [(59, 80), (300, 19), (0, 0)])
def test_too_little_data(trusted, old, new):
    past = detect.Past(trusted[:old], new, list(trusted[0]))
    got = detect.check(past, trusted[:new])
    assert {f.status for f in got} == {"cannot tell"} and all(f.note for f in got)


# 5. files, exit codes and odd input
def test_formats_agree(tmp_path, trusted):
    new = records(EX / "2-price-is-shipping.csv")
    (tmp_path / "a.json").write_text(json.dumps(new))
    (tmp_path / "a.jsonl").write_text("\n".join(map(json.dumps, new)))
    assert records(tmp_path / "a.json") == records(tmp_path / "a.jsonl") == new


def test_exit_codes(tmp_path, capsys):
    new = lambda n: str(EX / f"{n}.csv")
    assert cli.main(["check", str(TRUSTED), new("1-nothing-wrong")]) == 0
    assert cli.main(["check", str(TRUSTED), new("2-price-is-shipping")]) == 1
    capsys.readouterr()
    assert cli.main(["check", str(TRUSTED), new("2-price-is-shipping"), "--json"]) == 1
    out = {f["field"]: f for f in json.loads(capsys.readouterr().out)}
    assert out["price"]["status"] == "suspect" and out["title"]["status"] == "ok"
    assert cli.main(["check", str(TRUSTED), "missing.csv"]) == 2
    assert cli.main(["check", str(TRUSTED), new("1-nothing-wrong"), "--fields", "prise"]) == 2
    (tmp_path / "bad.json").write_text("{")
    assert cli.main(["check", str(TRUSTED), str(tmp_path / "bad.json")]) == 2
    few = tmp_path / "few.csv"
    few.write_text("\n".join(TRUSTED.read_text().splitlines()[:6]))
    assert cli.main(["check", str(TRUSTED), str(few)]) == 3


def test_odd_values_do_not_break_it(trusted):
    new = [{**r, "price": v} for r, v in zip(trusted, [None, "", 12.5, "無料", "1,,2", "\t", "é" * 5000, True] * 10)]
    assert "price" in suspects(trusted, new)
    empty = [{**r, "price": None} for r in trusted[:80]]
    assert found(trusted, empty)["price"].reasons[0].measure == "missing"
    dropped = [{k: v for k, v in r.items() if k != "price"} for r in trusted[:80]]
    assert "price" in found(trusted, dropped)


def test_a_field_empty_everywhere_is_quiet(trusted):
    blank = [{**r, "note": ""} for r in trusted]
    assert found(blank[:220], blank[220:])["note"].status == "ok"


# 6. the published numbers hang together
def test_study_files():
    dev, test = (json.loads((ROOT / f"study/{n}.json").read_text()) for n in ("dev", "test"))
    for m, e in test["methods"].items():
        assert e["level"] == dev["methods"][m]["level"]
        assert dev["methods"][m]["false alarm rate"] <= 0.02
    assert abs(dev["methods"]["scrapetruth"]["level"] - detect.THRESHOLD) < 0.001


def test_demo_page_is_self_contained(tmp_path, capsys):
    assert cli.main(["demo", "--out", str(tmp_path / "x/index.html")]) == 0
    page = (tmp_path / "x/index.html").read_text()
    assert "http" not in page and "<script" not in page and page.count("<article") == 6

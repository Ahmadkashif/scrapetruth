"""Write the made-up bookshop in examples/. Every value is invented. Run once; the files are in the repo."""
import csv
import random
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "examples"
rng = random.Random(21)
FIRST = "Ada Bram Cleo Dov Esme Finn Gita Hugo Ines Joss Kaya Leif Mina Noor Otis Pia Quin Rafe Suri Tove".split()
LAST = "Alder Birch Cobb Dunmore Eastly Farrow Gale Holt Inkwell Jessop Kestrel Lorne Marsh Netley Orchard".split()
ADJ = "Quiet Broken Silver Last Hidden Burning Paper Winter Hollow Crooked Distant Salt Glass Second".split()
NOUN = "Harbour Garden Letter Orchard Machine River Kingdom Map Lantern Season Bridge Archive Island Clock".split()
KIND = {"novel": (8, 19), "cookbook": (18, 40), "travel": (12, 28), "children": (5, 14)}


def book(i, kinds):
    k = rng.choice(kinds)
    lo, hi = KIND[k]
    was = rng.randint(lo, hi) + 0.99
    now = round(was * rng.choice([1, .9, .8, .75, .7]), 2)
    title = rng.choice([f"The {rng.choice(ADJ)} {rng.choice(NOUN)}", f"{rng.choice(NOUN)} of the {rng.choice(ADJ)} {rng.choice(NOUN)}",
                        f"A {rng.choice(ADJ)} {rng.choice(NOUN)}: {rng.choice(['Stories', 'A Novel', 'Notes', 'Recipes'])}"])
    author = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
    day = f"{rng.choice('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split())} {rng.randint(1, 28)}, {rng.randint(2015, 2025)}"
    row = {"url": f"/book/{1000 + i}", "title": title, "author": author, "price": f"${now:.2f}",
           "list_price": f"${was:.2f}", "published": day}
    spare = {"shipping": f"${rng.choice([3.99, 4.99, 5.99])}", "updated": f"Dec {rng.randint(20, 28)}, 2026",
             "ebook": f"${now * .95:.2f}"}
    return row, spare


def save(name, rows):
    with open(OUT / name, "w", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


OUT.mkdir(exist_ok=True)
save("trusted.csv", [book(i, list(KIND))[0] for i in range(300)])
new = [book(300 + i, list(KIND)) for i in range(80)]
save("1-nothing-wrong.csv", [r for r, _ in new])
save("2-price-is-shipping.csv", [{**r, "price": s["shipping"]} for r, s in new])
save("3-price-is-list-price.csv", [{**r, "price": r["list_price"]} for r, _ in new])
save("4-published-is-updated.csv", [{**r, "published": s["updated"]} for r, s in new])
save("5-title-is-author.csv", [{**r, "title": r["author"]} for r, _ in new])
save("6-price-is-ebook-price.csv", [{**r, "price": s["ebook"]} for r, s in new])

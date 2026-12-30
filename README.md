# scrapetruth

When a website changes, a scraper can quietly start copying the wrong thing, such as a shipping fee instead of a price. It is still a valid price, so nothing complains; scrapetruth notices.

It uses fixed rules and statistics. No model is used, and nothing is sent anywhere.

![Six batches from a made-up bookshop, and results on real pages](demo/screenshot.png)

## Quick start

```sh
uv run scrapetruth demo                                  # a made-up bookshop, about a second
uv run scrapetruth check trusted.csv new.csv             # CSV, JSON or JSON lines
uv run scrapetruth check examples/trusted.csv examples/3-price-is-list-price.csv
```

```
SUSPECT      price            score 0.53
             list_price is the same as price: 21% before, 100% now (moved 0.79, usually up to 0.04)
             list_price is not above price: 21% before, 100% now (moved 0.79, usually up to 0.04)
             list_price shares a word with price: 39% before, 100% now (moved 0.61, usually up to 0.06)
SUSPECT      list_price       score 0.41
```

The exit code is 0 when all is well, 1 when a field is suspect, 2 on an error and 3 when there are too few records to tell. It needs at least 60 trusted and 20 new records. `--json` prints everything.

## How it works

1. **Measure each field** in twelve ways: formats, length, digits, size of the numbers, how values end, new words, repeats, empty values and so on.
2. **Learn how fields relate.** For each pair: is one the same as the other, inside it, not above it, or do they share a word, and how often.
3. **Learn what is normal here.** The same measures are taken between slices of the trusted batch. That shows how far each one moves when nothing is wrong.
4. **Score only what goes beyond normal.** A field's score is the average of its five strongest signs. A field that is suddenly empty is always flagged.

## Measured results

The pages come from SWDE, a public set of saved web pages with the right answers marked. I used 300 pages from each of 59 websites with cars, books, cameras, jobs, films and universities. Half the sites were used to build the tool and set each method's alarm level, so that at most 2% of healthy batches raised an alarm. The table shows the other 29 sites.

A slip makes the scraper read **another real spot on the same page**, with a similar type and length: the invoice price for the list price, the director for the title. Each slip was checked against the marked answers. Each batch has 50 pages, compared with 150 trusted ones.

| | Found, every page wrong | Found, half the pages wrong | False alarms |
|---|---|---|---|
| **scrapetruth** | **331 of 366 (90%)** | **255 of 366 (70%)** | 8 of 213 |
| scrapetruth without rules between fields | 322 (88%) | 220 (60%) | 8 of 213 |
| Formats never seen before | 261 (71%) | 66 (18%) | 1 of 213 |
| Distribution test on length and size | 218 (60%) | 15 (4%) | 10 of 213 |
| Shift in the average | 152 (42%) | 118 (32%) | 9 of 213 |
| Type and empty check | 51 (14%) | 40 (11%) | 3 of 213 |

**How to read this**

- The best simple check, "formats never seen before", raised fewer false alarms. With one false alarm allowed for each method, scrapetruth finds 307 and that check 264. I worked this out after seeing the results.
- scrapetruth went over its 2% limit on new sites: 8 of 213 is 3.8%. The eight come from four fields.
- **On prices alone it is no better than simple checks.** It found 15 of 23, the same as the distribution test and the shift in the average.
- When only one page in five is wrong, it finds almost nothing: 7 of 365. The shift in the average finds 77.
- The 366 batches come from 123 different slips on 28 sites, so they are not independent. Resampling whole sites gives a range of 84% to 96% for the 90%.
- Slips to a label with (nearly) the same text on every page are easier and are kept out of the table. It found 719 of 722.

The slips are staged. SWDE holds one copy of each page, not a site before and after a redesign, so the kind and share of real breakages may differ.

After scoring, a test showed that a field that went completely empty was not flagged. I added that rule and scored again. No number changed.

## Limits

- It says "this field changed its meaning", not "this value is wrong". Look at the page before acting.
- A real change can look like a slip. In the made-up shop, 30% off every book is flagged as a suspect price. So is a batch holding only the dearest books.
- A wrong value close to the right one can pass. On one of the sites used for building, other prices on the page sit 2% to 9% under the real one, and 15 of 18 such batches were missed.
- If the trusted batch was already wrong, so is the comparison.
- When a rule between two fields breaks, both may be flagged. The higher score is the better guess.

## Reproduce

```sh
uv sync --group study
uv run python scripts/fetch.py       # 149 MB download, 1.3 GB unpacked
uv run python scripts/extract.py
uv run python scripts/study.py dev && uv run python scripts/study.py test
uv run python scripts/same_alarms.py
uv run pytest
```

The bookshop in `examples/` is synthetic. It shows how the tool works and is not evidence that it does.

Sources and licences: [DATA_LICENSES.md](DATA_LICENSES.md). The code is MIT.

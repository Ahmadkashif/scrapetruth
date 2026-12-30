# scrapetruth: spec

**User:** the person who runs scrapers for prices, listings or research data and who answers for it when a field turns out to have been wrong for weeks.

**Core idea:** compare each new batch with a batch you trust, and judge the difference against how much that site changes when nothing is wrong. Check each field alone, and the rules between fields.

## Acceptance criteria

1. A field that now holds another value of the same type (shipping fee, crossed-out price, update date, author) is flagged, and the broken field gets the highest score.
2. A new batch that was read correctly stays quiet. A site that swings a lot is given more room than a steady one.
3. Rules between fields are learned from the trusted batch without setup, such as "price is not above list price", and a broken rule raises the score.
4. With too few records the answer is "cannot tell", never "ok".
5. It reads CSV, JSON and JSON lines, copes with empty and odd values, flags a field that went empty, and has clear exit codes.
6. It is scored on real pages against marked answers, on websites not used while building it, next to four simpler checks held to the same false alarm limit.

## Out of scope

Scraping, repairing selectors, comparing several websites, finding single wrong records, and deciding whether the trusted batch was right in the first place.

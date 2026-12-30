# Status: done

- Tests: `18 passed` (`uv run pytest`, from a clean copy)
- Demo: `uv run scrapetruth demo`, about a second, offline, writes `demo/index.html`

| Criterion | Evidence |
|---|---|
| 1 Wrong meaning, right type | `test_wrong_meaning_is_flagged` (5 cases) |
| 2 Quiet when healthy, more room for a swinging site | `test_new_healthy_batch_is_quiet`, `test_healthy_splits_are_quiet`, `test_a_site_that_swings_is_given_more_room` |
| 3 Rules between fields | `test_swapped_fields_need_a_rule_between_fields` |
| 4 Cannot tell | `test_too_little_data` |
| 5 Files, odd values, exit codes | `test_formats_agree`, `test_exit_codes`, `test_odd_values_do_not_break_it` |
| 6 Scored on sites kept aside | `study/test.json`: 331 of 366 found, best simple check 261. False alarms 8 of 213, best simple check 1 |

## Known gaps

- The slips are staged on real pages. No public set of before and after redesigns was used.
- No better than simple checks on prices alone (15 of 23), and almost blind when one page in five is wrong.
- A real shop-wide sale is flagged.
- `study/frozen.sha256` holds the files as published. The rule for fields that go empty was added after the first scoring, and no number changed.

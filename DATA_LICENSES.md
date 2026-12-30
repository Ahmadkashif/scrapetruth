# Data licences

The MIT licence in this repo covers the code and the made-up bookshop in `examples/`.

## SWDE (Structured Web Data Extraction dataset)

- Made by Qiang Hao, Rui Cai, Yanwei Pang and Lei Zhang: "From One Tree to a Forest: a Unified Solution for Structured Web Data Extraction", SIGIR 2011.
- Original home: http://swde.codeplex.com, now closed. Read on 2026-12-31 in the [Web Archive](http://web.archive.org/web/20140702194931/http://swde.codeplex.com:80/).
- **Licence: Microsoft Reciprocal License (Ms-RL).** It is in `license/license.json` inside the [archived original project](http://web.archive.org/web/20210630013015/https://codeplexarchive.blob.core.windows.net/archive/projects/swde/swde.zip), read on 2026-12-31. It grants "a non-exclusive, worldwide, royalty-free copyright license to reproduce its contribution, prepare derivative works of its contribution, and distribute its contribution". Anyone who passes on the files must do so "only under this license".
- Some copies on Hugging Face say Apache 2.0 or give no licence. This project goes by the original.
- The saved pages belong to the websites they came from. The dataset's licence may not cover them.
- **In this repo: no page, no value from a page and no marked answer.** Only counts and rates, in `study/`.
- Fetched 2026-12-31 with `scripts/fetch.py` from https://huggingface.co/datasets/abdo-Mansour/SWDE at commit `ad3c9e9201a13fb0306fd83cd72e236ca7898505`, because the Web Archive copy downloads very slowly. The archives are checked by SHA-256. The numbers of car, book, camera, job, film and university pages match the original home page. The files were not compared one by one with the original.
- Not used: the restaurant section, and the basketball player section because it describes real people.

## Made-up bookshop

- `examples/` is written by `scripts/make_examples.py`. Every title, author, price and date is invented.

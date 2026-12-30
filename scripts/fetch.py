"""Download the SWDE pages and answers into data/ (git-ignored) and unpack the first 300 pages per site.

usage: fetch.py [section ...]
"""
import hashlib
import sys
import urllib.request
from pathlib import Path

import py7zr

BASE = ("https://huggingface.co/datasets/abdo-Mansour/SWDE/resolve/"
        "ad3c9e9201a13fb0306fd83cd72e236ca7898505/")
SHA = {
    "auto": "43494053906dde1ac44c72d30ecdc66aea060b2c02daed3379c88e382f2e79f5",
    "book": "34899c1f7f44b6858c8d1a24924b4b16cf9d9dd85a41a0c30de0315c04569c1f",
    "camera": "549f29713295cff31d0ccaa1420d80efc9c6470affea983770a8db47f149f913",
    "job": "0a0c8e4fabbc7150cf7313acba2386721d9e3011655e0cac79d6140b8acee408",
    "movie": "1323f66fd1d7fcc13d03137fdb6ccbd9faf1e05e882b880981b203fd90d4153f",
    "university": "acc7b3df25fc06accadbf1a04108f8edaa8eaecaf0d26b2da8b3276d0fe91ad2",
}
PAGES = 300
DATA = Path(__file__).resolve().parent.parent / "data"


def get(url, path):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(url, headers={"User-Agent": "generic-client"})
        with urllib.request.urlopen(req, timeout=120) as r:
            path.write_bytes(r.read())


for section in sys.argv[1:] or SHA:
    archive = DATA / f"{section}.7z"
    get(f"{BASE}files/{section}.7z", archive)
    get(f"{BASE}data/{section}-00000-of-00001.parquet", DATA / "gt" / f"{section}.parquet")
    if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA[section]:
        sys.exit(f"{archive} is not the file this study used")
    with py7zr.SevenZipFile(archive) as z:
        want = [n for n in z.getnames() if n.endswith(".htm") and int(n[-8:-4]) < PAGES]
        z.extract(path=DATA / "pages", targets=want)
    print(section, len(want), "pages")

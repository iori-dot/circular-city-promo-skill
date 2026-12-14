#!/usr/bin/env python3
"""Download free OFL Chinese theatrical-anime and editorial fonts on demand."""
from __future__ import annotations

import argparse
import urllib.request
from pathlib import Path

FONTS = {
    "MaShanZheng-Regular.ttf": "https://github.com/google/fonts/raw/main/ofl/mashanzheng/MaShanZheng-Regular.ttf",
    "ZCOOLXiaoWei-Regular.ttf": "https://github.com/google/fonts/raw/main/ofl/zcoolxiaowei/ZCOOLXiaoWei-Regular.ttf",
    "LXGWWenKai-Medium.ttf": "https://github.com/lxgw/LxgwWenKai/releases/latest/download/LXGWWenKai-Medium.ttf",
}


def main():
    ap = argparse.ArgumentParser(description="Download free OFL Chinese fonts for circular city promos")
    ap.add_argument("--out-dir", type=Path, default=Path("fonts"))
    ap.add_argument("--only", nargs="*", choices=list(FONTS.keys()), default=None)
    args = ap.parse_args()

    out = args.out_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)
    targets = args.only or list(FONTS.keys())

    for name in targets:
        dest = out / name
        if dest.is_file() and dest.stat().st_size > 100_000:
            print(f"[skip] {dest} already exists ({dest.stat().st_size // 1024} KB)")
            continue
        url = FONTS[name]
        print(f"[download] {name} <- {url}")
        req = urllib.request.Request(url, headers={"User-Agent": "circular-city-promo-skill/1.0"})
        with urllib.request.urlopen(req, timeout=45) as resp:
            dest.write_bytes(resp.read())
        print(f"  saved {dest.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()

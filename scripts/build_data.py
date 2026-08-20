#!/usr/bin/env python3
"""JPOの市区郡別書店数CSVから、index.html埋め込み用のデータを再生成する。

使い方:
    python3 scripts/build_data.py           # data.json生成 + index.htmlへ注入
    python3 scripts/build_data.py --dry     # data.jsonの生成のみ

前提:
- data/bookstore_counts_long.csv
  列: 県コード,都道府県名,地区コード,市区郡名,行政区再編,年度,書店数,前年差
- index.html 内に <script id="d" type="application/json">...</script> が存在すること

データ更新時: CSVを差し替えてこのスクリプトを実行するだけ。
年度範囲が変わる場合は YEARS と index.html 側のYEARS定数を合わせること。
"""
import csv
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
YEARS = list(range(2017, 2026))  # index.html の YEARS と一致させる


def build() -> str:
    rows = defaultdict(dict)
    reorg: dict[tuple, str] = {}
    with (ROOT / "data" / "bookstore_counts_long.csv").open(encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            y = int(r["年度"])
            if y not in YEARS:
                continue
            key = (r["都道府県名"], r["市区郡名"])
            rows[key][y] = int(float(r["書店数"] or 0))
            if r.get("行政区再編"):
                reorg[key] = r["行政区再編"]

    recs = []
    for (pref, city), yv in rows.items():
        rec = {"p": pref, "c": city, "v": [yv.get(y, 0) for y in YEARS]}
        if (pref, city) in reorg:
            rec["r"] = reorg[(pref, city)]
        recs.append(rec)

    data = json.dumps(recs, ensure_ascii=False, separators=(",", ":"))
    (ROOT / "data" / "data.json").write_text(data, encoding="utf-8")
    print(f"data.json: {len(recs)} records, {len(data)//1024} KB")
    return data


def inject(data: str) -> None:
    html_path = ROOT / "index.html"
    html = html_path.read_text(encoding="utf-8")
    new_html, n = re.subn(
        r'(<script id="d" type="application/json">).*?(</script>)',
        lambda m: m.group(1) + data + m.group(2),
        html,
        flags=re.S,
    )
    if n != 1:
        raise SystemExit(f"expected exactly 1 data block in index.html, found {n}")
    html_path.write_text(new_html, encoding="utf-8")
    print("index.html: data injected")


if __name__ == "__main__":
    d = build()
    if "--dry" not in sys.argv:
        inject(d)

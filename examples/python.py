#!/usr/bin/env python3
"""Run the K-beauty Actors from Python with the standard library only.

    APIFY_TOKEN=... python3 examples/python.py

Writes hwahae_margin.csv and prints the products priced furthest above the global shelf.
"""
import csv
import json
import os
import urllib.request

TOKEN = os.environ.get("APIFY_TOKEN")
if not TOKEN:
    raise SystemExit("set APIFY_TOKEN first (https://console.apify.com/account/integrations)")

BASE = "https://api.apify.com/v2/acts/{actor}/run-sync-get-dataset-items?token={token}"


def run_sync(actor: str, payload: dict) -> list[dict]:
    url = BASE.format(actor=actor, token=TOKEN)
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "User-Agent": "kbeauty-market-mcp/1.0"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=300) as res:
        return json.loads(res.read().decode())


korea = run_sync(
    "seoul_data_lab~kbeauty-margin-trend-intel",
    {
        "rankings": ["trending", "shopping"],
        "maxProducts": 100,
        "includeGlobalComparison": True,
        "globalRetailers": ["stylekorean", "roseroseshop", "sokoglam", "pureseoul", "yeppo"],
        "minMatchConfidence": "medium",
    },
)

japan = run_sync(
    "seoul_data_lab~cosme-japan-kbeauty-monitor",
    {"categories": ["skincare", "serum", "sheet_mask"], "kbeautyOnly": True, "maxProducts": 100},
)

matched = sorted((r for r in korea if r.get("marginGapPct") is not None), key=lambda r: -r["marginGapPct"])
print(f"Hwahae rows: {len(korea)} · matched with a global price: {len(matched)}")
for r in matched[:10]:
    print(
        f"{r['marginGapPct']:+6.1f}%  {r['brand']:<10} {r['productNameKr'][:28]:<30} "
        f"KRW {r['krPriceKrw']:,} vs ${r['globalPriceUsd']} at {r['globalRetailer']} "
        f"({r['matchConfidence']})"
    )

print(f"\n@cosme rows: {len(japan)}")
for r in japan[:5]:
    print(f"#{r['rank']} {r['brand']} {r['productName']} — ¥{r['priceJpy']:,} ({r['rating']}/7, {r['reviewCount']} reviews)")

cols = [
    "brand", "productNameKr", "productNameEn", "capacity", "krPriceKrw", "krPriceUsd",
    "globalPriceUsd", "globalRetailer", "marginGapPct", "pricePerUnitKrw", "pricePerUnitLabel",
    "rank", "reviewCount", "reviewRating", "matchConfidence", "productUrl", "globalProductUrl",
]
with open("hwahae_margin.csv", "w", newline="", encoding="utf-8-sig") as fh:
    writer = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(matched)
print("\nwrote hwahae_margin.csv")

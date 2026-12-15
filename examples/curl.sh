#!/usr/bin/env bash
# Run both K-beauty Actors synchronously and save the rows.
#   APIFY_TOKEN=... ./examples/curl.sh
set -euo pipefail

: "${APIFY_TOKEN:?set APIFY_TOKEN first (https://console.apify.com/account/integrations)}"

OUTDIR="${1:-.}"

echo "→ Korean side: Hwahae rankings + global USD + margin gap"
curl -s "https://api.apify.com/v2/acts/seoul_data_lab~kbeauty-margin-trend-intel/run-sync-get-dataset-items?token=${APIFY_TOKEN}" \
  -H 'Content-Type: application/json' \
  -d '{
        "rankings": ["trending", "shopping"],
        "maxProducts": 100,
        "includeGlobalComparison": true,
        "globalRetailers": ["stylekorean", "roseroseshop", "sokoglam", "pureseoul", "yeppo"],
        "minMatchConfidence": "medium"
      }' \
  -o "${OUTDIR}/hwahae_margin.json"

echo "→ Korea Pulse: KOSPI/KOSDAQ, USD/KRW, kimchi premium, shopping ranks, suggestions"
curl -s "https://api.apify.com/v2/acts/seoul_data_lab~korea-pulse-mcp/run-sync-get-dataset-items?token=${APIFY_TOKEN}" \
  -H 'Content-Type: application/json' \
  -d '{
        "tool": "full_snapshot",
        "assets": ["BTC", "ETH"],
        "categories": ["beauty", "food"],
        "keywords": ["선크림"],
        "lookbackDays": 7
      }' \
  -o "${OUTDIR}/korea_pulse.json"

echo "→ Japan side: @cosme bestsellers + JPY price + review score"
curl -s "https://api.apify.com/v2/acts/seoul_data_lab~cosme-japan-kbeauty-monitor/run-sync-get-dataset-items?token=${APIFY_TOKEN}" \
  -H 'Content-Type: application/json' \
  -d '{
        "categories": ["skincare", "serum", "sheet_mask"],
        "kbeautyOnly": true,
        "sortBy": "bestseller",
        "maxProducts": 100
      }' \
  -o "${OUTDIR}/cosme_japan.json"

python3 - "${OUTDIR}" <<'PY'
import json, sys, pathlib
out = pathlib.Path(sys.argv[1])
for name in ("hwahae_margin.json", "cosme_japan.json", "korea_pulse.json"):
    rows = json.loads((out / name).read_text() or "[]")
    print(f"{name}: {len(rows)} rows")
    if name == "hwahae_margin.json":
        rows = [r for r in rows if r.get("marginGapPct") is not None]
        rows.sort(key=lambda r: -r["marginGapPct"])
        print(f"  matched with a global price: {len(rows)}")
        for r in rows[:5]:
            print(f"  {r['marginGapPct']:+6.1f}%  {r['brand']:<10} {r['productNameKr'][:28]:<30} KRW {r['krPriceKrw']:,} vs ${r['globalPriceUsd']} ({r['globalRetailer']})")
    if name == "korea_pulse.json":
        for r in rows:
            if r.get("recordType") in ("index", "kimchi_premium", "fx_rate"):
                print("  " + json.dumps({k: r.get(k) for k in list(r)[:6]}, ensure_ascii=False))
PY

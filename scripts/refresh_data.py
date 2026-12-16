#!/usr/bin/env python3
"""Refresh the public sample data in this repository from the three Apify Actors.

Used by .github/workflows/weekly-refresh.yml. Standard library only.

Environment:
  APIFY_TOKEN   Apify API token (set as a GitHub Actions repository secret)

Outputs (overwritten only after every required Actor run succeeds):
  data/latest_margin_rows.json
  data/latest_cosme_rows.json
  data/latest_korea_pulse_rows.json
  data/top_margin_gap.csv
  data/sample_margin_row.json
  data/sample_cosme_row.json
  data/sample_korea_pulse_rows.json
  data/refresh_status.json
  README.md  (auto-refresh note between AUTO_REFRESH markers)
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
API = "https://api.apify.com/v2"

ACTORS = {
    "margin": "seoul_data_lab~kbeauty-margin-trend-intel",
    "cosme": "seoul_data_lab~cosme-japan-kbeauty-monitor",
    "pulse": "seoul_data_lab~korea-pulse-mcp",
}

MARGIN_FIELDS = [
    "brand", "brandKr", "capacity", "fetchedAt", "fxSource", "fxUsdKrw",
    "globalCandidatesConsidered", "globalPriceUsd", "globalProductTitle",
    "globalProductUrl", "globalRetailer", "imageUrl", "isNewEntry",
    "krDiscountPct", "krListPriceKrw", "krPriceKrw", "krPriceUsd",
    "marginGapPct", "matchConfidence", "pricePerUnitKrw", "pricePerUnitLabel",
    "pricePerUnitUsd", "productNameEn", "productNameKr", "productUrl", "rank",
    "rankDelta", "ranking", "rankingUpdatedAt", "reviewCount", "reviewRating",
    "snapshotDate", "source", "unitCount", "unitType",
]

README_START = "<!-- AUTO_REFRESH_START -->"
README_END = "<!-- AUTO_REFRESH_END -->"


def api_json(method: str, path: str, token: str, body: dict | None = None, timeout: int = 90):
    url = API + path
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, method=method, data=data)
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Accept", "application/json")
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", "replace")
        raise RuntimeError(f"Apify API {method} {path} failed: HTTP {exc.code}: {raw[:500]}") from None


def run_actor(token: str, actor: str, actor_input: dict, *, max_wait_s: int = 1200) -> tuple[list[dict], dict]:
    run = api_json("POST", f"/acts/{actor}/runs", token, actor_input)["data"]
    run_id = run["id"]
    dataset_id = run["defaultDatasetId"]
    deadline = time.time() + max_wait_s
    while True:
        status = run.get("status")
        if status in ("SUCCEEDED", "FAILED", "ABORTED", "TIMED-OUT"):
            break
        if time.time() > deadline:
            raise RuntimeError(f"Actor {actor} run {run_id} did not finish in {max_wait_s}s (status {status})")
        time.sleep(5)
        run = api_json("GET", f"/actor-runs/{run_id}", token)["data"]

    if run.get("status") != "SUCCEEDED":
        detail = run.get("statusMessage") or run.get("exitCode") or run.get("status")
        raise RuntimeError(f"Actor {actor} run {run_id} ended as {run.get('status')}: {detail}")

    raw = api_json("GET", f"/datasets/{dataset_id}/items?clean=true&format=json", token, timeout=180)
    rows = raw if isinstance(raw, list) else []
    meta = {
        "actor": actor,
        "runId": run_id,
        "datasetId": dataset_id,
        "status": run.get("status"),
        "startedAt": run.get("startedAt"),
        "finishedAt": run.get("finishedAt"),
        "usageTotalUsd": run.get("usageTotalUsd"),
        "rows": len(rows),
    }
    return rows, meta


def as_float(value):
    try:
        if value is None or value == "":
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def clean_row(row: dict) -> dict:
    return {k.replace("\ufeff", "").strip().strip('"'): v for k, v in row.items()}


def match_margin_row(rows: list[dict]) -> list[dict]:
    matched = []
    for raw in rows:
        row = clean_row(raw)
        gap = as_float(row.get("marginGapPct"))
        if gap is None:
            continue
        row["marginGapPct"] = gap
        matched.append(row)
    matched.sort(key=lambda r: (-(as_float(r.get("marginGapPct")) or -1e9), str(r.get("brand", "")), str(r.get("productNameKr", ""))))
    return matched


def pick_cosme_row(rows: list[dict]) -> dict:
    if not rows:
        return {}
    top = [r for r in rows if "k-beauty top" in str(r.get("rankScope", "")).lower()]
    pool = top or rows
    pool = sorted(pool, key=lambda r: (r.get("rank") if isinstance(r.get("rank"), int) else 10**9, str(r.get("brand", ""))))
    return pool[0]


def pick_pulse_rows(rows: list[dict]) -> list[dict]:
    by_type: dict[str, list[dict]] = {}
    for r in rows:
        by_type.setdefault(str(r.get("recordType")), []).append(r)

    picked: list[dict] = []
    idx = by_type.get("index", [])
    kospi = next((r for r in idx if str(r.get("ticker", "")).upper() == "KOSPI"), None)
    if kospi or idx:
        picked.append(kospi or idx[0])

    fx = by_type.get("fx_rate", [])
    usd_krw = next((r for r in fx if str(r.get("pair", "")).upper() == "USD/KRW"), None)
    if usd_krw or fx:
        picked.append(usd_krw or fx[0])

    kp = by_type.get("kimchi_premium", [])
    btc = next((r for r in kp if str(r.get("asset", "")).upper() == "BTC"), None)
    if btc or kp:
        picked.append(btc or kp[0])

    trends = by_type.get("shopping_trend", [])
    beauty = next((r for r in trends if r.get("categoryKey") == "beauty" and r.get("rank") == 1), None)
    first_trend = beauty or next((r for r in sorted(trends, key=lambda x: x.get("rank") or 10**9) if r.get("rank") == 1), None)
    if first_trend or trends:
        picked.append(first_trend or trends[0])

    sugg = by_type.get("keyword_suggestion", [])
    naver = next((r for r in sugg if r.get("engine") == "naver" and (r.get("position") or 10**9) == 1), None)
    if naver or sugg:
        picked.append(naver or sugg[0])

    return picked


def build_readme_block(status: dict) -> str:
    counts = status["counts"]
    stamp = status["refreshed_at"]
    snapshot = status.get("snapshot_date") or "unknown"
    return (
        f"{README_START}\n"
        f"> **Data refresh:** last automated refresh **{stamp}** · snapshot **{snapshot}** · "
        f"margin rows **{counts['margin_total']}** (**{counts['margin_matched']}** matched with a global price) · "
        f"@cosme rows **{counts['cosme_total']}** · Korea Pulse rows **{counts['korea_pulse_total']}**. "
        f"See [`data/refresh_status.json`](data/refresh_status.json). "
        f"Refreshed weekly by GitHub Actions (Mondays 06:00 UTC).\n"
        f"{README_END}"
    )


def update_readme(text: str, block: str) -> str:
    if README_START in text and README_END in text:
        before, rest = text.split(README_START, 1)
        _, after = rest.split(README_END, 1)
        return before + block + after
    if README_START in text or README_END in text:
        raise RuntimeError("README has only one AUTO_REFRESH marker; fix the markers before refreshing")
    lines = text.splitlines(keepends=True)
    for i, line in enumerate(lines):
        if line.startswith("No login, no browser, no proxy"):
            insert_at = i + 2 if i + 1 < len(lines) and not lines[i + 1].strip() else i + 1
            lines[insert_at:insert_at] = ["\n", block + "\n"]
            return "".join(lines)
    return block + "\n\n" + text


def atomic_write(path: pathlib.Path, content: str) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(content, encoding="utf-8")
    tmp.replace(path)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-products", type=int, default=100, help="Product rows per K-beauty Actor run")
    parser.add_argument("--skip-korea-pulse", action="store_true", help="Refresh only the two K-beauty Actors")
    parser.add_argument("--dry-run", action="store_true", help="Call the Actors and validate, but write no files")
    args = parser.parse_args()

    token = os.environ.get("APIFY_TOKEN", "").strip()
    if not token:
        print("APIFY_TOKEN is empty. Set the repository secret APIFY_TOKEN or export it locally.", file=sys.stderr)
        return 2

    max_products = max(10, min(int(args.max_products), 100))
    margin_input = {
        "rankings": ["trending", "shopping"],
        "maxProducts": max_products,
        "includeGlobalComparison": True,
        "globalRetailers": ["stylekorean", "roseroseshop", "sokoglam", "pureseoul", "yeppo"],
        "minMatchConfidence": "medium",
    }
    cosme_input = {
        "categories": ["skincare", "serum", "sheet_mask"],
        "kbeautyOnly": True,
        "sortBy": "bestseller",
        "maxProducts": max_products,
    }
    pulse_input = {
        "tool": "full_snapshot",
        "assets": ["BTC", "ETH"],
        "categories": ["fashion_apparel", "beauty", "food"],
        "keywords": ["선크림"],
        "lookbackDays": 7,
    }

    run_meta = []
    print(f"Running {ACTORS['margin']} (maxProducts={max_products})...", flush=True)
    margin_rows, meta = run_actor(token, ACTORS["margin"], margin_input)
    run_meta.append(meta)
    print(f"  {len(margin_rows)} rows, run {meta['runId']}", flush=True)

    print(f"Running {ACTORS['cosme']} (maxProducts={max_products})...", flush=True)
    cosme_rows, meta = run_actor(token, ACTORS["cosme"], cosme_input)
    run_meta.append(meta)
    print(f"  {len(cosme_rows)} rows, run {meta['runId']}", flush=True)

    pulse_rows: list[dict] = []
    if not args.skip_korea_pulse:
        print(f"Running {ACTORS['pulse']} (full_snapshot)...", flush=True)
        pulse_rows, meta = run_actor(token, ACTORS["pulse"], pulse_input)
        run_meta.append(meta)
        print(f"  {len(pulse_rows)} rows, run {meta['runId']}", flush=True)

    matched = match_margin_row(margin_rows)
    if not margin_rows or not matched:
        raise RuntimeError("Margin Actor returned no matched rows; refusing to overwrite existing data")
    if not cosme_rows:
        raise RuntimeError("@cosme Actor returned no rows; refusing to overwrite existing data")
    if not args.skip_korea_pulse and not pulse_rows:
        raise RuntimeError("Korea Pulse Actor returned no rows; refusing to overwrite existing data")

    top = matched[:15]
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    snapshot_candidates = [str(r.get("snapshotDate")) for r in margin_rows + cosme_rows if r.get("snapshotDate")]
    snapshot_date = max(snapshot_candidates) if snapshot_candidates else now[:10]

    status = {
        "refreshed_at": now,
        "schedule": "Weekly - Mondays 06:00 UTC via GitHub Actions",
        "snapshot_date": snapshot_date,
        "counts": {
            "margin_total": len(margin_rows),
            "margin_matched": len(matched),
            "margin_top_rows": len(top),
            "cosme_total": len(cosme_rows),
            "korea_pulse_total": len(pulse_rows),
        },
        "actor_runs": run_meta,
    }

    outputs: dict[pathlib.Path, str] = {}
    outputs[DATA / "latest_margin_rows.json"] = json.dumps(margin_rows, ensure_ascii=False, indent=2) + "\n"
    outputs[DATA / "latest_cosme_rows.json"] = json.dumps(cosme_rows, ensure_ascii=False, indent=2) + "\n"
    if not args.skip_korea_pulse:
        outputs[DATA / "latest_korea_pulse_rows.json"] = json.dumps(pulse_rows, ensure_ascii=False, indent=2) + "\n"

    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=MARGIN_FIELDS, extrasaction="ignore", lineterminator="\r\n")
    writer.writeheader()
    for row in top:
        writer.writerow({k: ("" if row.get(k) is None else row.get(k)) for k in MARGIN_FIELDS})
    outputs[DATA / "top_margin_gap.csv"] = buf.getvalue()

    outputs[DATA / "sample_margin_row.json"] = json.dumps(top[0], ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    outputs[DATA / "sample_cosme_row.json"] = json.dumps(pick_cosme_row(cosme_rows), ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if not args.skip_korea_pulse:
        outputs[DATA / "sample_korea_pulse_rows.json"] = json.dumps(pick_pulse_rows(pulse_rows), ensure_ascii=False, indent=2) + "\n"
    outputs[DATA / "refresh_status.json"] = json.dumps(status, ensure_ascii=False, indent=2) + "\n"

    readme_path = ROOT / "README.md"
    readme_text = readme_path.read_text(encoding="utf-8")
    outputs[readme_path] = update_readme(readme_text, build_readme_block(status))

    if args.dry_run:
        print("Dry run: validated data, no files written.")
    else:
        for path, content in outputs.items():
            atomic_write(path, content)
        print(f"Wrote {len(outputs)} files. Top margin gap: {top[0].get('brand')} {top[0].get('productNameKr')} {top[0].get('marginGapPct')}%")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:  # clear failure for the Actions log, no traceback noise with env data
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)

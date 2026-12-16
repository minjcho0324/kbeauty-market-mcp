# Korean market data MCP — K-Beauty margin intel & Korea Pulse

**Three Apify Actors that turn Korean market signals into JSON for AI agents, n8n, Make, Zapier and any HTTP client.**

| # | Actor | What it answers |
|---|---|---|
| 1 | [`kbeauty-margin-trend-intel`](https://apify.com/seoul_data_lab/kbeauty-margin-trend-intel) | *Which K-beauty products on the Hwahae ranking are priced highest above the US/EU shelf?* |
| 2 | [`cosme-japan-kbeauty-monitor`](https://apify.com/seoul_data_lab/cosme-japan-kbeauty-monitor) | *What is a K-beauty SKU ranked, priced and reviewed at on Japan's @cosme?* |
| 3 | [`korea-pulse-mcp`](https://apify.com/seoul_data_lab/korea-pulse-mcp) | *What is happening in Korea right now — KOSPI/KOSDAQ, USD/KRW, kimchi premium, what Korea is shopping for, what Korea is typing?* |

No login, no browser, no proxy, no account on the source sites. Public pages and public endpoints only.

<!-- AUTO_REFRESH_START -->
> **Data refresh:** last automated refresh **2026-12-16T23:19:30+00:00** · snapshot **2026-12-17** · margin rows **86** (**15** matched with a global price) · @cosme rows **94** · Korea Pulse rows **85**. See [`data/refresh_status.json`](data/refresh_status.json). Refreshed weekly by GitHub Actions (Mondays 06:00 UTC).
<!-- AUTO_REFRESH_END -->

```
Hwahae ranking ──┐
(rank, KRW,      ├──► marginGapPct ──┐
 reviews, size)  │   (global vs KR)  │
5 global stores ─┘                   ├──► MCP · API · n8n · Make · Zapier ──► agent, sheet, alert
@cosme (Japan) ─────► JPY price, rank, review score ─┘
Korea Pulse ────────► KOSPI, USD/KRW, kimchi premium, Naver shopping ranks, autocomplete
```

---

## The three Actors

| | 1 · Korea (K-beauty) | 2 · Japan (@cosme) | 3 · Korea Pulse |
|---|---|---|---|
| Actor | `seoul_data_lab/kbeauty-margin-trend-intel` | `seoul_data_lab/cosme-japan-kbeauty-monitor` | `seoul_data_lab/korea-pulse-mcp` |
| Actor ID | `GakPOlPxqKkYOR3x0` | `glsZmrY5zgJ4hG41V` | `PybIkSm04CeFpIDsj` |
| Source | Hwahae (화해) rankings + StyleKorean, RoseRoseShop, SokoGlam, Pure Seoul, Yeppo | @cosme (アットコスメ) SHOPPING, category + K-beauty rankings | Naver Stock mobile API, Upbit + Bithumb + OKX, open.er-api.com, Naver DataLab Shopping Insight, Naver autocomplete + Google Suggest |
| Returns | rank, rank movement, KRW price, review count/rating, size, **USD price on 5 global stores**, **`marginGapPct`**, price per 10ml/10g/sheet, live FX | bestseller position, @cosme review rank, K-beauty top-list rank, **JPY price**, review score (/7), review count, Best Cosme flag, unit price | `index` (KOSPI/KOSDAQ), `fx_rate`, `kimchi_premium` per asset, `market_leader`, `stock_quote`, `shopping_trend` (rank of a keyword per Naver category), `keyword_suggestion`, plus a `SUMMARY` key-value record |
| Price | **$2.50 / 1,000 product records** | **$2.50 / 1,000 product records** | **$2.50 / 1,000 data records** |
| Default run | 100 rows ≈ 1 min | 100 rows ≈ 1 min | `market_pulse`, a few rows in seconds; `full_snapshot` ≈ 243 rows |

`marginGapPct = (globalPriceUsd − krPriceUsd) / krPriceUsd × 100`
Positive = the product is **more expensive outside Korea** (sourcing in Korea has room);
negative = the overseas shelf is **already below** the Korean price (no margin in a straight resale).

---

## Quick start — MCP

Nothing to host: the Actors are MCP tools through Apify's MCP server.

**Claude Desktop / Cursor / VS Code** — add to `mcp.json` (copy of [`mcp.json`](mcp.json) in this repo):

```json
{
  "mcpServers": {
    "korean-market": {
      "command": "npx",
      "args": [
        "-y", "@apify/actors-mcp-server",
        "--actors",
        "seoul_data_lab~kbeauty-margin-trend-intel,seoul_data_lab~cosme-japan-kbeauty-monitor,seoul_data_lab~korea-pulse-mcp"
      ],
      "env": { "APIFY_TOKEN": "<your-apify-token>" }
    }
  }
}
```

Ask in plain language — *"Which K-beauty SKUs are priced most above the US shelf this week, and what is the kimchi premium doing?"* — and the agent chains `kbeauty-margin-trend-intel` with `korea-pulse-mcp` on its own.

Remote (no local install), one URL for all three:

```
https://mcp.apify.com/?actors=seoul_data_lab~kbeauty-margin-trend-intel,seoul_data_lab~cosme-japan-kbeauty-monitor,seoul_data_lab~korea-pulse-mcp
Authorization: Bearer <APIFY_TOKEN>
```

---

## Quick start — no-code: Make · Zapier · n8n (≈3 minutes)

Both setups need only **an Apify token + one input JSON**. Full walkthrough:
[`examples/no-code-setup.md`](examples/no-code-setup.md).

**Actor slugs to paste**

```
seoul_data_lab~kbeauty-margin-trend-intel     ← Korea: Hwahae + 5 global stores, marginGapPct
seoul_data_lab~cosme-japan-kbeauty-monitor    ← Japan: @cosme price / rank / reviews
seoul_data_lab~korea-pulse-mcp                ← Korea Pulse: KOSPI, kimchi premium, Naver trends
```

| Platform | Route | Steps |
|---|---|---|
| **n8n** | Apify node `@apify/n8n-nodes-apify`, or import [`examples/n8n-kbeauty-margin-workflow.json`](examples/n8n-kbeauty-margin-workflow.json) | Install node → credential *Apify API* (token) → **Run an Actor** (`seoul_data_lab~kbeauty-margin-trend-intel`, custom input JSON) → **Get dataset items** (`{{ $json.defaultDatasetId }}`) → Sheets/Slack |
| **Make** | Apify app (official, vendor-maintained) | **Apify → Run an Actor** (token or OAuth) → **Get dataset items** → Google Sheets *Add a row*. Free-plan synchronous runs time out ≈40 s → for bigger runs use **Run an Actor** (no wait) → **Watch Actor Runs** → **Get dataset items** |
| **Zapier** | Apify app | **Run Actor and fetch results** → pick the Actor → input JSON → map fields such as `marginGapPct` / `kimchiPremiumPercent` into Sheets, Slack or Notion |
| **Any platform, no app** | HTTP module | `POST https://api.apify.com/v2/acts/<slug>/run-sync-get-dataset-items?token=<TOKEN>` with the JSON body, then parse JSON → array of rows |

Input JSON to paste as *custom input* / *raw JSON body*:

```json
{ "rankings": ["trending", "shopping"], "maxProducts": 100, "includeGlobalComparison": true,
  "globalRetailers": ["stylekorean", "roseroseshop", "sokoglam", "pureseoul", "yeppo"],
  "minMatchConfidence": "medium" }
```

```json
{ "categories": ["skincare", "serum", "sheet_mask"], "kbeautyOnly": true, "maxProducts": 100 }
```

```json
{ "tool": "full_snapshot", "assets": ["BTC", "ETH"], "categories": ["beauty", "food"],
  "keywords": ["선크림"], "lookbackDays": 7 }
```

**MCP URL for any AI/automation host** (n8n *MCP Client Tool*, Make HTTP, Claude, Cursor): the same
`https://mcp.apify.com/?actors=…` URL as above, with `Authorization: Bearer <APIFY_TOKEN>`.

---

## Quick start — plain HTTP (any language, server, cron)

```bash
# 1. K-beauty margin: Hwahae ranking + USD price on 5 global stores + gap %
curl -s "https://api.apify.com/v2/acts/seoul_data_lab~kbeauty-margin-trend-intel/run-sync-get-dataset-items?token=$APIFY_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"rankings":["trending","shopping"],"maxProducts":100,"includeGlobalComparison":true}' -o margin.json

# 2. Japan: @cosme bestsellers, JPY price, review score
curl -s "https://api.apify.com/v2/acts/seoul_data_lab~cosme-japan-kbeauty-monitor/run-sync-get-dataset-items?token=$APIFY_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"categories":["skincare","serum","sheet_mask"],"kbeautyOnly":true,"maxProducts":100}' -o cosme.json

# 3. Korea Pulse: indices + FX + kimchi premium + shopping ranks + suggestions in one call
curl -s "https://api.apify.com/v2/acts/seoul_data_lab~korea-pulse-mcp/run-sync-get-dataset-items?token=$APIFY_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"tool":"full_snapshot","assets":["BTC","ETH"],"categories":["beauty"],"keywords":["선크림"]}' -o pulse.json
```

Ready-to-run: [`examples/curl.sh`](examples/curl.sh) · [`examples/node.mjs`](examples/node.mjs) ·
[`examples/python.py`](examples/python.py) (standard library only) ·
[`examples/n8n-kbeauty-margin-workflow.json`](examples/n8n-kbeauty-margin-workflow.json).

---

## Korea Pulse — the six tools

| `tool` | Rows it returns | Example input |
|---|---|---|
| `market_pulse` *(default)* | `index` × (KOSPI, KOSDAQ) + `fx_rate` + `kimchi_premium` per asset | `{"tool":"market_pulse","assets":["BTC","ETH","XRP"]}` |
| `market_leaders` | `market_leader` — top Korean stocks by market cap | `{"tool":"market_leaders","markets":["KOSPI","KOSDAQ"],"limitPerCategory":30}` |
| `stock_quotes` | `stock_quote` for named KRX tickers | `{"tool":"stock_quotes","tickers":["005930","000660"]}` |
| `shopping_trends` | `shopping_trend` — Naver DataLab keyword ranks per category (`fashion_apparel`, `beauty`, `food`, `digital_appliances`, `furniture_interior`, `baby_kids`, `sports_leisure`, `living_health`, `travel_leisure`, or `all`) | `{"tool":"shopping_trends","categories":["beauty"],"limitPerCategory":20}` |
| `keyword_demand` | `keyword_suggestion` — Naver autocomplete + Google Suggest, with position | `{"tool":"keyword_demand","keywords":["선크림"],"engines":["naver","google"]}` |
| `full_snapshot` | everything above in one run (+ a compact `SUMMARY` in the key-value store) | `{"tool":"full_snapshot","categories":["beauty","food"],"keywords":["선크림"]}` |

Measured rows from a real run on **2026-12-16 08:44 KST** ([`data/sample_korea_pulse_rows.json`](data/sample_korea_pulse_rows.json)):

```json
{"recordType":"index","ticker":"KOSPI","name":"코스피","value":5010.04,"changePercent":0.0,"marketStatus":"PREOPEN","observedAt":"2026-12-16T08:44:42+09:00"}
{"recordType":"fx_rate","pair":"USD/KRW","rate":1324.770718,"observedAt":"2026-12-16T08:44:42+09:00"}
{"recordType":"kimchi_premium","asset":"BTC","upbitPriceKrw":60386000,"bithumbPriceKrw":60367000,"offshorePriceUsd":44442.9,"offshoreSource":"okx","impliedKrwPrice":58876652.54,"kimchiPremiumPercent":2.564,"fxUsdKrw":1324.770718}
{"recordType":"shopping_trend","categoryKey":"fashion_apparel","categoryName":"Fashion & apparel","rank":1,"keyword":"경량패딩","periodStart":"2026-12-09","periodEnd":"2026-12-16"}
```

> `kimchiPremiumPercent` = (Upbit KRW price − OKX USD price × USD/KRW) / implied KRW price × 100.
> Positive means Korean exchanges trade **above** the offshore USD price.

---

## Sample K-beauty output (measured, not illustrative)

Top of a real run on **2026-12-15** (`includeGlobalComparison: true`, 100 Hwahae rows → 15 cleanly matched
products, FX 1,324.77 KRW/USD from open.er-api.com). Full table: [`data/top_margin_gap.csv`](data/top_margin_gap.csv).

| # | Brand | Product (KR) | Size | Korea (KRW) | Global (USD) | Store | Margin gap | Match |
|---:|---|---|---|---:|---:|---|---:|---|
| 1 | Anua | PDRN 히알루론산 캡슐 100 세럼 | 세럼 50ml +크림 10ml | 23,500 | 33.15 | stylekorean | **+86.9%** | high |
| 2 | Torriden | 다이브인 저분자 히알루론산 클렌징 폼 | 150ml ×2 | 17,900 | 18.00 | pureseoul | +33.2% | high |
| 3 | Anua | 어성초 LHA 모이스처 필링젤 | 120ml | 18,000 | 18.00 | stylekorean | +32.5% | high |
| 4 | Torriden | 다이브인 저분자 히알루론산 크림 | 100ml 기획 | 14,900 | 12.08 | roseroseshop | +7.4% | high |
| 5 | Torriden | 다이브인 저분자 히알루론산 수딩 크림 | 100ml 세트 | 16,900 | 12.08 | roseroseshop | −5.3% | high |
| 6 | numbuzin | 1번 진정 맑게담은 청초토너 | 300ml | 26,000 | 18.00 | stylekorean | −8.3% | medium |
| 7 | SKINFOOD | 블랙슈가 퍼펙트 PHA 앰플 | 50ml | 27,000 | 18.00 | stylekorean | −11.7% | medium |
| 8 | SKINFOOD | 로열허니 프로폴리스 인리치 에센스 | 50ml ×2 | 32,000 | 19.50 | stylekorean | −19.3% | high |
| 9 | JUMISO | 디 판테놀 베리어 수딩 클렌징 밀크 | 300ml | 28,000 | 16.80 | stylekorean | −20.5% | high |
| 10 | TONYMOLY | 세라마이드 모찌 토너 | 500ml | 14,400 | 8.15 | roseroseshop | −25.0% | high |

One row as stored in the dataset ([`data/sample_margin_row.json`](data/sample_margin_row.json)):

```json
{
  "brand": "Anua",
  "productNameKr": "PDRN 히알루론산 캡슐 100 세럼",
  "productNameEn": "KDH PDRN Hyaluronic Acid Capsule 100 Serum 50ml",
  "capacity": "세럼 50ml +크림 10ml",
  "krPriceKrw": 23500, "krPriceUsd": 17.74,
  "globalPriceUsd": 33.15, "globalRetailer": "stylekorean",
  "marginGapPct": 86.9,
  "pricePerUnitKrw": 4700, "pricePerUnitLabel": "per 10ml",
  "rank": 10, "rankDelta": -4, "ranking": "hwahae-trending",
  "reviewCount": 13197, "reviewRating": 4.61,
  "matchConfidence": "high", "fxUsdKrw": 1324.77, "snapshotDate": "2026-12-15"
}
```

Japan row ([`data/sample_cosme_row.json`](data/sample_cosme_row.json)):

```json
{
  "rank": 1, "rankScope": "K-Beauty top ranking", "brand": "Anua",
  "productName": "PDRNヒアルロン酸100セラム / 30ml",
  "priceJpy": 2970, "priceKrw": 24324,
  "rating": 5.2, "reviewCount": 14347, "bestCosmeAward": true, "cosmeReviewRank": 1,
  "pricePerUnitJpy": 990, "pricePerUnitLabel": "per 10ml",
  "fxJpyKrw": 8.1899, "snapshotDate": "2026-12-16"
}
```

---

## Inputs worth knowing

**K-beauty, Korean side** (`kbeauty-margin-trend-intel`)

| Input | Default | Notes |
|---|---|---|
| `rankings` | `["trending","shopping","best_new"]` | Hwahae boards to read |
| `maxProducts` | `100` | Each row is one charged `product-record` event |
| `includeGlobalComparison` | `true` | Off → Korean rows only, no USD / no gap |
| `globalRetailers` | `["stylekorean","roseroseshop","sokoglam"]` | Add `pureseoul`, `yeppo` |
| `minMatchConfidence` | `"medium"` | `"high"` = brand + size + distinctive line name only |
| `fxRateUsdKrw` | live | Override to freeze an FX rate in every row |

**@cosme, Japan** (`cosme-japan-kbeauty-monitor`)

| Input | Default | Notes |
|---|---|---|
| `categories` | skincare, serum, sheet_mask, base_makeup, makeup | 17 categories |
| `kbeautyOnly` | `true` | Uses @cosme's K-beauty filter (tag 877) |
| `sortBy` | `"bestseller"` | or `cosme_popular`, `new`, `price_low`, `price_high` |
| `includeKoreaComparison` | `false` | Experimental Hwahae match → `priceGapVsKoreaPct`; strict, a minority of rows match |
| `maxProducts` | `100` | Charged per `product-record` |

**Honest limitations.** Korean prices are promotional; some listings are sets and some are singles, so read
`pricePerUnitKrw` next to `krPriceKrw`. `matchConfidence: "medium"` rows are name-similarity matches — open
`globalProductUrl` before quoting one. FX is snapshot-time. Japan's Korea-comparison column is off by default.
Korea Pulse reports the market state it reads at the moment of the run (`marketStatus: PREOPEN` before the
open, index values then carry the previous close).

---

## Use it from an agent

| Tool | What the agent can ask |
|---|---|
| `kbeauty-margin-trend-intel` | "Which Hwahae top-100 products are priced highest above the US/EU shelf right now?" · "Give me the 20 fastest-rising serums with their unit price." |
| `cosme-japan-kbeauty-monitor` | "What are the current @cosme bestsellers in sheet masks, with JPY price and review count?" · "Which K-beauty SKUs entered the @cosme top 10 this month?" |
| `korea-pulse-mcp` | "What is the kimchi premium on BTC right now?" · "Which beauty keywords is Korea searching this week?" · "Give me a Korea snapshot before I publish the morning brief." |

Chain all three in one prompt for a Korea-vs-Japan-vs-US view of the same category, with the macro context attached.

---

## Self-hosting / directory submission

- [`smithery.yaml`](smithery.yaml) — Smithery stdio config (`npx @apify/actors-mcp-server`, all three Actors).
- [`Dockerfile`](Dockerfile) — container that runs the same MCP server (Glama, any container host).
- [`glama.json`](glama.json) — maintainer manifest for Glama.
- [`server.json`](server.json) — Official MCP Registry metadata (`io.github.minjcho0324/kbeauty-market-mcp`) for the hosted Apify MCP endpoint.

```bash
docker build -t korean-market-mcp .
docker run --rm -i -e APIFY_TOKEN=<token> korean-market-mcp
```

## Data policy

Public pages and public endpoints only. No login, no cookies, no personal data, no captcha or block
circumvention; robots.txt and each site's terms are respected. If a source forbids collection, the Actor
reports it instead of working around it.

## License

MIT — see [LICENSE](LICENSE). The data belongs to the sites it is read from; this repository ships code and
a measured sample, not a dataset for redistribution.

# No-code setup — Make · Zapier · n8n (about 3 minutes each)

All three platforms reach the same two Actors. Pick the route that fits your stack:

| Platform | Best route | What you paste |
|---|---|---|
| **n8n** | Apify node (`@apify/n8n-nodes-apify`), or the importable workflow in this repo | Actor slug + input JSON |
| **Make** | Apify app (official, vendor-maintained) — *Run an Actor* → *Get dataset items* | Actor slug + input JSON |
| **Zapier** | Apify app — *Run Actor and fetch results* | Actor slug + input JSON |
| **Any platform without an Apify app** | HTTP module, `POST /run-sync-get-dataset-items` | URL + body below |
| **AI agent (Claude, Cursor, ChatGPT, n8n AI Agent)** | MCP endpoint | `https://mcp.apify.com/?actors=…` (all three Actors) |

You need one thing first: an **Apify API token** → <https://console.apify.com/account/integrations>.
Runs are billed at **$2.50 per 1,000 product records** on either Actor.

Actor slugs (paste these exactly):

```
seoul_data_lab~kbeauty-margin-trend-intel     ← Korea (Hwahae + 5 global stores, marginGapPct)
seoul_data_lab~cosme-japan-kbeauty-monitor    ← Japan (@cosme price/rank/reviews)
seoul_data_lab~korea-pulse-mcp                ← Korea Pulse (KOSPI, USD/KRW, kimchi premium, Naver trends)
```

Input JSON that works for both (edit the numbers):

```json
{
  "rankings": ["trending", "shopping"],
  "maxProducts": 100,
  "includeGlobalComparison": true,
  "globalRetailers": ["stylekorean", "roseroseshop", "sokoglam", "pureseoul", "yeppo"],
  "minMatchConfidence": "medium"
}
```

```json
{
  "categories": ["skincare", "serum", "sheet_mask"],
  "kbeautyOnly": true,
  "maxProducts": 100
}
```

```json
{
  "tool": "full_snapshot",
  "assets": ["BTC", "ETH"],
  "categories": ["beauty", "food"],
  "keywords": ["선크림"],
  "lookbackDays": 7
}
```

---

## n8n — 3 steps

**Option A · import this repo's workflow (fastest)**

1. n8n → *Workflows* → *Import from File* → pick [`n8n-kbeauty-margin-workflow.json`](n8n-kbeauty-margin-workflow.json).
2. Open the HTTP node and check the query parameter `token` — set `APIFY_TOKEN` in your n8n environment, or paste the token directly.
3. Point the Google Sheets node at your sheet (or delete it), then *Execute workflow*. Schedule: every Monday 07:00.

**Option B · Apify node**

1. *Settings → Community Nodes → Install* → `@apify/n8n-nodes-apify` (on n8n Cloud: search "Apify" in the node panel → *Install node*).
2. Create credential *Apify API* with your token (Cloud also supports OAuth2).
3. Add node **Apify → Actor → Run an Actor**, Actor: `seoul_data_lab~kbeauty-margin-trend-intel`, *Custom input*: the JSON above, *Wait for finish*: on.
4. Add **Apify → Actor → Get dataset items**, Dataset ID = `{{ $json.defaultDatasetId }}`.
5. Next node: Google Sheets / Slack / Notion. Done — no code.

**MCP inside n8n** (AI Agent workflows): add an *MCP Client Tool* node with URL
`https://mcp.apify.com/?actors=seoul_data_lab~kbeauty-margin-trend-intel,seoul_data_lab~cosme-japan-kbeauty-monitor,seoul_data_lab~korea-pulse-mcp`
and header `Authorization: Bearer <APIFY_TOKEN>`.

---

## Make — 3 steps

1. New scenario → add the **Apify** module (search "Apify"; it is the official vendor-maintained app). Connect with OAuth, or paste your API token.
2. Choose **Run an Actor** → Actor `seoul_data_lab/kbeauty-margin-trend-intel` → paste the input JSON → set *Run synchronously* / wait for output.
3. Add **Apify → Get dataset items** (Dataset ID from the previous module) → then Google Sheets *Add a row*, Slack, Airtable, whatever you like.

*Synchronous runs have a plan-dependent timeout* (about 40 s on Free). If your run is bigger than that, use the async pair instead: **Run an Actor** without waiting → **Watch Actor Runs** trigger → **Get dataset items**.

**No Apify app? Use HTTP:** add *HTTP → Make a request*
· URL `https://api.apify.com/v2/acts/seoul_data_lab~kbeauty-margin-trend-intel/run-sync-get-dataset-items`
· Method `POST` · Query `token=<APIFY_TOKEN>` · Headers `Content-Type: application/json` · Body type `Raw` / `JSON` → the input JSON
· Then *JSON → Parse JSON* to get an array of rows.

---

## Zapier — 3 steps

1. New Zap → action **Apify** → connect your Apify account (or paste the API token).
2. Action event: **Run Actor and fetch results** → *Search Actors from*: Apify Store Actors → Actor: `kbeauty-margin-trend-intel` → *Actor input* JSON → *Run synchronously*: Yes.
3. Next step: **Google Sheets → Create Spreadsheet Row** (or Slack, Airtable, Notion, Gmail). Map fields such as `brand`, `productNameKr`, `krPriceKrw`, `globalPriceUsd`, `globalRetailer`, `marginGapPct`.

For runs longer than ~5 minutes use **Run Actor** (synchronously: No) + **Fetch Dataset Items**, or a second Zap starting with the *Finished Actor Run* trigger.

**Webhook route (no Apify app):** *Webhooks by Zapier → POST* → URL above with `?token=…`, Payload type `json`, then *Formatter → Utilities → Line item to text* or a *Code by Zapier* step to sort by `marginGapPct`.

---

## MCP URL for any agent host

```
https://mcp.apify.com/?actors=seoul_data_lab~kbeauty-margin-trend-intel,seoul_data_lab~cosme-japan-kbeauty-monitor,seoul_data_lab~korea-pulse-mcp
```

Header: `Authorization: Bearer <APIFY_TOKEN>` — works with Claude, Cursor, VS Code, ChatGPT connectors,
n8n's MCP Client Tool, Make's HTTP module and anything else that speaks MCP over HTTP.
Locally, `npx -y @apify/actors-mcp-server --actors …` does the same over stdio (see [`../mcp.json`](../mcp.json)).

---

## What to do with the rows

- **Sort by `marginGapPct` descending** → products where the overseas shelf is already above the Korean price.
- **Filter `marginGapPct <= 0`** → the reverse list: products you should *not* buy in Korea for resale.
- **Compare `pricePerUnitKrw` with `globalPriceUsd` per 10ml** before trusting a total-price gap (sets vs singles).
- **`matchConfidence: "medium"`** rows: open `globalProductUrl` before you quote a number to a client.

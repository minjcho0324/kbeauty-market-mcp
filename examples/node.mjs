#!/usr/bin/env node
// Run the K-beauty Actors from Node (>=18, no dependencies) and print the biggest margin gaps.
//   APIFY_TOKEN=... node examples/node.mjs
const TOKEN = process.env.APIFY_TOKEN;
if (!TOKEN) throw new Error("set APIFY_TOKEN first (https://console.apify.com/account/integrations)");

const runSync = (actor, input) =>
  fetch(`https://api.apify.com/v2/acts/${actor}/run-sync-get-dataset-items?token=${TOKEN}`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(input),
  }).then(async (res) => {
    if (!res.ok) throw new Error(`${actor} ${res.status}: ${await res.text()}`);
    return res.json();
  });

const KR = "seoul_data_lab~kbeauty-margin-trend-intel";
const JP = "seoul_data_lab~cosme-japan-kbeauty-monitor";

const [koreaRows, japanRows] = await Promise.all([
  runSync(KR, {
    rankings: ["trending", "shopping"],
    maxProducts: 100,
    includeGlobalComparison: true,
    globalRetailers: ["stylekorean", "roseroseshop", "sokoglam", "pureseoul", "yeppo"],
  }),
  runSync(JP, {
    categories: ["skincare", "serum", "sheet_mask"],
    kbeautyOnly: true,
    maxProducts: 100,
  }),
]);

const matched = koreaRows.filter((r) => r.marginGapPct != null).sort((a, b) => b.marginGapPct - a.marginGapPct);
console.log(`Hwahae rows: ${koreaRows.length} · matched with a global price: ${matched.length}`);
for (const r of matched.slice(0, 10)) {
  console.log(
    `${r.marginGapPct >= 0 ? "+" : ""}${r.marginGapPct.toFixed(1)}%`.padStart(8),
    r.brand.padEnd(10),
    `${r.productNameKr} (${r.capacity})`,
    `— KRW ${r.krPriceKrw.toLocaleString()} vs $${r.globalPriceUsd} at ${r.globalRetailer}`
  );
}

console.log(`\n@cosme rows: ${japanRows.length}`);
for (const r of japanRows.slice(0, 5)) {
  console.log(`#${r.rank} ${r.brand} ${r.productName} — ¥${r.priceJpy.toLocaleString()} (${r.rating}/7, ${r.reviewCount} reviews)`);
}

// Write a CSV an operator can open in Excel/Sheets.
const cols = ["brand", "productNameKr", "capacity", "krPriceKrw", "globalPriceUsd", "globalRetailer", "marginGapPct", "matchConfidence", "productUrl", "globalProductUrl"];
const csv = [cols.join(","), ...matched.map((r) => cols.map((c) => `"${String(r[c] ?? "").replace(/"/g, '""')}"`).join(","))].join("\n");
await import("node:fs/promises").then((fs) => fs.writeFile("kbeauty_margin_gap.csv", csv, "utf8"));
console.log("\nwrote kbeauty_margin_gap.csv");

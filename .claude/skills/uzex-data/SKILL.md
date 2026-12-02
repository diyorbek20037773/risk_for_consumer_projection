---
name: uzex-data
description: Structure of etender.uzex.uz and xarid.uzex.uz (UZEX public procurement portals), field dictionary Uzbek → English column names, endpoint discovery procedure and polite scraping rules. Use before writing or changing any scraper or ingestion code.
---
# UZEX procurement data

## Sources
| Source | Section | Volume (approx.) | Lot URL |
|---|---|---|---|
| etender.uzex.uz | "Amalga oshgan bitimlar" `/deals-list` | ~165k lots (tenders/competitions) | `/lot/<id>` |
| xarid.uzex.uz | "Amalga oshgan bitimlar" (auksion, elektron do'kon, eng yaxshi taklif, tender) | ~225k auction lots | TBD |

Both are SPAs. Internal JSON endpoints: **TO BE FILLED after discovery** (section "Endpoints" below).

## Endpoint discovery procedure
1. Open the page in a browser, DevTools → Network → Fetch/XHR, reload, paginate, open a lot, open "Ishtirokchilar" modal, click "Asosiy bayonnoma".
2. Record for each request: method, URL, query/body params, pagination scheme, response shape, auth headers (if any token is needed for public data, note how it is obtained — never use personal login).
3. Fallback: download the main JS bundle and grep for `/api/`, `baseURL`, `axios.create`.
4. Fallback 2: Playwright headless, intercept responses.
5. Save one raw sample per endpoint in `data/raw/<source>/_samples/`.

## Field dictionary (Uzbek UI label → English column)
| Uzbek label | Column | Notes |
|---|---|---|
| Lot raqami | lot_number | |
| Bayonnoma sanasi | protocol_date | date |
| Nomi / Lot nomi | title | |
| Buyurtmachi | customer_name | |
| Buyurtmachi STIR | customer_stir | 9-digit TIN |
| G'olib | winner_name | |
| G'olib STIR | winner_stir | individuals (YTT) may have 14-digit PINFL instead → personal data |
| Boshlang'ich summa | start_amount | |
| Shartnoma summasi | contract_amount | |
| Valyuta | currency | |
| Buyurtmachi turi | customer_type | budget / corporate |
| Ishtirokchilar soni | n_participants | |
| Ishtirokchilar | bidders[] | modal list of names (STIR?) |
| Asosiy bayonnoma | protocol_file | may contain losing bids' prices — VERIFY |
| Berilgan takliflar soni | n_offers | xarid |
| Tovar toifasi | category | xarid |
| Hudud | region | if present |

## Endpoints
_(fill after discovery: method, URL, params, pagination, sample file path)_

## Polite scraping rules
- Public data only; no login, no captcha bypass.
- Delay 1–2 s (+ jitter), concurrency ≤ 2.
- Header `User-Agent: TenderScanAI-NeoTech/0.1 (hackathon research)`.
- Cache: `data/raw/<source>/<endpoint>/<key>.json`; check before fetching; never refetch.
- Checkpoint file `data/raw/<source>/_state.json` for resume.
- Backoff on 429/5xx (2, 4, 8, 16 s…); stop on repeated 403 and report.

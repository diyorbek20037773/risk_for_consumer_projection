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

## Endpoints (verified 2026-12-02, samples in data/raw/*/_samples/)
Headers: `Origin`/`Referer` = site origin, our User-Agent. No auth needed.

### etender.uzex.uz → API host `https://apietender.uzex.uz`
| Purpose | Call | Notes |
|---|---|---|
| Completed deals list | `POST /api/common/DealsList` body `{"From":1,"To":100,"System_Id":0}` | 1-based row range; `total_count` in each row (165,387 on 2026-12-02). Do NOT send `currencyId:0` (returns []). Optional `TypeId`, `RegionId`, `CategoryId`. Fields: deal_id, trade_id, display_no, deal_date, start_cost, deal_cost, currency_name, participants_count, customer_name/inn, customer_type_name, provider_name/inn (winner), category_name (actually lot title), deal_status_name, founder, beneficiary |
| Lot detail | `GET /api/common/GetTrade/{trade_id}/0` | type_name (method), valuation (ball/price), start/end dates, customer region/district/address/phone, delivering_region, financing_source, budget_products (JSON: product codes, qty, price), tech/cost coefficients |
| Participants (names) | `GET /api/Common/GetCriteriaFiles/{trade_id}` | list of criteria → `bids[]` with bid_id + provider_name (no STIR, no price) |
| **Main protocol PDF** | `POST /api/Protocol/DownloadPDF/` body `{"keyword": base64(RSA_PKCS1v15(str(trade_id))), "lang": 2}` | Public RSA key is in the site bundle (see scraper). PDF contains: commission members, qualification checks per bidder (tax debt, bankruptcy, unscrupulous registry, MIB court debts) with reasons, **technical scores per bidder per criterion**, **every bidder's price (with/without VAT)**, price scores, final scores, **bid submission timestamps**, winner + reserve winner with STIR, commission votes |
| `GET /api/common/GetProposalUsers/{id}` | alternative-energy lots only — not useful |

### xarid.icppa.uz (national procurement information portal — aggregates xarid.uzex.uz, xt-xarid.uz, new.cooperation.uz, tender.mc.uz, ebirja.uz)
| Purpose | Call | Notes |
|---|---|---|
| Contracts search | `POST /api/v1/lot/searchlots?page=0&size=100` body `{}` | ~1.69M rows. Fields: lotId, organ/organInn, vendor/vendorInn (winner only), enktCodes/enktNames (product classifier), organizationType, startSumma/contractSumma (check units — user reports tiyin, verify), date, platformName, purchaseType, regionName, districtName, contractStatus, lotStatus |
| **Attribution required**: any use of materials must link to xarid.icppa.uz (show in dashboard footer and pitch). |

## Polite scraping rules
- Public data only; no login, no captcha bypass.
- Delay 1–2 s (+ jitter), concurrency ≤ 2.
- Header `User-Agent: TenderScanAI-NeoTech/0.1 (hackathon research)`.
- Cache: `data/raw/<source>/<endpoint>/<key>.json`; check before fetching; never refetch.
- Checkpoint file `data/raw/<source>/_state.json` for resume.
- Backoff on 429/5xx (2, 4, 8, 16 s…); stop on repeated 403 and report.

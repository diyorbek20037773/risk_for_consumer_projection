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

### etender main protocol PDF ("Asosiy bayonnoma") — `scraper/etender_protocols.py` + `pipeline/protocols.py`
Cache `data/raw/etender/protocols/<trade_id>.pdf`; targets `_targets.csv`; non-PDF answers `_skipped.csv`; run stats `_state.json`.
Politeness for this endpoint: 1 request at a time, 4–5 s pause, guard (median of last 10 > 5 s or 3 consecutive timeout/5xx → 10 min pause, retry once, then stop; 403 → stop).
Parsed with pdfplumber (numbers: space thousands, comma decimals; "00,00" = 0). Verified on 31 PDFs (2026-12-02): start_amount, winner total = deals contract_amount, bidder count = deals n_participants in 31/31.

| PDF label (Uzbek) | Column | Table | Notes |
|---|---|---|---|
| Sana | protocol_datetime | protocol_lots | header line, dd.mm.yyyy hh:mm |
| Takliflarni baholash usuli | eval_method | protocol_lots | seen: "Ball usuli" (score-based), "Eng past narx usuli" (lowest price; tech column shows "O'tgan" = passed → tech_score NaN) |
| Min. ball | min_score | protocol_lots | min technical score; free value set by customer (seen 560 once) |
| Boshlang'ich narx (price section) | start_amount, currency | protocol_lots | lot total; per-product tables summed as fallback |
| Tovar (ish, xizmat) nomi tables | n_products | protocol_lots | multi-product lots have up to ~60 product tables |
| g'olibni aniqladi: NAME / ID | winner_name, winner_stir | protocol_lots | ID = 9-digit STIR, or foreign code (e.g. 18-char Chinese USCC); YTT individuals are published WITHOUT ID → NULL |
| zahira g'olibi: NAME ( ID ) | reserve_name, reserve_stir | protocol_lots | reserve (runner-up) winner; YTT → empty "( )" |
| Komissiya raisi / a'zosi / mas'ul kotibi / Kuzatuvchi | role | protocol_commission | chair / member / secretary / observer. Secretary and observer do not vote |
| F.I.Sh. | full_name | protocol_commission | personal data — pseudonymise in demo |
| (2nd column, no header) | position | protocol_commission | job title |
| (3rd column, no header) | workplace | protocol_commission | inferred: organisation name of the member (unlabelled in PDF) |
| Berilgan ovoz / Ovoz berilgan sana / Izohlar | vote, vote_date, vote_comment | protocol_commission | seen only "Rozi" (agree) so far |
| Baholash natijasi (Muvofiq/Nomuvofiq) + Sabab | qualified, disqualify_reason | protocol_bids | per qualification requirement №N; reasons grouped "№1, №2: text" |
| Bitim summasi: Narx QQS siz / QQS / Jami | price_no_vat, vat, price_total | protocol_bids | in lot currency (converted for foreign bids); price score uses price WITHOUT VAT |
| Taklif etilgan narx (per product) | bid_currency, bid_no_vat_orig, bid_vat_orig | protocol_bids | original bid currency (USD seen); orig sums kept only when verifiable |
| Qo'llanilgan preferensiya | preference | protocol_bids | applied preference (always 0 so far); NaN when table not extractable |
| Malaka qismi natijasi | qualification_result | protocol_bids | Muvofiq / empty for failed rows |
| Texnik qism uchun umumiy ball | tech_score | protocol_bids | weighted technical score |
| Narx qismi uchun umumiy ball | price_score | protocol_bids | |
| Mahalliy ishlab chiqaruvchilar uchun qo'shimcha ball | local_bonus | protocol_bids | |
| Yakuniy ball | final_score | protocol_bids | rank = order by final_score among qualified (1 = best) |
| Taklif yuborilgan sana | submitted_at | protocol_bids | bid submission timestamp (minute precision) |
| "O'ta olmagan" in final table | qualified = False | protocol_bids | failed rows are column-shifted in the PDF → scores NULL |
| Maks. bal / Ishtirokchi qiymati / Ishtirokchi bali / Baholash turi / Izoh | max_score, value, score, eval_type, comment | protocol_tech_scores | per criterion №N (raw, unweighted); "Доп.критерии" column always empty so far → not stored |
| "Dastlabki malaka tanlovi qismi bo'yicha natijalar" → "№N Talab. <text>" | requirement_no, requirement_text | protocol_qualification | one row per (trade_id, requirement_no, bidder). Heading has a dot after "Talab" (technical criteria have none). Text Uzbek Cyrillic (some Russian) |
| (derived from requirement text) | requirement_type | protocol_qualification | resources / legal_capacity / tax_debt / bankruptcy / unscrupulous_register / mib_court_debt / license / other. The 6 statutory checks appear in all 665 PDFs; no heading mentioned a licence (license = 0); 896 extra customer-defined blocks → other (anti-corruption declaration, conflict of interest/affiliation, founding documents, past contract obligations, financial statements, reputation, preferential tax regime disclosure, bid security, certificates, foreign sanctions) |
| Ishtirokchi nomi | bidder_name | protocol_qualification | mapped to the protocol_bids name (joins 100% on trade_id + bidder_name) |
| Baholash natijasi | result, passed | protocol_qualification | only "Muvofiq" (passed) / "Nomuvofiq" (failed) seen |
| Baholash turi | eval_type | protocol_qualification | only "Ekspert" seen |
| Sabab | reason | protocol_qualification | free text by the commission; only filled for Nomuvofiq. Most reasons are about missing/outdated documents, not a confirmed debt |
| Xarid predmeti: Tovar (ish, xizmat) nomi | product_name, line_no | protocol_products | one 2-column label/value table per product line; split tables continue on the next page (no header) |
| Batafsil maʼlumot | details | protocol_products | free text by the customer |
| (code inside text) | product_code | protocol_products | the PDF has NO classifier column; a classifier-like code (`dd.dd.dd.ddd-ddddd`) was typed into the details text in 1/665 PDFs. Real product codes: GetTrade budget_products |
| Tovar soni | quantity | protocol_products | rounded to 2 decimals in the PDF; values < 1 printed as ",05" |
| O'lchov birligi | unit | protocol_products | Russian unit abbreviations (шт, т, усл. ед, маш/час …) |
| Tovar (ish, xizmat)ning bir birlik narxi | unit_price | protocol_products | |
| Boshlang'ich narx / Valyuta | start_amount, currency | protocol_products | per line; Σ lines = protocol_lots.start_amount in 665/665 |
| (parse checks) | qual_ok, products_ok, products_sum_match, *_problems, *_error | protocol_extras_status | per-lot status of the two tables above; `warn:` problems do not fail the check |

### xarid.icppa.uz (national procurement information portal — aggregates xarid.uzex.uz, xt-xarid.uz, new.cooperation.uz, tender.mc.uz, ebirja.uz)
| Purpose | Call | Notes |
|---|---|---|
| Contracts search | `POST /api/v1/lot/searchlots?page=0&size=100` body `{}` | ~1.69M rows. Fields: lotId, organ/organInn, vendor/vendorInn (winner only), enktCodes/enktNames (product classifier), organizationType, startSumma/contractSumma (check units — user reports tiyin, verify), date, platformName, purchaseType, regionName, districtName, contractStatus, lotStatus |
| **Attribution required**: any use of materials must link to xarid.icppa.uz (show in dashboard footer and pitch). |

## Polite scraping rules
- Public data only; no login, no captcha bypass.
- Delay 1–2 s (+ jitter), concurrency ≤ 2.
- Header `User-Agent: Risk-NeoTech/0.1 (hackathon research)`.
- Cache: `data/raw/<source>/<endpoint>/<key>.json`; check before fetching; never refetch.
- Checkpoint file `data/raw/<source>/_state.json` for resume.
- Backoff on 429/5xx (2, 4, 8, 16 s…); stop on repeated 403 and report.

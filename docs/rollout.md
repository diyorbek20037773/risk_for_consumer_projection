# Risk — Rollout plan for state and business systems

Version: 2026-12-02 · Team NeoTech · Uzbek version: `docs/rollout_uz.md` · Architecture: `docs/architecture.md`

> Risk gives a **risk signal** ("xavf signali") and says "tekshiruvga tavsiya etiladi" (recommended for review). It never establishes a violation, never changes the bid ranking and never appoints a winner. **The final decision is made by a human.**

Every number below comes from `docs/sources.md`, `docs/benchmark.md`, `docs/risk_profiles.md` or our own data (script named). Durations of future phases are **proposals** to agree with the Committee, not facts.

## 1. Target user and goal
- **Primary user:** Competition Promotion and Consumer Protection Committee (Raqobat qo'mitasi) — *"Davlat xaridlarida raqobatni ta'minlash va insofsiz raqobatga qarshi kurashish boshqarmasi"*. 9–10 staff (team brief; `docs/risk_profiles.md` records 8 from the mentor talk — confirm with the Committee). Today the department works mostly **after** the contract is signed.
- **Goal:** a **pre-contract** ("до контракт") alert — after the winner is known and the protocol is formed, before the contract is signed.
- **Second user:** the customer's procurement commission, for supplier–supplier signals only (section 4).
- **The window exists in open data:** 1,869 etender lots had the status "Баённома шакллантирилган" (protocol formed, no contract yet); 231 of them appeared on 1–2 Dec 2026 (`docs/risk_profiles.md` §2). This is the `/nazorat` queue in the demo.
- **Volume to plan for (our data, last 12 months, per working day):** etender.uzex.uz completed tenders — median 58, 90th percentile 87; xarid.icppa.uz competitive purchases — median 318, 90th percentile 441 (`docs/risk_profiles.md` §2).

## 2. Starting point (what the prototype already does)
| Capability | Status in the repo |
|---|---|
| Open-data ingestion (etender deals, xarid.icppa.uz lots, etender protocols) | Working, polite cached scrapers (`scraper/`) |
| Lot risk score + red/green + up to 3 Uzbek reasons | Working, **temporary percentile-calibrated baseline** (`ml/engine.py`) |
| Protocol screens P1–P8, refusal chains, network graph | Computed offline; only the graph is in the UI |
| Benchmark on real labelled cartel data | Foreign data only (`docs/benchmark.md`) |
| Committee pre-contract queue with capacity settings, statuses, urgent flag, audit log | Working (`/nazorat`, `api/review.py`) |
| Customer commission desk (supplier–supplier signals only) | Working (`/komissiya`) |
| Pseudonymisation, no commission names, PDF/CSV with disclaimer | Working (`api/masking.py`, `scripts/make_demo_snapshot.py`) |
| On-premise deployment, offline | Docker Compose (`docs/runbook.md`) |

## 3. Phases

### Phase 1 — Pilot: one region / one platform (3 months)
Scope: **etender.uzex.uz** (its protocols publish every bid price, which is what price screens need) in **one region** chosen by the Committee. Deployed on a Committee server; data stays in Uzbekistan.

| | |
|---|---|
| **Deliverables** | (1) Daily ingestion and scoring of pre-contract lots for the pilot region. (2) **Uzbek labelled set:** the Committee's 2025 confirmed cases become labels (positives), reviewed-and-dismissed alerts become negatives. (3) Model re-selection on these labels using the existing train/test pipeline (`ml/train_benchmark.py` method: grouped split, several models plus rule baselines). (4) Threshold set at **precision ≥ 0.90** on held-out pilot labels; **recall at that threshold reported as measured**. (5) Protocol screens (P1–P8) and refusal chains added to the score if they improve test metrics. (6) Staff training (non-technical; reading the lot card and network). (7) Pilot report. |
| **KPIs** | Precision at the chosen threshold (target ≥ 0.90); recall at that threshold (reported, no target promised); false-positive rate; share of red lots alerted **before** contract signing; share of alerts reviewed within the SLA set by the department; number of review outcomes fed back as labels. |
| **Honest baseline** | **Today there is no Uzbek labelled data.** All current metrics are measured on foreign data (Japan, Switzerland, Italy, 7 EU countries). The live red share (~3%) is a consequence of percentile calibration, not a finding (`docs/model_plan.md`). |
| **Risks** | Few labels, and they are biased towards cases found through complaints → also label a random sample of reviewed lots. Committee's confirmed cases may not be linkable to lot IDs → agree the case-to-lot mapping at kickoff. Protocol PDF layout changes break the parser → contract tests on samples; Phase 2 replaces PDFs with structured data. Staff capacity → daily queue limit (section 4). |

### Phase 2 — Integration with UZEX and the national procurement portal (proposed: after the pilot, duration depends on inter-agency agreements)
- **API integration** with UZEX (etender.uzex.uz, xarid.uzex.uz) and **xarid.icppa.uz** (the portal of decree PF-259, `docs/sources.md` #3 / R2). Bids are received **at the evaluation stage, before the protocol and the contract** — structured bids, prices, technical scores and submission times instead of scraping and PDF parsing.
- Risk returns a score + reasons per lot through an API, so the portal / Committee systems can show it in their own screens.

**Closed data the Committee must open, in order of value:**
| # | Data | Owner | Enables (profile) | Legal basis needed |
|---|---|---|---|---|
| 1 | Bid **IP address**, **e-signature signer PINFL**, **file metadata** (author, creation time) | UZEX | `same_ip`, `same_signer`, identical documents (A5, A7) | Personal Data law + Committee mandate; inter-agency agreement with UZEX |
| 2 | **Founders and directors with PINFL** and shares | Tax Committee / state registry | `shared_person`, `shared_founder` (A5, B10) | Personal Data law; registry access agreement |
| 3 | **Kinship** (FHDY civil registry) | Ministry of Justice — FHDY | `relatives_link` (A5, B10) | Personal Data law; strictest — query-only, per case |
| 4 | **E-invoices between bidders** | Tax Committee (Soliq) | `subcontract_to_loser` (winner pays the loser) | Personal Data / tax secrecy rules |

Also needed for customer–supplier signals: commission members' PINFL (customer / UZEX, `docs/data_plan.md` C4). Telecom contact metadata (C5) is **not** requested: it normally requires a court order; IP, signer and timing are its lawful substitutes. A single signal such as a shared IP is not enough on its own — a Russian court overturned a FAS case built only on shared IP/email (`docs/sources.md` #12), so Risk always combines several signals.

| | |
|---|---|
| **Deliverables** | UZEX and xarid.icppa.uz API connectors; closed-data connectors 1–4 (already designed, demo uses a synthetic sandbox only); hard signals (`same_ip`, `same_signer`, `shared_person`, `relatives_link`, `commission_supplier_link`) that force red (`docs/risk_framework.md` §2); data processing agreements; security review. |
| **KPIs** | Share of lots received before protocol signing; time from bid opening to score; uptime; World Bank ToR throughput test "at least 10,000 bid submissions within 5 minutes" (**not yet measured**); precision at threshold kept ≥ 0.90 on new labels. |
| **Risks** | Inter-agency agreements take long → pilot keeps running on open data. Unclear legal basis for some data → connect only what is approved, in the order above. Leak of customer–supplier signals to the customer → enforced routing + access control + audit. Sensitive data security → on-prem, encryption, role-based access (not yet implemented in the prototype). |

### Phase 3 — Scale: all regions (proposed: after integration)
| | |
|---|---|
| **Deliverables** | All regions and all platforms aggregated by xarid.icppa.uz (xarid.uzex.uz, xt-xarid.uz, new.cooperation.uz, tender.mc.uz, ebirja.uz — `docs/data_plan.md` §3.2). **Russian UI** completed (uz/ru/en dictionaries already exist in `web/src/i18n/`; Russian coverage to be checked). **Alerts to staff** (in-app "Alertlar" page plus email or Telegram, channel to agree). Customer commission cabinet in the procurement portal. Regular retraining on review outcomes. Savings tracking (ALICE-style). |
| **KPIs** | Share of competitive procurements scored; daily red queue within staff capacity; precision at threshold stable over time (drift monitoring); review outcomes per month fed back; reported savings from changed or cancelled awards (method to agree). |
| **Risks** | Alert fatigue — Korea's BRIAS reportedly produced 80+ flags/month that overwhelmed investigators (`docs/sources.md` R12, not yet verified) → keep the red zone small and tied to capacity. Colluders adapt → several independent signals + retraining loop. Tenfold data growth (ToR) → columnar Parquet storage; load test before scale-up. |

## 4. Routing and workflow
| Situation | Who sees it | What the system recommends |
|---|---|---|
| **Supplier–supplier** signal (cover bids, rotation, co-bidding, affiliated bidders) | The **customer's commission** (`/komissiya`) and the Committee | Ask bidders for an explanation; refer to the Committee if beyond the commission's authority |
| **Customer–supplier** signal (captive customer, repeat winner at the customer, commission–supplier link) | **Only the Committee** (`/nazorat`). The commission sees only "Qo'shimcha tekshiruv Raqobat qo'mitasi tomonidan o'tkazilmoqda." | Committee decides whether to ask for the contract to be held |
| **Urgent purchase** (emergency, time-critical service) | Same as above | **Alert only** — the API rejects a "hold the contract" recommendation for lots flagged urgent (`api/review.py`) |
| **Daily queue** | Committee | `daily limit = staff × lots per inspector per day`, set by the department in `/nazorat` (the code defaults, 10 × 8, are placeholders). Red lots are ordered by score; the rest stay "under watch" |
| **Audit log** | Committee management | Every status, assignee, urgent flag, settings change and commission action is logged with actor and time |
| **Decision** | A human | Statuses: Yangi → Ko'rib chiqilmoqda → Asossiz / Buyurtmachiga ogohlantirish / Shartnomani to'xtatib turish tavsiyasi. Outcomes become labels |

Prototype note: routing today maps baseline rule flags to the two channels (`api/labels.py`, marked TODO); in Phase 2 it uses explicit signal types (affiliation, shared person, commission–supplier link).

## 5. Mapping to the World Bank ToR
Source: `docs/wb_tor_mapping.md` (ToR IDA 6431-UZ for the Committee, `docs/sources.md` R7).

| # | ToR function | Shown now | Partial | Needs integration |
|---|---|---|---|---|
| 1 | Abnormal price deviations between bids | Price-drop rules on all scored etender lots; bidder prices on the lot card where a protocol is parsed | Bid screens (CV, spread, 1st–2nd gap, loser at start price, VAT anomaly) computed on 665 parsed protocols, not yet in the score | Structured bids for every lot (UZEX API) |
| 2 | Identical contact details, IP addresses, email domains | — | — | IP, e-signature signer, file metadata (UZEX); registry phone/email |
| 3 | Coordinated participation across tenders | Network graph with co-bidding and hand-off edges, communities (`/tarmoq`) | Refusal → reserve-winner chains computed offline, not yet scored | Founders / kinship to link firms beyond co-bidding |
| 4 | Suspicious timing (bids within short intervals) | — | Bids ≤ 10 min apart computed offline from protocols (P6), not yet scored | Bid submission timestamps from UZEX for all lots |
| 5 | Automatic alerts and analytical reports for staff | Pre-contract queue, lot PDF report, CSV export, commission desk | Email / Telegram alerts not built | Push into Committee systems |

Non-functional: precision ≥ 90% / recall ≥ 85% — **not yet measurable without Uzbek labels; pilot plan above.** 10,000 bids in 5 minutes — not yet measured. Uzbek + Russian — Uzbek complete, Russian dictionary present. Explainability — up to 3 Uzbek reasons per lot. Human decision — yes. Data in Uzbekistan — on-premise Docker.

## 6. Costs and resources (qualitative)
- **Infrastructure:** one on-premise server running Docker Compose (API + web). The models (logistic regression, tree ensembles, IsolationForest) do not need a GPU. Budget figures: `[TODO: source]`.
- **Software:** open-source stack (Python, FastAPI, scikit-learn, LightGBM, React); repository under MIT licence; no licence fees.
- **Committee side:** department staff as reviewers (their time is the main cost and sets the queue size); an IT contact for the server and integrations; lawyers for data agreements.
- **Delivery side:** ML/data engineer, backend/DevOps engineer; frontend work for the Russian UI and alerts.
- **Partners:** UZEX, ICPPA (xarid.icppa.uz), Tax Committee, Ministry of Justice (FHDY).

## 7. Legal basis and compliance
- Competition law **O'RQ-850, articles 19 and 29** — https://lex.uz/ru/acts/6518383 — **to verify** (`docs/sources.md` R3). Administrative Liability Code art. 178 — to verify (R3).
- Presidential decree **PF-259** (26.12.2025) on competition and transparency in public procurement (`docs/sources.md` #3, R2 — URL and details to verify).
- **Law "On Personal Data"** (`[TODO: source — law number and lex.uz URL]`): each closed dataset needs a documented legal basis; minimum necessary fields; **data stays in Uzbekistan** (on-premise deployment); individual entrepreneurs pseudonymised; commission members' names not shown; access logged.
- Signal, not accusation: every PDF/CSV ends with the disclaimer; the system cannot sanction or block anything by itself.

## 8. Open questions for the Committee
1. Which of the closed datasets (section 3, Phase 2) does the Committee already have a legal right to access?
2. Can the 2025 confirmed cases be shared as lot IDs (or STIR + date) for labelling?
3. Which region and platform for the pilot?
4. Alert channel (in-system, email, Telegram) and the review SLA.
5. Who keeps commission members' PINFL — UZEX or the customer?

# Risk — Architecture

Version: 2026-12-02 · Team NeoTech · Describes the code as it exists in this repository, not the target design.

> Risk produces **risk signals** ("xavf signali", "tekshiruvga tavsiya etiladi") for human review. It does not establish violations and does not choose winners.

## 1. Overview

```mermaid
flowchart LR
  subgraph SRC[Public data sources]
    E1[etender.uzex.uz<br/>apietender.uzex.uz<br/>DealsList / GetTrade / GetCriteriaFiles]
    E4[etender main protocol PDF<br/>Protocol/DownloadPDF]
    I1[xarid.icppa.uz<br/>lot/searchlots]
    X[External labelled cartel data<br/>Imhof & Wallimann, GTI<br/>data/external, not committed]
  end

  subgraph SCR[scraper/ — polite, cached, resumable]
    PC[common.PoliteClient<br/>UA Risk-NeoTech/0.1, 1–2 s pause,<br/>backoff, cache in data/raw/]
    SE[etender.py deals]
    SP[etender_protocols.py select/fetch<br/>1 req at a time, 4–5 s, latency guard]
    SI[icppa.py lots]
  end

  subgraph PIPE[pipeline/ — raw to Parquet]
    PB[build.py<br/>etender_deals, icppa_lots]
    PP[protocols.py pdfplumber<br/>protocol_bids / lots / tech_scores / commission]
  end

  subgraph ML[ml/ — offline jobs, data/processed/*.parquet]
    EN[features.py + engine.py<br/>baseline: 6 rules + IsolationForest + SHAP<br/>lot_scores]
    PR[protocol_profiles.py<br/>P1–P8, route A/B]
    RC[refusal_chains.py<br/>refusal_pairs]
    GB[graph_build.py<br/>PageRank, betweenness, Louvain<br/>graph_*]
    TB[train_benchmark.py<br/>grouped CV + leave-one-country-out<br/>docs/benchmark.md]
  end

  subgraph APP[Serving]
    API[FastAPI api/main.py<br/>mask=1 by default, audit log]
    WEB[React dashboard web/<br/>nginx :8080, /api proxy]
  end

  DEMO[(data/demo/<br/>pseudonymised offline snapshot)]

  E1 --> SE
  E4 --> SP
  I1 --> SI
  SE & SP & SI --> PC
  PC --> PB
  PC --> PP
  PB --> EN
  PB --> RC
  PP --> PR
  PB & PP & RC & EN --> GB
  X --> TB
  PP --> TB
  EN & GB --> API
  PB & PP --> API
  DEMO -. per-file fallback .-> API
  API --> WEB
```

Deployment: `docker compose up --build` starts `api` (:8000) and `web` (:8080). The ML jobs run offline on the developer machine; the containers only read their Parquet outputs.

## 2. Data sources
| Source | Endpoint(s) | Content | Collected by |
|---|---|---|---|
| etender.uzex.uz | `POST /api/common/DealsList`, `GET /api/common/GetTrade/{id}/0`, `GET /api/Common/GetCriteriaFiles/{id}` | completed deals: customer and winner STIR, start/contract amount, participant count, status | `scraper/etender.py` |
| etender main protocol ("Asosiy bayonnoma") | `POST /api/Protocol/DownloadPDF/` | every bid price (with/without VAT), technical scores, submission time, qualification and disqualification reason, winner and reserve winner, commission members and votes | `scraper/etender_protocols.py` |
| xarid.icppa.uz (national procurement information portal) | `POST /api/v1/lot/searchlots` | lots across platforms with region, district, product classifier (enkt), contract status | `scraper/icppa.py` |
| Imhof & Wallimann; GTI (Fazekas et al.) | Mendeley Data downloads | labelled cartel data (court / authority confirmed) | manual download to `data/external/` |

Volumes and endpoints: `docs/data_plan.md`. Licences of the external datasets are still `[TODO]` in `docs/sources.md`.

## 3. Scrapers (`scraper/`)
- `common.PoliteClient`: public endpoints only, User-Agent `Risk-NeoTech/0.1 (hackathon research)`, random 1–2 s pause, retry with backoff, every response cached under `data/raw/`; re-runs skip cached pages (resumable).
- `etender.py deals` — completed-deals list.
- `icppa.py lots --start --end --types ...` — TENDER, BEST_OFFER, SIMPLIFIED_LOW_VALUE_PURCHASE, AUCTION. Attribution to https://xarid.icppa.uz is required.
- `etender_protocols.py select` picks target lots (groups random / suspicious / control / anchor) offline; `fetch` downloads PDFs one request at a time with a 4–5 s pause, pauses 10 min on slow responses or repeated errors, stops on HTTP 403. The request body carries the trade id encrypted with the public RSA key from the etender JS bundle, which is what the browser does when a user clicks "Asosiy bayonnoma".
- Long jobs run detached via `scripts/run_bg.sh` (`docs/runbook.md` §8).

## 4. Pipeline (`pipeline/`)
- `build.py` → `data/processed/etender_deals.parquet` (deduplicated by `deal_id`, adds `price_drop`) and `icppa_lots.parquet`.
- `protocols.py --jobs 4` (pdfplumber) → `protocol_bids`, `protocol_lots`, `protocol_tech_scores`, `protocol_commission` Parquet. Current sample: 665 parsed protocols, 1,595 bids (`docs/eda_v2.md`).
- Storage is Parquet. DuckDB is listed in `requirements*.txt` but the current code reads Parquet with pandas; no DuckDB database file is built yet.

## 5. ML (`ml/`)
| Module | What it does | Output | Used by API/UI today? |
|---|---|---|---|
| `features.py` + `engine.py` | Lot features with history from **earlier lots only** (no look-ahead). Score = 0.6 × weighted rules (6 rules: low competition with no price drop, captive customer, winner never discounts, single bidder, repeat pair, drop below expected) + 0.4 × IsolationForest anomaly (counted only when the price fell less than expected). Percentile-calibrated to 0–100; `qizil` if ≥ 70. SHAP (TreeExplainer on the IsolationForest) names the top anomaly feature; up to 3 Uzbek reason sentences for scores ≥ 40. | `lot_scores.parquet` | **Yes** — the red/green level, score and reasons in every view |
| `protocol_profiles.py` | Protocol profiles P1 perennial runner-up, P2 filler bidder, P3 cover pair, P4 subjective score decides, P5 commission concentration, P6 bids ≤ 10 min apart, P7 losing bid ≥ 99% of start price, P8 VAT anomaly; each tagged route A (supplier–supplier) or B (customer–supplier). | `protocol_{lot,firm,pair,commission}_profiles.parquet` | Not in the score. `api/eda.py` can serve them but is **not mounted** in `api/main.py` yet |
| `refusal_chains.py` | Winner refuses → lot passes to the reserve winner; repeated, reciprocal and closed-loop (3–4 firm) hand-offs. Current result: 2,211 lots, 158 repeated pairs, 29 reciprocal pairs, 10 loops (`docs/risk_profiles.md`). | `refusal_pairs.parquet` | Not in the score. Hand-offs appear only as `handoff` edges / radar axis in the network graph |
| `graph_build.py` | Multi-type graph: supplier, customer, category, region nodes; contract, co-bid, hand-off, sells, located edges. PageRank, sampled betweenness (k = 256), Louvain communities (seed 42), node risk = red lots over-represented ≥ 2× the global red share (descriptive), radar of 6 signals. | `graph_{nodes,edges,clusters,timeline}.parquet`, `graph_meta.json` | **Yes** — `/tarmoq` network page, company profile |
| `train_benchmark.py` | Real-label benchmark on external data: LogisticRegression, RandomForest, LightGBM, XGBoost, CatBoost vs a single-screen rule and IsolationForest; grouped 5-fold CV and leave-one-country-out; FULL vs TRANSFER feature sets. | `docs/benchmark.md`, `uz_bid_screen_scores.parquet`, `uz_lot_model_scores.parquet` | Benchmark shown as a document; its Uzbek scores are **not** used for red/green |
| `scripts/build_eda_summary.py` | Collects EDA and profile numbers into one JSON. | `eda_summary.json` | Via `api/eda.py` once mounted |

## 6. API (`api/`, FastAPI)
- Data access (`store.py`): Parquet files resolved in `DATA_DIR` with a **per-file fallback to `data/demo/`**; mtime-based cache, so regenerated files are picked up without restart; caches are warmed at startup.
- Main endpoints: `/api/health`, `/api/stats/overview`, `/api/lots` (filters: level, text, customer/winner STIR, dates, min score; sort; paging), `/api/lots/{trade_id}`, `/api/companies/{stir}`, `/api/graph`, `/api/network/*` (graph-analyst router, with `network_fallback.py` if it fails to import), `/api/export/lots.csv`, `/api/report/{trade_id}.pdf`.
- Committee workflow: `/api/nazorat` (pre-contract queue = etender status "Баённома шакллантирилган"), `/api/review` + `/api/review/settings` (staff, lots per inspector per day, SLA hours) + `/api/review/{trade_id}` (status, assignee, urgent flag, comment).
- Customer commission view: `/api/komissiya/customers`, `/lots`, `/report/{id}`, `/action/{id}` (ask bidders for explanation / refer to the Committee / mark no risk with a comment).
- Every response carries `X-Response-Time-ms`. Swagger UI at `/api/docs`.

## 7. Dashboard (`web/`)
Vite + React + TypeScript + Tailwind. Routes: `/` overview, `/nazorat` Committee queue, `/komissiya` customer commission desk, `/lots`, `/lots/:tradeId` lot card, `/companies/:stir`, `/tarmoq` network graph (lazy-loaded), `/kompaniya/:id` network profile, `/haqida` about. A session role switches between Committee and commission views. UI dictionaries exist for Uzbek (default), Russian and English (`web/src/i18n/`).

## 8. Deployment (`docker-compose.yml`)
- `api`: `Dockerfile.api` (python:3.11-slim, non-root user), `requirements-api.txt`, healthcheck on `/api/health`. `data/processed` and `data/demo` mounted read-only; the demo snapshot is also baked into the image.
- `web`: `Dockerfile.web` (Node 22 build → nginx), proxies `/api` to the API, starts after the API is healthy.
- Offline: after one build with internet, `docker compose up` needs no network; the demo never calls procurement websites (`docs/runbook.md`).
- Review state and audit log are a JSON file (`REVIEW_STATE_PATH`); in Docker the data mount is read-only, so mount a volume to persist it.

## 9. Privacy and security layer
- **Pseudonymisation** (`api/masking.py`): individuals are detected by TIN starting with 4/5/6, a 14-digit PINFL, or YTT / ЯТТ / ИП / "yakka tartibdagi" in the name, and replaced by `YTT-<6 hex>` (salted SHA-256, salt from `MASK_SALT`). Deterministic, so graph links still work. `mask=1` is the default on every endpoint; the UI toggle is "Niqoblash".
- **No commission names**: `protocol_commission.parquet` is never put in the demo snapshot; the API exposes only the commission size; `protocol_profiles.py` identifies a commission composition by a hash of the sorted names.
- **Snapshot check**: `scripts/make_demo_snapshot.py` masks individuals and fails with `PERSONAL-DATA CHECK FAILED` if anything slips through.
- **Routing**: customer–supplier signals are never shown in customer-facing views (`api/labels.py` ROUTING, `/komissiya` filters them out).
- **Audit log**: every status, assignee, urgent-flag, settings change and commission action is logged with actor and time (`api/review.py`).
- **Disclaimer** on CSV and PDF: the result is a risk signal, not a finding.
- **No closed data**: IP, PINFL, kinship and e-invoice signals are not collected; they need official integration (`docs/rollout.md`).
- Not yet implemented: authentication / role-based access on the API (roles are a UI session switch only), append-only audit storage.

## 10. Model status (honest)
- **Live score = temporary baseline** (`ml/engine.py`). It is percentile-calibrated: 70 ≈ 97th percentile, so the ~3% red share is a consequence of the calibration, not a finding. The final threshold must come from test metrics on real labels (`docs/model_plan.md`).
- **Benchmark on external labelled data** (`docs/benchmark.md`):
  - In-domain (Imhof FULL, grouped 5-fold CV): LightGBM PR-AUC **0.743** vs cartel base rate **40.5%** (≈ 0.41). Models clearly beat chance inside a known market.
  - New market (leave-one-country-out): the simple CV screen (`Rule: mean3cvbid`, PR-AUC **0.593**) beats every ML model (best TRANSFER model LogisticRegression **0.551**; best FULL model RandomForest **0.472**). A simple screen transfers better than ML.
  - GTI lot-level TRANSFER features (computable from Uzbek etender data) are weak: best leave-one-country-out PR-AUC 0.418 vs base rate 36.9%.
- **Applied to Uzbek data**, the selected models are not calibrated: the bid-screen model gives a median probability of 0.873 even for the random sample group and 0.622 for the control group (660 protocol lots); the lot model puts 54.5% of 88,945 etender lots at ≥ 0.5. These outputs are therefore not used for red/green.
- **No Uzbek labelled data exists yet.** Precision/recall for Uzbekistan are not measurable until the Committee's confirmed cases are available (pilot, `docs/rollout.md`).
- Not yet in the score: protocol profiles (P1–P8), refusal chains, the benchmark models.

## 11. Commands
```bash
python -m scraper.etender deals
python -m scraper.icppa lots --start 2025-12-01 --end 2026-12-01 --types TENDER BEST_OFFER SIMPLIFIED_LOW_VALUE_PURCHASE AUCTION
python -m scraper.etender_protocols select && python -m scraper.etender_protocols fetch
python -m pipeline.build
python -m pipeline.protocols --jobs 4
python -m ml.engine
python -m ml.protocol_profiles
python -m ml.refusal_chains
python -m ml.graph_build
python -m ml.train_benchmark
python scripts/build_eda_summary.py
python scripts/make_demo_snapshot.py
docker compose up --build
```

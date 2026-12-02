# Risk — CLAUDE.md

Team **NeoTech**. Project: automatic screening of public procurement for bid rigging (collusion) and affiliation.
Hackathon: **AI Competition & Consumer Protection Challenge 2026** (organiser: Competition Promotion and Consumer Protection Committee of Uzbekistan). Tashkent, 2–4 Dec 2026, 48h offline, prize 150M UZS.
Track: AI for Competition → **AI-10 "Detecting collusion in tenders"**.
- Official problem: cartels are found only after complaints (reactive model).
- Expected solution: screening prototype on open procurement data — recurring co-bidders, price fixing, matching requisites.

## Judging must-haves (organisers' list) — every one must be visible in the demo
1. Trained AI/ML model + benchmark results → `ml/`, `docs/benchmark.md`
2. Real-time analytical dashboard or bot → `web/` + `api/`
3. Security, privacy and explainable AI (XAI) layer → SHAP/rule explanations, pseudonymization toggle
4. Live demo of a working system → golden path (see `.claude/skills/demo-and-pitch`)
5. Rollout plan for government & business systems → `docs/rollout.md`
6. Open-source repository + technical docs → `README.md`, `docs/`

## Key facts for the pitch (sources in `docs/sources.md` — never invent numbers)
- 2025: 28,304 anti-competitive actions found in 16,135 public procurement tenders; 685 = affiliation between participants, 61 = customer–participant affiliation (Competition Committee via daryo.uz).
- Karakalpakstan, H1 2026: 345 tenders analysed, 842 violations; participants split regions, same firms always bid together and one always won (kursiv.media).
- Presidential decree PF-259 (26.12.2025): strengthens competition and transparency in public procurement; publishing procurement results on a dedicated portal becomes mandatory.

## Team
- Musayev Eldor — PM / captain (demo script, pitch, priorities)
- Ubaydullayev G'iyosiddin — ML engineer (screening model, XAI)
- Diyorbek Ibragimov — DevOps (scraper infra, Docker, deploy)
- No frontend dev → Claude builds the dashboard. Keep it simple and reliable.

## Data sources
- **etender.uzex.uz → "Amalga oshgan bitimlar"** (`/deals-list`, ~165k lots). Per lot: lot number, protocol date, title, customer name + STIR (TIN), winner name + STIR, start amount, contract amount, currency, customer type, participant count, participant list ("Ishtirokchilar" modal), "Asosiy bayonnoma" (main protocol) file — may contain losing bids' prices (VERIFY). Lot page: `/lot/<id>`.
- **xarid.uzex.uz → "Amalga oshgan bitimlar"** (auction, e-shop, best offer, tender; ~225k auction lots). Card: start/contract amount, customer & winner STIR, number of offers, product category, dates.
- Both are SPAs → find internal JSON endpoints via DevTools/network first; Playwright only as fallback.
- If organisers provide a dataset, it becomes the primary source; scraper is supplementary.

### Scraping rules (mandatory)
- Only public pages; never anything behind login.
- 1–2 s pause between requests, concurrency ≤ 2.
- User-Agent contains team name: `Risk-NeoTech/0.1 (hackathon research)`.
- Cache every raw response in `data/raw/`; never fetch the same page twice; scrapers must be resumable.

## Tech stack (change only after justifying to the user)
- Python 3.11 target (Docker `python:3.11-slim`; local dev machine has 3.13, which also works). `pip` + venv (`uv` not installed).
- Data: DuckDB + Parquet (`data/processed/`).
- ML: pandas, scikit-learn, LightGBM, IsolationForest, SHAP; graph: NetworkX (Louvain).
- API: FastAPI.
- Dashboard: Vite + React + TypeScript + Tailwind + Recharts + `react-force-graph`. **UI text in Uzbek (Latin).**
- Docker Compose (api + web), one command; offline demo snapshot in `data/demo/`.

## Architecture
1. **Ingestion:** scraper → raw JSON → clean tables: `lots`, `bidders` (lot_id, company, stir, bid_price if any, is_winner), `customers`, `companies`.
2. **Screening signals** (lot or company-pair level):
   - Price drop `(start − contract)/start`; ~0% drop + few bidders = risk.
   - Share of single/two-bidder lots (by customer, category).
   - Winner concentration: HHI per customer, top supplier share.
   - Co-bidders: pairs that always bid together but never really compete (co-bidding graph, Jaccard).
   - Bid rotation; market sharing by region.
   - Cover bidding (if losing prices available): OECD screens — CV, relative distance (RD), skewness, kurtosis.
   - Name/requisite similarity (company names, address/phone if available).
3. **Model (team rule: nothing preset, everything data-driven):** collect data → feature EDA (numerical vs categorical) → define a REAL target (preferably public labelled cartel datasets; Uzbek real cases for validation; synthetic injection only as a stress test) → train/test split (grouped, leakage-free) → train several models (LogReg, RF, LightGBM/XGBoost, CatBoost, IsolationForest & rules as baselines) → pick the best by test metrics (PR-AUC, precision/recall, precision@k). The red/green threshold and red share also come from test metrics — never preset, never claim the user approved a number they did not. Output: **binary qizil / yashil** (team decision 2026-12-02) + 0–100 score. Full plan: `docs/model_plan.md`. `ml/engine.py` is only a temporary baseline.
4. **XAI:** per lot, top-3 signals with SHAP/rule explanation, one Uzbek sentence each.
5. **Benchmark:** inject synthetic cartel scenarios into real data → precision@k / recall; check patterns similar to publicly reported committee cases. Write to `docs/benchmark.md`.
6. **Dashboard pages:** (1) overview — risky lots count, amount, region chart; (2) risky lots list with filters; (3) lot card — score + explanation; (4) company network graph; (5) "Send case to committee" — PDF/CSV export.

## Legal & ethical rules (non-negotiable)
- The system **never accuses**; it only emits a **risk signal**. UI/pitch wording: "tekshiruvga tavsiya etiladi" (recommended for review), NEVER "qonunbuzarlik aniqlandi" (violation detected).
- Individual entrepreneurs (YTT) names may be personal data → demo mode has a **pseudonymization toggle** (part of the privacy/XAI layer).
- Never call a real company a "cartel" in the demo.
- Every number/fact has a source in `docs/sources.md`.
- See `.claude/skills/legal-guardrails`.

## Folder layout
```
scraper/      # uzex clients, polite fetcher, raw cache
pipeline/     # raw -> parquet/duckdb clean tables
ml/           # signals, graph, model, benchmark, explanations
api/          # FastAPI app
web/          # Vite React dashboard
data/raw/     # cached raw responses (gitignored)
data/processed/  # parquet + duckdb (gitignored)
data/demo/    # small offline snapshot (committed)
docs/         # architecture, benchmark, rollout, sources
scripts/      # one-off helpers, EDA
```

## Commands
```bash
python -m venv .venv && source .venv/Scripts/activate   # Windows Git Bash
pip install -r requirements.txt
python -m scraper.etender deals                         # resumable, cached (avoid deep pagination: server load)
python -m scraper.icppa lots --start 2025-12-01 --end 2026-12-01 --types TENDER BEST_OFFER SIMPLIFIED_LOW_VALUE_PURCHASE AUCTION
python -m pipeline.build                                # raw -> data/processed (needed before protocol select)
python -m scraper.etender_protocols select              # choose target lots (reads etender_deals.parquet)
python -m scraper.etender_protocols fetch               # protocol PDFs, 4-5 s/req, latency guard
python -m pipeline.protocols --jobs 4                   # PDFs -> protocol_bids/commission/lots parquet
python -m ml.engine                                     # temporary baseline -> lot_scores.parquet
python -m ml.protocol_profiles                          # P1-P8 -> protocol_*_profiles.parquet
python -m ml.refusal_chains                             # -> refusal_pairs.parquet
python -m ml.graph_build                                # -> graph_*.parquet (needs lot_scores, refusal_pairs, protocol_bids)
python -m ml.train_benchmark                            # external labelled data -> docs/benchmark.md
python scripts/build_eda_summary.py                     # -> data/processed/eda_summary.json
python scripts/make_totals.py                           # full-population KPI totals -> totals.json
python scripts/export_tables.py                         # Excel/CSV for manual EDA (data/export, gitignored)
python scripts/make_demo_snapshot.py                    # -> data/demo (pseudonymised)
uvicorn api.main:app --reload --port 8000
cd web && npm install && npm run dev                    # http://localhost:5173
docker compose up --build                               # api :8000 + web :8080
pytest -q
```
(Commands are the target contract; keep this list in sync as modules are created.)

## Working rules
- After every significant change, verify it actually runs.
- **Never break the demo golden path.** Run `/demo-check` before risky merges.
- Commit to git every 2–3 hours (small, descriptive commits) and **push after every commit**. `origin` has two push URLs, so a plain `git push` updates both repos:
  - https://github.com/diyorbek20037773/risk_for_consumer_projection
  - https://github.com/bojxonainstitu/risk_for_consumer_protection
  Before pushing, make sure no personal data (officials' names, YTT names, PINFL) or raw data is in the diff — the repos may be public.
- Secrets only in `.env` (gitignored); never read or commit `.env`.
- Time is scarce: simple and working beats clever.
- If a decision may cost >1h, or data differs from expectations → stop and give the user options.
- Mark assumptions explicitly; never invent numbers.
- Talk to the user in Uzbek; code, comments and files in English; UI strings in Uzbek (Latin).

## 48-hour plan (`/status` measures against this)
| Phase | Scope | Status |
|---|---|---|
| P0 — now, sequential | setup, scraper, schema, EDA, first rules | in progress |
| P1 | all signals, graph, model, risk score, benchmark v1 | todo |
| P2 (parallel with P1) | API + dashboard (list + lot card first, then graph) | todo |
| P3 | XAI texts, pseudonymization, report export, Docker, offline snapshot | todo |
| P4 | QA, golden path, speed, visual polish, `docs/` (architecture, benchmark, rollout, sources) | todo |
| P5 | pitch, 3 full demo rehearsals, backup video recording | todo |

Update the Status column as phases complete.

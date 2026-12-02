# TenderScan AI

**Proactive screening of public procurement for bid rigging and affiliation — explainable, privacy-aware, open source.**

Team **NeoTech** · AI Competition & Consumer Protection Challenge 2026 · Track AI-10 "Detecting collusion in tenders".

> TenderScan AI produces **risk signals** for human review. It does not establish violations.

## Problem
Bid-rigging cartels in public procurement are typically detected only after complaints. TenderScan AI screens every completed deal on open UZEX procurement data and ranks lots and company groups by collusion risk, with a plain-language explanation for each score.

## Features (planned)
- Ingestion of public completed deals from etender.uzex.uz and xarid.uzex.uz
- Screening signals: price drop, low competition, winner concentration (HHI), co-bidding pairs, bid rotation, market sharing, cover bidding screens, name similarity
- 0–100 risk score (rules + IsolationForest + weak-label LightGBM) with SHAP-based Uzbek explanations
- Company co-bidding network with community detection
- Dashboard (Uzbek UI), pseudonymization mode, CSV/PDF case export
- Benchmark on injected synthetic cartel scenarios

## Quick start
```bash
docker compose up --build        # api :8000, web :8080
```
Development:
```bash
python -m venv .venv && source .venv/Scripts/activate
pip install -r requirements.txt
uvicorn api.main:app --reload
cd web && npm install && npm run dev
```

## Repository layout
`scraper/` · `pipeline/` · `ml/` · `api/` · `web/` · `data/{raw,processed,demo}/` · `docs/` · `scripts/`

## Docs
- [Architecture](docs/architecture.md) · [Benchmark](docs/benchmark.md) · [Rollout plan](docs/rollout.md) · [Sources](docs/sources.md)

## Team
Musayev Eldor (PM) · Ubaydullayev G'iyosiddin (ML) · Diyorbek Ibragimov (DevOps)

## License
MIT

# Risk

**Proactive screening of public procurement for bid rigging and affiliation — explainable, privacy-aware, open source.**

Team **NeoTech** · AI Competition & Consumer Protection Challenge 2026 · Track AI-10 "Detecting collusion in tenders".

> Risk produces **risk signals** for human review. It does not establish violations.

## Problem
Bid-rigging cartels in public procurement are typically detected only after complaints. Risk screens every completed deal on open UZEX procurement data and ranks lots and company groups by collusion risk, with a plain-language explanation for each score.

## Features
- Ingestion of public completed deals from etender.uzex.uz and xarid.uzex.uz
- Screening signals: price drop, low competition, winner concentration (HHI), co-bidding pairs, bid rotation, market sharing, cover bidding screens, name similarity
- 100-point risk-indicator score (model v2, `docs/model_v2.md`): data-driven points per indicator, reasons + "what to check" in Uzbek/Russian/English, VM-653 references; qizil = ≥ 2 indicators and fits the Committee's daily capacity queue
- PU learning (CatBoost + SHAP) for "who to check first"; placebo test and competition-effect estimate (`docs/benchmark.md`)
- Integration catalogue for VM-653 item 4 (`docs/integrations.md`) and a clearly labelled SYNTHETIC "after integration" scenario (`docs/synthetic_integration.md`)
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
- [Architecture](docs/architecture.md) · [Benchmark](docs/benchmark.md) · [Rollout plan](docs/rollout.md) ([o'zbekcha](docs/rollout_uz.md)) · [Sources](docs/sources.md)
- [Runbook](docs/runbook.md) · [Data plan](docs/data_plan.md) · [Model plan](docs/model_plan.md) · [Risk profiles](docs/risk_profiles.md) · [Risk framework](docs/risk_framework.md) · [World Bank ToR mapping](docs/wb_tor_mapping.md)

## Team
Musayev Eldor (PM) · Ubaydullayev G'iyosiddin (ML) · Diyorbek Ibragimov (DevOps)

## License
MIT

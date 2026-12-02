---
description: Project status vs. the 48-hour plan — what is done, what is left, next 3 tasks
---
Report TenderScan AI status in Uzbek, concisely.

1. Read the "48-hour plan" table in CLAUDE.md.
2. Inspect the repo to determine real progress (do not trust the table blindly): `git log --oneline -15`, `git status --short`, existence and content of `scraper/`, `pipeline/`, `ml/`, `api/`, `web/`, `data/processed/` (row counts via DuckDB if parquet exists), `data/demo/`, `docs/` files, and scraper progress in `logs/` / `data/raw/*/_state.json`.
3. Output:
   - **Faza holati**: each phase P0–P5 → tayyor / jarayonda / boshlanmagan, with one-line evidence.
   - **Ma'lumot**: lots/bidders collected so far, scraper running or not.
   - **Xavflar**: anything blocking the golden path or behind schedule.
   - **Keyingi 3 vazifa**: concrete, ordered, with suggested owner (Eldor / G'iyosiddin / Diyorbek / Claude) and subagent.
4. If phases changed, update the Status column in CLAUDE.md.
$ARGUMENTS

---
name: demo-and-pitch
description: The demo golden path (exact click sequence that must always work), pitch structure (problem → numbers → live demo → XAI → rollout → team), judging-criteria mapping, and the jury question bank with answers. Use for pitch prep, demo rehearsal and QA of the demo flow.
---
# Demo & pitch

## Golden path (must ALWAYS work — offline too)
1. `docker compose up` (or fallback: venv + `npm run preview`) → open `http://localhost:8080`.
2. **Umumiy ko'rinish**: KPI tiles show real numbers from the dataset; risk distribution chart.
3. **Nazorat** → today's capacity queue (10 inspectors × 8 lots); qizil = ≥ 2 point-carrying indicators and fits the queue.
4. Open the pre-chosen demo lot (ID in `data/demo/demo_lot.txt`, currently 452941 — Forish refusal ring) → qizil,
   Xavf balli 33/100 (max in data 44), points table (+11 refusal ring, +11 hand-off repeat, +11 low competition), "Tekshirish" steps, VM-653 chips.
5. On the lot card click **Tarmoqda ko'rish** (company profile) → **Guruhni ochish (G1)** → refusal ring group: 4 firms, 23 hand-offs (`/api/groups/G1`). In Nazorat, AI-tagged rows are under the "AI" tab.
5b. (Optional, 20 s) **/ssenariy** — SINTETIK "after VM-653 integration" scenario: open data PR-AUC 0.03 → integrated 0.82 (medium hiding). Always say "sintetik ssenariy".
6. Toggle **Niqoblash** → YTT names/STIRs become aliases everywhere.
7. Back to lot → **Qo'mitaga yuborish** → PDF downloads with score, explanations, sources and disclaimer.
8. (Optional) Show `docs/benchmark.md` numbers on a slide.
Target duration: 2 min 30 s.

## Pitch (5:00)
| Time | Section | Content |
|---|---|---|
| 0:00–0:40 | Muammo | Cartels found only via complaints (reactive). Facts: 2025 — 28 304 violations in 16 135 tenders; Karakalpakstan H1 2026 case. |
| 0:40–1:00 | Yechim | Risk: proactive screening of every completed deal on open data. |
| 1:00–3:30 | Jonli demo | Golden path above. |
| 3:30–4:00 | XAI & maxfiylik | Every score explained; signal ≠ accusation; pseudonymization. |
| 4:00–4:30 | Benchmark | precision@k / recall on injected scenarios (numbers from docs/benchmark.md). |
| 4:30–4:50 | Joriy etish | Pilot with Committee → API integration with UZEX / procurement portal (PF-259) → regional dashboards. |
| 4:50–5:00 | Jamoa | NeoTech: Eldor (PM), G'iyosiddin (ML), Diyorbek (DevOps). |

## How to sell the AI (team decision 2026-12-02)
- PU learning / "AI naqsh tahlili" answers **"kimni birinchi tekshirish kerak?"**, not **"kim aybdor?"**.
- Pitch line: "Qo'mitada 9–10 xodim bor. AI ularning vaqtini eng ko'p foyda beradigan lotlarga yo'naltiradi — qaror esa har doim inson tomonidan qabul qilinadi."
- Never present a PU score as a probability or as evidence of guilt.

## Judging criteria → moment
| Criterion | Where shown |
|---|---|
| Trained model + benchmark | Benchmark slide + model section of README |
| Real-time dashboard | Whole demo; `/api/lots` live queries |
| Security, privacy, XAI | Explanations on lot card, Niqoblash toggle, legal disclaimer |
| Live demo | Golden path |
| Rollout plan | Rollout slide + docs/rollout.md |
| Open source + docs | GitHub link on last slide, docs/ |

## Jury question bank (expand in docs/jury_qa.md)
1. **Labellar yo'q, model nimani o'rgandi?** — Weak supervision + unsupervised anomaly; validated by synthetic injection; ready to retrain on committee's confirmed cases.
2. **False positive ko'p bo'lsa?** — It's a prioritisation tool; top-k reviewed by humans; threshold adjustable; precision@k reported.
3. **Ma'lumot qayerdan?** — Public UZEX "completed deals" pages, polite scraping, cached; ready to switch to official API/dataset.
4. **Shaxsiy ma'lumotlar?** — Only public data; YTT pseudonymization; no accusations; audit log.
5. **Qanday joriy etiladi?** — Rollout plan: pilot 1 region → integration → national.
6. **Real vaqtda?** — New deals ingested incrementally; scoring < 1 s per lot.
7. **Kartellar moslashib olsa?** — Multiple independent signals + graph; retraining loop with confirmed cases.
8. **Nimasi bilan mavjud tizimlardan farq qiladi?** — Proactive, explainable, network-level, open source.

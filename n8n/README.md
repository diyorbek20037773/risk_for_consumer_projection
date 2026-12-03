# n8n orchestration

n8n is the orchestrator: it only starts our existing Python modules in order and routes their results. All analysis stays in Python (`agent/`, `ml/`, `pipeline/`). The pipeline runs locally, with no LLM and no external AI API.

| Workflow | File | Trigger | What it does |
|---|---|---|---|
| Risk — AI agent orkestratori | `workflows/01_risk_agent.json` | Manual (replay demo), every 30 min (live) | `agent.run` (watch → read → registry → compare → score → queue) → `agent.requirements analyse` (VM-653) → read `agent_cases.json` → summary → IF recommended → publish (node **disabled** by default) |
| Risk — kunlik ma'lumot pipeline | `workflows/02_data_pipeline.json` | Daily 06:00 | `scraper.etender deals` → `pipeline.build` → `ml.engine` → `ml.protocol_profiles` ∥ `ml.refusal_chains` → `ml.graph_build` → runs workflow 01 |
| Risk — xatolar monitoringi | `workflows/03_errors.json` | Error Trigger (error workflow of 01 and 02) | appends workflow/node/time to `data/agent/n8n_errors.log` |

All workflows are imported **inactive**. Activating 01 or 02 starts scheduled runs. The 02 runs hit public sites politely (1–2 s pause, cache). The publish node in 01 pushes to the public `agent-feed` branch, so enable it on purpose only.

## Run (Windows, Git Bash)

```bash
# one-time install (outside the repo)
mkdir -p /d/tools/n8n && cd /d/tools/n8n && npm install n8n

# start (from the repo root)
bash n8n/start.sh            # imports workflows, then opens http://localhost:5678
```

On first open, n8n asks you to create the local owner account. That account stays on this machine.

Paths in the workflows are absolute (`D:\myprojects\hackathon_consumer_protection`). Change them if the repo lives elsewhere.

## Environment set by `start.sh`
- `N8N_USER_FOLDER=/d/tools/n8n/data`: n8n's own DB, separate from the repo and from `~/.n8n`.
- `NODES_EXCLUDE=[]`: n8n 2.x disables the Execute Command node by default; we need it to start Python.
- `N8N_RESTRICT_FILE_ACCESS_TO`: the Read File node may read only `data/agent/`.

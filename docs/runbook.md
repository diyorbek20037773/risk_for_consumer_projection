# Risk — Runbook

Operational guide for running the demo at the venue (Tashkent, 2–4 Dec 2026), with
fallbacks for no internet, no Docker and a failed laptop.

| Service | URL | Health |
|---|---|---|
| Dashboard (nginx) | http://localhost:8080 | `curl http://localhost:8080/` |
| API (FastAPI) | http://localhost:8000 | `curl http://localhost:8000/api/health` |
| API via dashboard proxy | http://localhost:8080/api/ | `curl http://localhost:8080/api/health` |

## 1. Start (primary: Docker)

Prerequisite: Docker Desktop running (`docker info` prints a server version).

```bash
cp .env.example .env        # first time only; set MASK_SALT
docker compose up --build   # foreground; Ctrl+C stops
# or detached:
docker compose up -d --build
docker compose ps           # both services should be "healthy"
docker compose logs -f api  # follow API logs
docker compose down         # stop
```

- `api` starts first; `web` waits until the API healthcheck (`/api/health`) passes.
- Both services have `restart: unless-stopped`, so they come back after a Docker
  Desktop restart.
- **Build the images once while you still have internet** (pulls `python:3.11-slim`,
  `node:22-alpine`, `nginx:alpine` and the pip/npm packages). After that,
  `docker compose up` (without `--build`) works fully offline. Rebuilding offline
  works only as long as the layer cache is intact.

## 2. Data and offline mode

- The API reads parquet files from `DATA_DIR` (Docker: `./data/processed` mounted
  read-only at `/app/data/processed`). **Every file missing there falls back to
  `data/demo/`**, the committed offline snapshot. No network access is needed at
  runtime — the demo never calls the procurement websites.
- `data/demo/` is also baked into the API image, so the container works even with
  an empty `data/processed/` (e.g. a fresh clone).
- To force demo-only mode (e.g. the full data is corrupt): set `DATA_DIR` to a path
  that does not exist, or temporarily rename `data/processed`.

### Regenerating the snapshot

```bash
source .venv/Scripts/activate          # Windows Git Bash
export PYTHONIOENCODING=utf-8
python scripts/make_demo_snapshot.py   # reads data/processed, writes data/demo
```

Contents: all red lots (`risk_level == 'qizil'` — no fixed red share; the count
follows whatever the current model outputs), a random sample of 3,000 green lots
(seed 42) and every lot with a parsed protocol (so offline lot cards still show
bidders; disable with `--no-protocol-lots`), plus the matching rows of
`etender_deals`, `protocol_bids`, `protocol_lots`, `protocol_tech_scores`, and the
xarid lots (`icppa_lots`). `protocol_commission.parquet` is **never** included
(commission members' names are personal data).

Individuals (TIN starting with 4/5/6, 14-digit PINFL, YTT/ЯТТ/ИП/"yakka tartibdagi"
legal forms, or a patronymic in the name) are replaced by `YTT-<6 hex>`; the script
fails with `PERSONAL-DATA CHECK FAILED` if anything slips through, and refuses to
write more than 50 MB. Check the printed summary before committing `data/demo/`.
Docker picks up the new snapshot without a rebuild (it is bind-mounted).

## 3. Fallback: no Docker (venv + Vite preview)

Use if Docker Desktop will not start (WSL/Hyper-V issue, corporate laptop, etc.).

```bash
# terminal 1 — API
python -m venv .venv && source .venv/Scripts/activate   # first time only
pip install -r requirements-api.txt                     # or requirements.txt (full)
export PYTHONIOENCODING=utf-8
uvicorn api.main:app --host 127.0.0.1 --port 8000

# terminal 2 — dashboard
cd web
npm ci            # first time only (needs internet or a filled npm cache)
npm run build
npx vite preview --port 8080 --strictPort
```

`vite preview` reuses the `/api` proxy from `vite.config.ts` (`preview.proxy`, or
`server.proxy` when no preview proxy is set) and forwards it to `http://localhost:8000`.
If the dashboard shows network errors, check that the proxy is configured and that
the API is up (`curl http://localhost:8000/api/health`).

Last resort (no Node at all): the API alone still serves `/api/docs` (Swagger UI)
for showing endpoints, and the backup video (section 7) covers the dashboard.

## 4. No internet at the venue

Nothing in the demo path needs internet once images/packages are installed:

- [ ] Docker images built at least once (`docker images | grep risk-`).
- [ ] `.venv` created and `pip install -r requirements.txt` done.
- [ ] `web/node_modules` present and `npm run build` succeeded.
- [ ] `data/demo/` present (committed) — `ls data/demo`.
- [ ] Backup video copied locally (section 7).
- [ ] Fonts/assets are bundled (no CDN links in `web/index.html`).

Smoke test with Wi-Fi turned **off**: `docker compose up -d`, open
http://localhost:8080, click through the golden path (overview → red lot card →
graph → PDF export).

## 5. Troubleshooting

| Symptom | Fix |
|---|---|
| `failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine` | Docker Desktop is not running. Start it from the Start menu (or `"C:\Program Files\Docker\Docker\Docker Desktop.exe"`), wait for "Engine running", re-check with `docker info`. If it never starts, use section 3. |
| `Bind for 0.0.0.0:8080 failed: port is already allocated` / `address already in use` | Find the process: `netstat -ano \| findstr :8080` then `taskkill /PID <pid> /F` (PowerShell/cmd). Or use other ports: set `WEB_PORT=8081` / `API_PORT=8001` in `.env`. |
| `web` stuck in "waiting" / never starts | API is unhealthy: `docker compose logs api`. Typical causes: corrupt parquet in `data/processed` (move it away → demo fallback), import error after an API change (rebuild: `docker compose up -d --build api`). |
| Dashboard loads but data calls fail (502) | `docker compose ps` — API restarting? `docker compose logs --tail 100 api`. |
| Old UI after a change | Rebuild web: `docker compose up -d --build web`, hard-refresh the browser (Ctrl+F5). |
| `npm ci` fails offline | Use the already-built image (`docker compose up` without `--build`), or `npm run build` on the backup laptop and copy `web/dist`. |
| Cyrillic garbled in Python output | `export PYTHONIOENCODING=utf-8`. |
| Health check | `docker inspect --format '{{json .State.Health}}' risk-api-1` |

## 6. Laptop failure — backup laptop steps

Keep a **second laptop prepared before the demo day**, not during it.

Preparation (day 1, with internet):
1. `git clone` the repo (either remote; both receive every push).
2. Copy the full `data/processed/` from the main laptop via USB stick (it is
   gitignored); without it the demo still runs on `data/demo/`.
3. Run `docker compose up -d --build` once (fills the image cache) **and** set up the
   no-Docker fallback (`.venv`, `pip install -r requirements.txt`, `cd web && npm ci && npm run build`).
4. Copy the backup video locally.
5. Test HDMI/USB-C output to a projector and the screen resolution (1280×720).

Switch-over (target < 3 minutes):
1. Announce "switching to the backup machine" — the presenter continues with the
   pitch slides meanwhile.
2. On the backup laptop: `git pull` (if network available), `docker compose up -d`
   (no `--build`), open http://localhost:8080.
3. If Docker fails → section 3. If everything fails → play the backup video.

A USB stick with the repo, `data/processed/`, built `web/dist/`, the video and the
slides (PDF) stays with the captain.

## 7. Recorded backup video

- Recorded during phase P5 (golden path, 3–4 min, 1280×720 or 1920×1080, MP4/H.264).
- Canonical location: **`demo/backup/risk_demo.mp4`** on both laptops and on
  the USB stick, plus a cloud copy (team Google Drive) — link to be added here:
  `[TODO: link]`. Do **not** commit the video to git (size; may show unmasked data).
- Record with masking ("Niqoblash") **on**.

## 8. Long-running scraper / pipeline jobs

Scrapers are resumable (every response is cached in `data/raw/`; re-running the
same command skips cached pages). Run them detached with logs in `logs/`:

```bash
scripts/run_bg.sh start etender_protocols -m scraper.etender_protocols fetch
scripts/run_bg.sh status etender_protocols   # running? last log lines
scripts/run_bg.sh tail   etender_protocols   # follow log (Ctrl+C stops following only)
scripts/run_bg.sh stop   etender_protocols
```

stdout/stderr go to `logs/<name>.stdout`, PID to `logs/<name>.pid`; the scrapers'
own logs are `logs/<name>.log`. After a crash or reboot, just `start` again.
Respect the scraping rules in `CLAUDE.md` (≤ 2 concurrent requests, 1–2 s pause).

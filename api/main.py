"""Risk API — run: uvicorn api.main:app --port 8000

Env: DATA_DIR (default data/processed, per-file fallback data/demo), MASK_SALT, CORS_ORIGINS.
"""
from __future__ import annotations

import csv
import io
import logging
import os
import time
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import Response, StreamingResponse
from pydantic import BaseModel, Field

from . import graph as graph_mod
from . import i18n as I
from . import labels as L
from . import nazorat as N
from . import review as R
from . import service as S
from .report import build_pdf
from .store import cache, lots, protocols

log = logging.getLogger("risk.api")

# Network analysis router: the graph-analyst's api/network.py wins when it imports cleanly;
# otherwise the fallback serves the same contract from lot_scores + protocol bids.
try:
    from .network import router as network_router  # type: ignore[import-not-found]
    NETWORK_SOURCE = "network"
except Exception as _e:  # noqa: BLE001 - any import problem must not take the API down
    from .network_fallback import router as network_router
    NETWORK_SOURCE = f"fallback ({type(_e).__name__})"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Warm caches so the first demo click is fast; never fail startup on missing data.
    t = time.perf_counter()
    try:
        lots()
        protocols()
        S.overview(True)
        S.history()
        graph_mod.full_graph()
        if NETWORK_SOURCE.startswith("fallback"):
            from .network_fallback import net
            net()
        log.warning("Risk data warmed in %.1fs", time.perf_counter() - t)
    except Exception as e:  # noqa: BLE001
        log.warning("Data warm-up failed: %s", e)
    yield


async def _lang_dep(lang: str = Query("uz", pattern="^(uz|ru|en)$", description="Response language")) -> None:
    # Async dependency: the ContextVar set here is copied into the threadpool that runs sync endpoints.
    I.set_current(lang)


app = FastAPI(title="Risk API", version="0.1.0", lifespan=lifespan, dependencies=[Depends(_lang_dep)],
              docs_url="/api/docs", openapi_url="/api/openapi.json")
app.include_router(network_router)
from .regions import router as regions_router  # noqa: E402

app.include_router(regions_router)
from .groups import router as groups_router  # noqa: E402

app.include_router(groups_router)
try:
    from .eda import router as eda_router

    app.include_router(eda_router)
except Exception as _e:  # noqa: BLE001
    log.warning("EDA router not mounted: %s", _e)
app.add_middleware(GZipMiddleware, minimum_size=2000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8080").split(","),
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition", "X-Response-Time-ms"],
)


@app.middleware("http")
async def timing(request: Request, call_next):
    t = time.perf_counter()
    resp = await call_next(request)
    resp.headers["X-Response-Time-ms"] = f"{(time.perf_counter() - t) * 1000:.1f}"
    return resp


def _need_data():
    try:
        lots()
    except FileNotFoundError as e:
        raise HTTPException(503, f"Ma'lumot fayli topilmadi: {e}") from e


Mask = Query(1, ge=0, le=1, description="1 = YTT / person names pseudonymised")


@app.get("/api/health")
def health():
    ok, n, err = True, 0, None
    try:
        n = len(lots().df)
    except Exception as e:  # noqa: BLE001
        ok, err = False, str(e)
    P = protocols() if ok else None
    return {
        "status": "ok" if ok else "degraded",
        "lots": n,
        "protocol_lots": len(P.trade_ids) if P else 0,
        "files": cache.info(),
        "network": NETWORK_SOURCE,
        "error": err,
    }


@app.get("/api/stats/overview")
def stats_overview(mask: int = Mask):
    _need_data()
    return S.overview(bool(mask))


def _filter(level, q, customer_stir, winner_stir, date_from, date_to, min_score, region=None) -> S.LotFilter:
    return S.LotFilter(level=level or None, q=q or None, customer_stir=customer_stir or None,
                       winner_stir=winner_stir or None, date_from=date_from or None, date_to=date_to or None,
                       min_score=min_score, region=region or None)


@app.get("/api/lots")
def list_lots(
    level: str | None = Query(None, pattern="^(qizil|yashil)?$"),
    q: str | None = None,
    customer_stir: str | None = None,
    winner_stir: str | None = None,
    date_from: str | None = Query(None, pattern=r"^(\d{4}-\d{2}-\d{2})?$"),
    date_to: str | None = Query(None, pattern=r"^(\d{4}-\d{2}-\d{2})?$"),
    min_score: int | None = Query(None, ge=0, le=100),
    region: str | None = Query(None, pattern=r"^[a-z-]*$"),
    sort: str = Query("score", pattern="^(score|date|amount)$"),
    order: str = Query("desc", pattern="^(asc|desc)$"),
    limit: int = Query(25, ge=1, le=500),
    offset: int = Query(0, ge=0),
    mask: int = Mask,
):
    _need_data()
    f = _filter(level, q, customer_stir, winner_stir, date_from, date_to, min_score, region)
    return S.list_lots(f, sort, order, limit, offset, bool(mask))


@app.get("/api/lots/{trade_id}")
def lot_detail(trade_id: int, deal_id: int | None = None, mask: int = Mask):
    _need_data()
    d = S.lot_detail(trade_id, deal_id, bool(mask))
    if d is None:
        raise HTTPException(404, "Savdo topilmadi")
    return d


@app.get("/api/companies/{stir}")
def company(stir: str, mask: int = Mask):
    _need_data()
    c = S.company(stir, bool(mask))
    if c is None:
        raise HTTPException(404, "Kompaniya topilmadi")
    return c


@app.get("/api/graph")
def graph(
    trade_id: int | None = None,
    company: str | None = None,
    min_weight: int = Query(1, ge=1, le=100),
    limit: int = Query(graph_mod.MAX_NODES, ge=10, le=graph_mod.MAX_NODES),
    mask: int = Mask,
):
    _need_data()
    return graph_mod.query(trade_id, company or None, min_weight, bool(mask), limit)


CSV_COLS = [
    ("lot_number", "Lot raqami"), ("trade_id", "Savdo ID"), ("protocol_date", "Sana"), ("title", "Predmet"),
    ("customer_name", "Buyurtmachi"), ("customer_stir", "Buyurtmachi STIR"), ("winner_name", "G'olib"),
    ("winner_stir", "G'olib STIR"), ("start_amount", "Boshlang'ich narx"), ("contract_amount", "Shartnoma narxi"),
    ("price_drop", "Narx pasayishi"), ("n_participants", "Ishtirokchilar"), ("risk_score", "Xavf balli (0–100)"), ("n_indicators", "Indikatorlar soni"),
    ("risk_level", "Xavf darajasi"), ("top_reason", "Asosiy signal"),
]


@app.get("/api/export/lots.csv")
def export_csv(
    level: str | None = Query(None, pattern="^(qizil|yashil)?$"),
    q: str | None = None,
    customer_stir: str | None = None,
    winner_stir: str | None = None,
    date_from: str | None = Query(None, pattern=r"^(\d{4}-\d{2}-\d{2})?$"),
    date_to: str | None = Query(None, pattern=r"^(\d{4}-\d{2}-\d{2})?$"),
    min_score: int | None = Query(None, ge=0, le=100),
    region: str | None = Query(None, pattern=r"^[a-z-]*$"),
    sort: str = Query("score", pattern="^(score|date|amount)$"),
    order: str = Query("desc", pattern="^(asc|desc)$"),
    limit: int = Query(20000, ge=1, le=100000),
    mask: int = Mask,
):
    _need_data()
    f = _filter(level, q, customer_stir, winner_stir, date_from, date_to, min_score, region)
    res = S.list_lots(f, sort, order, limit, 0, bool(mask))
    buf = io.StringIO()
    buf.write("﻿")
    w = csv.writer(buf, delimiter=";")
    w.writerow([h for _, h in CSV_COLS])
    for it in res["items"]:
        row = []
        for k, _ in CSV_COLS:
            v = it.get(k)
            if k == "risk_level":
                v = "qizil (tekshiruvga tavsiya etiladi)" if v == "qizil" else "yashil"
            elif k == "price_drop" and v is not None:
                v = f"{v:.4f}"
            elif isinstance(v, float):
                v = f"{v:.2f}"
            row.append("" if v is None else v)
        w.writerow(row)
    w.writerow([])
    w.writerow([I.t("disclaimer")])
    w.writerow([I.t("sources")])
    data = buf.getvalue().encode("utf-8")
    return Response(data, media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="risk_lots.csv"'})


@app.get("/api/report/{trade_id}.pdf")
def report_pdf(trade_id: int, deal_id: int | None = None, mask: int = Mask, download: int = 0):
    _need_data()
    d = S.lot_detail(trade_id, deal_id, bool(mask))
    if d is None:
        raise HTTPException(404, "Savdo topilmadi")
    pdf = build_pdf(d, audience="committee")
    disp = "attachment" if download else "inline"
    return StreamingResponse(io.BytesIO(pdf), media_type="application/pdf",
                             headers={"Content-Disposition": f'{disp}; filename="risk_{d["lot_number"]}.pdf"'})


# ---------------------------------------------------------------- Committee queue (/nazorat)
@app.get("/api/nazorat")
def nazorat_queue(
    window: int = Query(14, ge=0, le=3650, description="days since protocol; 0 = all pre-contract lots"),
    level: str | None = Query(None, pattern="^(qizil|yashil|flagged|ai|commission)?$"),
    status: str | None = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    mask: int = Mask,
):
    _need_data()
    return N.queue(window or None, level or None, status or None, limit, offset, bool(mask))


class SettingsIn(BaseModel):
    actor: str
    staff: int = Field(ge=1, le=50)
    per_day: int = Field(ge=1, le=100)
    sla_hours: int = Field(ge=1, le=720)


class ReviewIn(BaseModel):
    actor: str
    reason: str | None = Field(default=None, max_length=2000)
    status: str | None = None
    assignee: str | None = None
    urgent: bool | None = None
    comment: str | None = Field(default=None, max_length=2000)
    clear_assignee: bool = False


class CommissionIn(BaseModel):
    action: str
    comment: str = Field(default="", max_length=2000)


@app.get("/api/review")
def review_state(audit: int = Query(50, ge=0, le=1000)):
    s = R.load()
    return {"settings": s["settings"], "items": s["items"],
            "audit": [R.audit_view(e) for e in reversed(s["audit"][-audit:])] if audit else [],
            "statuses": I.t("statuses"), "state_path": str(R.state_path())}


@app.post("/api/review/settings")
def review_settings(body: SettingsIn):
    try:
        return R.update_settings(body.actor, body.staff, body.per_day, body.sla_hours)
    except R.ReviewError as e:
        raise HTTPException(422, e.message) from e


@app.post("/api/review/{trade_id}")
def review_item(trade_id: int, body: ReviewIn):
    _need_data()
    if not (lots().df["trade_id"] == trade_id).any():
        raise HTTPException(404, "Savdo topilmadi")
    patch = body.model_dump(exclude={"actor", "clear_assignee"}, exclude_none=True)
    if body.clear_assignee:
        patch["assignee"] = None
    try:
        return R.update_item(trade_id, body.actor, patch)
    except R.ReviewError as e:
        raise HTTPException(422, e.message) from e


# ---------------------------------------------------------------- Customer commission view (/komissiya)
@app.get("/api/komissiya/customers")
def komissiya_customers(mask: int = Mask):
    _need_data()
    return {"customers": N.commission_customers(bool(mask))}


@app.get("/api/komissiya/lots")
def komissiya_lots(customer_stir: str, mask: int = Mask):
    _need_data()
    return {"lots": N.commission_lots(customer_stir, bool(mask))}


@app.get("/api/komissiya/report/{trade_id:int}")
def komissiya_report(trade_id: int, deal_id: int | None = None, mask: int = Mask):
    _need_data()
    d = N.commission_report(trade_id, deal_id, bool(mask))
    if d is None:
        raise HTTPException(404, "Shartnomagacha bo'lgan savdo topilmadi")
    return d


@app.post("/api/komissiya/action/{trade_id}")
def komissiya_action(trade_id: int, body: CommissionIn):
    _need_data()
    if N.commission_report(trade_id, None, True) is None:
        raise HTTPException(404, "Shartnomagacha bo'lgan savdo topilmadi")
    try:
        return R.commission_action(trade_id, body.action, body.comment)
    except R.ReviewError as e:
        raise HTTPException(422, e.message) from e


@app.get("/api/komissiya/report/{trade_id}.pdf")
def komissiya_report_pdf(trade_id: int, deal_id: int | None = None, mask: int = Mask, download: int = 0):
    """Commission PDF: built from the commission-filtered report (no score, level or customer–supplier reasons)."""
    _need_data()
    d = N.commission_report(trade_id, deal_id, bool(mask))
    if d is None:
        raise HTTPException(404, "Shartnomagacha bo'lgan savdo topilmadi")
    pdf = build_pdf(d, audience="commission")
    disp = "attachment" if download else "inline"
    return StreamingResponse(io.BytesIO(pdf), media_type="application/pdf",
                             headers={"Content-Disposition": f'{disp}; filename="risk_komissiya_{d["lot_number"]}.pdf"'})


@app.get("/api/model/indicators")
def model_indicators():
    """Risk indicators and their fixed points (100-point system of model v2), route, VM-653 reference and source."""
    _need_data()
    return S.indicators_table()


@app.get("/api/scenario/integration")
def scenario_integration():
    """SYNTHETIC integration scenario (ml/synthetic_integration.py, docs/synthetic_integration.md).

    Not real accuracy: closed data (founders, kinship, IP, e-signature, tax, customs) are simulated on top of real
    lots under pseudonyms. Served only to the /ssenariy page; never joined to lot cards or the qizil list.
    """
    import json

    from .store import DEMO_DIR, data_dir

    for d in (data_dir(), DEMO_DIR):
        f = d / "synthetic_integration.json"
        if f.exists():
            out = json.loads(f.read_text(encoding="utf-8"))
            out["synthetic"] = True
            out.setdefault("label", "SINTETIK SSENARIY — real aniqlik emas")
            return out
    raise HTTPException(404, "synthetic_integration.json topilmadi")


@app.get("/api/status")
def project_status():
    """Project status / MVP snapshot for the "Loyiha holati" page (scripts/make_status.py): data sources, EDA,
    indicators, splits, benchmark metrics, PU, placebo, threshold history, real-case validation, the SYNTHETIC
    scenario, remaining tasks and the team. Aggregates only."""
    import json

    from .store import DEMO_DIR, data_dir

    for d in (data_dir(), DEMO_DIR):
        f = d / "status.json"
        if f.exists():
            return json.loads(f.read_text(encoding="utf-8"))
    raise HTTPException(404, "status.json topilmadi (python scripts/make_status.py)")


@app.get("/api/totals")
def totals_endpoint():
    """Full-population totals (totals.json) used by the overview and About pages; computed when absent."""
    from .store import totals

    t = totals()
    if t:
        return {**t, "source": "totals.json"}
    _need_data()
    o = S.overview(True)
    return {"lots_total": o["total_lots"], "red_total": o["red_count"], "red_share": o["red_share"],
            "red_contract_amount": o["red_amount"], "protocols_total": o["protocol_lots"], "source": "computed"}

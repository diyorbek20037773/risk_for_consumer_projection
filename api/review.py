"""Review workflow state + audit log for the Committee queue (/nazorat).

Stored as one JSON file. Path: env REVIEW_STATE_PATH, else <DATA_DIR>/../review_state.json when that
directory is writable (local dev -> data/review_state.json), else <tmp>/risk_review_state.json
(Docker: the data mount is read-only; mount a volume and set REVIEW_STATE_PATH to persist).
"""
from __future__ import annotations

import json
import os
import tempfile
import threading
from datetime import datetime
from pathlib import Path
from typing import Any

from . import i18n as I
from . import labels as L
from .store import data_dir

DEFAULT_SETTINGS = {"staff": 10, "per_day": 8, "sla_hours": 72}
_lock = threading.RLock()
AUDIT_MAX = 5000


def state_path() -> Path:
    env = os.environ.get("REVIEW_STATE_PATH")
    if env:
        return Path(env)
    cand = data_dir().parent
    if cand.exists() and os.access(cand, os.W_OK):
        return cand / "review_state.json"
    return Path(tempfile.gettempdir()) / "risk_review_state.json"


def _empty() -> dict:
    return {"settings": dict(DEFAULT_SETTINGS), "items": {}, "audit": []}


def load() -> dict:
    p = state_path()
    with _lock:
        if not p.exists():
            return _empty()
        try:
            s = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return _empty()
        s.setdefault("settings", dict(DEFAULT_SETTINGS))
        for k, v in DEFAULT_SETTINGS.items():
            s["settings"].setdefault(k, v)
        s.setdefault("items", {})
        s.setdefault("audit", [])
        return s


def _save(s: dict) -> None:
    p = state_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, p)


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%dT%H:%M:%S")


def _audit(s: dict, actor: str, action: str, trade_id: int | None, events: list[dict]) -> dict:
    """Append an audit entry. `events` are structured so the log can be shown in any UI language;
    `details` keeps an Uzbek rendering for plain-file readers."""
    e = {"ts": _now(), "actor": actor, "action": action, "trade_id": trade_id, "events": events,
         "details": render_events(events, "uz")}
    s["audit"].append(e)
    if len(s["audit"]) > AUDIT_MAX:
        s["audit"] = s["audit"][-AUDIT_MAX:]
    return e


def render_events(events: list[dict], lang: str) -> str:
    A = I.tr(lang, "audit")
    st = I.tr(lang, "statuses")
    ca = I.tr(lang, "commission_actions")
    parts = []
    for ev in events:
        p = dict(ev)
        typ = p.pop("type")
        if typ == "status":
            p = {"from": st.get(p["from"], p["from"]), "to": st.get(p["to"], p["to"])}
        if typ == "commission":
            p = {"label": ca.get(p["action"], p["action"]), "comment": p.get("comment", "")[:200]}
        parts.append(A[typ](p))
    return "; ".join(parts)


def audit_view(e: dict) -> dict:
    """Audit entry with details in the current request language."""
    out = dict(e)
    if e.get("events"):
        out["details"] = render_events(e["events"], I.cur())
    out.pop("events", None)
    return out


def commission_view(c: dict) -> dict:
    return {**c, "label": I.t("commission_actions").get(c.get("action"), c.get("label", ""))}


class ReviewError(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)

    @property
    def message(self) -> str:
        return I.t("errors").get(self.code, self.code)


def valid_actor(actor: str, staff: int) -> str:
    actor = (actor or "").strip()
    allowed = {"Bo'lim boshlig'i", "Rahbar"} | {f"Inspektor {i}" for i in range(1, staff + 1)}
    if actor not in allowed:
        raise ReviewError("actor")
    return actor


def update_settings(actor: str, staff: int, per_day: int, sla_hours: int) -> dict:
    with _lock:
        s = load()
        old = s["settings"]
        actor = valid_actor(actor, max(int(old["staff"]), staff, 3))
        new = {"staff": staff, "per_day": per_day, "sla_hours": sla_hours}
        changes = [f"{k}: {old.get(k)} → {v}" for k, v in new.items() if old.get(k) != v]
        if changes:
            s["settings"] = new
            _audit(s, actor, "settings", None, [{"type": "settings", "changes": changes}])
            _save(s)
        return s["settings"]


FINAL_STATUSES = {"asossiz", "ogohlantirish", "toxtatish"}


def update_item(trade_id: int, actor: str, patch: dict) -> dict:
    with _lock:
        s = load()
        staff = int(s["settings"]["staff"])
        actor = valid_actor(actor, max(staff, 3))
        key = str(trade_id)
        cur = dict(s["items"].get(key) or {"status": "yangi", "assignee": None, "comment": "", "urgent": False})
        ev: list[dict] = []
        reason = (patch.get("reason") or "").strip()[:2000]
        if "status" in patch and patch["status"] is not None:
            st = patch["status"]
            if st not in L.REVIEW_STATUSES:
                raise ReviewError("status")
            urgent = patch.get("urgent", cur.get("urgent", False))
            if urgent and st == "toxtatish":
                raise ReviewError("urgent_stop")
            if st != cur.get("status"):
                if st in FINAL_STATUSES and not reason:
                    raise ReviewError("reason")
                ev.append({"type": "status", "from": cur.get("status", "yangi"), "to": st})
                cur["status"] = st
        if "assignee" in patch:
            a = patch["assignee"] or None
            if a is not None and a not in {f"Inspektor {i}" for i in range(1, max(staff, 3) + 1)}:
                raise ReviewError("assignee")
            if a != cur.get("assignee"):
                ev.append({"type": "assign", "to": a} if a else {"type": "unassign"})
                cur["assignee"] = a
        if "urgent" in patch and patch["urgent"] is not None:
            u = bool(patch["urgent"])
            if u and cur.get("status") == "toxtatish":
                raise ReviewError("urgent_stop")
            if u != bool(cur.get("urgent")):
                ev.append({"type": "urgent_on" if u else "urgent_off"})
                cur["urgent"] = u
        if "comment" in patch and patch["comment"] is not None:
            c = str(patch["comment"]).strip()[:2000]
            if c != cur.get("comment", ""):
                ev.append({"type": "comment"})
                cur["comment"] = c
        if reason and ev:
            ev.append({"type": "reason", "text": reason})
            cur["reason"] = reason
        if ev:
            cur["updated_at"] = _now()
            cur["updated_by"] = actor
            s["items"][key] = cur
            _audit(s, actor, "item", trade_id, ev)
            _save(s)
        return cur


COMMISSION_ACTIONS = ("explain", "refer", "no_risk")
COMMISSION_ACTOR = "Buyurtmachi komissiyasi"


def commission_action(trade_id: int, action: str, comment: str) -> dict:
    if action not in COMMISSION_ACTIONS:
        raise ReviewError("action")
    comment = (comment or "").strip()[:2000]
    if action == "no_risk" and not comment:
        raise ReviewError("no_risk_comment")
    with _lock:
        s = load()
        key = str(trade_id)
        cur = dict(s["items"].get(key) or {"status": "yangi", "assignee": None, "comment": "", "urgent": False})
        entry = {"ts": _now(), "action": action, "comment": comment}
        cur.setdefault("commission", []).append(entry)
        s["items"][key] = cur
        _audit(s, COMMISSION_ACTOR, "commission", trade_id, [{"type": "commission", "action": action, "comment": comment}])
        _save(s)
        return commission_view(entry)

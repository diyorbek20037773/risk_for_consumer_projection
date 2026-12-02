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


def _audit(s: dict, actor: str, action: str, trade_id: int | None, details: str) -> dict:
    e = {"ts": _now(), "actor": actor, "action": action, "trade_id": trade_id, "details": details}
    s["audit"].append(e)
    if len(s["audit"]) > AUDIT_MAX:
        s["audit"] = s["audit"][-AUDIT_MAX:]
    return e


class ReviewError(ValueError):
    pass


def valid_actor(actor: str, staff: int) -> str:
    actor = (actor or "").strip()
    allowed = {"Bo'lim boshlig'i"} | {f"Inspektor {i}" for i in range(1, staff + 1)}
    if actor not in allowed:
        raise ReviewError("Noma'lum xodim. Ro'yxatdan xodimni tanlang.")
    return actor


def update_settings(actor: str, staff: int, per_day: int, sla_hours: int) -> dict:
    with _lock:
        s = load()
        old = s["settings"]
        actor = valid_actor(actor, max(int(old["staff"]), staff))
        new = {"staff": staff, "per_day": per_day, "sla_hours": sla_hours}
        changes = [f"{k}: {old.get(k)} → {v}" for k, v in new.items() if old.get(k) != v]
        if changes:
            s["settings"] = new
            _audit(s, actor, "settings", None, "Sig'im sozlamalari o'zgartirildi (" + "; ".join(changes) + ")")
            _save(s)
        return s["settings"]


def update_item(trade_id: int, actor: str, patch: dict) -> dict:
    with _lock:
        s = load()
        staff = int(s["settings"]["staff"])
        actor = valid_actor(actor, staff)
        key = str(trade_id)
        cur = dict(s["items"].get(key) or {"status": "yangi", "assignee": None, "comment": "", "urgent": False})
        msgs: list[str] = []
        if "status" in patch and patch["status"] is not None:
            st = patch["status"]
            if st not in L.REVIEW_STATUSES:
                raise ReviewError("Noma'lum holat.")
            urgent = patch.get("urgent", cur.get("urgent", False))
            if urgent and st == "toxtatish":
                raise ReviewError("Shoshilinch xarid uchun faqat ogohlantirish beriladi, to'xtatish tavsiyasi berilmaydi.")
            if st != cur.get("status"):
                msgs.append(f"Holat: {L.REVIEW_STATUSES.get(cur.get('status'), cur.get('status'))} → {L.REVIEW_STATUSES[st]}")
                cur["status"] = st
        if "assignee" in patch:
            a = patch["assignee"] or None
            if a is not None and a not in {f"Inspektor {i}" for i in range(1, staff + 1)}:
                raise ReviewError("Inspektor raqami xodimlar sonidan oshmasligi kerak.")
            if a != cur.get("assignee"):
                msgs.append(f"Biriktirildi: {a}" if a else "Biriktirish bekor qilindi")
                cur["assignee"] = a
        if "urgent" in patch and patch["urgent"] is not None:
            u = bool(patch["urgent"])
            if u and cur.get("status") == "toxtatish":
                raise ReviewError("Shoshilinch xarid uchun to'xtatish tavsiyasi berilmaydi. Avval holatni o'zgartiring.")
            if u != bool(cur.get("urgent")):
                msgs.append("Shoshilinch xarid belgilandi" if u else "Shoshilinch xarid belgisi olib tashlandi")
                cur["urgent"] = u
        if "comment" in patch and patch["comment"] is not None:
            c = str(patch["comment"]).strip()[:2000]
            if c != cur.get("comment", ""):
                msgs.append("Izoh yangilandi")
                cur["comment"] = c
        if msgs:
            cur["updated_at"] = _now()
            cur["updated_by"] = actor
            s["items"][key] = cur
            _audit(s, actor, "item", trade_id, "; ".join(msgs))
            _save(s)
        return cur


COMMISSION_ACTIONS = {
    "explain": "Ishtirokchilardan tushuntirish so'raldi",
    "refer": "Raqobat qo'mitasiga murojaat yuborildi",
    "no_risk": "Xavf yo'q deb belgilandi",
}
COMMISSION_ACTOR = "Buyurtmachi komissiyasi"


def commission_action(trade_id: int, action: str, comment: str) -> dict:
    if action not in COMMISSION_ACTIONS:
        raise ReviewError("Noma'lum amal.")
    comment = (comment or "").strip()[:2000]
    if action == "no_risk" and not comment:
        raise ReviewError("Xavf yo'q deb belgilash uchun izoh yozing.")
    with _lock:
        s = load()
        key = str(trade_id)
        cur = dict(s["items"].get(key) or {"status": "yangi", "assignee": None, "comment": "", "urgent": False})
        entry = {"ts": _now(), "action": action, "label": COMMISSION_ACTIONS[action], "comment": comment}
        cur.setdefault("commission", []).append(entry)
        s["items"][key] = cur
        _audit(s, COMMISSION_ACTOR, "commission", trade_id,
               COMMISSION_ACTIONS[action] + (f": {comment[:200]}" if comment else ""))
        _save(s)
        return entry

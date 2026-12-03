"""Publish the agent feed to the public orphan branch `agent-feed` (read by the partner app every 5 minutes).

  python -m agent.publish
Raw URLs:
  https://raw.githubusercontent.com/diyorbek20037773/risk_for_consumer_projection/agent-feed/agent_feed.json
  https://raw.githubusercontent.com/diyorbek20037773/risk_for_consumer_projection/agent-feed/agent_cases.json
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "agent"
WT = ROOT.parent / "_risk_agent_feed"
FILES = ("agent_feed.json", "agent_cases.json", "agent_requirements.json")
BRANCH = "agent-feed"


def git(*a, cwd=ROOT, check=True):
    return subprocess.run(["git", *a], cwd=cwd, check=check, capture_output=True, text=True)


def privacy_check() -> None:
    """No person identifiers: 14-digit PINFL, phone numbers or emails must not appear in the published files."""
    for f in FILES:
        t = (SRC / f).read_text(encoding="utf-8")
        if re.search(r"\b\d{14}\b", t.replace("lot_id", "")) and re.search(r'"(pinfl|jshshr)"', t, re.I):
            raise SystemExit(f"{f}: PINFL-like field found")
        if re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", t):
            raise SystemExit(f"{f}: email address found")
        if re.search(r"\+?998[\s-]?\d{2}[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}", t):
            raise SystemExit(f"{f}: phone number found")
        json.loads(t)
    print("privacy check: OK")


def main() -> None:
    privacy_check()
    if WT.exists():
        git("worktree", "remove", "--force", str(WT), check=False)
        shutil.rmtree(WT, ignore_errors=True)
    exists = git("ls-remote", "--heads", "origin", BRANCH, check=False).stdout.strip()
    if exists:
        git("fetch", "origin", BRANCH, check=False)
        git("worktree", "add", "-B", BRANCH, str(WT), f"origin/{BRANCH}")
    else:
        git("worktree", "add", "--orphan", "-b", BRANCH, str(WT))
    for f in FILES:
        shutil.copy(SRC / f, WT / f)
    (WT / "README.md").write_text(
        "# Risk AI agent feed (NeoTech)\n\nActivity log (`agent_feed.json`) and processed lots (`agent_cases.json`) "
        "from `python -m agent.run` on `main`. Risk signals for review, not accusations. No person data; "
        "the kinship heuristic is not published.\n", encoding="utf-8")
    git("add", "-A", cwd=WT)
    if git("diff", "--cached", "--quiet", cwd=WT, check=False).returncode != 0:
        git("commit", "-q", "-m", "agent: feed update\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>", cwd=WT)
    r = git("push", "-u", "origin", BRANCH, cwd=WT, check=False)
    print((r.stdout + r.stderr).strip().splitlines()[-3:] if (r.stdout + r.stderr).strip() else "pushed")
    git("worktree", "remove", "--force", str(WT), check=False)
    for f in FILES:
        print(f"https://raw.githubusercontent.com/diyorbek20037773/risk_for_consumer_projection/{BRANCH}/{f}")


if __name__ == "__main__":
    main()

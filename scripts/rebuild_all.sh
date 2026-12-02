#!/usr/bin/env bash
# Rebuild every derived artefact after new protocols / data arrive (order matters).
#   bash scripts/rebuild_all.sh            (Git Bash; uses .venv)
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONIOENCODING=utf-8
PY=.venv/Scripts/python
step() { echo; echo "=== $* ($(date +%H:%M:%S))"; }
step "parse protocols";        $PY -m pipeline.protocols --jobs 4
step "protocol profiles";      $PY -m ml.protocol_profiles
step "refusal chains";         $PY -m ml.refusal_chains
step "INN profiles";           $PY -m ml.inn_profile
step "registry parse";         $PY -m scraper.registry parse
step "model v2";               $PY -m ml.engine_v2
step "PU learning";            $PY -m ml.pu_model
step "totals";                 $PY scripts/make_totals.py
step "network graph";          $PY -m ml.graph_build
step "EDA summary";            $PY scripts/build_eda_summary.py
step "demo snapshot";          $PY scripts/make_demo_snapshot.py
step "totals (demo)";          $PY scripts/make_totals.py
step "demo extras";            $PY scripts/demo_extras.py
step "done"

#!/usr/bin/env bash
# Start local n8n with the Risk workflows (see n8n/README.md).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
N8N_BIN="${N8N_BIN:-/d/tools/n8n/node_modules/.bin/n8n}"
export N8N_USER_FOLDER="${N8N_USER_FOLDER:-/d/tools/n8n/data}"
export NODES_EXCLUDE='[]'
export N8N_RESTRICT_FILE_ACCESS_TO="D:/myprojects/hackathon_consumer_protection/data/agent"
export N8N_DIAGNOSTICS_ENABLED=false
export N8N_PERSONALIZATION_ENABLED=false
export GENERIC_TIMEZONE="Asia/Tashkent"
mkdir -p "$N8N_USER_FOLDER"
"$N8N_BIN" import:workflow --separate --input="$ROOT/n8n/workflows"
exec "$N8N_BIN" start

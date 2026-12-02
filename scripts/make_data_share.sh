#!/usr/bin/env bash
# Build the masked FULL dataset and push it to the orphan branch `data-share` (user-approved, 2026-12-02).
# Individuals (YTT names/STIRs) are pseudonymised with the same aliases as data/demo; commission names excluded.
#   bash scripts/make_data_share.sh
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONIOENCODING=utf-8
PY=.venv/Scripts/python
SHARE=data/share
rm -rf "$SHARE.tmp" && mkdir -p "$SHARE.tmp"
# full (not sampled): every green lot, using the snapshot's tested masking + personal-data check
$PY scripts/make_demo_snapshot.py --green 10000000 --out "$SHARE.tmp"
# extra tables (masked copies from data/demo or masked here)
for f in protocol_lot_profiles.parquet protocol_commission_profiles.parquet protocol_firm_profiles.parquet \
         protocol_pair_profiles.parquet inn_profiles.parquet pu_scores.parquet eda_summary.json graph_meta.json \
         integration_catalog.json integration_feed.parquet integration_feed_daily.parquet synthetic_integration.json; do
  [ -f "data/demo/$f" ] && cp "data/demo/$f" "$SHARE.tmp/"
done
cp data/processed/totals.json data/processed/placebo_results.json data/processed/entry_effect.json "$SHARE.tmp/"
cp docs/integrations.md docs/synthetic_integration.md docs/model_v2.md "$SHARE.tmp/"
$PY - "$SHARE.tmp" <<'PYEOF'
import sys, pandas as pd
from pathlib import Path
sys.path.insert(0, ".")
from api.masking import alias_for, is_person
out = Path(sys.argv[1]); P = Path("data/processed")
def m(x): return alias_for(x) if isinstance(x, str) and is_person(x) else x
q = pd.read_parquet(P / "protocol_qualification.parquet"); q["bidder_name"] = q.bidder_name.map(m)
q.to_parquet(out / "protocol_qualification.parquet", index=False)
pd.read_parquet(P / "protocol_products.parquet").to_parquet(out / "protocol_products.parquet", index=False)
r = pd.read_parquet(P / "refusal_pairs.parquet")
for a, b in (("refuser", "refuser_name"), ("taker", "taker_name")):
    person = [is_person(n, s) for n, s in zip(r[b], r[a])]
    r.loc[person, b] = [alias_for(s) for s in r.loc[person, a]]
    r.loc[person, a] = r.loc[person, b]
r.to_parquet(out / "refusal_pairs.parquet", index=False)
print("extras masked")
PYEOF
rm -rf "$SHARE" && mv "$SHARE.tmp" "$SHARE"
cat > "$SHARE/README.md" <<'EOF'
# Risk — masked processed data (team NeoTech)
Full processed tables behind the Risk app (model v2). Individuals (YTT) are pseudonymised as `YTT-xxxxxx`
(same aliases as `data/demo` on `main`); commission members' names are excluded. Sources: etender.uzex.uz,
xarid.icppa.uz (attribution required), orginfo.uz (legal entities only). Signals are risk indicators, not accusations.
See `main` → docs/ for definitions (model_v2.md, vm653_mapping.md, sources.md).
Synthetic files (integration_feed*.parquet, synthetic_integration.json) are a SIMULATED "after VM-653 integration"
scenario: pseudonymised SF-/SL- ids only, every row is_synthetic=True; never show them on real lot cards.
EOF
du -sh "$SHARE"
# publish on orphan branch via a temporary worktree
rm -rf ../_risk_share && git worktree add --orphan -b data-share ../_risk_share 2>/dev/null || git worktree add ../_risk_share data-share
cp -r "$SHARE"/. ../_risk_share/
( cd ../_risk_share && git add -A && git commit -q -m "data: masked full processed tables (model v2) for the research session

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" && git push -u origin data-share 2>&1 | grep -E "data-share|denied" )
git worktree remove --force ../_risk_share

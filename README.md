# Risk — masked processed data (team NeoTech)
Full processed tables behind the Risk app (model v2). Individuals (YTT) are pseudonymised as `YTT-xxxxxx`
(same aliases as `data/demo` on `main`); commission members' names are excluded. Sources: etender.uzex.uz,
xarid.icppa.uz (attribution required), orginfo.uz (legal entities only). Signals are risk indicators, not accusations.
See `main` → docs/ for definitions (model_v2.md, vm653_mapping.md, sources.md).
Synthetic files (integration_feed*.parquet, synthetic_integration.json) are a SIMULATED "after VM-653 integration"
scenario: pseudonymised SF-/SL- ids only, every row is_synthetic=True; never show them on real lot cards.

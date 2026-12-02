---
description: Refresh the pitch and demo script from the current project state via the pitch-coach subagent
---
Launch the `pitch-coach` subagent with this task:

"Read CLAUDE.md, docs/sources.md, docs/benchmark.md (if present), the dashboard pages that exist in web/src, and the golden path in `.claude/skills/demo-and-pitch/SKILL.md`. Update docs/pitch.md (5-minute script in Uzbek with timings), docs/demo_script.md (click-by-click, using only features that actually work now), docs/jury_qa.md (≥ 15 Q&A) and docs/rollout.md. Use only sourced numbers; mark gaps as [TODO: source]. List at the end what features the pitch mentions that are not yet built."

Then tell the user in Uzbek: what changed, which TODOs remain, and any pitch claim not backed by a working feature.
$ARGUMENTS

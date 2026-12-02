---
description: Full end-to-end check of the demo golden path via the qa-reviewer subagent
---
Launch the `qa-reviewer` subagent with this task:

"Run the complete checklist in your instructions against the current repo. Follow the golden path in `.claude/skills/demo-and-pitch/SKILL.md` step by step. Start services if needed (prefer `docker compose up -d --build`; fall back to uvicorn + `npm run preview`), and stop anything you started when done. Report BLOCKER / MAJOR / MINOR issues with file:line and reproduction steps, then the verdict DEMO READY / NOT READY."

Then summarise the result to the user in Uzbek: verdict first, then blockers with a proposed fix for each. Do not fix anything without the user's go-ahead unless it is a trivial typo.
$ARGUMENTS

# Single-service fixture

Task mode: issue. Follow [task management](../../.agents/skills/task-management/SKILL.md).

Use [architecture design](../../.agents/skills/architecture-design/SKILL.md) during design or technology selection and reassess the proposal before coding. Discussion alone never starts work.

Use [production readiness](../../.agents/skills/production-readiness/SKILL.md) for affected failure handling or runtime behavior and [frontend engineering](../../.agents/skills/frontend-engineering/SKILL.md) for UI decisions and affected interactions. Keep small visual fixes local.

Start with [scope](../../.agents/skills/review-scope/SKILL.md). For a diff or defect use [code review](../../.agents/skills/code-review/SKILL.md). For a repair use the same [verification](../../.agents/skills/verify-change/SKILL.md) and [delivery](../../.agents/skills/delivery-check/SKILL.md) procedures as other projects.

Use [code simplification](../../.agents/skills/find-simplifications/SKILL.md) to retire obsolete paths within authorized changes. Major redesigns rebuild the affected module by default; check every reuse exception.

Use [task cleanup](../../.agents/skills/task-cleanup/SKILL.md) for task scratch at completion, failure, interruption or handoff and for inventory or authorized reclamation. Do not treat inventory as permission to delete.

[Project inputs](project.json) bind the [required contract check](VERIFY.md) at the repository root. The local issue adapter supports readback and authorized transitions. Record browser observations as text; do not capture images. No live credentials or remote changes.

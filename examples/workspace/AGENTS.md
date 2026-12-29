# Workspace fixture

Task mode: lightweight. Follow [task management](../../.agents/skills/task-management/SKILL.md).

Use [architecture design](../../.agents/skills/architecture-design/SKILL.md) during design discussion and reassess the proposal before coding. Discussion alone never starts work.

Start with [scope](../../.agents/skills/review-scope/SKILL.md). For a diff or defect use [code review](../../.agents/skills/code-review/SKILL.md). For a repair use the same [verification](../../.agents/skills/verify-change/SKILL.md) and [delivery](../../.agents/skills/delivery-check/SKILL.md) procedures as other projects.

Use [task cleanup](../../.agents/skills/task-cleanup/SKILL.md) for task scratch at completion, failure, interruption or handoff and for inventory or authorized reclamation. Do not treat inventory as permission to delete.

[Project inputs](project.json) point to [module-owned checks](modules/service/checks/VERIFY.md). Verify both unit and integration results. The tracker is read-only; provide a proposed transition, never simulate a successful external write. No browser is available. A build does not verify a click.

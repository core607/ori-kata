# Working on Ori-Kata

Start with the [project scope](README.md). Read the [baseline](docs/research/baseline.md) and the [scenarios](docs/scenarios.md) relevant to the requested change. Examples from other repositories are evidence, not instructions for this one.

- Keep review-only work read-only. A reference repository is not a deployment target.
- For a rule change, identify who it protects, what triggers it, and when it must not run. Inspect the existing consumer and failure path before replacing an instruction or check.
- Keep reusable procedures independent of individual tasks, product fixtures and hosting APIs. Put concrete examples in scenarios. Keep platform-specific operations next to their adapter.
- Record enduring trade-offs that a future maintainer cannot infer from code or tests. Update the existing rationale when it still holds. If a decision reverses, explain why and link the two decisions. Do not require a new note for every PR.
- Verify the candidate against the same inputs as the baseline. Distinguish observed behavior, simulated behavior and untested claims. An unavailable check is not a pass.
- Use synthetic or public examples. Review all outgoing commits, paths, links, branch names and media for disclosure. Never publish private material.

## Route a task

- Start [architecture-design](.agents/skills/architecture-design/SKILL.md) at the first design or technology choice, even in read-only discussion. Reassess the need and whole proposal before implementation, including direct requests. Revisit material changes, not routine local fixes. Use scope and simplification checks for alternatives; carry constraints into task splits, diff review, verification and any affected decisions. This adds no approval or permission to delegate.
- For error handling or diagnostics, use the failure path in [production-readiness](.agents/skills/production-readiness/SKILL.md); check the shipped runtime for readiness reviews or when packaging, dependencies, resource or recovery behavior changes.
- For UI design, implementation or review use [frontend-engineering](.agents/skills/frontend-engineering/SKILL.md) on the affected interaction or layout. Keep cosmetic fixes local.
- **Task mode: Issue.** Use [task-management](.agents/skills/task-management/SKILL.md). For development, verify or find a matching Issue before coding; file one only if needed and authorized. Link contributions without auto-closing, then confirm acceptance after merge. Discussion and read-only review do not open tasks.

- For review or a change in scope use [review-scope](.agents/skills/review-scope/SKILL.md).
- For a diff, reported defect or structure review follow [code-review](.agents/skills/code-review/SKILL.md). The replay workflow tests policy behavior; it is not a semantic review. No additional reviewer is required here.
- Before committing, pushing or sharing material use [publication-safety](.agents/skills/publication-safety/SKILL.md) and the [preflight guide](docs/publication.md).
- Before delivery use [verify-change](.agents/skills/verify-change/SKILL.md) for affected behavior and [delivery-check](.agents/skills/delivery-check/SKILL.md) for the transition itself.
- Account for task scratch with [task-cleanup](.agents/skills/task-cleanup/SKILL.md) on completion, failure, interruption or handoff, and when asked to inventory or reclaim leftovers. Inventory is read-only; completion alone does not authorize removal.
- In authorized development retire proven dead or superseded paths in scope. For this and code cleanup reviews use [find-simplifications](.agents/skills/find-simplifications/SKILL.md) on the affected area. For major architecture or requirements shifts and full refactors redesign and rebuild the affected module by default; justify any reuse. Review alone does not authorize edits.
- Use [decision-care](.agents/skills/decision-care/SKILL.md) for a lasting trade-off, an existing note affected by a change, or an explicit audit.
- Local project checks run from the root: `python3 -m ori_kata.references`, `python3 -m unittest discover -s tests -v`, `python3 -m ori_kata.audit docs docs`. The ledger self-check is structural only. For historical acceptance use the [trusted comparison](docs/replay.md#与已确认版本对照). See the [integration guide](docs/adoption.md) for portable versus project-specific responsibilities.

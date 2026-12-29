---
name: task-cleanup
description: Account for temporary build, test and diagnostic resources at task completion, failure, interruption or handoff. Use also for inventory or authorized cleanup of task leftovers, not code simplification or general host maintenance.
---

# Leave the result, not the scratch space

When creating scratch resources, prefer a private task-specific location separate from deliverables and evidence. Use existing task records to keep track of significant outputs, their purpose and last consumer. No temporary resources and no inventory request? Skip this step.

## Decide per resource

- **Scope first.** Use the requested boundary and applicable retention and deletion rules. Inventory is read-only. Finishing work does not authorize destruction. Reuse valid permission for the exact action and scope; do not ask again. If permission is missing, report the candidate and impact, and seek only the missing decision when needed. Continue with independent authorized items.
- **Establish origin and use.** Match the exact resource to the creating task using creation records, build outputs or equivalent evidence. Age, size, name, ignored status and a shared account prove neither ownership nor disuse. Check open handles, workers, locks, references and downstream consumers, including pending retries and handoffs. Do not stop other work to make something disposable.
- **Protect what matters.** Keep user changes, source, deliverables, shared caches, backups, rollback material and required records. On failure or interruption preserve the minimum permitted evidence and inputs needed to diagnose or resume before releasing anything. At handoff identify remaining resources, who needs them and when to revisit. Reclaim only verified task-owned, unused, reproducible scratch with known inputs and a viable rebuild path. If uncertain, keep that item.

## Act and verify

1. Measure the scoped footprint and available space on the relevant filesystem. Inspect paths from a trusted root, including ancestors and directory contents. Do not follow links, cross mounts or sweep mixed trees. Exclude ambiguous aliases and unknown children; never turn a list of candidates into a parent deletion.
2. Immediately before each removal recheck authority, identity, containment, contents, retention and use. Use an exact, bounded operation that cannot be redirected by concurrent changes. If safety cannot be established or anything changed, skip that item and reassess. Avoid broad prunes, privilege escalation or blind retries.
3. Read back which items are gone and which protected outputs still work. Remeasure on the same basis. Distinguish candidate size from observed space change; concurrent writes or retained blocks can make them differ. Report actual results, failures, retained or unverified items and why, without exposing sensitive data. After partial or ambiguous results reconcile before retrying; keep cleanup errors separate from the original task outcome.

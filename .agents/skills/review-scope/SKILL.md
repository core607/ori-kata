---
name: review-scope
description: Decide what an agent may change; use for reviews, implementation plans, and scope changes.
---

# Start from the requested outcome

Read the project entry point and affected directory policy. Identify the actor, starting state and intended change. Inspect the current diff, callers and related decisions. For a rewrite, establish what the old mechanism protected and what still relies on it, including existing data and indirect users.

- Review only: inspect without editing the target or publishing anything. Report reproducible findings by impact, location, trigger and evidence. State uncovered areas. Do not manufacture findings.
- Authorized fix: implement within scope, retain the reproducer and verify the affected path. Do not ask again for the same decision. An unrelated defect stays a finding.
- New authority, wider disclosure, destructive recovery or a consequential unassigned choice: separate the affected action, alternatives and cost. Obtain a decision from the responsible owner before that action. Continue independent work. Do not let your own proposed rule become a blocker.

For multiple outcomes, record each base, dependency, owner and acceptance path before splitting. Keep tests with behavior. For a simplification, check what is actually removed, not just what became shorter.

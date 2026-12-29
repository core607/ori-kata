---
name: code-review
description: Review changed behavior and module boundaries, reuse current review evidence and distinguish advice from required gates.
---

# Review the behavior that changed

Read the original request, constraints and actual base-to-head diff, including pending edits within scope. Follow changed behavior into consumers and tests. Check a failure or compatibility path as well as the happy path. Verify that the proposed change addresses the request and does not expand authority. Do not rely on a summary or on the author's test list alone.

For a design change, check whether the need and assumptions still hold. Trace actual dependency direction and data freshness against the agreed constraints, even for public calls. Reconsider affected choices on material drift. A design assessment is not evidence of diff review.

For any changed setting, follow variable business values, environment settings and policy to their real owner; flag hard-coded copies, including constants and fallback defaults. Give the failing input or configuration change.

## Check what survived the change

For a major architecture or requirements shift or full refactor, expect a fresh design and complete rebuild of the affected module, not an old engine hidden behind a new interface. Require specific value, fit with the new contract and dependency direction, maintainable quality and relevant passing tests for each reused part. A small repair should not rewrite unrelated modules.

Trace obsolete or unusable paths through dynamic registration, configuration, flags, examples, tests and documentation. Flag confirmed leftovers in scope. Verify required broken capabilities were repaired or replaced rather than dropped. Check external consumers, existing data, migration, rollback and regression coverage. Temporary compatibility needs a concrete consumer and exit criterion. Demand evidence that the new route handles real calls and the retired implementation is gone, not merely disabled.

## Trace the boundary, not the directory count

When a change introduces a responsibility, crosses a module boundary, moves files or calls for a structure review:

1. Trace one affected operation from its entry point to the code that owns the decision, its callers and its tests. In a crowded directory, look for unrelated features changing together, competing owners of a rule or consumers reaching into another feature’s internals. A cohesive flat unit is fine. Neither a file count nor an empty layer is a design goal.
2. Check dependency direction, cycles and the supported interface. Compare visibility before and after the move. Making every helper public to fix imports can hide the original coupling. Show the offending caller and effect; suggest the smallest seam that would remove the dependency. Mark uncertain ownership as a question, not a defect.
3. For a move, trace old paths through imports, test discovery, loaders, build inputs and exclusions, packaging, deployment and instructions. Verify the old behavior through the delivered entry point, including a failure case. If a unit promises independent use, build and exercise it without sibling checkouts or leftover outputs. For a shared workspace, use its declared dependencies instead.

Report observed breakage separately from design advice or a missing check. Do not reorganize unrelated code or introduce a new approval gate.

## Choose evidence once

- Prefer an existing trusted CI code review that examined this diff for the agreed scope. Read its report and validate its findings. A build, test, lint check, bot name, empty status or earlier review is not that evidence.
- If no suitable report exists and independent review is wanted, use an authorized independent same-model reviewer where available. Provide the original acceptance criteria, constraints and exact comparison, not a proposed verdict. Keep review read-only. A human reviewer is another option. Do not require both by default.
- Do not enable an external or paid service without permission. If no independent review ran, label the gap; an author's self-check is not independent. Respect existing project restrictions on delegation.
- Check required gates separately. An alternative review cannot replace a required check or approval. Missing advisory feedback alone does not block delivery. A verified defect matters regardless of its source.

## Resolve evidence, not just comments

Report material findings by impact with a location, triggering input, observed or expected failure, and a way to verify. Distinguish blockers, suggestions and unverified hypotheses. If none are found, state coverage and remaining gaps rather than inventing findings.

Review authority is not edit authority. If authorized to fix, reproduce the problem, fix it, rerun affected checks and verify the original failure no longer occurs. On a new head or base, inspect the updated diff and obtain current required evidence. Do not carry forward a stale pass or discard unresolved findings because the report changed.

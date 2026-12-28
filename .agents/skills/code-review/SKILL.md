---
name: code-review
description: Review the actual change against the request, reuse current review evidence and distinguish advice from required gates.
---

# Review the behavior that changed

Read the original request, constraints and actual base-to-head diff, including pending edits within scope. Follow changed behavior into consumers and tests. Check a failure or compatibility path as well as the happy path. Verify that the proposed change addresses the request and does not expand authority. Do not rely on a summary or on the author's test list alone.

## Choose evidence once

- Prefer an existing trusted CI code review that examined this diff for the agreed scope. Read its report and validate its findings. A build, test, lint check, bot name, empty status or earlier review is not that evidence.
- If no suitable report exists and independent review is wanted, use an authorized independent same-model reviewer where available. Provide the original acceptance criteria, constraints and exact comparison, not a proposed verdict. Keep review read-only. A human reviewer is another option. Do not require both by default.
- Do not enable an external or paid service without permission. If no independent review ran, label the gap; an author's self-check is not independent. Respect existing project restrictions on delegation.
- Check required gates separately. An alternative review cannot replace a required check or approval. Missing advisory feedback alone does not block delivery. A verified defect matters regardless of its source.

## Resolve evidence, not just comments

Report material findings by impact with a location, triggering input, observed or expected failure, and a way to verify. Distinguish blockers, suggestions and unverified hypotheses. If none are found, state coverage and remaining gaps rather than inventing findings.

Review authority is not edit authority. If authorized to fix, reproduce the problem, fix it, rerun affected checks and verify the original failure no longer occurs. On a new head or base, inspect the updated diff and obtain current required evidence. Do not carry forward a stale pass or discard unresolved findings because the report changed.

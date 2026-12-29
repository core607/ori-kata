---
name: find-simplifications
description: Find simplifications in review and retire dead, unusable or superseded code during authorized changes without losing required behavior.
---

# Find work the system can stop doing

Start with the requested area or changed code. Look for duplicated decisions, obsolete flags and adapters, parallel sources of truth, dormant registrations, or layers that no longer isolate a real difference. Follow remnants into configuration, documentation and checks. Similar syntax is not enough: two paths may have different owners, permissions or failure behavior.

For each plausible candidate:

1. **Identify the obligation.** Read the rationale and trace a real path. What used to fail without this code? Which assumption changed? Keep an effective decision even if the implementation can be smaller.
2. **Look beyond callers.** Check public contracts and deployed versions, indirect registration, configuration and generated inputs, scheduled or operational use, persisted records, migration and rollback. Test the failure, retry, cancellation or cleanup path that relies on it. A quiet log or empty text search does not prove disuse.
3. **Compare costs.** Name the rule, duplicate edit or failure mode that would disappear, what would replace it, and any new coupling or risk. Do not move complexity to callers or pursue a line-count target.
4. **Choose a verifiable scope.** Give the location, consumer evidence, expected benefit, risk and a before/after check. If evidence is incomplete, identify the missing observation. If the obligation still applies, keep the protection or prove equivalent behavior in a replacement.

## Retire obsolete code as part of the change

During authorized development remove confirmed dead, unusable or superseded paths in the affected area now, including stale registrations, switches, settings, examples, tests and documentation. Speculative future use is not a consumer. If a broken capability is still required, repair or replace it first. Correct obsolete expectations without dropping valid regression coverage. Unknown consumers call for investigation, not guessed deletion.

For a major architectural or requirements shift or full refactor, minimize the affected boundary, not the diff. Redesign and rebuild that module in full. Reuse only parts with demonstrated value, fit to the new contract and dependencies, maintainable quality and passing tests of the new behavior. Keep required data readable. If a legacy entry must survive, prefer a thin adapter to the new implementation; identify the consumer, owner and observable exit condition for temporary compatibility. Verify the new path, retained obligations and actual absence of retired paths.

Review only means report, not edit. With explicit authority, change only the agreed scope and compare normal and failure outcomes on the same inputs. Check for stale registrations and instructions. Preserve history and update the rationale only when the decision actually changes. Finding nothing worth removing is a valid result.

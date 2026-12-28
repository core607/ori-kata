---
name: find-simplifications
description: Find duplication, expired compatibility, leftover paths and needless indirection without erasing behavior or safeguards.
---

# Find work the system can stop doing

Start with the requested area or changed code. Look for duplicated decisions, obsolete flags and adapters, parallel sources of truth, dormant registrations, or layers that no longer isolate a real difference. Follow remnants into configuration, documentation and checks. Similar syntax is not enough: two paths may have different owners, permissions or failure behavior.

For each plausible candidate:

1. **Identify the obligation.** Read the rationale and trace a real path. What used to fail without this code? Which assumption changed? Keep an effective decision even if the implementation can be smaller.
2. **Look beyond callers.** Check public contracts and deployed versions, indirect registration, configuration and generated inputs, scheduled or operational use, persisted records, migration and rollback. Test the failure, retry, cancellation or cleanup path that relies on it. A quiet log or empty text search does not prove disuse.
3. **Compare costs.** Name the rule, duplicate edit or failure mode that would disappear, what would replace it, and any new coupling or risk. Do not move complexity to callers or pursue a line-count target.
4. **Propose the smallest verifiable change.** Give the location, consumer evidence, expected benefit, risk and a before/after check. If evidence is incomplete, identify the missing observation. If the obligation still applies, keep the protection or prove equivalent behavior in a replacement.

Review only means report, not edit. With explicit authority, change only the agreed scope and compare normal and failure outcomes on the same inputs. Check for stale registrations and instructions. Preserve history and update the rationale only when the decision actually changes. Finding nothing worth removing is a valid result.

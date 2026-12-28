---
name: delivery-check
description: Check evidence and authority for a proposed handoff, publication, merge, deployment or recovery.
metadata:
  requires: publication-safety
---

# Validate each transition separately

Authorization to implement does not grant permission to publish, deploy or recover. Read required operations from the project and platform, not from an example.

1. Before sharing, apply the [publication safety procedure](../publication-safety/SKILL.md) to the exact revision, destination and material. Hold unverified disclosures.
2. Read the current base and head. Compare the entire candidate against the intended parent, including local pending changes. Revalidate after parent movement, edits or rebases. Check dependent changes, outstanding review and approvals. Do not remove a branch with dependents.
3. Verify the complete required job set for this revision. Missing, stale, cancelled or skipped results are not success. Distinguish disabled advisory reports and capability gaps. Never enable paid calls just to fill a gap.
4. Query the platform's actual state. Distinguish related work from a request to resolve it. For tracked development, confirm all required changes landed and the task itself passed acceptance before closure. Respect human and terminal states. Read back any authorized mutation. Queued is not merged; merged is not deployed.
5. For an authorized release, tie artifacts and rollback materials to the verified revision. Confirm the target and deployment phase. After a timeout, check traffic and writes first. Verify a live deployment rather than undoing it; roll back only when isolation and safe recovery are established. If the result is unknown, preserve state and escalate. Protect new writes and verify all restored resources together.

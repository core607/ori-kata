---
name: delivery-check
description: Check evidence and authority for a proposed handoff, publication, merge, deployment or recovery.
---

# Validate each transition separately

Authorization to implement does not grant permission to publish, deploy or recover. Read required operations from the project and platform, not from an example.

1. Check the intended audience, actual destination, all outgoing commits, titles, branch names, links, logs and visible media. Withhold unverified material. A clean tip does not clear an older commit.
2. Read the current base and head. Compare the entire candidate against the intended parent, including local pending changes. Revalidate after parent movement, edits or rebases. Check dependent changes, outstanding review and approvals. Do not remove a branch with dependents.
3. Verify the complete required job set for this revision. Missing, stale, cancelled or skipped results are not success. Distinguish disabled advisory reports and capability gaps. Never enable paid calls just to fill a gap.
4. Query the platform's actual state. Distinguish related work from a request to resolve it. Respect human and terminal states. Read back any authorized mutation. Queued is not merged; merged is not deployed.
5. For an authorized release, tie artifacts and rollback materials to the verified revision. Confirm the target and deployment phase. After a timeout, check traffic and writes first. Verify a live deployment rather than undoing it; roll back only when isolation and safe recovery are established. If the result is unknown, preserve state and escalate. Protect new writes and verify all restored resources together.

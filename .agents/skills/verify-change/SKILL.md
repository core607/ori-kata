---
name: verify-change
description: Verify changed behavior and distinguish actual, simulated and missing evidence before reporting success.
---

# Check behavior from the caller's side

Use the project's declared checks for the affected surface. Establish a baseline, candidate revision, input and expected observation. Exercise a real entry point when available, and a negative case that would have caught the regression. Keep synthetic evidence separate.

- Design constraints: exercise the integrated path against the original acceptance case and a counterexample that distinguishes the chosen design from the rejected one. Observe actual calls and, where applicable, vary the authoritative setting without editing code. Reconsider assumptions contradicted by the result.
- Replacement or retirement: capture the old entry and a distinguishing failure before changing it. Exercise the new public entry on the same inputs and verify which implementation ran, including on error. Check the delivered artifact, registrations, flags and dynamic callers: retired routes must be absent, not just idle. Exercise any required compatibility entry against the new implementation, plus old data, migration and rollback obligations. Keep valid regressions; a passing test after removing the failing case is not evidence.
- Writes: observe the authoritative record from a fresh reader. Verify stale input, lost responses, retries and revocation. After an ambiguous reply, reconcile by operation identity before retrying; do not infer failure from silence.
- Visibility: verify access at the point of use under the current identity. Test an unauthorized view as well as the intended account without exposing another person's data.
- Failures: check what the caller can distinguish, including cancellation versus a separate cleanup error. Observe background work stopping and required resources remaining available until their last consumer finishes.
- Interfaces: check both sides of a change, including cancellation, errors, cleanup and installed artifacts. For a compatibility break, identify released consumers, migration steps, and what an older reader must still be able to read. Do not silently rewrite historic data.
- UI: test the actual interactions, constrained layout, errors, navigation and reload. Use only permitted evidence. If a required observation cannot be made, report the gap rather than substituting a successful build.
- Flakes: reproduce the failing resource and concurrency conditions. Wait on observable state, release resources to quiescence and test isolation. Retrying until green is not a repair.

Report what ran and what did not, inputs, versions, scope and residual risk. Mechanical checks cannot certify semantic completeness.

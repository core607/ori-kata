---
name: verify-change
description: Verify changed behavior and distinguish actual, simulated and missing evidence before reporting success.
---

# Check behavior from the caller's side

Use the project's declared checks for the affected surface. Establish a baseline, candidate revision, input and expected observation. Exercise a real entry point when available, and a negative case that would have caught the regression. Keep synthetic evidence separate.

- Writes: observe the authoritative record from a fresh reader. Verify stale input, lost responses, retries and revocation. After an ambiguous reply, reconcile by operation identity before retrying; do not infer failure from silence.
- Interfaces: check both sides of a change, including cancellation, errors, cleanup and installed artifacts. For a compatibility break, identify released consumers, migration steps, and what an older reader must still be able to read. Do not silently rewrite historic data.
- UI: test the actual interactions, constrained layout, errors, navigation and reload. Use only permitted evidence. If a required observation cannot be made, report the gap rather than substituting a successful build.
- Flakes: reproduce the failing resource and concurrency conditions. Wait on observable state, release resources to quiescence and test isolation. Retrying until green is not a repair.

Report what ran and what did not, inputs, versions, scope and residual risk. Mechanical checks cannot certify semantic completeness.

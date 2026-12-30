---
name: production-readiness
description: Design or review failure handling, diagnostics and operational readiness. Use for changes to error paths, runtime dependencies, packaging, resource use, startup, upgrades or recovery.
---

# Can someone act on a failure?

Follow the affected operation, not a deployment checklist. Use just the relevant checks: a misleading error needs no installation rehearsal, and unrelated edits need neither. Discussion and review stay read-only. Use permitted isolated tests, not live disruption; this procedure grants no deployment, data access or recovery authority.

## Follow one failure across boundaries

- Trace where the failure originates, where it changes meaning and who must act. Preserve the cause when translating errors. Distinguish invalid input, denial, cancellation, unavailability and an uncertain write where outcomes differ. Include asynchronous work and cleanup; do not mask the primary error, swallow a rejection, substitute empty data or claim full success after partial failure. For intentional degradation define what remains valid and how the loss is noticed.
- Tell the caller **which action** failed or remains unconfirmed, what happened to their work and the safest available next step. Preserve actionable distinctions in machine interfaces too. Avoid vague errors, raw exceptions and promises of retry when the outcome is unknown. For ambiguous writes reconcile by operation identity before another attempt. Keep public messages indistinguishable where detail would reveal protected information.
- At the responsible boundary, connect the safe response or support reference to restricted diagnostics. Retain the operation, stage, outcome, sanitized cause chain and an opaque correlation identifier across calls and retries. Do not log raw payloads, credentials or private values, including nested exceptions, URLs and telemetry labels. Minimize access and retention. Use existing signals to distinguish normal rejection from sustained failure; avoid duplicate noise and unbounded metric dimensions.
- Where useful, inject distinct failures behind the same symptom. Starting only with the caller's observation, locate the failed stage and cause in the permitted signals. Check redaction on both surfaces, side effects and recovery. A logged exception alone does not prove diagnosability.

## Start with only what ships

1. Identify the actual artifact, target runtime, minimum documented configuration, dependencies and persistent state. Trace each essential setting to its owner and authoritative source; vary it to verify the effective value without exposing secrets. In a clean target-like environment use only declared inputs, not checkout files, cached state or developer defaults. Check missing or invalid essentials fail clearly and safely. Verify readiness through a real operation, not process existence.
2. Exercise affected limits and dependencies. Check representative usage against resource budgets (including storage growth), startup ordering, upstream failure and return, bounded timeouts and safe retries. Observe degradation, signals and recovery without retry amplification. Stop and restart with existing state; check work in progress, cleanup and durability.
3. For upgrades, exercise the supported previous version and data, migration or interruption, compatibility and a viable restore or forward repair. Account for new writes before considering rollback. Identify who can diagnose and recover with the shipped instructions, time, capacity and ongoing maintenance cost.

Report the artifact and environment actually exercised, observable failure and recovery, and any missing evidence or operational risk. Separate simulation from target behavior; do not certify an untested path.

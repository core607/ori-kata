---
name: architecture-design
description: Use from the first design discussion to test requirements, technology choices and alternatives, then challenge the whole design before implementation and when its premises change.
---

# Decide what is worth building

Start when a question or proposal affects responsibilities, dependencies, contracts, state, trust, technology or operation. Do not wait for a plan, a settled request or a diff. A one-line call can change a boundary; a wording fix or local repair within an unchanged contract needs no design ceremony. Discussion is read-only: no filing, implementation or publication. A request just to file ends with the task.

## While choices are open

1. Inspect the actual starting point. Trace a representative operation through callers, data owners and failures; check existing capabilities, conventions, consumers and the reasons behind earlier decisions. State what you could not inspect. If no implementation exists, distinguish proposed behavior from observed facts.
2. Separate the user's outcome and observable acceptance from **explicit constraints**, suggested means and unverified assumptions. Preserve a mandated choice; explain costs and flag conflicts rather than silently relaxing it. A question about a choice is not a change request.
3. Compare the suggestion with the simplest viable alternative, including keeping or removing behavior, against the same requirements and failure cases. Give a recommendation now, its decisive evidence, cost and what would reverse it. Neither agree nor object by reflex. On challenge, check the evidence; explain a retained decision or what changed your mind.
4. Investigate first. Ask only about an unresolved fact or trade-off that changes the decision. Isolate the affected choice and continue independent work within authority.

### When choosing technology

Compare plausible options against the **same operation, constraints and failure cases**: an existing capability (possibly with a thin adapter), the standard library or platform, a mature, maintained component (including open source) and the smallest custom solution. Eliminate obvious mismatches briefly. A local change within the existing stack needs no survey.

- Check the actual supported versions, contract fit, integration effort, maturity, maintenance and security history. Include transitive dependencies, licensing constraints where relevant, operational cost, upgrade responsibility and the cost of switching out (including data). Verify decisive claims against available evidence or a focused trial; unknown support is not proven incompatibility.
- Prefer the simplest adequate option over a fashionable framework or a new abstraction for its own sake. A mature component can cost less than owning a deceptively small implementation; it can also be unnecessary. For custom general-purpose machinery, show the concrete gap or unacceptable cost in reuse, why adaptation is insufficient, what stays out, how edge cases will be tested and who will own fixes and upgrades. If imposed, distinguish the constraint from your recommendation and surface remaining risks.

## When the options narrow, before writing code

Reassess the need and the whole proposal, not just the disputed detail. Do this even for a direct implementation request with no earlier discussion. A reusable review must cover these same premises, not merely a prior expression of agreement.

- Start from the original request, constraints, acceptance examples, neutral candidate descriptions, evidence and gaps. Omit the author's preference, ranking and desired verdict. Where permitted and available, use an independent same-model reviewer with read-only scope. Respect delegation and disclosure limits. A request sent is not a review received. If independent review is unavailable, unauthorized or inconclusive, perform a fresh self-check and report the independent evidence gap explicitly. This is not an extra approval; honor any existing mandatory checks.
- **Need:** Which concrete failure or unmet outcome justifies the change? Can the existing contract, deletion or a smaller change solve it? What would disprove the need?
- **Ownership:** Who decides, supplies and may read each value, and at what time? Trace both dependency directions, including callbacks, stale state, changed permissions and partial outages. Compare the smallest contract that works without the extra dependency.
- **Fit:** Reuse an existing capability that still meets the need rather than adding a second one. This does not grandfather its implementation. Recheck the selection against the final constraints. Identify the authoritative source and validation of each variable setting. Never hard-code changeable business values, environment settings or policy in code, including hidden defaults or renamed constants. Do not create a second source of truth.
- **Lifetime cost:** Walk through integration, ordinary use, operation and diagnosis of a failure. What can the caller distinguish? Who can recover? Check likely extension, migration and exit costs without designing for speculative needs.

### Major changes reset the implementation baseline

For a major architectural change, a shift in requirements that changes the model, or a full refactor, design from the new outcome and constraints first. By default rebuild the **entire affected module** around its new responsibilities, not a wrapper over the old engine, a parallel fallback or a sequence of patches preserving its shape. Bound the module by behavior and dependencies. A local fix is not a mandate to rewrite unrelated code.

Carry forward valid contracts, data readability, regression cases and safety guarantees, not implementation by default. Admit an old component only with positive evidence of all four: specific continuing value, fit with the new semantics and dependency direction, maintainable quality under current conventions, and isolated tests demonstrating the new contract and failure behavior. Old green tests alone are insufficient. Plan how live consumers migrate and how the replaced path exits. Staging the switch is not a reason to keep two permanent implementations.

Return a short verdict (keep, revise, omit or resolve a specific unknown), decisive counterexample or disconfirming test, and the smallest warranted action. Separate substantiated risks and their effects from missing evidence and optional advice. The owner checks the reasoning, resolves material objections and states any remaining gap. Do not invent a defect, a document requirement or a vote.

## Carry the decision through the change

Keep one owner for the end-to-end outcome. When splitting authorized work, pass along responsibilities, allowed dependencies, invariants and observable success and failure cases, not a frozen implementation plan. Enforce the agreed configuration sources in code rather than hard-coding variable settings. Use existing task and decision practices; record only durable trade-offs or affected rationale as appropriate.

Check the actual diff, callers, configuration and failure path against those invariants. Test the integrated result and revisit whether the original design still serves the need. Reopen affected conclusions on material changes to requirements, evidence or boundaries, not routine implementation details. Design review cannot certify the resulting code; a green build cannot certify the design.

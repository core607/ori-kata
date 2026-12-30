---
name: frontend-engineering
description: Design, implement or review frontend stack choices, components, responsive layouts and interactive flows, including state ownership, request races and recovery.
---

# Follow the user's path through the interface

Start at the actual entry and trace the affected task to completion or recovery. Match effort to risk: a wording or spacing fix needs a focused check, not a stack review or full journey suite. Discussion and review do not authorize implementation.

## Fit the product

- Check adjacent screens and the supported stack, shared components, tokens and interaction conventions before adding variants. Reuse fitting primitives; compare the assembled page for hierarchy, density, alignment, focus, keyboard and narrow-screen behavior. When starting from scratch, establish a minimal shared visual and interaction baseline and check it across the whole page. Do not copy a defect or fork a component to change one state.
- For a new surface or a genuine stack gap, weigh target devices, accessibility, existing capabilities, compatibility and upkeep. Use the smallest coherent approach.
- For new and existing views, favor type-safe contracts and established checks; do not impose a language, framework, global store or new design system. Validate untrusted route, storage and network values at runtime. A cast does not make malformed data a valid empty result.

## Give state an owner and a lifetime

- Distinguish navigable state, authoritative server data, drafts and temporary view state. Decide what back, forward, refresh, deep links and identity changes restore or clear. Avoid duplicate derived state. Scope caches and invalidate them on relevant mutations and permission changes.
- Make loading, valid empty, stale, failed and recovered states distinguishable. Keep user work where safe and give a reachable action for the failed operation. Release subscriptions and obsolete requests. Cancellation alone cannot prevent late completions: only the current identity, view and request generation may update data, errors or pending flags, even when a query repeats.
- Guard writes across rapid clicks, keyboard submission and navigation. Use the server's deduplication or reconciliation contract; a disabled button is not that guarantee. Preserve operation identity through an uncertain result, check what committed before retrying and surface gaps in the contract rather than claiming exactly-once delivery.

## Observe the affected behavior

Exercise the real interface where available. Pick cases that can break this change: constrained and wide layouts with long content, zoom, keyboard and focus after transitions, direct entry and history navigation, reload, delayed or reordered responses, duplicate submits and failure followed by recovery. Check visible state, reachability and the resulting requests and durable effects, not just handler calls.

Use permitted evidence such as layout measurements, focus, history and request observations. Capture restrictions need not prevent interaction checks. Distinguish actual browser results from component tests, simulations and untested visual or device behavior. A build alone verifies none of these interactions.

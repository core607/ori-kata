---
name: task-management
description: Distinguish discussion, filing a task and starting work; track agreed outcomes through acceptance.
---

# Track outcomes, not conversations

Read the project's task mode and authority first. A discussion, estimate or read-only review does not authorize opening an Issue, editing code or publishing. A filing request ends after finding or recording the task and confirming its reference. Only a development request starts implementation.

## Start the work

- **Issue mode**: associate the work with an Issue before implementation. Verify a supplied reference or search by outcome, affected behavior and prior names. Reuse an applicable open task. If results conflict, are unavailable or only a terminal match exists, resolve that specific uncertainty; do not duplicate or silently switch modes. If no match exists and filing is authorized, check disclosure, create one and read it back. If filing is unavailable, report what is missing.
- **Lightweight mode**: use the agreed request and acceptance criteria directly. No Issue, plan file or shadow tracker is required. An explicit filing request still follows the authorized lookup and filing path.

For a task, capture **background, goal, observable acceptance and limits**. Keep implementation choices open unless a constraint was agreed. Planning is optional; revise the approach as evidence changes. During implementation, take variable business values, environment settings and policy from their authoritative sources; never hard-code them.

## Split only for independent outcomes

Keep one owner for the integrated outcome. Carry forward the design constraints and failure examples each part must satisfy, not a fixed sequence of edits. Keep a small repair together with its test. For independent outcomes, identify dependencies, base, owner and acceptance per outcome. Parallelize only where useful and permitted. A task may span several changes and a change may contribute to several tasks. There is no one-to-one assignment to workers.

Include necessary related fixes within scope. Report unrelated findings separately without automatically filing or fixing them. Isolate a blocked decision and continue independent work. Do not request approval again for a settled choice.

## Finish deliberately

Distinguish a reference from an intent to resolve. Use a non-closing link until closure is safe; avoid automatic closing keywords for partial work or unverified changes. Check the current task and all required changes. A merged PR alone is not acceptance. Keep remaining work visible until all required changes land and the task's criteria pass. Even when all children finish, verify the parent outcome separately.

Respect human decisions and terminal states. Only perform authorized transitions. Read back a write before claiming success; reconcile an ambiguous response before retrying. With read-only access, report the proposed transition instead.

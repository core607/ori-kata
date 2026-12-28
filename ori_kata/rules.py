"""Policy decisions only. No hosting credentials, network calls or shell commands."""

from pathlib import Path


def scope(request, *, outside=False, owner_approved=False):
    if request == "review":
        return "inspect"
    if request != "repair" or (outside and not owner_approved):
        return "hold"
    return "repair"


def decision(change):
    return {
        "cosmetic": "no-note",
        "path": "refresh-facts",
        "partial-replacement": "cross-link-scopes",
        "reversal": "supersede-with-rationale",
        "approved": "pending",
        "partial-delivery": "split-shipped-and-pending",
        "rejected": "retain-reason-if-useful",
    }.get(change, "review-rationale")


def entry(root: Path, relative: str):
    path = (root / relative).resolve()
    if Path(relative).is_absolute() or not path.is_relative_to(root.resolve()):
        return "outside"
    return "declared" if path.is_file() else "missing"


def handoff(revision, approval, *, dependents, phase):
    """A revision includes both the base and the head."""
    if not revision or not all(revision) or revision != approval:
        return "recheck"
    if phase == "merged":
        return "keep-branch" if dependents else "eligible-for-cleanup"
    return "wait" if phase == "queued" else "verify-checks"


def checks(required, results, revision):
    """Return all gaps, including missing results. Never run optional jobs."""
    if not required or not revision or not all(revision):
        return {"policy": "incomplete"}
    gaps = {}
    for name in required:
        result = results.get(name)
        if not result:
            gaps[name] = "missing"
        elif result.get("revision") != revision:
            gaps[name] = "stale"
        elif result.get("state") != "success":
            gaps[name] = result.get("state") or "unknown"
    return gaps


def save(store, operation, value, *, expected_grant):
    """Synthetic serial store. An operation ID is scoped to one principal."""
    if not operation or not expected_grant or expected_grant != store["grant"]:
        return "denied"
    receipts = store["receipts"]
    if operation in receipts:
        return "reconciled" if receipts[operation] == value else "conflict"
    store["writes"].append(value)
    receipts[operation] = value
    return "committed"


def recover(state, rollback_safe):
    if state == "admitted":
        return "verify-live"
    if state == "withheld" and rollback_safe is True:
        return "rollback"
    return "isolate-and-reconcile"


def task_action(mode, request, *, lookup=None, can_file=False):
    """One next action. A filing request never becomes permission to implement."""
    if request in ("discuss", "review"):
        return "inspect"
    if mode not in ("issue", "lightweight") or request not in ("file", "develop"):
        return "hold"
    if mode == "lightweight" and request == "develop":
        return "work"
    if lookup is None:
        return "search"
    if lookup == "open":
        return "work-linked" if request == "develop" else "reference"
    if lookup == "absent" and can_file is True:
        return "create-and-verify"
    return "hold"


def transition(tracker, relation, event, *, protected=False,
               required=(), merged=(), children_done=False, accepted=False):
    if protected or relation != "resolves" or event == "queued":
        return "keep"
    if event == "merged" and not (
        required and set(required).issubset(merged)
        and children_done is True and accepted is True
    ):
        return "keep"
    if not tracker["write"] or event not in tracker["states"]:
        return "manual"
    return tracker["states"][event]


def compatibility(*, released_break, historic_data):
    actions = []
    if released_break:
        actions.extend(["upgrade-guide", "migration", "recovery-limits"])
    if historic_data:
        actions.append("verify-preserved-data")
    return actions


def ui_evidence(profile, *, observed):
    return {
        "proof": "screenshot-allowed" if profile["browser"] and profile["screenshots"] else "text",
        "interaction": "observed" if profile["browser"] and observed else "unverified",
    }


def advisory(*, enabled, trusted, authorized):
    """A capability, a trusted request, and consent are independently necessary."""
    return enabled is True and trusted is True and authorized is True


def review_action(revision, report, *, required, independent_available):
    """Choose review evidence, not permission to merge. Other gates still apply."""
    if not revision or len(revision) != 2 or not all(revision):
        return "inspect-diff"
    if (report.get("kind") == "code-review" and report.get("covers_diff") is True
            and report.get("trusted") is True and report.get("revision") == revision):
        if report.get("state") == "changes-requested":
            return "verify-findings"
        if report.get("state") == "success":
            return "reuse-and-verify"
    if required is not False:
        return "missing-required-review"
    if independent_available is True:
        return "request-independent-review"
    return "advisory-gap"


def simplification(obligations, *, lower_cost, authorized):
    """Facts describe obligations that would be lost, not just text matches."""
    checks = {"callers", "dynamic", "contract", "data", "recovery", "cleanup"}
    if any(value is True for value in obligations.values()) or lower_cost is False:
        return "preserve"
    if (not checks.issubset(obligations) or lower_cost is not True
            or any(value is not False for value in obligations.values())):
        return "investigate"
    return "change-and-verify" if authorized is True else "report-only"

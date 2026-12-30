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


def _names(items):
    return isinstance(items, (list, tuple)) and all(isinstance(x, str) and x.strip() for x in items)


def _revision(value):
    return _names(value) and len(value) == 2


def handoff(revision, approval, *, dependents, phase, parent_merged=None):
    """An independent change supplies True once the absence of a parent is verified."""
    if not _revision(revision) or revision != approval:
        return "recheck"
    if type(dependents) is not int or dependents < 0 or type(parent_merged) is not bool:
        return "recheck"
    if parent_merged is not True or phase == "queued":
        return "wait"
    if phase == "merged":
        return "keep-branch" if dependents else "eligible-for-cleanup"
    return "verify-checks" if phase == "open" else "recheck"


def checks(required, results, revision):
    """Return all gaps, including missing results. Never run optional jobs."""
    if not _names(required) or not required or not _revision(revision) or not isinstance(results, dict):
        return {"policy": "incomplete"}
    gaps = {}
    for name in required:
        result = results.get(name)
        if not isinstance(result, dict) or not result:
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


def transition(tracker, relation, event, *, protected=None,
               required=(), merged=(), children_done=False, accepted=False):
    if protected is not False or relation != "resolves" or event not in ("review", "changes", "merged"):
        return "keep"
    if event == "merged" and not (
        _names(required) and required and _names(merged) and set(required).issubset(merged)
        and children_done is True and accepted is True
    ):
        return "keep"
    states = tracker.get("states")
    if tracker.get("write") is not True or not isinstance(states, dict):
        return "manual"
    state = states.get(event)
    if (not isinstance(state, str) or not state.strip() or not states.get("merged")
            or event != "merged" and state == states["merged"]):
        return "manual"
    return state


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


def review_action(revision, report, *, required, independent_available,
                  independent_wanted=False, independent_authorized=False):
    """Choose review evidence, not permission to merge. Other gates still apply."""
    if not _revision(revision):
        return "inspect-diff"
    if (isinstance(report, dict) and report.get("kind") == "code-review" and report.get("covers_diff") is True
            and report.get("trusted") is True and report.get("revision") == revision):
        if report.get("state") == "changes-requested":
            return "verify-findings"
        if report.get("state") == "success":
            return "reuse-and-verify"
    if required is not False:
        return "missing-required-review"
    if independent_available is True and independent_wanted is True and independent_authorized is True:
        return "request-independent-review"
    return "advisory-gap"


def boundary_findings(*, owners, calls, public, approved):
    """Inspect declared symbol edges, not directory names or total file counts."""
    findings = []
    for caller, target in calls:
        if not owners.get(caller) or not owners.get(target):
            findings.append(["check-owner", caller, target])
        elif owners[caller] != owners[target] and target not in public:
            findings.append(["private-dependency", caller, target])
    for name in sorted(set(public) - set(approved)):
        findings.append(["unexpected-export", name])
    return findings


def simplification(obligations, *, lower_cost, authorized):
    """Facts describe obligations that would be lost, not just text matches."""
    checks = {"callers", "dynamic", "contract", "data", "recovery", "cleanup"}
    if any(value is True for value in obligations.values()) or lower_cost is False:
        return "preserve"
    if (not checks.issubset(obligations) or lower_cost is not True
            or any(value is not False for value in obligations.values())):
        return "investigate"
    return "change-and-verify" if authorized is True else "report-only"


def design_action(*, request, design_choice, settled, authorized, available):
    """Route a design question; neither a review request nor a self-check is approval."""
    if request == "file" or design_choice is False:
        return "normal-scope"
    if settled is not True:
        return "compare-read-only"
    if request != "develop":
        return "reassess-read-only"
    if authorized is True and available is True:
        return "request-independent-read-only"
    return "self-check-with-gap"


def design_evidence(*, reviewer, current, independent_input, assesses_need, assesses_solution):
    """Classify a received assessment, not the intent to request one or its verdict."""
    if current is not True or assesses_need is not True or assesses_solution is not True:
        return "incomplete"
    if reviewer == "author":
        return "self-check-with-gap"
    if reviewer == "independent" and independent_input is True:
        return "independent-assessment"
    return "unverified"


def cleanup_action(*, request, authorized, origin, in_use, retention, rebuildable,
                   boundary, same_item):
    """One scratch item at the point of use. A task state is not an authorization."""
    if request not in ("closeout", "cleanup") or authorized is not True:
        return "report-only"
    if (origin != "task" or in_use is not False or retention != "released"
            or rebuildable is not True or boundary != "private" or same_item is not True):
        return "keep"
    return "remove-and-verify"


def implementation_scope(*, major, authorized, value, fit, quality, verified):
    """A reuse exception concerns one component, not the whole replacement."""
    if authorized is not True:
        return "report-only"
    if major is False:
        return "local-change"
    if major is not True:
        return "check-scope"
    if all(test is True for test in (value, fit, quality, verified)):
        return "rebuild-with-proven-part"
    return "rebuild"


def retire_path(*, authorized, required, broken, temporary_consumer, exit_known):
    """Assess an obsolete candidate after checking indirect obligations."""
    if authorized is not True:
        return "report-only"
    if required is True and broken is True:
        return "repair-or-replace"
    if temporary_consumer is True:
        return "bridge" if exit_known is True else "define-exit"
    if required is False and temporary_consumer is False:
        return "retire-and-verify"
    return "preserve" if required is True else "investigate"


def choose_reader(options):
    """Fixture: fit and maintainability are required; compare estimated days over one horizon."""
    viable = {}
    for name, facts in options.items():
        if facts["fits"] is False or facts["maintained"] is False:
            continue
        if facts["fits"] is not True or facts["maintained"] is not True:
            return "verify-support"
        viable[name] = facts["build"] + facts["upkeep"] + facts["exit"]
    return min(viable, key=viable.get) if viable else "unresolved"

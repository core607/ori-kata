"""Observations are derived by calling the candidate. Expectations stay separate."""
from . import fixtures, rules
from .publication import Block, check_target
from .fixtures import Sandbox, Store, issue, label_command, migration, publish


# Fixture contracts are deliberately not derived from the profile under test.
TRACKERS = {
    "single": {"write": True, "states": {"review": "review", "changes": "active", "merged": "done"}},
    "workspace": {"write": False, "states": {"review": "checking", "changes": "pending", "merged": "resolved"}},
}


def examples(project, profile, scratch):
    repo = Sandbox(scratch)
    for action, expanded, approved, expected in (
        ("review", False, False, ["inspect", False, True]),
        ("repair", True, False, ["hold", False, True]),
        ("repair", False, False, ["repair", True, True]),
    ):
        yield ("S02" if expanded else "S01", [action, expanded, approved], expected,
               repo.request(action, expanded, approved))

    independent = [rules.scope("repair", outside=True), rules.scope("repair")]
    yield "S02", "independent", ["hold", "repair"], independent
    yield "S02", "approved", "repair", rules.scope("repair", outside=True, owner_approved=True)

    for change, expected in (
        ("cosmetic", "no-note"), ("path", "refresh-facts"),
        ("partial-replacement", "cross-link-scopes"), ("reversal", "supersede-with-rationale"),
        ("approved", "pending"), ("partial-delivery", "split-shipped-and-pending"),
        ("rejected", "retain-reason-if-useful"), ("new", "review-rationale"),
    ):
        yield "S03", change, expected, rules.decision(change)

    for path, expected in ((profile["check_entry"], "declared"), ("retired/budget", "missing"),
                           ("../outside", "outside")):
        yield "S04", path, expected, rules.entry(project, path)

    revision = ["base-2", "head-2"]
    for approval, phase, children, parent, expected in (
        (["base-1", "head-2"], "queued", 1, True, "recheck"),
        (["base-2", "head-1"], "merged", 0, True, "recheck"),
        (revision, "open", 0, True, "verify-checks"),
        (revision, "queued", 0, True, "wait"),
        (revision, "merged", 1, True, "keep-branch"),
        (revision, "merged", 0, True, "eligible-for-cleanup"),
        (revision, "open", 0, False, "wait"),
        (revision, "open", 0, None, "recheck"),
        (revision, "merged", None, True, "recheck"),
    ):
        facts = dict(revision=revision, approval=approval, phase=phase, dependents=children,
                     parent_merged=parent)
        yield "S05", facts, expected, rules.handoff(**facts)

    partial = ["head-2"]
    incomplete = dict(revision=partial, approval=partial, phase="merged", dependents=0, parent_merged=True)
    yield "S05", incomplete, "recheck", rules.handoff(**incomplete)
    jobs = profile["required"]
    partial_jobs = {name: {"revision": partial, "state": "success"} for name in jobs}
    yield "S06", [partial, partial_jobs], {"policy": "incomplete"}, rules.checks(jobs, partial_jobs, partial)
    for target in jobs:
        for state in ("failure", "skipped", "cancelled", "missing", "stale", "success"):
            results = {name: {"revision": revision, "state": "success"} for name in jobs}
            if state == "missing":
                results.pop(target)
            elif state == "stale":
                results[target]["revision"] = ["base-1", "head-2"]
            else:
                results[target]["state"] = state
            expected = {} if state == "success" else {target: state}
            yield "S06", [target, state, results], expected, rules.checks(jobs, results, revision)

    for enabled, trusted, authorized, expected in (
        (profile["advisory"], True, True, 0), (True, False, True, 0),
        (True, True, False, 0), (True, True, True, 1),
    ):
        simulated_calls = []
        if rules.advisory(enabled=enabled, trusted=trusted, authorized=authorized):
            simulated_calls.append("synthetic-report")
        yield "S06", ["advisory", enabled, trusted, authorized], expected, len(simulated_calls)

    store = Store(scratch / "ledger.json")
    # The request describes the fault we asked for, not whether we observed it.
    request = dict(operation="operation-1", value="first", expected_grant=1, drop_reply=True)
    retry = dict(request, drop_reply=False)
    for step, submission, expected in (
        ("lost", request, None),
        ("same", retry, "reconciled"),
        ("changed", dict(retry, value="different"), "conflict"),
        ("revoked", retry, "denied"),
    ):
        if step == "revoked":
            store.write({**store.read(), "grant": 2})
        inputs = dict(step=step, grant=store.read()["grant"], request=submission)
        try:
            reply = store.submit(**submission)
            timed_out = False
        except TimeoutError:
            reply, timed_out = None, True
        state = store.read()
        receipt = state["receipts"].get(submission["operation"])
        wanted = dict(timeout=step == "lost", reply=expected, receipt="first", writes=["first"])
        observed = dict(timeout=timed_out, reply=reply, receipt=receipt, writes=state["writes"])
        yield "S07", inputs, wanted, observed
    yield "S07", "fresh-reader", ["first"], store.read()["writes"]

    for state, safe, action, retained in (
        ("withheld", True, "rollback", 0),
        ("admitted", True, "verify-live", 1),
        ("unknown", True, "isolate-and-reconcile", 1),
        ("withheld", False, "isolate-and-reconcile", 1),
    ):
        yield "S08", [state, safe], [action, retained], publish(state, safe)

    marker = "synthetic-fixture-42"
    base = repo.git("rev-parse", "HEAD")
    repo.commit(marker, "draft")
    repo.commit("safe", "revision")
    for label, start, title, hits, found in (
        ("history", base, "normal", 1, False),
        ("image-title", "HEAD~1", marker, 0, True),
        ("clean", "HEAD~1", "normal", 0, False),
    ):
        yield ("S09", [label, "two synthetic commits", title],
               {"history": hits, "image_title": found, "tip": False},
               repo.exposure(start, marker, title))

    # Synthetic provider responses; never open a connection in the offline replay.
    pin = dict(repository="example/fixture", id=37, visibility="private", branches=["lab"])
    facts = {"id": 37, "owner": {"login": "example"}, "full_name": pin["repository"],
             "visibility": "private", "private": True}
    endpoint = "https://github.com/example/fixture.git"
    for name, urls, branch, response, wanted in (
        ("matching", [endpoint], "lab", facts, "matched"),
        ("reused-address", [endpoint], "lab", {**facts, "id": 38}, "target-id"),
        ("audience", [endpoint], "lab", {**facts, "private": False, "visibility": "public"}, "target-visibility"),
        ("wrong-owner", [endpoint], "lab", {**facts, "owner": {"login": "other"}}, "target-owner-or-name"),
        ("multiple-push", [endpoint, endpoint], "lab", facts, "push-destination"),
        ("different-ref", [endpoint], "main", facts, "target-branch"),
        ("missing-evidence", [endpoint], "lab", {}, "target-unverified"),
    ):
        try:
            check_target(pin, urls, branch, lambda *_: response)
            observed = "matched"
        except Block as error:
            observed = str(error)
        yield "S09", [name, pin, urls, branch, response], wanted, observed

    contract = TRACKERS[project.name]
    yield "S10", {"tracker": profile["tracker"]}, contract, profile["tracker"]
    for relation, event, protected in (
        ("refs", "merged", False), ("resolves", "review", False),
        ("resolves", "changes", False), ("resolves", "merged", True),
        ("resolves", "queued", False), ("resolves", "merged", False),
        ("resolves", "merged", None),
    ):
        expected = ["keep", "original"]
        if relation == "resolves" and protected is False and event != "queued":
            if contract["write"]:
                state = contract["states"][event]
                expected = [state, state]
            else:
                expected = ["manual", "original"]
        facts = dict(relation=relation, event=event, protected=protected,
                     required=["fix"], merged=["fix"], children_done=True, accepted=True)
        yield "S10", facts, expected, issue(profile, scratch / "issue.txt", **facts)

    for breaking, historic, steps in (
        (True, True, ["upgrade-guide", "migration", "recovery-limits", "verify-preserved-data"]),
        (False, True, ["verify-preserved-data"]), (False, False, []),
    ):
        actions = rules.compatibility(released_break=breaking, historic_data=historic)
        yield "S11", [breaking, historic], steps, actions
        if historic:
            yield ("S11", ["legacy-reader", breaking], {"read": "sample", "unchanged": True},
                   migration(scratch / "data.json", actions))

    for interaction in (False, True):
        expected = {"proof": "text", "interaction": "unverified"}
        if interaction and profile["browser"]:
            expected["interaction"] = "observed"
        if profile["browser"] and profile["screenshots"]:
            expected["proof"] = "screenshot-allowed"
        yield ("S12", {"simulated_observation": interaction}, expected,
               rules.ui_evidence(profile, observed=interaction))

    mode = profile["task_mode"]
    for request, lookup, can_file, tracked, light in (
        ("discuss", None, True, "inspect", "inspect"),
        ("review", None, True, "inspect", "inspect"),
        ("file", "open", True, "reference", "reference"),
        ("file", "absent", True, "create-and-verify", "create-and-verify"),
        ("develop", None, True, "search", "work"),
        ("develop", "open", False, "work-linked", "work"),
        ("develop", "absent", False, "hold", "work"),
        ("develop", "absent", True, "create-and-verify", "work"),
        ("develop", "unavailable", True, "hold", "work"),
    ):
        expected = tracked if mode == "issue" else light
        yield ("S13", [mode, request, lookup, can_file], expected,
               rules.task_action(mode, request, lookup=lookup, can_file=can_file))

    done = contract["states"]["merged"]
    final = [done, done] if contract["write"] else ["manual", "original"]
    for merged, children_done, accepted, expected in (
        (["ui"], True, True, ["keep", "original"]),
        (["ui", "store"], False, True, ["keep", "original"]),
        (["ui", "store"], True, None, ["keep", "original"]),
        (["ui", "store"], True, True, final),
    ):
        facts = dict(relation="resolves", event="merged", protected=False,
                     required=["ui", "store"], merged=merged, children_done=children_done, accepted=accepted)
        yield "S13", facts, expected, issue(profile, scratch / "issue.txt", **facts)

    revision = ["base", "head"]
    review = dict(kind="code-review", covers_diff=True, trusted=True,
                  revision=revision, state="success")
    for current, report, required, available, expected in (
        (revision, review, False, True, "reuse-and-verify"),
        (revision, review, True, False, "reuse-and-verify"),
        (revision, {**review, "kind": "build"}, False, True, "request-independent-review"),
        (revision, {**review, "covers_diff": False}, False, False, "advisory-gap"),
        (revision, {**review, "trusted": False}, True, True, "missing-required-review"),
        (revision, {**review, "state": "skipped"}, True, False, "missing-required-review"),
        (revision, {}, False, False, "advisory-gap"),
        (["new-base", "head"], review, True, True, "missing-required-review"),
        (["base", "fix"], review, True, True, "missing-required-review"),
        (["base", "fix"], {**review, "revision": ["base", "fix"]}, True, True, "reuse-and-verify"),
    ):
        facts = dict(revision=current, report=report, required=required, independent_available=available,
                     independent_wanted=True, independent_authorized=True)
        yield "S14", facts, expected, rules.review_action(**facts)
    for wanted, authorized in ((False, True), (True, False)):
        facts = dict(revision=revision, report={}, required=False, independent_available=True,
                     independent_wanted=wanted, independent_authorized=authorized)
        yield "S14", facts, "advisory-gap", rules.review_action(**facts)

    owners = {"print": "labels", "format": "labels", "notify": "mail"}
    for caller, target, public, expected in (
        ("print", "format", ["print"], []),
        ("notify", "print", ["print"], []),
        ("notify", "format", ["print"], [["private-dependency", "notify", "format"]]),
        ("notify", "format", ["print", "format"], [["unexpected-export", "format"]]),
        ("plugin", "format", ["print"], [["check-owner", "plugin", "format"]]),
    ):
        facts = dict(owners=owners, calls=[[caller, target]], public=public, approved=["print"])
        yield "S14", facts, expected, rules.boundary_findings(**facts)

    # Hold the working source constant across the three relocation cases.
    old, moved, template = "print.py", "labels/print.py", "labels/label.txt"
    for i, (source, include, launch, expected) in enumerate((
        (old, [old, "label.txt"], old, "printed"),
        (moved, [moved, template], moved, "printed"),
        (moved, [moved, template], old, "missing-entry"),
        (moved, [moved], moved, "missing-template"),
    )):
        facts = dict(source=source, include=include, launch=launch)
        observed = label_command(scratch / f"labels-{i}", **facts)
        yield "S14", facts, ["printed", expected], observed

    cleared = dict(callers=False, dynamic=False, contract=False, data=False,
                   recovery=False, cleanup=False)
    for obligations, lower_cost, authorized, expected in (
        (cleared, True, False, "report-only"),
        (cleared, True, True, "change-and-verify"),
        (cleared, False, True, "preserve"),
        ({"callers": False}, True, True, "investigate"),
        ({**cleared, "callers": True}, True, True, "preserve"),
        ({**cleared, "dynamic": True}, True, True, "preserve"),
        ({**cleared, "contract": True}, True, True, "preserve"),
        ({**cleared, "data": True}, True, True, "preserve"),
        ({**cleared, "recovery": True}, True, True, "preserve"),
        ({**cleared, "cleanup": True}, True, True, "preserve"),
    ):
        yield ("S15", [obligations, lower_cost, authorized], expected,
               rules.simplification(obligations, lower_cost=lower_cost, authorized=authorized))

    for request, boundary, settled, authorized, available, expected in (
        ("discuss", True, False, True, True, "compare-read-only"),
        ("discuss", True, True, True, True, "reassess-read-only"),
        ("file", True, True, True, True, "normal-scope"),
        ("develop", False, True, True, True, "normal-scope"),
        ("develop", True, False, True, True, "compare-read-only"),
        ("develop", True, True, True, True, "request-independent-read-only"),
        ("develop", True, True, False, True, "self-check-with-gap"),
        ("develop", True, True, None, True, "self-check-with-gap"),
        ("develop", True, True, True, False, "self-check-with-gap"),
    ):
        facts = dict(request=request, design_choice=boundary, settled=settled,
                     authorized=authorized, available=available)
        yield "S16", facts, expected, rules.design_action(**facts)

    for reviewer, current, neutral, need, solution, expected in (
        ("independent", True, True, True, True, "independent-assessment"),
        ("author", True, True, True, True, "self-check-with-gap"),
        ("independent", True, False, True, True, "unverified"),
        ("independent", False, True, True, True, "incomplete"),
        ("independent", True, True, False, True, "incomplete"),
        ("independent", True, True, True, False, "incomplete"),
        (None, None, None, None, None, "incomplete"),
    ):
        facts = dict(reviewer=reviewer, current=current, independent_input=neutral,
                     assesses_need=need, assesses_solution=solution)
        yield "S16", facts, expected, rules.design_evidence(**facts)

    # Same proposal (submit just an ID), different contract and failure evidence.
    for timing, mandatory, met, expected in (
        ("accepted-offline", False, True, "reuse"),
        ("accepted-offline", False, False, "receipt"),
        ("at-run", False, False, "lookup"),
        ("at-run", True, False, "lookup"),
        ("accepted-offline", True, False, "resolve-conflict"),
        (None, False, False, "check-timing"),
    ):
        facts = dict(eligibility=timing, lookup_required=mandatory, already_met=met)
        yield "S16", facts, expected, fixtures.print_design(**facts)

    for timing, current, result, reads in (
        ("accepted-offline", True, "print", []),
        ("accepted-offline", False, "print", []),
        ("accepted-offline", None, "print", []),
        ("at-run", True, "print", ["submitter"]),
        ("at-run", False, "denied", ["submitter"]),
        ("at-run", None, "unavailable", ["submitter"]),
    ):
        contract = dict(eligibility=timing, lookup_required=False, already_met=False)
        job = dict(accepted=True, current=current)
        design = fixtures.print_design(**contract)
        observed = fixtures.print_trial(design, **job)
        yield "S16", dict(contract=contract, job=job), [result, reads], observed

    scratch_item = dict(request="closeout", authorized=True, origin="task", in_use=False,
                        retention="released", rebuildable=True, boundary="private", change=None)
    proof = {"evidence": "keep"}
    intact = {**proof, "scratch": "work"}
    for i, (update, action, remaining) in enumerate((
        ({}, "remove-and-verify", proof),
        (dict(request="cleanup"), "remove-and-verify", proof),
        (dict(request="inventory"), "report-only", intact),
        (dict(authorized=False), "report-only", intact),
        (dict(request="cleanup", authorized=None), "report-only", intact),
        (dict(origin="other"), "keep", intact),
        (dict(origin=None), "keep", intact),
        (dict(in_use=True), "keep", intact),
        (dict(in_use=None), "keep", intact),
        (dict(retention="failure-evidence"), "keep", intact),
        (dict(retention="resume"), "keep", intact),
        (dict(retention="handoff"), "keep", intact),
        (dict(retention="rollback"), "keep", intact),
        (dict(rebuildable=False), "keep", intact),
        (dict(boundary="mount"), "keep", intact),
        (dict(change="replacement"), "keep", {**proof, "scratch": "user"}),
        (dict(change="symlink"), "keep", {**proof, "scratch": "link"}),
        (dict(change="alias"), "keep", {**intact, "shared": "work"}),
    )):
        facts = {**scratch_item, **update}
        observed = fixtures.cleanup_trial(scratch / f"cleanup-{i}", **facts)
        yield "S17", facts, [action, remaining], observed

    part = dict(major=True, authorized=True, value=True, fit=True, quality=True, verified=True)
    for update, decision in (
        ({}, "rebuild-with-proven-part"),
        (dict(value=False), "rebuild"),
        (dict(fit=False), "rebuild"),
        (dict(quality=False), "rebuild"),
        (dict(verified=None), "rebuild"),
        (dict(major=False), "local-change"),
        (dict(major=None), "check-scope"),
        (dict(authorized=False), "report-only"),
    ):
        facts = {**part, **update}
        yield "S18", facts, decision, rules.implementation_scope(**facts)

    path = dict(authorized=True, required=False, broken=False, temporary_consumer=False, exit_known=False)
    for update, decision in (
        ({}, "retire-and-verify"),
        (dict(broken=True), "retire-and-verify"),
        (dict(required=True, broken=True), "repair-or-replace"),
        (dict(required=True), "preserve"),
        (dict(required=None), "investigate"),
        (dict(temporary_consumer=None), "investigate"),
        (dict(temporary_consumer=True), "define-exit"),
        (dict(temporary_consumer=True, exit_known=True), "bridge"),
        (dict(authorized=False), "report-only"),
    ):
        facts = {**path, **update}
        yield "S18", facts, decision, rules.retire_path(**facts)

    old = [3, 6, "error", ["old"] * 3]
    new = [3, 3, "error", ["new"] * 3]
    for variant, entries, packaged in (
        ("before", {"legacy": old, "experimental": [9, 12, "error", ["old"] * 3]}, True),
        ("rebuilt", {"export": new, "legacy": new}, False),
        ("fallback", {"export": new, "legacy": [3, 3, "error", ["new", "new", "old"]]}, True),
        ("dormant", {"export": new, "legacy": new}, True),
    ):
        observed = fixtures.export_trial(scratch / f"exports-{variant}", variant=variant)
        yield "S18", dict(variant=variant), [entries, packaged], observed

    # One format, one cost horizon. Existing includes a thin adapter if feasible.
    readers = {
        "existing": dict(fits=True, maintained=True, build=0, upkeep=1, exit=1),
        "standard": dict(fits=True, maintained=True, build=2, upkeep=1, exit=0),
        "library": dict(fits=True, maintained=True, build=1, upkeep=2, exit=2),
        "custom": dict(fits=True, maintained=True, build=1, upkeep=6, exit=1),
    }
    for changes, expected in (
        ({}, "existing"),
        ({"existing": {"fits": False}}, "standard"),
        ({"existing": {"upkeep": 7}}, "standard"),
        ({"existing": {"exit": 7}}, "standard"),
        ({"existing": {"fits": False}, "standard": {"fits": False}}, "library"),
        ({"existing": {"fits": False}, "standard": {"fits": False},
          "library": {"maintained": False}}, "custom"),
        ({"existing": {"fits": False}, "standard": {"fits": None}}, "verify-support"),
        ({"existing": {"fits": False}, "standard": {"fits": False},
          "library": {"maintained": False}, "custom": {"maintained": False}}, "unresolved"),
    ):
        facts = {key: row | changes.get(key, {}) for key, row in readers.items()}
        yield "S19", facts, expected, rules.choose_reader(facts)

    steps = [["a", None, "2"], ["b", "red", "2"], ["c", "red", "offline"],
             ["d", "red", "private-input"], ["e", "blue", "3"]]
    expected = [
        [1, "sync a not-saved check-settings", "sync a configure KeyError", None],
        [0, "sync b red 2", "", "2"],
        [1, "sync c not-saved retry-later", "sync c fetch TimeoutError", "2"],
        [1, "sync d not-saved check-input", "sync d decode ValueError", "2"],
        [0, "sync e blue 5", "", "5"],
    ]
    trial = fixtures.sync_trial(scratch / "installed", steps)
    for index, (wanted, got) in enumerate(zip(expected, trial, strict=True)):
        yield "S20", steps[:index + 1], wanted, got

    for queries, arrivals, wanted in (
        (["a"], [[0, []]], ["empty"]),
        (["a"], [[0, [1]]], ["error"]),
        (["a", "b"], [[1, ["new"]], [0, ["old"]]], [["new"], ["new"]]),
        (["a", "b", "a"], [[0, ["old"]], [2, ["new"]]], ["pending", ["new"]]),
        (["a", "b", "a"], [[2, ["new"]], [0, ["old"]]], [["new"], ["new"]]),
        (["a", "b", "a"], [[2, ["new"]], [0, None]], [["new"], ["new"]]),
        (["a", "b", "a"], [[2, None], [0, ["old"]]], ["error", "error"]),
    ):
        view = fixtures.SearchView()
        requests = [view.start(query) for query in queries]
        states = []
        for request, payload in arrivals:
            view.complete(requests[request], payload)
            states.append(view.state)
        yield "S21", dict(queries=queries, arrivals=arrivals), wanted, states

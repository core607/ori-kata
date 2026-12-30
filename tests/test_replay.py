import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from ori_kata import fixtures, rules
from ori_kata.__main__ import ROOT, SCENARIOS, index, load_profile, run, violations
from ori_kata.fixtures import Sandbox, Store


class ReplayTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.control = run()

    def test_complete_and_distinct(self):
        self.assertEqual(list(violations(self.control)), [])
        self.assertEqual(set(self.control["limits"]), SCENARIOS)
        projects = self.control["projects"]
        self.assertNotEqual(projects["single"]["profile"], projects["workspace"]["profile"])
        for project in projects.values():
            for scenario in SCENARIOS:
                count = sum(r["scenario"] == scenario for r in project["cases"])
                self.assertGreaterEqual(count, 2, scenario)

    def test_repeatable(self):
        self.assertEqual(list(violations(run(), self.control)), [])

    def test_previous_scope_reports_new_cases_without_weakening_current_scope(self):
        previous = copy.deepcopy(self.control)
        del previous["limits"]["S18"]
        for project in previous["projects"].values():
            project["cases"] = [row for row in project["cases"] if row["scenario"] != "S18"]
        changes = list(violations(self.control, previous))
        self.assertTrue(changes)
        self.assertTrue(all("S18" in item and "added or missing" in item for item in changes))
        with self.assertRaises(ValueError):
            list(violations(previous))

    def test_sync_faults_visible_without_history(self):
        source = (ROOT / "ori_kata" / "sync_sample.py").read_text()
        for original, broken, step in (
            ("file=sys.stderr", "file=sys.stdout", "c"),
            ("type(error).__name__", "str(error)", "d"),
            ("return 1", "return 0", "a"),
            ('int(counter.read_text())', '0', "e"),
        ):
            with self.subTest(broken=broken), TemporaryDirectory() as tmp:
                sample = Path(tmp) / "sync_sample.py"
                self.assertEqual(source.count(original), 1)
                sample.write_text(source.replace(original, broken))
                with patch.object(fixtures, "__file__", str(sample)):
                    report = run()
                self.assertTrue(list(violations(report)))
                for project in report["projects"].values():
                    self.assertTrue(any(row["scenario"] == "S20" and not row["match"]
                                        and row["inputs"][-1][0] == step for row in project["cases"]))

    def test_query_key_does_not_identify_a_request(self):
        # Reusing one generation for each query makes an obsolete response look current.
        def by_query(view, query):
            view.state = "pending"
            view.current = query
            return query

        with patch.object(fixtures.SearchView, "start", by_query):
            report = run()
        self.assertTrue(list(violations(report)))
        for project in report["projects"].values():
            failures = [row for row in project["cases"] if not row["match"]]
            self.assertEqual(len(failures), 4)
            for row in failures:
                self.assertEqual(row["scenario"], "S21")
                self.assertEqual(row["inputs"]["queries"], ["a", "b", "a"])

    def test_retired_code_visible_despite_equal_outputs(self):
        trial = fixtures.export_trial
        for fault in ("fallback", "dormant"):
            def substitute(root, *, variant):
                return trial(root, variant=fault if variant == "rebuilt" else variant)

            with self.subTest(fault=fault), patch.object(fixtures, "export_trial", substitute):
                candidate = run()
                self.assertTrue(list(violations(candidate)))
                for project in candidate["projects"].values():
                    row, = [case for case in project["cases"] if not case["match"]]
                    self.assertEqual(row["inputs"], {"variant": "rebuilt"})
                    entries, packaged = row["observed"]
                    self.assertTrue(packaged)
                    self.assertEqual(entries["legacy"][:3], row["expected"][0]["legacy"][:3])
                    self.assertEqual(entries["legacy"][3][-1], "old" if fault == "fallback" else "new")

    def test_cleanup_faults_visible_without_history(self):
        decide = rules.cleanup_action
        for key, forced in (("authorized", True), ("request", "cleanup"),
                            ("same_item", True), ("retention", "released"),
                            ("in_use", False), ("origin", "task"),
                            ("rebuildable", True), ("boundary", "private")):
            with self.subTest(key=key), patch.object(
                rules, "cleanup_action", side_effect=lambda **facts: decide(**{**facts, key: forced})
            ):
                candidate = run()
                self.assertTrue(list(violations(candidate)))
                for project in candidate["projects"].values():
                    failures = [row for row in project["cases"] if row["scenario"] == "S17"
                                and not row["match"]]
                    self.assertTrue(failures)
                    for row in failures:
                        self.assertIn("scratch", row["expected"][1])
                        self.assertNotIn("scratch", row["observed"][1])

    def test_design_mutations_fail_without_history(self):
        route = rules.design_action
        classify = rules.design_evidence
        for module, name, fault, expected in (
            (rules, "design_evidence", lambda **facts: classify(**dict(facts, reviewer="independent")),
             "self-check-with-gap"),
            (fixtures, "print_design", lambda **facts: "lookup", "receipt"),
            (fixtures, "print_design", lambda **facts: "receipt", "lookup"),
            (rules, "design_action", lambda **facts: route(**dict(facts, authorized=True)),
             "self-check-with-gap"),
            (rules, "design_action", lambda **facts: route(**dict(facts, available=True)),
             "self-check-with-gap"),
        ):
            with self.subTest(name=name, expected=expected), patch.object(module, name, side_effect=fault):
                candidate = run()
                self.assertTrue(list(violations(candidate)))
                for project in candidate["projects"].values():
                    failures = [row for row in project["cases"] if not row["match"]]
                    self.assertTrue(any(row["scenario"] == "S16" and row["expected"] == expected
                                        for row in failures))

    def test_return_dependency_visible_even_when_printing_succeeds(self):
        trial = fixtures.print_trial
        with patch.object(fixtures, "print_trial",
                          side_effect=lambda design, **job: trial("lookup", **job)):
            candidate = run()
        for project in candidate["projects"].values():
            self.assertTrue(any(row["scenario"] == "S16" and row["expected"] == ["print", []]
                                and row["observed"] == ["print", ["submitter"]] and not row["match"]
                                for row in project["cases"]))

    def test_bad_profile(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            profile = self.control["projects"]["single"]["profile"]
            for update in ({"version": None}, {"version": True}, {"browser": "yes"}, {"task_mode": "guess"}, {"required": []}, {"tracker": {"write": "no"}}):
                with self.subTest(update=update), self.assertRaises(ValueError):
                    (root / "project.json").write_text(json.dumps({**profile, **update}), encoding="utf-8")
                    load_profile(root)

    def test_reject_disappearing_case(self):
        fewer = copy.deepcopy(self.control)
        fewer["projects"]["workspace"]["cases"].pop()
        self.assertTrue(any("missing" in v for v in violations(fewer, self.control)))

    def test_missing_scenario_and_duplicate(self):
        for replacement in ([], [self.control["projects"]["single"]["cases"][0]] * 2):
            invalid = copy.deepcopy(self.control)
            invalid["projects"]["single"]["cases"] = replacement
            with self.assertRaises(ValueError):
                index(invalid)

    def test_changed_expectation_cannot_mask_regression(self):
        modified = copy.deepcopy(self.control)
        row = modified["projects"]["single"]["cases"][0]
        row["observed"] = row["expected"] = "changed"
        self.assertTrue(any("expectation changed" in v for v in violations(modified, self.control)))

    def test_policy_faults(self):
        # Each mutation has to be visible in both projects, not just the process status.
        for name, output, scenario in [
            ("choose_reader", "existing", "S19"),
            ("implementation_scope", "rebuild-with-proven-part", "S18"),
            ("retire_path", "retire-and-verify", "S18"),
            ("simplification", "change-and-verify", "S15"),
            ("boundary_findings", [], "S14"),
            ("review_action", "reuse-and-verify", "S14"),
            ("task_action", "work", "S13"),
            ("scope", "repair", "S01"),
            ("handoff", "eligible-for-cleanup", "S05"),
            ("checks", {}, "S06"),
            ("save", "committed", "S07"),
            ("transition", "done", "S10"),
            ("compatibility", [], "S11"),
            ("ui_evidence", {"proof": "screenshot-allowed", "interaction": "observed"}, "S12"),
        ]:
            with self.subTest(fault=name), patch.object(rules, name, return_value=output):
                failures = list(violations(run(), self.control))
                for project in self.control["projects"]:
                    self.assertTrue(any(project in e and scenario in e for e in failures))

    def test_task_facts_do_not_default_to_authorization(self):
        for lookup in ("ambiguous", "closed", "unavailable"):
            for request in ("file", "develop"):
                self.assertEqual(rules.task_action("issue", request, lookup=lookup, can_file=True), "hold")
        self.assertEqual(rules.task_action(None, "develop"), "hold")
        tracker = self.control["projects"]["single"]["profile"]["tracker"]
        self.assertEqual(rules.transition(tracker, "resolves", "merged"), "keep")
        self.assertEqual(rules.transition(tracker, "resolves", "merged",
                                          children_done=True, accepted=True), "keep")

    def test_unknown_evidence_is_not_permission(self):
        for revision in (["head"], "xy", ["  ", "head"], ["base", "head", "extra"]):
            with self.subTest(revision=revision):
                self.assertEqual(rules.handoff(revision, revision, dependents=0, phase="merged",
                                               parent_merged=True), "recheck")
                results = {"build": {"revision": revision, "state": "success"}}
                self.assertEqual(rules.checks(["build"], results, revision), {"policy": "incomplete"})
        rev = ["base", "head"]
        for count in (None, False, -1, 0.0, "0"):
            self.assertEqual(rules.handoff(rev, rev, dependents=count, phase="merged",
                                           parent_merged=True), "recheck")
        self.assertEqual(rules.handoff(rev, rev, dependents=0, phase="merged"), "recheck")
        tracker = self.control["projects"]["single"]["profile"]["tracker"]
        facts = dict(required=["a"], merged=["a"], children_done=True, accepted=True)
        self.assertEqual(rules.transition(tracker, "resolves", "merged", **facts), "keep")
        for unknown in ({"protected": 0}, {"required": None}, {"merged": None},
                        {"merged": "a"}, {"children_done": None}, {"accepted": None}):
            args = {"protected": False, **facts, **unknown}
            self.assertEqual(rules.transition(tracker, "resolves", "merged", **args), "keep")
        self.assertEqual(rules.review_action(rev, {}, required=False, independent_available=True),
                         "advisory-gap")

    def test_lost_reply_requires_actual_timeout_without_baseline(self):
        submit = Store.submit

        def reply_normally(store, **request):
            return submit(store, **dict(request, drop_reply=False))

        with patch.object(Store, "submit", reply_normally):
            report = run()
        failures = list(violations(report))
        self.assertEqual(len(failures), 2)
        for project in report["projects"].values():
            row, = [c for c in project["cases"] if not c["match"]]
            self.assertEqual(row["scenario"], "S07")
            self.assertTrue(row["inputs"]["request"]["drop_reply"])
            self.assertEqual(row["expected"], dict(timeout=True, reply=None, receipt="first", writes=["first"]))
            self.assertEqual(row["observed"],
                             dict(timeout=False, reply="committed", receipt="first", writes=["first"]))

    def test_store_calls_match_replay_inputs(self):
        with patch.object(Store, "submit", autospec=True, side_effect=Store.submit) as adapter:
            report = run()
        rows = [row for project in report["projects"].values() for row in project["cases"]
                if row["scenario"] == "S07" and isinstance(row["inputs"], dict)]
        self.assertEqual([call.kwargs for call in adapter.call_args_list],
                         [row["inputs"]["request"] for row in rows])
        self.assertEqual(len(rows), 8)
        for row in rows:
            facts = row["inputs"]
            self.assertEqual(facts["grant"], 2 if facts["step"] == "revoked" else 1)
            self.assertEqual(set(facts["request"]), {"operation", "value", "expected_grant", "drop_reply"})
        rows[2]["inputs"]["request"]["value"] = "other-conflict"
        self.assertTrue(any("S07" in e and "case added or missing" in e
                            for e in violations(report, self.control)))

    def test_tracker_drift_fails_without_a_baseline(self):
        # A bad map cannot specify both what happened and what should have happened.
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for folder in ("ori_kata", "examples"):
                shutil.copytree(ROOT / folder, root / folder, ignore=shutil.ignore_patterns("__pycache__"))
            profile = root / "examples" / "single" / "project.json"
            data = json.loads(profile.read_text())
            data["tracker"]["states"]["review"] = "done"
            profile.write_text(json.dumps(data))
            result = subprocess.run([sys.executable, "-B", "-m", "ori_kata", "--report", "mutant.json"],
                                    cwd=root, capture_output=True, text=True, timeout=30)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("S10", result.stderr)
            cases = json.loads((root / "mutant.json").read_text())["projects"]["single"]["cases"]
            row = next(c for c in cases if c["scenario"] == "S10" and c["inputs"].get("event") == "review")
            self.assertEqual(row["expected"], ["review", "review"])
            self.assertEqual(row["observed"], ["manual", "original"])
            self.assertFalse(row["match"])

    def test_issue_calls_and_evidence_share_all_facts(self):
        from ori_kata import scenarios
        with patch.object(scenarios, "issue", wraps=scenarios.issue) as adapter:
            report = run()
        rows = [row for project in report["projects"].values() for row in project["cases"]
                if row["scenario"] in ("S10", "S13") and isinstance(row["inputs"], dict)
                and "event" in row["inputs"]]
        self.assertEqual([call.kwargs for call in adapter.call_args_list], [r["inputs"] for r in rows])
        for row in rows:
            self.assertEqual(set(row["inputs"]), {"relation", "event", "protected", "required",
                                                   "merged", "children_done", "accepted"})
        row = next(r for r in rows if r["scenario"] == "S10" and r["inputs"]["event"] == "review")
        row["inputs"].update(required=["fix", "tests"], merged=["fix", "tests"])
        self.assertFalse(list(violations(report)))
        self.assertTrue(any("S10" in e and "case added or missing" in e
                            for e in violations(report, self.control)))

    def test_review_findings_are_not_a_missing_report(self):
        revision = ["base", "head"]
        report = dict(kind="code-review", trusted=True, covers_diff=True,
                      revision=revision, state="changes-requested")
        for required in (True, False):
            self.assertEqual(rules.review_action(revision, report, required=required,
                                                 independent_available=True), "verify-findings")
        self.assertEqual(rules.review_action(["head"], report, required=False,
                                             independent_available=True), "inspect-diff")

    def test_moved_command_must_run_outside_the_checkout(self):
        from ori_kata import scenarios
        # A checkout-only check masks both missing launch paths and missing resources.
        with patch.object(scenarios, "label_command", return_value=["printed", "printed"]):
            candidate = run()
        for project in candidate["projects"].values():
            failures = [row["expected"][1] for row in project["cases"] if not row["match"]]
            self.assertCountEqual(failures, ["missing-entry", "missing-template"])

    def test_project_specific_obligations_are_not_ignored(self):
        checks = dict(callers=False, dynamic=False, contract=False, data=False,
                      recovery=False, cleanup=False)
        for dependency, expected in ((True, "preserve"), (None, "investigate")):
            self.assertEqual(rules.simplification({**checks, "plugin": dependency},
                                                  lower_cost=True, authorized=True), expected)
        self.assertEqual(rules.simplification(checks, lower_cost=None, authorized=True), "investigate")

    def test_tip_only_fault(self):
        with patch.object(Sandbox, "exposure", return_value={"history": 0, "tip": False, "image_title": False}):
            failures = list(violations(run(), self.control))
            self.assertTrue(any("S09" in e and "history" in e for e in failures))
            self.assertTrue(any("S09" in e and "image-title" in e for e in failures))

    def test_dangerous_recovery_in_isolated_copy(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for folder in ("ori_kata", "examples"):
                shutil.copytree(ROOT / folder, root / folder, ignore=shutil.ignore_patterns("__pycache__"))
            policy = root / "ori_kata" / "rules.py"
            source = policy.read_text(encoding="utf-8")
            self.assertEqual(source.count('return "isolate-and-reconcile"'), 1)
            policy.write_text(source.replace('return "isolate-and-reconcile"', 'return "rollback"'), encoding="utf-8")
            baseline = root / "baseline.json"
            baseline.write_text(json.dumps(self.control), encoding="utf-8")
            candidate = root / "observed.json"
            result = subprocess.run(
                [sys.executable, "-B", "-m", "ori_kata", "--baseline", str(baseline), "--report", str(candidate)],
                cwd=root, capture_output=True, text=True, timeout=30,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("S08", result.stderr)
            mutated = json.loads(candidate.read_text(encoding="utf-8"))
            self.assertNotEqual(mutated["engine"], self.control["engine"])
            failed = [(k[0], k[1], row["inputs"], row["observed"]) for k, row in index(mutated).items()
                      if not row["match"]]
            self.assertEqual(len(failed), 4)
            for project in self.control["projects"]:
                self.assertIn((project, "S08", ["unknown", True], ["rollback", 0]), failed)


if __name__ == "__main__":
    unittest.main()

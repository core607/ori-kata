import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from ori_kata import rules
from ori_kata.__main__ import ROOT, SCENARIOS, index, load_profile, run, violations
from ori_kata.fixtures import Sandbox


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

    def test_bad_profile(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            profile = self.control["projects"]["single"]["profile"]
            for update in ({"browser": "yes"}, {"task_mode": "guess"}, {"required": []}, {"tracker": {"write": "no"}}):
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
            ("simplification", "change-and-verify", "S15"),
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

    def test_review_findings_are_not_a_missing_report(self):
        revision = ["base", "head"]
        report = dict(kind="code-review", trusted=True, covers_diff=True,
                      revision=revision, state="changes-requested")
        for required in (True, False):
            self.assertEqual(rules.review_action(revision, report, required=required,
                                                 independent_available=True), "verify-findings")
        self.assertEqual(rules.review_action(["head"], report, required=False,
                                             independent_available=True), "inspect-diff")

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

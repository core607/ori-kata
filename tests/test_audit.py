from pathlib import Path
import tempfile
import unittest

from ori_kata.audit import compare, read


class LedgerTest(unittest.TestCase):
    def setUp(self):
        self.old = Path(__file__).resolve().parents[1] / "docs" / "research"
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.new = Path(tmp.name)
        for filename in ("sources.tsv", "preservation.md"):
            (self.new / filename).write_bytes((self.old / filename).read_bytes())

    def test_controls(self):
        self.assertEqual(list(compare(self.old, self.new)), [])
        _, rules = read(self.old)
        self.assertEqual(rules["budget"][0], "历史")
        self.assertEqual(rules["budget"][4], "不适用")

    def test_lost_entry_and_orphan_rule(self):
        src = self.new / "sources.tsv"
        rows = src.read_text(encoding="utf8").splitlines()
        src.write_text("\n".join(r for r in rows if "budget" not in r.split("\t")[2].split(",")), encoding="utf8")
        errors = list(compare(self.old, self.new))
        self.assertIn("missing evidence budget", errors)
        self.assertTrue(any("history/java/AGENTS.md" in e for e in errors))

    def test_second_obligation_and_provenance(self):
        src = self.new / "sources.tsv"
        original = src.read_text(encoding="utf8")
        self.assertIn("gate,errors,seal,docs,upgrade", original)
        src.write_text(original.replace("gate,errors,seal,docs,upgrade", "gate,seal,docs,upgrade"))
        self.assertTrue(any("changed assignment" in e and "run-gates" in e
                            for e in compare(self.old, self.new)))
        src.write_text(original.replace("gate,errors,seal", "gate,absent,seal"))
        self.assertTrue(any("unmapped" in e and "absent" in e for e in compare(self.new, self.new)))
        for bad in ("gate,gate", "gate,,errors", "gate, errors"):
            src.write_text(original.replace("gate,errors,seal", bad))
            with self.assertRaises(ValueError):
                read(self.new)
        src.write_text(original)
        doc = self.new / "preservation.md"
        old = doc.read_text(encoding="utf8")
        doc.write_text(old.replace("版本 ", "新版本 "))
        self.assertIn("review changed source attribution or version", list(compare(self.old, self.new)))
        doc.write_text(old.replace("- P：", ""))
        with self.assertRaisesRegex(ValueError, "version"):
            read(self.new)

    def test_lost_behavior(self):
        doc = self.new / "preservation.md"
        lines = doc.read_text(encoding="utf8").splitlines()
        doc.write_text("\n".join(l for l in lines if not l.startswith("| recovery ")), encoding="utf8")
        errors = list(compare(self.old, self.new))
        self.assertIn("missing rule recovery", errors)
        self.assertTrue(any("recovery.yml" in e for e in errors))

    def test_changed_exception_needs_review(self):
        doc = self.new / "preservation.md"
        doc.write_text(doc.read_text(encoding="utf8").replace("不凭空新增", "必须运行"), encoding="utf8")
        self.assertIn("review changed rule budget", list(compare(self.old, self.new)))

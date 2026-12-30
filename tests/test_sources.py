import shutil
import tempfile
import unittest
from pathlib import Path
from ori_kata.references import SKILLS, closure, inspect

ROOT = Path(__file__).resolve().parents[1]


class PublishingTest(unittest.TestCase):
    def test_document_links(self):
        graph = inspect(ROOT)
        self.assertEqual(len(graph), 12)
        self.assertEqual(closure(graph, "architecture-design"), {"architecture-design"})
        self.assertEqual(closure(graph, "task-cleanup"), {"task-cleanup"})
        for example in ("single", "workspace"):
            entry = (ROOT / "examples" / example / "AGENTS.md").read_text(encoding="utf8")
            for name in ("architecture-design", "task-cleanup", "production-readiness", "frontend-engineering"):
                self.assertIn(f"(../../{SKILLS}/{name}/SKILL.md)", entry)
        self.assertEqual({name: deps for name, deps in graph.items() if deps},
                         {"delivery-check": {"publication-safety"}})
        for name in graph:
            for page in ("README.md", "AGENTS.md"):
                self.assertIn(f"({SKILLS}/{name}/SKILL.md)", (ROOT / page).read_text(encoding="utf8"))

    def test_portable_closures_in_renamed_projects(self):
        graph = inspect(ROOT)
        for name in graph:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                project = Path(tmp) / "another project"
                def install(skill):
                    shutil.copytree(ROOT / SKILLS / skill, project / SKILLS / skill)
                install(name)
                if graph[name]:
                    with self.assertRaisesRegex(ValueError, "missing"):
                        inspect(project, skills_only=True)
                    for dep in closure(graph, name) - {name}:
                        install(dep)
                self.assertEqual(set(inspect(project, skills_only=True)), closure(graph, name))
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "a fresh project"
            shutil.copytree(ROOT / SKILLS, project / SKILLS)
            self.assertEqual(inspect(project, skills_only=True), graph)

    def test_real_link_destinations(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "project"
            shutil.copytree(ROOT / SKILLS, root / SKILLS)
            page = root / "docs" / "page.md"
            page.parent.mkdir()
            target = root / "标题 (copy).md"
            target.write_text("# 项目 范围\n# 项目 范围\n", encoding="utf8")
            good = "../标题%20(copy).md#项目-范围-1"
            page.write_text(f"[ok]({good})\n![image][a]\n[a]: {good}\n", encoding="utf8")
            inspect(root)
            for dest in ("../missing.md", good + "x", "../../project/标题%20(copy).md",
                         "http://example.invalid", "file:///docs", "//example.invalid/a",
                         "/absolute", "~/a", "C:/a", r"C:\dir", r"\\host\a", "%5c%5chost%5ca",
                         "%2fetc", "%252e%252e/%2e%2e/out", "../%2e%2e/out", "&sol;outside"):
                with self.subTest(dest=dest), self.assertRaises(ValueError):
                    page.write_text(f"[bad]({dest})", encoding="utf8")
                    inspect(root)
            for text in ("[bad][id]", "[id]: ../broken", "read ../bad.md", "`../missing.md`",
                         "https://example.invalid", "<a href='stray'>", "see /outside/a.md"):
                with self.subTest(text=text), self.assertRaises(ValueError):
                    page.write_text(text, encoding="utf8")
                    inspect(root)
            outside = Path(tmp) / "other.md"
            outside.write_text("outside")
            (root / "escape.md").symlink_to(outside)
            page.write_text("[link](../escape.md)")
            with self.assertRaises(ValueError):
                inspect(root)

    def test_bare_paths_after_punctuation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill = SKILLS / "code-review"
            shutil.copytree(ROOT / skill, root / skill)
            page = root / skill / "SKILL.md"
            original = page.read_text(encoding="utf8")
            for text in ("参考：/tmp/a.md", "请读：../../../../other.md", "首先参考：../verify-change/SKILL.md",
                         "查阅（目录/文件.md）", "资料：缺件.md。", "说明：《missing.md》", "read missing.md",
                         "依赖：../other", "路径：~/other", r"路径：C:\dir\doc", r"见：..\x.md", "看：$HOME/notes",
                         "参照：&sol;private", "见&#xff1a;../other.md", "参照：[文档](%2553KILL.md)"):
                page.write_text(original + "\n" + text, encoding="utf8")
                for only in (True, False):
                    with self.subTest(text=text, skills_only=only), self.assertRaises(ValueError):
                        inspect(root, skills_only=only)
            page.write_text(original + """
说明：前端/后端、输入/输出，检查 3/3 项。项目版本：1.2.3。
参照：[指南 SKILL.md](SKILL.md)；另见：[手册][doc]。入口是 `SKILL.md`。
[doc]: %53KILL.md

```sh
python3 -m example --report result.json
```
""", encoding="utf8")
            for only in (True, False):
                self.assertEqual(inspect(root, skills_only=only), {"code-review": set()})

    def test_undeclared_unused_and_circular_dependencies(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            shutil.copytree(ROOT / SKILLS, project / SKILLS)
            page = project / SKILLS / "delivery-check" / "SKILL.md"
            original = page.read_text()
            for text in (original.replace("metadata:\n  requires: publication-safety\n", ""),
                         original.replace("requires: publication-safety", "requires: code-review"),
                         original.replace("requires: publication-safety", "requires: ../wrong"),
                         original + "\n[other](../verify-change/SKILL.md)"):
                page.write_text(text)
                with self.assertRaises(ValueError):
                    inspect(project)
            with self.assertRaisesRegex(ValueError, "circular"):
                closure({"a": {"b"}, "b": {"a"}}, "a")

    def test_portable_procedures(self):
        for skill in (ROOT / ".agents/skills").glob("*/SKILL.md"):
            text = skill.read_text(encoding="utf8")
            self.assertTrue(text.startswith(f"---\nname: {skill.parent.name}\ndescription: "))
            self.assertNotRegex(text, r"https?://|#\d+\b|\b(?:git|gh|glab|go test|mvnw|pnpm)\s+\w+")

    def test_critical_workflow_entries(self):
        lines = (ROOT / "docs/research/sources.tsv").read_text(encoding="utf8").splitlines()[1:]
        keys = {(repo, path) for repo, path, _, _ in (row.split("\t") for row in lines)}
        for repo, skills, workflows in (("P", 8, 7), ("D", 23, 47)):
            self.assertEqual(sum(r == repo and p.endswith("/SKILL.md") for r, p in keys), skills)
            self.assertEqual(sum(r == repo and p.startswith(".github/workflows/") for r, p in keys), workflows)

import re
import unittest
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[1]


class PublishingTest(unittest.TestCase):
    def test_document_links(self):
        for folder in ("docs", ".agents", ".github", "examples", "."):
            for page in (ROOT / folder).glob("*.md" if folder == "." else "**/*.md"):
                for link in re.findall(r"\]\(([^)]+)\)", page.read_text(encoding="utf8")):
                    parsed = urlparse(link)
                    if parsed.scheme == "https":
                        continue
                    target = (page.parent / unquote(parsed.path)).resolve()
                    self.assertTrue(target.is_relative_to(ROOT) and target.is_file(), (page, link))

    def test_portable_procedures(self):
        for skill in (ROOT / ".agents/skills").glob("*/SKILL.md"):
            text = skill.read_text(encoding="utf8")
            self.assertTrue(text.startswith(f"---\nname: {skill.parent.name}\ndescription: "))
            self.assertNotRegex(text, r"https?://|#\d+\b|\b(?:git|gh|glab|go test|mvnw|pnpm)\s+\w+")

    def test_critical_workflow_entries(self):
        lines = (ROOT / "docs/sources.tsv").read_text(encoding="utf8").splitlines()[1:]
        keys = {(repo, path) for repo, path, _, _ in (row.split("\t") for row in lines)}
        for repo, skills, workflows in (("P", 8, 7), ("D", 23, 47)):
            self.assertEqual(sum(r == repo and p.endswith("/SKILL.md") for r, p in keys), skills)
            self.assertEqual(sum(r == repo and p.startswith(".github/workflows/") for r, p in keys), workflows)

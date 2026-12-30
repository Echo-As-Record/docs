"""Offline fixtures for the Formats source, independent of Server and its SDK pin."""

import os
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.build import ROOT, assemble, git, resolve


PAGES = {
    "index": "docs/guide/README.md",
    "conventions": "docs/conventions.md",
    "compatibility": "docs/compatibility.md",
    "ai-conversation": "docs/ai-conversation/README.md",
    "specification": "docs/ai-conversation/specification.md",
    "attachments": "docs/ai-conversation/attachments.md",
    "archive": "docs/ai-conversation/archive.md",
    "eupho-mapping": "docs/ai-conversation/eupho-mapping.md",
    "contributing": "docs/CONTRIBUTING.md",
}


class FormatsTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.repo = self.root / "formats"
        self.repo.mkdir()
        git(self.repo, "init", "-q")
        self.project = tomllib.loads((ROOT / "sources.toml").read_text())["formats"]
        self.sources = {"formats": self.project}
        (self.repo / "pyproject.toml").write_text('[project]\nversion = "0.1.0.dev1"\n')
        (self.repo / "README.md").write_text("# Repository, not the guide\n")

    def record(self, branch, paths):
        for path in paths:
            article = self.repo / path
            article.parent.mkdir(parents=True, exist_ok=True)
            article.write_text(f"# {path}\n")
        git(self.repo, "add", ".")
        tree = git(self.repo, "write-tree").strip()
        sha = git(self.repo, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                  "commit-tree", tree, "-m", "fixture").strip()
        git(self.repo, "update-ref", f"refs/heads/{branch}", sha)
        return sha

    def collect(self):
        self.project["editions"] = resolve(self.sources, self.root)["projects"]["formats"]
        return assemble(self.sources, self.root / "work", self.root)["formats"]

    @patch.dict(os.environ, GITHUB_REPOSITORY_OWNER="untrusted-fork")
    def test_dev_only_uses_exact_pages_and_project_version_without_tenon(self):
        tip = self.record("dev", [*PAGES.values(), "docs/private.md", "docs/developer/README.md"])
        (self.repo / PAGES["index"]).write_text("# Uncommitted\n")
        dev, = self.collect()
        self.assertEqual(self.project["editions"], [{"kind": "branch", "label": "dev", "commit": tip}])
        self.assertEqual(dev["name"], "Eupho Formats")
        self.assertEqual(dev["repo"], "https://github.com/eupho-project/eupho-formats")
        self.assertEqual(dev["path"], "formats/dev/")
        self.assertEqual(dev["version"], "0.1.0.dev1")
        self.assertIsNone(dev["tenon"])
        self.assertNotIn("tenonLink", dev)
        self.assertEqual({key: page["file"] for key, page in dev["pages"].items()}, PAGES)
        self.assertEqual(list(dev["groups"].items()), [
            ("开始使用", ["index", "conventions", "compatibility"]),
            ("AI 对话", ["ai-conversation", "specification", "attachments", "archive", "eupho-mapping"]),
            ("参与标准制定", ["contributing"]),
        ])
        folder = self.root / "work/formats/dev"
        self.assertEqual({p.name for p in folder.iterdir()}, {f"{key}.md" for key in PAGES})
        for key, path in PAGES.items():
            self.assertEqual((folder / f"{key}.md").read_text(), f"# {path}\n")

    def test_no_legacy_layout_or_cross_version_fallback(self):
        self.record("main", ["docs/developer/README.md", PAGES["conventions"]])
        self.record("dev", PAGES.values())
        self.assertEqual([v["path"] for v in self.collect()], ["formats/dev/"])

    def test_incomplete_dev_fails_even_with_other_guides(self):
        incomplete = [path for key, path in PAGES.items() if key != "attachments"]
        self.record("dev", [*incomplete, "docs/developer/README.md"])
        with self.assertRaisesRegex(ValueError, "docs/ai-conversation/attachments.md"):
            self.collect()

"""Offline checks for the source selection used by the project preview."""

import tempfile
import unittest
from pathlib import Path

from tools.build import assemble, build, git


class AssemblyTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.repo = self.root / "repos/example"
        self.repo.mkdir(parents=True)
        git(self.repo, "init", "-q")
        (self.repo / "notes.md").write_text("# Internal notes\n")
        (self.repo / "alias.md").symlink_to("guide.md")
        self.old = self.record("1.0.0", "# First\n")
        self.new = self.record("1.1.0", "# Second\n")
        (self.repo / "guide.md").write_text("# Not committed\n")
        self.project = {
            "name": "Example",
            "repository": "example",
            "version_field": "Cargo.toml:package",
            "pages": {"intro": "guide.md"},
            "editions": [
                {"label": "dev", "commit": self.new},
                {"label": "v1.0.0", "commit": self.old},
            ],
        }

    def record(self, version, text):
        (self.repo / "Cargo.toml").write_text(f'[package]\nversion="{version}"\n')
        (self.repo / "guide.md").write_text(text)
        git(self.repo, "add", ".")
        tree = git(self.repo, "write-tree").strip()
        return git(
            self.repo,
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.invalid",
            "commit-tree",
            tree,
            "-m",
            "fixture",
        ).strip()

    def collect(self):
        return assemble(
            {"example": self.project}, self.root / "work", self.root / "repos"
        )

    def test_each_edition_uses_its_own_tree_and_version(self):
        latest, previous = self.collect()["example"]
        self.assertEqual((latest["version"], previous["version"]), ("1.1.0", "1.0.0"))
        for label, text in [("dev", "# Second\n"), ("v1.0.0", "# First\n")]:
            folder = self.root / "work/example" / label
            self.assertEqual(list(folder.iterdir()), [folder / "intro.md"])
            self.assertEqual((folder / "intro.md").read_text(), text)

    def test_skip_unreviewed_refs(self):
        self.project["editions"][0]["commit"] = "HEAD"
        with self.assertRaisesRegex(ValueError, "SHA"):
            self.collect()

    def test_link_is_not_a_page(self):
        self.project["pages"]["alias"] = "alias.md"
        with self.assertRaisesRegex(ValueError, "non-regular"):
            self.collect()

    def test_no_framework_includes_in_upstream(self):
        self.project["editions"][0]["commit"] = self.record(
            "1.2.0", "# Title\n<<< ./notes.md\n"
        )
        with self.assertRaisesRegex(ValueError, "Markdown"):
            self.collect()

    def test_no_overwrite(self):
        with self.assertRaises(FileExistsError):
            build(self.root, None, "/docs/")

    def test_transition_guides_are_only_in_dev_and_have_distinct_origins(self):
        self.project["guides"] = {"start": "docs/ear/start.md"}
        latest, previous = self.collect()["example"]
        self.assertEqual(latest["pages"]["start"]["guide"], "docs/ear/start.md")
        self.assertNotIn("file", latest["pages"]["start"])
        self.assertNotIn("start", previous["pages"])

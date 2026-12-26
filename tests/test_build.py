"""Offline checks for the source selection used by the project preview."""

import tempfile
import unittest
from pathlib import Path

from tools.build import assemble, build, discover, git, ref_path, tenon_link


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
                {"kind": "branch", "label": "dev", "commit": self.new},
                {"kind": "tag", "label": "v1.0.0", "commit": self.old},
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

    def test_discovery_peels_tags_and_sorts_releases_numerically(self):
        git(self.repo, "update-ref", "refs/heads/dev", self.new)
        git(self.repo, "update-ref", "refs/heads/main", self.old)
        git(self.repo, "update-ref", "refs/heads/feature/draft", self.new)
        for tag in ["v1.9.0", "v1.0.0-rc.1", "preview/docs", "custom"]:
            git(self.repo, "tag", tag, self.old)
        git(
            self.repo,
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.invalid",
            "tag",
            "-a",
            "v1.10.0",
            self.new,
            "-m",
            "release",
        )
        self.assertEqual(
            discover(self.project, self.repo),
            [
                {"kind": "tag", "label": "v1.10.0", "commit": self.new},
                {"kind": "tag", "label": "v1.9.0", "commit": self.old},
                {"kind": "branch", "label": "main", "commit": self.old},
                {"kind": "branch", "label": "dev", "commit": self.new},
                {"kind": "tag", "label": "custom", "commit": self.old},
                {"kind": "tag", "label": "preview/docs", "commit": self.old},
                {"kind": "tag", "label": "v1.0.0-rc.1", "commit": self.old},
            ],
        )

    def test_snapshot_is_unchanged_if_dev_moves_after_discovery(self):
        git(self.repo, "update-ref", "refs/heads/dev", self.old)
        self.project["editions"] = discover(self.project, self.repo)
        git(self.repo, "update-ref", "refs/heads/dev", self.new)
        self.assertEqual(self.collect()["example"][0]["commit"], self.old)

    def test_no_branch_or_mismatched_release(self):
        with self.assertRaisesRegex(ValueError, "Missing dev"):
            discover(self.project, self.repo)
        self.project["editions"][1]["label"] = "v1.0.9"
        self.assertEqual([v["label"] for v in self.collect()["example"]], ["dev"])

    def test_old_tag_never_inherits_new_articles(self):
        (self.repo / "advanced.md").write_text("# More\n")
        self.project["pages"]["more"] = "advanced.md"
        self.project["editions"][0]["commit"] = self.record("1.1.0", "# Current\n")
        latest, old = self.collect()["example"]
        self.assertIn("more", latest["pages"])
        self.assertNotIn("more", old["pages"])

    def test_dependency_uses_exact_revision_or_fixed_source(self):
        host = {"repository": "tenon-host"}
        releases = [{"commit": self.old, "path": "tenon/v1.0.0/"}]
        self.assertEqual(tenon_link(self.old, releases, host), "tenon/v1.0.0/")
        self.assertEqual(
            tenon_link(self.new, releases, host),
            f"https://github.com/Echo-As-Record/tenon-host/tree/{self.new}/docs",
        )

    def test_main_without_guide_does_not_copy_dev(self):
        self.project["pages"]["intro"] = "new-guide.md"
        (self.repo / "new-guide.md").write_text("# New guide\n")
        head = self.record("2.0.0", "# New\n")
        git(self.repo, "update-ref", "refs/heads/main", self.old)
        git(self.repo, "update-ref", "refs/heads/dev", head)
        git(self.repo, "tag", "old", self.old)
        self.project["editions"] = discover(self.project, self.repo)
        published = self.collect()["example"]
        self.assertEqual([v["path"] for v in published], ["example/dev/"])

    def test_tag_named_like_a_branch_cannot_follow_its_tip(self):
        git(self.repo, "update-ref", "refs/heads/dev", self.new)
        git(self.repo, "update-ref", "refs/heads/main", self.new)
        git(self.repo, "update-ref", "refs/heads/docs/draft", self.new)
        git(self.repo, "tag", "main", self.old)
        self.project["editions"] = discover(self.project, self.repo)
        published = self.collect()["example"]
        self.assertEqual(
            [(v["path"], v["commit"]) for v in published],
            [
                ("example/main/", self.new),
                ("example/dev/", self.new),
                ("example/tags/main/", self.old),
            ],
        )

    def test_only_the_two_branches_are_accepted_in_build_plans(self):
        self.project["editions"][0]["label"] = "feature"
        with self.assertRaisesRegex(ValueError, "Unsupported ref"):
            self.collect()

    def test_special_tag_paths_are_safe_and_distinct(self):
        names = ["组件/初版", "preview/v1", "dev", "v1.0.0-rc.1", "foo#bar"]
        paths = {ref_path({"kind": "tag", "label": n}) for n in names}
        self.assertEqual(len(paths), len(names))
        for path in paths:
            self.assertRegex(path, r"^tags/(encoded/)?[A-Za-z0-9._-]+$")

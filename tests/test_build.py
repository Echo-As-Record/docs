"""Offline checks for the source selection used by the project preview."""

import os
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.build import (
    ROOT,
    assemble,
    build,
    discover,
    git,
    ref_path,
    tenon_link,
    upstream,
    write_redirects,
)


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
            "pages": {"index": "guide.md"},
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
            self.assertEqual(list(folder.iterdir()), [folder / "index.md"])
            self.assertEqual((folder / "index.md").read_text(), text)

    def test_home_uses_the_upstream_article_without_a_second_intro_page(self):
        for project in tomllib.loads((ROOT / "sources.toml").read_text()).values():
            for layout in ("pages", "previous_pages", "legacy_pages"):
                if layout not in project:
                    continue
                paths = project[layout]
                self.assertEqual(next(iter(paths)), "index")
                self.assertNotIn("intro", paths)
        edition = self.collect()["example"][0]
        self.assertEqual(edition["pages"], {"index": {"file": "guide.md", "title": "Second"}})

    def test_old_intro_route_is_reserved(self):
        self.project["pages"]["intro"] = "notes.md"
        with self.assertRaisesRegex(ValueError, "notes.md"):
            self.collect()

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

    def tenon_commit(self, paths):
        for path in paths:
            article = self.repo / path
            article.parent.mkdir(parents=True, exist_ok=True)
            article.write_text(f"# {path}\n")
        return self.record("1.0.0", "# Fixture\n")

    def test_tenon_chooses_one_layout_per_commit_and_groups_available_pages(self):
        self.project = tomllib.loads((ROOT / "sources.toml").read_text())["tenon"]
        old = self.tenon_commit([
            "docs/developer/README.md", "docs/developer/delivery.md",
            "docs/architecture/runtime.md", "docs/protocol/pipe.md",
            "sdk/python/README.md", "docs/reference/cli.md",
        ])
        mixed = self.tenon_commit(["docs/guide/README.md", "docs/reference/deployment.md"])
        latest = self.tenon_commit(self.project["pages"].values())
        self.project["editions"] = [
            {"kind": "tag", "label": "v1.0.0", "commit": old},
            {"kind": "branch", "label": "main", "commit": mixed},
            {"kind": "branch", "label": "dev", "commit": latest},
        ]
        tag, main, dev = self.collect()["example"]
        self.assertEqual(tag["groups"], {
            "开始使用": ["index", "delivery"],
            "模块开发": ["runtime"],
            "通信协议": ["pipe"],
        })
        self.assertEqual(tag["pages"]["delivery"]["file"], "docs/developer/delivery.md")
        self.assertEqual(list(main["pages"]), ["index", "delivery", "cli", "pipe", "python"])
        self.assertEqual(main["pages"]["delivery"]["file"], "docs/reference/deployment.md")
        self.assertFalse((self.root / "work/example/main/runtime.md").exists())
        self.assertEqual(list(dev["groups"].items()), [
            ("开始使用", ["index", "install", "command-line", "delivery", "configuration", "cli"]),
            ("模块开发", ["start", "model", "services", "runtime"]),
            ("通信协议", ["protocol", "pipe"]),
            ("SDK", ["python"]),
            ("Tenon 开发", ["contributing", "roadmap", "host-runtime", "management", "decisions"]),
        ])
        self.assertEqual(dev["pages"]["install"]["file"], "docs/guide/install.md")
        self.assertEqual(dev["pages"]["command-line"]["file"], "docs/guide/command-line.md")
        self.assertEqual(dev["pages"]["cli"]["file"], "docs/reference/cli.md")
        self.assertEqual(dev["pages"]["model"]["file"], "docs/reference/package.md")
        self.assertEqual(dev["pages"]["runtime"]["file"], "docs/reference/runtime.md")

    def test_tenon_sdk_move_keeps_the_same_route_and_separate_snapshots(self):
        self.project = tomllib.loads((ROOT / "sources.toml").read_text())["tenon"]
        before = self.tenon_commit(self.project["previous_pages"].values())
        self.project["editions"] = [{"kind": "branch", "label": "dev", "commit": before}]
        previous = self.collect()["example"][0]
        self.assertEqual(len(previous["pages"]), 11)
        self.assertEqual(previous["pages"]["python"]["file"], "sdk/python/README.md")
        self.assertNotIn("Tenon 开发", previous["groups"])
        # A leftover SDK README cannot replace a missing article after migration.
        partial = self.tenon_commit(["docs/CONTRIBUTING.md"])
        latest = self.tenon_commit(self.project["pages"].values())
        self.project["editions"] = [
            {"kind": "branch", "label": "main", "commit": partial},
            {"kind": "branch", "label": "dev", "commit": latest},
        ]
        main, dev = assemble({"example": self.project}, self.root / "next", self.root / "repos")["example"]
        self.assertNotIn("python", main["pages"])
        self.assertNotIn("SDK", main["groups"])
        self.assertEqual(dev["pages"]["python"]["file"], "docs/sdk/python.md")
        self.assertEqual(dev["pages"]["contributing"]["file"], "docs/CONTRIBUTING.md")
        self.assertEqual(dev["pages"]["host-runtime"]["file"], "docs/architecture/runtime.md")
        self.assertTrue(all(p["file"].startswith("docs/") for p in dev["pages"].values()))

    def test_tenon_dev_requires_all_pages_of_the_selected_layout(self):
        self.project = tomllib.loads((ROOT / "sources.toml").read_text())["tenon"]
        old = self.tenon_commit(self.project["legacy_pages"].values())
        self.project["editions"] = [{"kind": "branch", "label": "dev", "commit": old}]
        legacy = self.collect()["example"][0]
        self.assertEqual(len(legacy["pages"]), 9)
        self.assertNotIn("SDK", legacy["groups"])
        self.project["editions"][0]["commit"] = self.tenon_commit(
            path for key, path in self.project["pages"].items() if key != "runtime"
        )
        with self.assertRaisesRegex(ValueError, "docs/reference/runtime.md"):
            assemble({"example": self.project}, self.root / "next", self.root / "repos")

    def test_eupho_keeps_old_routes_and_uses_the_new_guide_as_home(self):
        self.project = tomllib.loads((ROOT / "sources.toml").read_text())["eupho"]
        (self.repo / "pyproject.toml").write_text('[project]\nversion="1.0.0"\n')
        old = self.tenon_commit(self.project["legacy_pages"].values())
        current = self.tenon_commit(self.project["pages"].values())
        self.project["editions"] = [
            {"kind": "branch", "label": "dev", "commit": current},
            {"kind": "tag", "label": "v1.0.0", "commit": old},
        ]
        dev, tag = self.collect()["example"]
        self.assertEqual(dev["pages"]["index"]["file"], "docs/guide/README.md")
        self.assertEqual(tag["pages"]["index"]["file"], "docs/developer/README.md")
        self.assertEqual(len(tag["pages"]), 13)
        self.assertLess(tag["pages"].keys(), dev["pages"].keys())
        self.assertNotIn("api", tag["pages"])
        self.assertEqual(dev["pages"]["api"]["file"], "docs/api/README.md")
        self.assertEqual(dev["pages"]["check"]["file"], "docs/modules/testing.md")
        self.assertEqual(tag["pages"]["check"]["file"], "docs/developer/testing.md")
        self.assertEqual(list(dev["groups"]), [
            "开始使用", "模块开发", "模块协议", "HTTP API", "Eupho Core 开发",
        ])
        self.assertTrue(all(p["file"].startswith("docs/") for p in dev["pages"].values()))

    def test_dependency_uses_exact_revision_or_fixed_source(self):
        host = {"repository": "tenon-host"}
        releases = [{"commit": self.old, "path": "tenon/v1.0.0/"}]
        self.assertEqual(tenon_link(self.old, releases, host), "tenon/v1.0.0/")
        self.assertEqual(
            tenon_link(self.new, releases, host),
            f"https://github.com/eupho-project/tenon-host/tree/{self.new}/docs",
        )

    def collect_eupho(self, url, rev):
        sources = tomllib.loads((ROOT / "sources.toml").read_text())
        (self.repo / "pyproject.toml").write_text(
            '[project]\nversion="1.0.0"\n[tool.uv.sources]\n'
            f'tenon-module-sdk = {{ git = "{url}", rev = "{rev}" }}\n'
        )
        head = self.record("1.0.0", "# Example\n")
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for key, project in sources.items():
            (root / key).symlink_to(self.repo)
            project["pages"] = {"index": "guide.md"}
            project["editions"] = [{"kind": "branch", "label": "dev", "commit": head}]
        return assemble(sources, root / "work", root)["eupho"][0]

    @patch.dict(os.environ, GITHUB_REPOSITORY_OWNER="untrusted-fork")
    def test_only_reviewed_upstreams_in_fork_builds(self):
        item = self.collect_eupho(
            "https://github.com/eupho-project/tenon-host.git", self.old
        )
        self.assertEqual(item["name"], "Eupho Core")
        self.assertEqual(item["path"], "eupho/dev/")
        self.assertEqual(item["repo"], "https://github.com/eupho-project/eupho-server")
        self.assertEqual(
            item["tenonLink"],
            f"https://github.com/eupho-project/tenon-host/tree/{self.old}/docs",
        )

    @patch.dict(os.environ, GITHUB_REPOSITORY_OWNER="untrusted-fork")
    def test_rejects_unofficial_sdk_sources_even_with_full_revision(self):
        for url in [
            "https://github.com/untrusted-fork/tenon-host.git",
            "https://github.com/eupho-project/tenon-host-mirror.git",
            "https://example.invalid/eupho-project/tenon-host.git",
            "https://github.com/eupho-project/tenon-host.git/other",
            "http://github.com/eupho-project/tenon-host.git",
        ]:
            with self.subTest(url=url):
                with self.assertRaisesRegex(ValueError, "exact Tenon revision"):
                    self.collect_eupho(url, self.new)

    def test_sdk_pin_requires_full_revision(self):
        host = upstream({"repository": "tenon-host"}) + ".git"
        for revision in [self.new[:12], "dev", "z" * 40]:
            with self.subTest(revision=revision):
                with self.assertRaisesRegex(ValueError, "exact Tenon revision"):
                    self.collect_eupho(host, revision)

    def test_main_without_guide_does_not_copy_dev(self):
        self.project["pages"]["index"] = "new-guide.md"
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

    def test_build_plan_requires_configured_projects_and_explicit_ref_kind(self):
        dev = {"kind": "branch", "label": "dev", "commit": self.new}
        original = {"tenon": [dev], "eupho": [dev]}
        missing_kind = {"label": "dev", "commit": self.new}
        for projects, error in [
            ({**original, "other": [dev]}, "projects"),
            (original, "projects"),
            ({**original, "formats": [missing_kind]}, "Missing development snapshot: formats"),
        ]:
            with self.subTest(projects=projects):
                with self.assertRaisesRegex(ValueError, error):
                    build(self.root / "out", self.root / "repos", "/", {"projects": projects})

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


class RedirectTest(unittest.TestCase):
    def test_project_default_and_standalone_routes(self):
        dist = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (dist / "index.html").touch()
        for folder, pages in {
            "formats/dev": ["index"],
            "eupho/main": ["index"],
            "eupho/dev": ["index", "versions"],
            "tenon/dev": ["index", "start", "model", "protocol"],
            "tenon/tags/old": ["index"],
        }.items():
            (dist / folder).mkdir(parents=True)
            for page in pages:
                (dist / folder / f"{page}.html").touch()
        catalog = {
            "formats": [{"path": "formats/dev/"}],
            "eupho": [{"path": "eupho/main/"}, {"path": "eupho/dev/"}],
            "tenon": [{"path": "tenon/dev/"}, {"path": "tenon/tags/old/"}],
        }
        write_redirects(dist, "/docs/", catalog)
        for old, new in {
            "formats/index.html": "formats/dev/",
            "formats/dev/intro.html": "formats/dev/",
            "eupho/index.html": "eupho/main/",
            "tenon/index.html": "tenon/dev/",
            "tenon/dev/intro.html": "tenon/dev/",
            "tenon/tags/old/intro.html": "tenon/tags/old/",
            "eupho/main/intro.html": "eupho/main/",
            "eupho/dev/intro.html": "eupho/dev/",
            "versions.html": "eupho/dev/versions.html",
            "dev/index.html": "",
            "dev/versions.html": "eupho/dev/versions.html",
            "tenon/start.html": "tenon/dev/start.html",
            "tenon/package.html": "tenon/dev/model.html",
            "dev/tenon/rpc.html": "tenon/dev/protocol.html",
        }.items():
            with self.subTest(old=old):
                self.assertIn(
                    f'location.replace("/docs/{new}"+location.search+location.hash)',
                    (dist / old).read_text(),
                )

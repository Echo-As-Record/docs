"""Assemble reviewed Git snapshots. Never load config or run a build from a source repo."""

import argparse
import json
import os
import re
import shutil
import subprocess
import tempfile
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def slug(value):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", value):
        raise ValueError(f"Invalid path segment: {value}")
    return value


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args], encoding="utf-8")


def snapshot(repo, project, edition, source):
    commit = edition["commit"]
    if git(repo, "cat-file", "-t", commit).strip() != "commit":
        raise ValueError("Expected a commit object")

    def read(path):
        if path.startswith("/") or ".." in path.split("/"):
            raise ValueError(path)
        entry = git(repo, "--literal-pathspecs", "ls-tree", commit, "--", path)
        if not entry.startswith(("100644 blob ", "100755 blob ")):
            raise ValueError(f"Missing or non-regular file: {path} at {commit}")
        return git(repo, "cat-file", "blob", f"{commit}:{path}")

    manifest, section = project["version_field"].split(":")
    version = tomllib.loads(read(manifest))[section]["version"]
    pages = {}
    seen = set()
    source.mkdir(parents=True)
    for key, path in edition.get("pages", project["pages"]).items():
        if slug(key) in ("404", "index") or not path.endswith(".md") or path in seen:
            raise ValueError(path)
        seen.add(path)
        text = read(path)
        title = text.split("\n", 1)[0]
        if not title.startswith("# ") or re.search(
            r"(?im)^\s*(?:<<<|:::|<!--\s*@include)|<(?:script|style|template)\b", text
        ):
            raise ValueError(f"Expected plain Markdown starting with a title: {path}")
        pages[key] = {"file": path, "title": title[2:].strip()}
        (source / f"{key}.md").write_text(text, encoding="utf-8")
    if not pages:
        raise ValueError("Empty edition")
    return {
        "name": project["name"],
        "label": edition["label"],
        "version": version,
        "commit": commit,
        "pages": pages,
        "repo": "https://github.com/Echo-As-Record/" + slug(project["repository"]),
    }


def assemble(sources, work, repos):
    catalog = {}
    for key, project in sources.items():
        versions = catalog[slug(key)] = []
        repo = repos / key if repos else work / "repos" / key
        if not repos:
            repo.mkdir(parents=True)
            git(repo, "init", "-q", "--bare")
        for edition in project["editions"]:
            label = slug(edition["label"])
            if not re.fullmatch(r"[0-9a-f]{40}", edition["commit"]):
                raise ValueError("Expected a full commit SHA")
            if not repos:
                url = f"https://github.com/Echo-As-Record/{slug(project['repository'])}.git"
                git(
                    repo,
                    "fetch",
                    "--quiet",
                    "--no-tags",
                    "--depth=1",
                    url,
                    edition["commit"],
                )
            item = snapshot(repo, project, edition, work / key / label)
            item["path"] = f"{key}/{label}/"
            versions.append(item)
        if not versions:
            raise ValueError(f"No versions for {key}")
    return catalog


def build(output, repos, base):
    if not re.fullmatch(r"/(?:[a-zA-Z0-9_-]+/)*", base):
        raise ValueError("Use a base path like /docs/")
    if output.exists():
        raise FileExistsError(f"Expected a new output directory: {output}")
    with tempfile.TemporaryDirectory(dir=ROOT, prefix=".assemble-") as tmp:
        work = Path(tmp)
        with (ROOT / "sources.toml").open("rb") as stream:
            sources = tomllib.load(stream)
        catalog = assemble(sources, work, repos)
        home = work / "home"
        home.mkdir()
        shutil.copyfile(ROOT / "site/index.md", home / "index.md")
        config = work / "build.json"
        projects = []
        for key, versions in catalog.items():
            default = versions[0]
            projects.append(
                {
                    "summary": sources[key]["summary"],
                    **{
                        k: default[k]
                        for k in ("name", "version", "label", "commit", "path")
                    },
                }
            )

        def render(source, current, versions):
            config.write_text(
                json.dumps(
                    {
                        "base": base,
                        "source": str(source),
                        "output": str(work / "dist"),
                        "projects": [] if current else projects,
                        "current": current,
                        "versions": versions,
                    }
                ),
                encoding="utf-8",
            )
            subprocess.run(
                [ROOT / "node_modules/.bin/vitepress", "build", "site"],
                cwd=ROOT,
                env=dict(os.environ, SITE_BUILD=str(config)),
                check=True,
            )

        render(home, None, [])
        for versions in catalog.values():
            for item in versions:
                src = work / item["path"]
                shutil.copyfile(ROOT / "site/project.md", src / "index.md")
                render(src, item, versions)
        shutil.copytree(work / "dist", output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--repos", type=Path, help="Local Git repositories under tenon/ and ear/"
    )
    parser.add_argument("--base", default="/")
    args = parser.parse_args()
    build(args.output, args.repos, args.base)

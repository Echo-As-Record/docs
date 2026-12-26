"""Assemble reviewed Git snapshots. Never load config or run a build from a source repo."""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BRANCHES = ("main", "dev")
VERSION = re.compile(r"v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")
SHA = re.compile(r"[0-9a-f]{40}")


def slug(value):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", value):
        raise ValueError(f"Invalid path segment: {value}")
    return value


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args], encoding="utf-8")


def upstream(project):
    return "https://github.com/Echo-As-Record/" + slug(project["repository"])


def discover(project, local=None):
    """Only follow main/dev tips and the commits named by tags, never other heads."""
    remote = str(local.resolve()) if local else upstream(project) + ".git"
    heads = [f"refs/heads/{name}" for name in BRANCHES]
    lines = subprocess.check_output(
        ["git", "ls-remote", remote, *heads, "refs/tags/*"], encoding="utf-8"
    )
    refs = {
        ref: sha
        for sha, ref in (
            line.split("\t", 1) for line in lines.rstrip("\n").split("\n") if line
        )
    }
    if "refs/heads/dev" not in refs:
        raise ValueError(f"Missing dev in {remote}")
    branches = [
        {"kind": "branch", "label": name, "commit": refs[ref]}
        for name, ref in zip(BRANCHES, heads)
        if ref in refs
    ]
    releases, tags = [], []
    for ref, sha in refs.items():
        if not ref.startswith("refs/tags/") or ref.endswith("^{}"):
            continue
        name = ref.removeprefix("refs/tags/")
        # Annotated tags have a separate peeled object in ls-remote.
        tag = {"kind": "tag", "label": name, "commit": refs.get(ref + "^{}", sha)}
        match = VERSION.fullmatch(name)
        if match:
            releases.append((tuple(map(int, match.groups())), tag))
        else:
            tags.append(tag)
    return (
        [tag for _, tag in sorted(releases, reverse=True)]
        + branches
        + sorted(tags, key=lambda tag: tag["label"])
    )


def ref_path(edition):
    """Preserve old release URLs and never use arbitrary Git names as paths."""
    name = edition["label"]
    kind = edition.get("kind")
    if kind == "branch" and name in BRANCHES:
        return name
    if kind != "tag" or not name:
        raise ValueError(f"Unsupported ref: {kind} {name}")
    if VERSION.fullmatch(name):
        return slug(name)
    if re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,119}", name):
        return "tags/" + name
    return "tags/encoded/" + hashlib.sha256(name.encode()).hexdigest()


def resolve(sources, repos=None):
    return {
        "site": os.environ.get("GITHUB_SHA"),
        "projects": {
            name: discover(project, repos / slug(name) if repos else None)
            for name, project in sources.items()
        },
    }


def snapshot(repo, project, edition, source):
    commit = edition["commit"]
    if git(repo, "cat-file", "-t", commit).strip() != "commit":
        if edition["kind"] == "tag":
            return None
        raise ValueError("Expected a commit object")

    def read(path):
        if path.startswith("/") or ".." in path.split("/"):
            raise ValueError(path)
        entry = git(repo, "--literal-pathspecs", "ls-tree", commit, "--", path)
        if not entry.startswith(("100644 blob ", "100755 blob ")):
            raise ValueError(f"Missing or non-regular file: {path} at {commit}")
        return git(repo, "cat-file", "blob", f"{commit}:{path}")

    manifest, section = project["version_field"].split(":")
    release = edition["kind"] == "tag" and VERSION.fullmatch(edition["label"])
    paths = project["pages"]
    if edition["kind"] == "tag" or edition["label"] == "main":
        # Older snapshots can predate the public guides. Never backfill from dev.
        files = set(git(repo, "ls-tree", "-r", "--name-only", commit).splitlines())
        if manifest not in files or paths.get("intro") not in files:
            return None
        paths = {key: path for key, path in paths.items() if path in files}
    metadata = tomllib.loads(read(manifest))
    version = metadata[section]["version"]
    if release and version != edition["label"][1:]:
        return None
    dependency = None
    if project["repository"] == "Echo-As-Record":
        sdk = metadata["tool"]["uv"]["sources"]["tenon-module-sdk"]
        if sdk.get(
            "git"
        ) != "https://github.com/Echo-As-Record/tenon-host.git" or not SHA.fullmatch(
            sdk.get("rev", "")
        ):
            raise ValueError("Cannot determine the exact Tenon revision for Ear")
        dependency = sdk["rev"]
    pages = {}
    seen = set()
    source.mkdir(parents=True)
    for key, path in paths.items():
        if slug(key) in ("404", "index") or not path.endswith(".md") or path in seen:
            raise ValueError(path)
        seen.add(path)
        text = read(path)
        title = text.split("\n", 1)[0]
        if not title.startswith("# ") or re.search(
            r"(?im)^\s*(?:<<<|:::)|<!--\s*@include|<(?:script|style|template)\b|\{\{",
            text,
        ):
            raise ValueError(f"Expected plain Markdown starting with a title: {path}")
        pages[key] = {"file": path, "title": title[2:].strip()}
        (source / f"{key}.md").write_text(text, encoding="utf-8")
    if not pages:
        raise ValueError("Empty edition")
    return {
        "name": project["name"],
        "kind": edition["kind"],
        "label": edition["label"],
        "version": version,
        "commit": commit,
        "pages": pages,
        "repo": upstream(project),
        "tenon": dependency,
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
            directory = ref_path(edition)
            if not SHA.fullmatch(edition["commit"]):
                raise ValueError("Expected a full commit SHA")
            if not repos:
                url = upstream(project) + ".git"
                git(
                    repo,
                    "fetch",
                    "--quiet",
                    "--no-tags",
                    "--depth=1",
                    url,
                    edition["commit"],
                )
            item = snapshot(repo, project, edition, work / key / directory)
            if item is None:
                print(
                    f"Skipping {key}/{directory}: no matching manifest and public guide",
                    file=sys.stderr,
                )
                continue
            item["path"] = f"{key}/{directory}/"
            versions.append(item)
        if not versions:
            raise ValueError(f"No versions for {key}")
    for ear in catalog.get("ear", []):
        ear["tenonLink"] = tenon_link(ear["tenon"], catalog["tenon"], sources["tenon"])
    return catalog


def tenon_link(revision, editions, project):
    # Neither the service version nor the host SemVer identifies a source tree.
    for edition in editions:
        if edition["commit"] == revision:
            return edition["path"]
    return f"{upstream(project)}/tree/{revision}/docs"


def redirect_legacy(dist, base):
    """Keep bookmarks to both deployments of the previous site, not a second site."""
    routes = {
        "": "",
        "versions.html": "ear/dev/versions.html",
        "tenon/start.html": "tenon/dev/start.html",
        "tenon/package.html": "tenon/dev/model.html",
        "tenon/rpc.html": "tenon/dev/protocol.html",
    }
    for key in ("start", "processor", "apps", "settings", "check"):
        routes[f"ear/{key}.html"] = f"ear/dev/{key}.html"
    for old, new in routes.items():
        if not (dist / (new or "index.html")).is_file():
            raise ValueError(f"Missing redirect destination: {new}")
        for prefix in ("", "dev/"):
            if not prefix and not old:
                continue
            path = dist / prefix / (old or "index.html")
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("x", encoding="utf-8") as stream:
                stream.write(
                    '<!doctype html><meta charset="utf-8"><title>文档地址已更新</title>'
                    f'<script>location.replace("{base}{new}"+location.search+location.hash)</script>'
                    f'<a href="{base}{new}">打开新地址</a>'
                )


def build(output, repos, base, plan=None):
    if not re.fullmatch(r"/(?:[a-zA-Z0-9_-]+/)*", base):
        raise ValueError("Use a base path like /docs/")
    if output.exists():
        raise FileExistsError(f"Expected a new output directory: {output}")
    with tempfile.TemporaryDirectory(dir=ROOT, prefix=".assemble-") as tmp:
        work = Path(tmp)
        with (ROOT / "sources.toml").open("rb") as stream:
            sources = tomllib.load(stream)
        if plan is None:
            plan = resolve(sources, repos)
        refs = plan["projects"]
        for name, project in sources.items():
            project["editions"] = refs[name]
            # Plans exported before branch/tag grouping used only dev and vX.Y.Z.
            for ref in refs[name]:
                if "kind" not in ref and VERSION.fullmatch(ref["label"]):
                    ref["kind"] = "tag"
                elif "kind" not in ref and ref["label"] == "dev":
                    ref["kind"] = "branch"
            if not any(
                v.get("kind") == "branch" and v["label"] == "dev" for v in refs[name]
            ):
                raise ValueError(f"Missing development snapshot: {name}")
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
                        "versions": [
                            {
                                "kind": v["kind"],
                                "label": v["label"],
                                "path": v["path"],
                                "pages": list(v["pages"]),
                            }
                            for v in versions
                        ],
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
        redirect_legacy(work / "dist", base)
        (work / "dist/sources.json").write_text(
            json.dumps(plan, sort_keys=True, indent=2) + "\n", encoding="utf-8"
        )
        shutil.copytree(work / "dist", output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--resolve", action="store_true", help="Write a build plan, without rendering"
    )
    mode.add_argument(
        "--plan", type=Path, help="Use the exact revisions resolved earlier"
    )
    parser.add_argument(
        "--repos", type=Path, help="Local Git repositories under tenon/ and ear/"
    )
    parser.add_argument("--base", default="/")
    args = parser.parse_args()
    if args.resolve:
        with (ROOT / "sources.toml").open("rb") as stream:
            refs = resolve(tomllib.load(stream), args.repos)
        with args.output.open("x", encoding="utf-8") as stream:
            json.dump(refs, stream, sort_keys=True, indent=2)
            stream.write("\n")
    else:
        plan = json.loads(args.plan.read_text(encoding="utf-8")) if args.plan else None
        build(args.output, args.repos, args.base, plan)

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

if __package__:
    from . import coverage_data
else:
    import coverage_data

ROOT = Path(__file__).resolve().parents[1]
# Only this reviewed login selects upstream repositories, even in fork builds.
GITHUB_OWNER = "eupho-project"
BRANCHES = ("main", "dev")
VERSION = re.compile(r"v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")
SHA = re.compile(r"[0-9a-f]{40}")


def slug(value):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", value):
        raise ValueError(f"Invalid path segment: {value}")
    return value


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args], encoding="utf-8")


def github_repo(name):
    return f"https://github.com/{GITHUB_OWNER}/{slug(name)}"


def upstream(project):
    return github_repo(project["repository"])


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


def client_snapshot(key):
    path = ROOT / 'coverage' / f'{slug(key)}.toml'
    if not path.is_file() or path.is_symlink() or path.stat().st_size > 256 * 1024:
        raise ValueError(f'Expected a regular client snapshot up to 256 KiB: {key}')
    return path.read_bytes()


def resolve(sources, repos=None):
    return {
        "clients": {key: hashlib.sha256(client_snapshot(key)).hexdigest()
                    for key in coverage_data.CLIENTS},
        "site": os.environ.get("GITHUB_SHA"),
        "projects": {
            name: discover(project, repos / slug(name) if repos else None)
            for name, project in sources.items()
        },
    }


def snapshot(repo, project, edition, source, *, tenon):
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
    partial = edition["kind"] == "tag" or edition["label"] == "main"
    if partial or "legacy_pages" in project:
        files = set(git(repo, "ls-tree", "-r", "--name-only", commit).splitlines())
        # Select one guide layout per commit. Old architecture notes may still exist.
        legacy = project.get("legacy_pages")
        previous = project.get("previous_pages")
        if legacy and paths["index"] not in files and legacy["index"] in files:
            paths = legacy
        elif (
            previous
            and paths["index"] in files
            and previous["python"] in files
            and paths["python"] not in files
            and paths["contributing"] not in files
        ):
            # Before consolidation the SDK guide lived next to its Python sources.
            paths = previous
        if partial:
            if manifest not in files or paths["index"] not in files:
                return None
            paths = {key: path for key, path in paths.items() if path in files}
    metadata = tomllib.loads(read(manifest))
    version = metadata[section]["version"]
    if release and version != edition["label"][1:]:
        return None
    dependency = None
    if tenon is not None:
        sdk = metadata["tool"]["uv"]["sources"]["tenon-module-sdk"]
        dependency = sdk.get("rev")
        if (
            sdk.get("git") != upstream(tenon) + ".git"
            or not isinstance(dependency, str)
            or not SHA.fullmatch(dependency)
        ):
            raise ValueError("Cannot determine the exact Tenon revision for Eupho")
    if "index" not in paths:
        raise ValueError("Missing upstream index page")
    pages = {}
    seen = set()
    source.mkdir(parents=True)
    for key, path in paths.items():
        if slug(key) in ("404", "intro") or not path.endswith(".md") or path in seen:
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
    groups = {}
    for title, keys in project.get("groups", {}).items():
        available = [key for key in keys if key in pages]
        if available:
            groups[title] = available
    if "groups" in project and [k for keys in groups.values() for k in keys] != list(pages):
        raise ValueError("Navigation groups must cover each page once in manifest order")
    return {
        "name": project["name"],
        "kind": edition["kind"],
        "label": edition["label"],
        "version": version,
        "commit": commit,
        "pages": pages,
        "groups": groups or None,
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
            item = snapshot(
                repo,
                project,
                edition,
                work / key / directory,
                tenon=sources["tenon"] if key == "eupho" else None,
            )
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
    for eupho in catalog.get("eupho", []):
        eupho["tenonLink"] = tenon_link(
            eupho["tenon"], catalog["tenon"], sources["tenon"]
        )
    return catalog


def read_data(repo, commit, path):
    # A missing declaration is different from a failed Git read or an empty file.
    entry = git(repo, '--literal-pathspecs', 'ls-tree', commit, '--', path)
    if not entry:
        return None
    if not entry.startswith(('100644 blob ', '100755 blob ')):
        raise ValueError(f'Not a regular data file: {path}')
    spec = f'{commit}:{path}'
    if int(git(repo, 'cat-file', '-s', spec)) > 256 * 1024:
        raise ValueError(f'Oversized data file: {path}')
    return git(repo, 'cat-file', 'blob', spec)


def add_coverage(work, repos, catalog, plan):
    dev = next(item for item in catalog['eupho'] if item['path'] == 'eupho/dev/')
    roots = repos if repos else work / 'repos'
    server = read_data(roots / 'eupho', dev['commit'], coverage_data.INVENTORY)
    if server is None:
        # Historical snapshots predate the inventory. Never use another revision.
        return
    digests = plan.get('clients', {})
    if digests.keys() != coverage_data.CLIENTS.keys():
        raise ValueError('Expected the configured client snapshots')
    data = []
    for key, (label, date, url) in coverage_data.CLIENTS.items():
        mapping = client_snapshot(key)
        if hashlib.sha256(mapping).hexdigest() != digests[key]:
            raise ValueError(f'Client snapshot changed since resolution: {key}')
        snapshot = coverage_data.join(server, mapping.decode('utf-8'), dev['pages'])
        data.append(dict(snapshot, name=label, date=date, url=url))
    folder = work / dev['path']
    (folder / 'public').mkdir()
    payload = json.dumps(data, ensure_ascii=False, sort_keys=True).encode('utf-8')
    asset = f'client-coverage-{hashlib.sha256(payload).hexdigest()[:16]}.json'
    (folder / 'public' / asset).write_bytes(payload)
    dev['coverage'] = asset
    title = '客户端功能对照'
    dev['pages']['client-coverage'] = {'title': title, 'file': coverage_data.INVENTORY}
    group = dev['groups']['HTTP API']
    group.insert(group.index('api') + 1, 'client-coverage')
    # Never interpolate client text into Markdown, Vue source or site config.
    with (folder / 'client-coverage.md').open('x', encoding='utf-8') as stream:
        stream.write(f'---\naside: false\n---\n# {title}\n')


def tenon_link(revision, editions, project):
    # Neither the service version nor the host SemVer identifies a source tree.
    for edition in editions:
        if edition["commit"] == revision:
            return edition["path"]
    return f"{upstream(project)}/tree/{revision}/docs"


def write_redirects(dist, base, catalog):
    """Route the project entry to its default and keep early standalone URLs."""

    def page(route):
        if not route or route.endswith("/"):
            return dist / route / "index.html"
        return dist / route

    def redirect(old, new):
        if not page(new).is_file():
            raise ValueError(f"Missing redirect destination: {new}")
        path = page(old)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf-8") as stream:
            stream.write(
                '<!doctype html><meta charset="utf-8"><title>文档地址已更新</title>'
                f'<script>location.replace("{base}{new}"+location.search+location.hash)</script>'
                f'<a href="{base}{new}">打开新地址</a>'
            )

    for project, versions in catalog.items():
        redirect(f"{project}/", versions[0]["path"])
        for version in versions:
            redirect(version["path"] + "intro.html", version["path"])
    redirect("dev/", "")
    routes = {
        "versions.html": "eupho/dev/versions.html",
        "tenon/start.html": "tenon/dev/start.html",
        "tenon/package.html": "tenon/dev/model.html",
        "tenon/rpc.html": "tenon/dev/protocol.html",
    }
    for old, new in routes.items():
        redirect(old, new)
        redirect("dev/" + old, new)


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
        if refs.keys() != sources.keys():
            raise ValueError("Build plan projects must match sources.toml")
        for name, project in sources.items():
            project["editions"] = refs[name]
            if not any(
                v.get("kind") == "branch" and v["label"] == "dev" for v in refs[name]
            ):
                raise ValueError(f"Missing development snapshot: {name}")
        catalog = assemble(sources, work, repos)
        add_coverage(work, repos, catalog, plan)
        home = work / "home"
        home.mkdir()
        # VitePress needs an entry route. The theme renders the project picker.
        (home / "index.md").write_text("---\nlayout: page\n---\n", encoding="utf-8")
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
                        "siteRepo": github_repo("docs"),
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
                render(work / item["path"], item, versions)
        write_redirects(work / "dist", base, catalog)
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
        "--repos", type=Path, help="Local Git repositories under tenon/, eupho/ and formats/"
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

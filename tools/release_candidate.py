"""Build a read-only DocFlags release candidate from an exact Git revision."""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import sysconfig
import venv
import zipfile

from tools.build_reproducible import digest
from tools.release_preflight import project_version, require


VERSION = r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)"
COMMIT = r"[0-9a-f]{40}"
REPOSITORY = "KronossAi/docflags"
TOOLS = Path(__file__).resolve().parent
RELEASE_FILES = ("notes.md", "server.json", "preflight.json")


def run(root, *command):
    print("+", subprocess.list2cmdline([str(arg) for arg in command]), flush=True)
    subprocess.run(command, cwd=root, check=True)


def git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root, text=True).strip()


def check_public_tag(root, commit, tag):
    remote = git(root, "ls-remote", "--tags", f"https://github.com/{REPOSITORY}.git",
                 f"refs/tags/{tag}", f"refs/tags/{tag}^{{}}")
    refs = {ref: sha for sha, ref in (line.split() for line in remote.splitlines())}
    require(refs.get(f"refs/tags/{tag}^{{}}", refs.get(f"refs/tags/{tag}")) == commit,
            "public tag does not resolve to the reviewed commit")


def notes(root, version, development):
    changelog = (root / "CHANGELOG.md").read_text(encoding="utf-8")
    heading = "Unreleased" if development else version
    pattern = rf"^## {re.escape(heading)}[ \t]*\n(.*?)(?=^## |\Z)"
    matches = re.findall(pattern, changelog, re.M | re.S)
    require(len(matches) == 1 and matches[0].strip(), f"missing or empty changelog section: {heading}")
    reviewed = root / ".github" / "releases" / f"v{version}.md"
    if not development and reviewed.is_file():
        text = reviewed.read_text(encoding="utf-8").rstrip()
        require(text, f"reviewed release notes are empty: {reviewed.name}")
        return text + "\n"
    return f"# DocFlags {version}\n\n{matches[0].strip()}\n"


def artifact_paths(version, editor):
    return {
        *RELEASE_FILES,
        f"dist/docflags-{version}-py3-none-any.whl",
        f"dist/docflags-{version}.tar.gz",
        f"DocFlags-{version}.mcpb",
        f"docflags-{editor}.vsix",
    }


def verify_bundle(bundle, commit, tag, manifest_sha):
    path = bundle / "manifest.json"
    require(re.fullmatch(r"[a-f0-9]{64}", manifest_sha) and digest(path) == manifest_sha,
            "candidate manifest hash differs from the approved fingerprint")
    data = json.loads(path.read_text(encoding="utf-8"))
    require(data["schema"] == 1 and not data["development"]
            and re.fullmatch(COMMIT, commit) and data["commit"] == commit
            and re.fullmatch(VERSION, data["version"]) and tag == "v" + data["version"]
            and data["tag"] == tag, "candidate commit, tag or release mode mismatch")
    require(re.fullmatch(VERSION, data["editor_version"]), "invalid extension version")
    required = artifact_paths(data["version"], data["editor_version"])
    require(set(data["files"]) == required, "candidate manifest has an unexpected file inventory")
    present = {p.relative_to(bundle).as_posix() for p in bundle.rglob("*") if not p.is_dir()}
    require(present == required | {"manifest.json"}, "candidate archive has an unexpected file inventory")
    for name in sorted(required):
        artifact = bundle / name
        require(artifact.resolve().is_relative_to(bundle.resolve()) and not artifact.is_symlink(),
                f"unsafe candidate file: {name}")
        require(digest(artifact) == data["files"][name], f"candidate file hash mismatch: {name}")
    return data


def smoke_install(root, box, artifact, version):
    venv.EnvBuilder(with_pip=True).create(box)
    bin_dir = box / ("Scripts" if os.name == "nt" else "bin")
    suffix = ".exe" if os.name == "nt" else ""
    python = bin_dir / ("python" + suffix)
    # Reuse the pinned test dependencies, while resolving DocFlags from this fresh install first.
    site_path = subprocess.check_output(
        [python, "-c", "import sysconfig; print(sysconfig.get_path('purelib'))"], text=True).strip()
    dependency_site = ascii(sysconfig.get_path("purelib"))
    (Path(site_path) / "release-test-dependencies.pth").write_text(
        f"import site; site.addsitedir({dependency_site})\n", encoding="ascii")
    run(root, python, "-m", "pip", "install", "--no-deps", "--no-build-isolation",
        "--force-reinstall", artifact)
    cli = bin_dir / ("docflags" + suffix)
    actual = subprocess.check_output([cli, "--version"], cwd=root, text=True).strip()
    require(actual == f"docflags {version}", f"installed CLI version mismatch: {actual}")
    run(root, cli, "--list-presets")
    run(root, python, TOOLS / "release_mcp_smoke.py", cli)


def package_artifacts(source, output, commit, version, editor, development):
    output.mkdir(parents=True, exist_ok=False)
    bundle, preview, scratch = (output / name for name in ("candidate", "pages", "scratch"))
    bundle.mkdir()
    scratch.mkdir()
    dist = bundle / "dist"
    wheel = dist / f"docflags-{version}-py3-none-any.whl"
    sdist = dist / f"docflags-{version}.tar.gz"
    mcpb = bundle / f"DocFlags-{version}.mcpb"
    vsix = bundle / f"docflags-{editor}.vsix"
    dev_args = ["--development"] if development else []
    python = sys.executable
    npm = "npm.cmd" if os.name == "nt" else "npm"
    npx = "npx.cmd" if os.name == "nt" else "npx"

    def python_tool(name, *args):
        run(source, python, source / "tools" / f"{name}.py", *args)

    epoch = git(source, "show", "-s", "--format=%ct", commit)
    python_tool("build_reproducible", "--epoch", epoch, "--output-dir", dist)
    run(source, python, "-m", "twine", "check", "--strict", wheel, sdist)
    shutil.copytree(source / "docs", preview)
    python_tool("build_playground", "--wheel", wheel, "--output-dir", preview)
    stage = scratch / "mcpb"
    python_tool("build_mcpb", "--wheel", wheel, "--output-dir", stage)
    run(scratch, npx, "--yes", "--package", "@anthropic-ai/mcpb@2.1.2", "mcpb",
        "validate", stage / "manifest.json")
    run(scratch, npx, "--yes", "--package", "@anthropic-ai/mcpb@2.1.2", "mcpb", "pack", stage, mcpb)
    run(source / "integrations/vscode", npx, "--yes", "--package", "@vscode/vsce@3.6.1",
        "vsce", "package", "--out", vsix)
    evidence = subprocess.check_output(
        [python, source / "tools/release_preflight.py", "--version", version, *dev_args,
         "--complete", "--wheel", wheel, "--sdist", sdist, "--playground",
         preview / "playground-config.json", "--mcpb", mcpb, "--vsix", vsix], cwd=source)
    print(evidence.decode(), flush=True)
    (bundle / "preflight.json").write_bytes(evidence)
    extracted = scratch / "mcpb-extracted"
    with zipfile.ZipFile(mcpb) as archive:
        archive.extractall(extracted)
    run(extracted, python, TOOLS / "release_mcp_smoke.py", "--script",
        extracted / "src/docflags_mcp.py")
    smoke_install(scratch, scratch / "wheel-install", wheel, version)
    smoke_install(scratch, scratch / "sdist-install", sdist, version)
    run(scratch, npm, "install", "--prefix", scratch, "--no-audit", "--no-fund", "--save-exact", "pyodide@0.27.7")
    run(source, "node", source / "tests/playground/smoke.mjs", preview, scratch / "node_modules/pyodide")
    return bundle


def build(source, output, commit, tag, development):
    source, output = source.resolve(), output.resolve()
    require(not output.is_relative_to(source), "candidate output must be outside the source checkout")
    version = project_version(source / "pyproject.toml")
    require(not (development and tag), "development candidates cannot be promoted")
    require(re.fullmatch(COMMIT, commit), "expected a full lowercase commit SHA")
    require(git(source, "rev-parse", "HEAD") == commit, "checkout differs from reviewed commit")
    require(not git(source, "status", "--porcelain", "--untracked-files=all"),
            "candidate checkout must be clean")
    if tag:
        require(re.fullmatch("v" + VERSION, tag) and tag == f"v{version}", "tag/version mismatch")
        check_public_tag(source, commit, tag)
    release_notes = notes(source, version, development)
    editor = json.loads((source / "integrations/vscode/package.json").read_text(encoding="utf-8"))["version"]
    require(re.fullmatch(VERSION, editor), "invalid extension version")
    dev_args = ["--development"] if development else []
    python = sys.executable
    run(source, python, source / "tools/release_preflight.py", "--version", version, *dev_args)
    run(source, python, "-m", "unittest", "discover", "-s", "tests")
    javascript = sorted((source / "integrations/vscode").glob("*.test.js"))
    javascript += sorted((source / "tests/playground").glob("*.test.mjs"))
    run(source, "node", "--test", *javascript)
    bundle = package_artifacts(source, output, commit, version, editor, development)

    (bundle / "notes.md").write_text(release_notes, encoding="utf-8", newline="\n")
    shutil.copyfile(source / "server.json", bundle / "server.json")
    manifest = {
        "schema": 1, "commit": commit, "tag": tag, "version": version,
        "development": development, "editor_version": editor,
        "files": {name: digest(bundle / name) for name in sorted(artifact_paths(version, editor))},
    }
    manifest_path = bundle / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"Candidate manifest SHA-256: {digest(manifest_path)}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path("."))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--tag", default="")
    parser.add_argument("--development", action="store_true")
    try:
        build(**vars(parser.parse_args()))
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Release candidate: {error}\n")


if __name__ == "__main__":
    main()

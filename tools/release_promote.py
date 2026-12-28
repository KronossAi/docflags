"""Reconcile an approved DocFlags candidate with public release endpoints."""

import argparse
import hashlib
from http.client import HTTPException
import json
import os
from pathlib import Path
import shutil
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen

from tools.release_candidate import REPOSITORY, check_public_tag, verify_bundle
from tools.release_preflight import require


def public_json(url):
    request = Request(url, headers={"User-Agent": "DocFlags release verification", "Cache-Control": "no-cache"})
    try:
        with urlopen(request, timeout=30) as response:
            return json.load(response)
    except HTTPError as error:
        if error.code == 404:
            return None
        raise


def pypi_state(manifest, document, verify_bytes=False):
    expected = {Path(name).name: sha for name, sha in manifest["files"].items() if name.startswith("dist/")}
    if document is None:
        return sorted(expected)
    info = document["info"]
    require(info["name"] == "docflags" and info["version"] == manifest["version"]
            and f'mcp-name: {manifest["mcp_name"]}' in info["description"],
            "published PyPI package identity or MCP ownership differs")
    seen = set()
    for file in document["urls"]:
        name = file["filename"]
        require(name not in seen and name in expected and not file["yanked"]
                and file["digests"]["sha256"] == expected[name],
                f"conflicting or withdrawn file on PyPI: {name}")
        if verify_bytes:
            url = urlsplit(file["url"])
            require(url.scheme == "https" and url.netloc == "files.pythonhosted.org"
                    and url.path.endswith("/" + name), "unexpected public PyPI file URL")
            digest = hashlib.sha256()
            try:
                with urlopen(file["url"], timeout=30) as response:
                    for block in iter(lambda: response.read(1024 * 1024), b""):
                        digest.update(block)
            except (OSError, HTTPException) as error:
                raise ValueError(f"could not download public PyPI file {name}: {error}") from error
            require(digest.hexdigest() == expected[name], f"public PyPI download hash mismatch: {name}")
        seen.add(name)
    return sorted(set(expected) - seen)


def mcp_state(expected, document):
    if document is None:
        return "missing"
    require(document["server"] == expected, "conflicting metadata at the exact MCP Registry version")
    require(document["_meta"]["io.modelcontextprotocol.registry/official"]["status"] == "active",
            "exact MCP Registry version is not active")
    return "verified"


def github_state(tag, notes, document):
    if document is None:
        return "missing"
    body = document["body"]
    require(document["tag_name"] == tag and not document["draft"] and not document["prerelease"]
            and isinstance(body, str) and body.splitlines() == notes.splitlines(),
            "existing GitHub Release differs from the approved stable release")
    return "verified"


def verify_later(check, complete):
    for attempt in range(6):
        state = check()
        if complete(state):
            return
        if attempt < 5:
            time.sleep(10)
    raise ValueError(f"public endpoint did not converge: {state}")


def reconcile(mode, bundle, commit, tag, manifest_sha, stage):
    manifest = verify_bundle(bundle, commit, tag, manifest_sha)
    check_public_tag(Path.cwd(), commit, tag)
    server = json.loads((bundle / "server.json").read_text(encoding="utf-8"))
    require(server["name"] == "io.github.KronossAi/docflags" and server["version"] == manifest["version"],
            "candidate MCP identity differs from approved release")
    manifest["mcp_name"] = server["name"]
    notes = (bundle / "notes.md").read_text(encoding="utf-8")
    pypi = f'https://pypi.org/pypi/docflags/{manifest["version"]}/json'
    mcp = f'https://registry.modelcontextprotocol.io/v0.1/servers/{quote(server["name"], safe="")}/versions/{server["version"]}'
    github = f"https://api.github.com/repos/{REPOSITORY}/releases/tags/{tag}"

    def pypi_check(verify_bytes=False):
        return pypi_state(manifest, public_json(pypi), verify_bytes)

    def mcp_check():
        return mcp_state(server, public_json(mcp))

    def github_check():
        return github_state(tag, notes, public_json(github))

    if mode == "verify-pypi":
        verify_later(lambda: pypi_check(verify_bytes=True), lambda missing: not missing)
        print("PyPI: both public downloads have the approved SHA-256")
    elif mode == "verify-mcp":
        verify_later(mcp_check, lambda state: state == "verified")
        print("MCP Registry: active metadata matches the approved manifest")
    elif mode == "verify-github":
        verify_later(github_check, lambda state: state == "verified")
        print("GitHub Release: public exact tag and approved notes verified")
    elif mode == "stage-pypi":
        require(stage is not None, "an empty staging location is required")
        missing = pypi_check(verify_bytes=True)
        mcp_check()
        github_check()
        stage.mkdir(parents=True, exist_ok=False)
        for name in missing:
            shutil.copyfile(bundle / "dist" / name, stage / name)
        write_output("publish", "true" if missing else "false")
        print(f"PyPI missing files: {missing}")
    elif mode == "plan-mcp":
        require(not pypi_check(verify_bytes=True), "PyPI must be verified before MCP")
        write_output("publish", "true" if mcp_check() == "missing" else "false")
    elif mode == "plan-github":
        require(not pypi_check(verify_bytes=True) and mcp_check() == "verified",
                "PyPI and MCP Registry must both be verified before GitHub Releases")
        write_output("publish", "true" if github_check() == "missing" else "false")
    else:
        report = {}
        checks = (("PyPI", lambda: pypi_check(verify_bytes=mode == "report")),
                  ("MCP Registry", mcp_check), ("GitHub Releases", github_check))
        for name, check in checks:
            try:
                state = check()
                if isinstance(state, list):
                    if state:
                        state = f"missing: {', '.join(state)}"
                    else:
                        state = "verified" if mode == "report" else "metadata verified; downloads not checked"
                report[name] = state
            except (OSError, ValueError, KeyError, TypeError, HTTPException) as error:
                report[name] = f"blocked: {error}"
        print(json.dumps(report, indent=2))
        if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
            with Path(summary).open("a", encoding="utf-8") as stream:
                stream.write("### Public distribution state\n\n")
                for name, state in report.items():
                    stream.write(f"- {name} — {state}\n")
        require(not any(state.startswith("blocked:") for state in report.values()), "public state has conflicts or could not be verified")
        if mode == "report":
            require(all(state == "verified" for state in report.values()), "partial release: inspect the public distribution state")


def write_output(key, value):
    if output := os.environ.get("GITHUB_OUTPUT"):
        with Path(output).open("a", encoding="utf-8") as stream:
            stream.write(f"{key}={value}\n")
    else:
        print(f"{key}={value}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["plan", "stage-pypi", "verify-pypi", "plan-mcp", "verify-mcp",
                                         "plan-github", "verify-github", "report"])
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--manifest-sha", required=True)
    parser.add_argument("--stage", type=Path)
    try:
        reconcile(**vars(parser.parse_args()))
    except (OSError, ValueError, KeyError, URLError) as error:
        parser.exit(1, f"Release reconciliation: {error}\n")


if __name__ == "__main__":
    main()

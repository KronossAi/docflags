"""One-time owner-approved release of the exact reviewed DocFlags 1.4.0 tree.

This script belongs only to publish/v1.4.0. It uses the repository's own
GitHub Actions token, not a saved user credential, and never modifies main.
It dispatches the existing trusted-publisher workflows without changing them.
"""
import json
import os
from pathlib import Path
import subprocess
import time
import urllib.error
import urllib.request

REPO = "KronossAi/docflags"
BASE = "1034e80cec92553d7917cefa95d4dda1106c70af"
CANDIDATE = "3a9836c8a25ff95b904fbbdac2238264f77293eb"
TAG = "v1.4.0"
VERSION = "1.4.0"
BRANCH = "refs/heads/publish/v1.4.0"
CI = (51581827563, 51581827531, 51581827483)
PYPI = "https://pypi.org/pypi/docflags/1.4.0/json"
REGISTRY = "https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.KronossAi%2Fdocflags"
NAME = "io.github.KronossAi/docflags"
DIGESTS = {
    "docflags-1.4.0-py3-none-any.whl": "8c3f34b5f2fd17e871412815903fd5b0a53d12a2ef44c35d0e2e4da20bc11d65",
    "docflags-1.4.0.tar.gz": "58e4d5b214341c53aee07334ed09cf92b2097913a8bdfc6c1f92e3581e14f206",
}


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def api(path, method="GET", data=None, missing_ok=False):
    # Fixed origin only; never send a token to the public verification endpoints.
    require(path.startswith("/repos/" + REPO + "/"), "API route outside target repository")
    request = urllib.request.Request(
        "https://api.github.com" + path,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": "Bearer " + os.environ["GH_TOKEN"],
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "docflags-release-one-time",
            "Content-Type": "application/json",
        },
        method=method,
        data=None if data is None else json.dumps(data).encode(),
    )
    try:
        with urllib.request.build_opener(NoRedirect()).open(request, timeout=30) as response:
            result = response.read()
            return json.loads(result) if result else {}
    except urllib.error.HTTPError as error:
        if missing_ok and error.code == 404:
            return None
        raise RuntimeError(f"GitHub {method} {path} returned HTTP {error.code}") from None


def public_json(url, missing_ok=False):
    require(url in (PYPI, REGISTRY), "Unexpected public validation URL")
    request = urllib.request.Request(url, headers={"User-Agent": "docflags-release-verification"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        if missing_ok and error.code == 404:
            return None
        raise RuntimeError(f"Public verification returned HTTP {error.code}") from None


def route(suffix):
    return "/repos/" + REPO + "/" + suffix


def check_main():
    require(api(route("git/ref/heads/main"))["object"]["sha"] == BASE,
            "main moved; stop rather than publishing a stale candidate")


def known_registry_entries():
    result = public_json(REGISTRY, missing_ok=False)
    return [entry["server"] for entry in result["servers"]
            if entry["server"]["name"] == NAME and entry["server"]["version"] == VERSION]


def verify_package():
    info = public_json(PYPI, missing_ok=True)
    if info is None:
        return False
    require(info["info"]["version"] == VERSION, "PyPI version mismatch")
    require(info["info"]["name"].lower() == "docflags", "Wrong PyPI package")
    require("mcp-name: " + NAME in info["info"]["description"], "MCP namespace marker missing")
    actual = {item["filename"]: item["digests"]["sha256"] for item in info["urls"]}
    require(actual == DIGESTS, "Published distribution hashes do not match reviewed artifacts")
    return True


def verify_registry():
    entries = known_registry_entries()
    if not entries:
        return False
    require(len(entries) == 1, "Ambiguous registry entries")
    packages = entries[0]["packages"]
    require(len(packages) == 1 and packages[0]["registryType"] == "pypi"
            and packages[0]["identifier"] == "docflags" and packages[0]["version"] == VERSION,
            "Registry package mismatch")
    return True


def wait_until(check, label, timeout=180, interval=10):
    deadline = time.monotonic() + timeout
    while time.monotonic() <= deadline:
        result = check()
        if result:
            return result
        time.sleep(interval)
    raise RuntimeError(label + " not verified before deadline")


def run_dispatch(workflow):
    check_main()
    runs_path = route(f"actions/workflows/{workflow}/runs?event=workflow_dispatch&branch=main&per_page=50")
    before = {item["id"] for item in api(runs_path)["workflow_runs"]}
    response = api(route(f"actions/workflows/{workflow}/dispatches"), "POST",
                   {"ref": "main", "inputs": {"tag": TAG, "publish": True}})
    # The API can return an empty 204. Identify only a unique new dispatch on main.
    def find():
        rows = [item for item in api(runs_path)["workflow_runs"]
                if item["id"] not in before and item["head_sha"] == BASE
                and item["event"] == "workflow_dispatch"]
        if response.get("workflow_run_id"):
            rows = [item for item in rows if item["id"] == int(response["workflow_run_id"])]
        require(len(rows) <= 1, "Multiple new workflow runs; refusing to guess")
        return rows[0] if rows else None

    run = wait_until(find, f"{workflow} dispatch", timeout=120, interval=5)
    run_id = run["id"]
    print(f"{workflow}: https://github.com/{REPO}/actions/runs/{run_id}", flush=True)

    def complete():
        result = api(route(f"actions/runs/{run_id}"))
        require(result["head_sha"] == BASE and result["event"] == "workflow_dispatch",
                "Dispatch identity changed")
        if result["status"] != "completed":
            return False
        require(result["conclusion"] == "success", f"{workflow} failed: {result['conclusion']}")
        return result

    wait_until(complete, workflow, timeout=540, interval=10)


def publish():
    require(os.environ.get("GITHUB_REPOSITORY") == REPO, "Wrong repository")
    require(os.environ.get("GITHUB_REF") == BRANCH, "Wrong trigger branch")
    require(os.environ.get("GITHUB_RUN_ATTEMPT") == "1", "No automatic reruns")
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    require(event["created"] is True and event["ref"] == BRANCH, "Not initial approved branch creation")
    check_main()
    require(api(route("git/ref/heads/release/v1.4.0"))["object"]["sha"] == CANDIDATE,
            "Release candidate moved")
    for run_id in CI:
        run = api(route(f"actions/runs/{run_id}"))
        require(run["head_sha"] == CANDIDATE and run["status"] == "completed"
                and run["conclusion"] == "success", f"Candidate check {run_id} not green")
    require(api(route("git/ref/tags/" + TAG), missing_ok=True) is None, "Tag already exists")
    require(public_json(PYPI, missing_ok=True) is None, "PyPI version already exists")
    require(not known_registry_entries(), "Registry version already exists")
    require(api(route("releases/tags/" + TAG), missing_ok=True) is None, "GitHub release already exists")

    # Tag the reviewed source itself, not this publication-only workflow.
    created = api(route("git/refs"), "POST", {"ref": "refs/tags/" + TAG, "sha": CANDIDATE})
    require(created["object"]["sha"] == CANDIDATE, "Tag creation mismatch")
    require(api(route("git/ref/tags/" + TAG))["object"]["sha"] == CANDIDATE, "Tag did not persist")
    print("Tag created at reviewed candidate.", flush=True)

    run_dispatch("publish-to-pypi.yml")
    wait_until(verify_package, "Public PyPI distributions", timeout=180, interval=10)
    print("PyPI published, both exact artifact hashes verified.", flush=True)

    run_dispatch("publish-to-mcp-registry.yml")
    wait_until(verify_registry, "Official MCP registry", timeout=180, interval=10)
    print("Official MCP registry version and package verified.", flush=True)

    check_main()
    # Release notes are from the exact reviewed source commit parent.
    notes = subprocess.check_output(
        ["git", "show", CANDIDATE + ":.github/releases/v1.4.0.md"], text=True
    ) if subprocess.run(["git", "cat-file", "-e", CANDIDATE], capture_output=True).returncode == 0 else None
    if notes is None:
        # checkout uses a shallow fetch; the branch contains the identical notes.
        # Compare the blob to the reviewed candidate with read-only GitHub content API.
        import base64
        notes = base64.b64decode(api(route("contents/.github/releases/v1.4.0.md?ref=" + CANDIDATE))["content"]).decode()
    notes += "\n\n- [PyPI package](https://pypi.org/project/docflags/1.4.0/)\n- [Official MCP registry](https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.KronossAi%2Fdocflags)\n"
    release = api(route("releases"), "POST", {
        "tag_name": TAG, "target_commitish": CANDIDATE,
        "name": "DocFlags 1.4.0", "body": notes, "draft": False,
        "prerelease": False, "make_latest": "true",
    })
    require(release["tag_name"] == TAG and not release["draft"], "Release not published")
    verified = api(route("releases/tags/" + TAG))
    require(verified["id"] == release["id"] and not verified["draft"], "Release verification failed")
    print("Verified GitHub release:", verified["html_url"], flush=True)
    print("Publication complete; main was not changed.", flush=True)


if __name__ == "__main__":
    publish()

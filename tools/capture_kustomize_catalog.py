"""Capture advertised Kustomize 5.4.2 CLI leaves using checksum-verified help."""
import argparse
import hashlib
import json
from pathlib import Path
import pprint
import re
import subprocess
import sys
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.capture_buildx_catalog import parse_rows, encode

VERSION = "5.4.2"
ARCHIVE_SHA = "881c6e9007c7ea2b9ecc214d13f4cdd1f837635dcf4db49ce4479898f7d911a3"
RELEASE = "https://github.com/kubernetes-sigs/kustomize/releases/tag/kustomize%2Fv5.4.2"
DOWNLOAD = "https://github.com/kubernetes-sigs/kustomize/releases/download/kustomize%2Fv5.4.2/"
SENTINEL = "--docflags-kustomize-absent"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def capture(archive, binary):
    if digest(archive.read_bytes()) != ARCHIVE_SHA:
        raise ValueError("unverified release archive")
    with tarfile.open(archive, "r:gz") as tar:
        member = tar.getmember("kustomize")
        if not member.isfile() or digest(tar.extractfile(member).read()) != digest(binary.read_bytes()):
            raise ValueError("binary differs from verified archive")
    commands, aliases, sources, routes, evidence, excluded = {}, {}, {}, {}, {}, {}
    with tempfile.TemporaryDirectory() as home:
        env = {"HOME": home, "PATH": "/usr/bin:/bin", "LC_ALL": "C",
               "KUBECONFIG": home + "/absent", "DOCKER_HOST": "unix:///nonexistent-docflags.sock"}

        def run(*args):
            return subprocess.run([str(binary.resolve()), *args], env=env, cwd=home,
                                  stdin=subprocess.DEVNULL, capture_output=True, timeout=8)

        if run("version").stdout.decode().strip() != "v" + VERSION:
            raise ValueError("native version mismatch")
        todo = [()]
        visited = set()
        while todo:
            path = todo.pop()
            if path in visited or len(visited) >= 128 or len(path) > 5:
                raise ValueError("command graph limit")
            visited.add(path)
            native = run(*path, "--help")
            if native.returncode:
                raise ValueError("help failed: " + " ".join(path))
            raw = native.stdout.decode("utf-8")
            children, active = [], False
            for line in raw.splitlines():
                if line == "Available Commands:":
                    active = True
                    continue
                if active and not line.startswith("  "):
                    active = False
                if active and (m := re.match(r"^  ([a-z][a-z0-9-]*)\s+\S", line)):
                    children.append(path + (m[1],))
            if children:
                todo.extend(children)
                excluded["kustomize " + " ".join(path)] = "parent dispatch"
                continue
            if not path:
                raise ValueError("missing root commands")
            name = "kustomize " + " ".join(path)
            try:
                flags, rows = parse_rows(raw)
            except ValueError:
                excluded[name] = "unrecognized help format"
                continue
            invalid = run(*path, SENTINEL, "--help")
            if invalid.returncode == 0 or f"unknown flag: {SENTINEL}".encode() not in invalid.stderr:
                excluded[name] = "unknown-option rejection not attested"
                continue
            route = {}
            if "--stack-trace" in flags:
                for pos in range(len(path)):
                    control = run(*path[:pos], "--stack-trace", *path[pos:], "--help")
                    if control.returncode == 0 and control.stdout == native.stdout:
                        route[pos + 1] = ["--stack-trace"]
            commands[name], aliases[name] = encode(flags)
            routes[name] = route
            sources[name] = (RELEASE, DOWNLOAD + "checksums.txt")
            evidence[name] = {"help_sha256": digest(native.stdout), "option_spellings": len(flags),
                              "unknown_flag_rejected": True, "verified_global_positions": route}
    if "kustomize build" not in commands:
        raise ValueError("build help unavailable")
    return {"kustomize-" + VERSION: {"commands": commands, "aliases": aliases, "sources": sources}}, routes, {
        "version": VERSION, "archive_sha256": ARCHIVE_SHA, "binary_sha256": digest(binary.read_bytes()),
        "release": RELEASE, "checksums_url": DOWNLOAD + "checksums.txt",
        "definition": "Advertised leaves with parsed native help and unknown-option rejection. Parent and unsupported scopes omitted. No build, cluster, plugin or repository examples execute.",
        "commands": evidence, "excluded": excluded}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--binary", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--evidence", required=True, type=Path)
    args = parser.parse_args()
    presets, routes, proof = capture(args.archive, args.binary)
    args.output.write_text('"""Verified Kustomize 5.4.2 help-only catalog."""\n\nKUSTOMIZE_PRESETS = '+pprint.pformat(presets,width=100,sort_dicts=True)+"\n\nKUSTOMIZE_ROUTES = "+pprint.pformat(routes,width=100,sort_dicts=True)+"\n")
    args.evidence.write_text(json.dumps(proof,indent=2,sort_keys=True)+"\n")
    print(len(proof["commands"]), "verified leaves", sum(v["option_spellings"] for v in proof["commands"].values()), "spellings", len(proof["excluded"]), "excluded")


if __name__ == "__main__":
    main()

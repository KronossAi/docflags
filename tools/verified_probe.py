"""Verify a trusted local Go probe before comparing controlled parser output."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON field")
        result[key] = value
    return result


def verify_probe(path, module_dir, dependency, expected):
    require(path.is_file() and re.fullmatch(r"[a-fA-F0-9]{64}", expected), "invalid probe or SHA-256")
    checksum = hashlib.sha256(path.read_bytes()).hexdigest()
    require(checksum == expected.lower(), "probe SHA-256 mismatch")
    mod = (module_dir / "go.mod").read_text(encoding="utf-8").splitlines()
    modules = [line.split()[1] for line in mod if line.startswith("module ")]
    pins = [line.split()[-1] for line in mod if line.split()[:2] == ["require", dependency]]
    require(len(modules) == len(pins) == 1, "expected one pinned probe dependency")
    sums = (module_dir / "go.sum").read_text(encoding="utf-8").splitlines()
    metadata = subprocess.check_output(
        ["go", "version", "-m", str(path)], text=True, timeout=10,
        env={**os.environ, "GOTOOLCHAIN": "local", "GOENV": "off", "GOFLAGS": ""},
    )
    fields = [line.split() for line in metadata.splitlines() if line.strip()]
    require(not any(f[0] == "=>" for f in fields), "replacement module in probe")
    require([f for f in fields if f[0] == "path"] == [["path", modules[0]]], "wrong Go probe")
    main = [f for f in fields if f[0] == "mod"]
    require(len(main) == 1 and len(main[0]) >= 3 and main[0][1] == modules[0], "wrong Go main module")
    deps = [f for f in fields if f[:2] == ["dep", dependency]]
    require(len(deps) == 1 and len(deps[0]) == 4, "missing or ambiguous probe dependency")
    _, name, version, digest = deps[0]
    require(version == pins[0] and f"{name} {version} {digest}" in sums, "probe pin or checksum mismatch")
    require(hashlib.sha256(path.read_bytes()).hexdigest() == checksum, "probe changed during verification")
    return {"native_parser": f"{name} {version}", "probe_sha256": checksum, "module_sum": digest}


def replay(module_dir, dependency, fixture, compare):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parser_probe", type=Path)
    parser.add_argument("--expected-sha256", required=True, help="independently approved SHA-256 of this build")
    args = parser.parse_args()
    try:
        path = args.parser_probe.resolve(strict=True)
        proof = verify_probe(path, module_dir, dependency, args.expected_sha256)
        raw = subprocess.check_output([str(path)], input=fixture, text=True, timeout=10)
        rows = json.loads(raw, object_pairs_hook=unique_object)
        require(type(rows) is list and all(type(r) is dict for r in rows), "invalid parser output")
        result = compare(rows)
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        print(f"probe verification failed: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({**proof, **result}))
    return 0

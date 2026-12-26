"""Versioned, offline catalog manifests assembled from existing help snapshots."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys

from docflags_help import FORMATS, FlagSpecs
from docflags_io import safe_path_text, MAX_HELP_BYTES

COMMAND = re.compile(r"[A-Za-z0-9_./-]+(?: [A-Za-z0-9_./-]+)*\Z")
MAX_SNAPSHOT_BYTES = MAX_HELP_BYTES
SCHEMA = "docflags-help-catalog/v1"


def read_snapshot(path):
    safe_path_text(path)
    if not path.is_file():
        raise ValueError(f"{path}: expected an existing regular help file")
    with path.open("rb") as source:
        payload = source.read(MAX_SNAPSHOT_BYTES + 1)
    if len(payload) > MAX_SNAPSHOT_BYTES:
        raise ValueError(f"{path}: help snapshot is larger than 16 MiB")
    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{path}: help snapshot is not UTF-8") from exc
    return text, hashlib.sha256(payload).hexdigest()


def valid_metadata(value):
    return isinstance(value, str) and bool(value.strip()) and not any(
        ord(char) < 32 for char in value
    )


def parse_manifest(catalog_file, document, parse_help, *, snapshot_reader=read_snapshot):
    """Parse a manifest with explicit same-version sources and hash checks."""
    if document.get("schema") != SCHEMA or set(document) != {"schema", "commands"}:
        raise ValueError("unrecognized catalog manifest schema")
    commands = document["commands"]
    if not isinstance(commands, dict) or not commands:
        raise ValueError("manifest commands must be a non-empty object")
    result = {}
    for command, snapshots in commands.items():
        if not isinstance(command, str) or not COMMAND.fullmatch(command):
            raise ValueError("manifest commands must use literal space-separated tokens")
        if not isinstance(snapshots, list) or not snapshots:
            raise ValueError(f"{command}: expected one or more snapshots")
        merged, booleans, version = {}, set(), None
        for snapshot in snapshots:
            if not isinstance(snapshot, dict) or set(snapshot) != {
                    "path", "version", "source", "format", "sha256"}:
                raise ValueError(f"{command}: invalid snapshot metadata")
            if not all(valid_metadata(snapshot[key])
                       for key in ("path", "version", "source", "format")):
                raise ValueError(f"{command}: missing or invalid provenance")
            if snapshot["format"] not in FORMATS:
                raise ValueError(f"{command}: unsupported help format")
            if not isinstance(snapshot["sha256"], str) or not re.fullmatch(
                    r"[0-9a-f]{64}", snapshot["sha256"]):
                raise ValueError(f"{command}: invalid snapshot SHA-256")
            if version is not None and snapshot["version"] != version:
                raise ValueError(f"{command}: cannot merge snapshots from different versions")
            version = snapshot["version"]
            path = catalog_file.parent / snapshot["path"]
            text, actual = snapshot_reader(path)
            if actual != snapshot["sha256"]:
                raise ValueError(f"{command}: snapshot checksum mismatch: {path}")
            options = parse_help(text, help_format=snapshot["format"])
            for name, value in options.items():
                if name not in merged and name in getattr(options,"booleans",()):booleans.add(name)
                elif name not in getattr(options,"booleans",()):booleans.discard(name)
                if name in merged and merged[name] != value:
                    raise ValueError(f"{command}: conflicting snapshot declarations for {name}")
                merged[name] = value
        result[tuple(command.split())] = FlagSpecs(merged,booleans=booleans)
    return result


def import_catalog(argv, parse_help):
    """Construct a hash-pinned snapshot manifest without executing anything."""
    parser = argparse.ArgumentParser(
        prog="docflags import-catalog",
        description="Build a versioned catalog from existing UTF-8 help files; no command is run.",
    )
    parser.add_argument("--output", "-o", type=Path, default=Path("cli-help-manifest.json"))
    parser.add_argument(
        "--entry", action="append", nargs=5, required=True,
        metavar=("COMMAND", "HELP_FILE", "VERSION", "SOURCE", "FORMAT"),
        help="repeat for each snapshot; source is provenance, never fetched; format: "
             + ", ".join(FORMATS),
    )
    args = parser.parse_args(argv)
    try:
        output = args.output.parent.resolve(strict=True) / args.output.name
        document = {"schema": SCHEMA, "commands": {}}
        for command, snapshot, version, source, family in args.entry:
            path = Path(snapshot).resolve(strict=True)
            _, digest = read_snapshot(path)
            entry = {
                "path": os.path.relpath(path, output.parent),
                "version": version,
                "source": source,
                "format": family,
                "sha256": digest,
            }
            document["commands"].setdefault(command, []).append(entry)
        # Reject malformed input, conflicting aliases and cross-version
        # unions before writing; exclusive open is compatible with init-catalog.
        parse_manifest(output, document, parse_help)
        with output.open("x", encoding="utf-8") as file:
            file.write(json.dumps(document, indent=2, sort_keys=True) + "\n")
    except (OSError, ValueError, RuntimeError) as err:
        print(f"docflags import-catalog: {err}", file=sys.stderr)
        return 2
    print(f"Wrote {args.output} ({len(document['commands'])} command(s)). Keep the referenced help files.")
    return 0


# Detector imports are deliberately stricter than explicit ordinary local lint.
# They are evidence only, not a closed-world parser or installed-version claim.
DETECTOR_MAX_BYTES = 4 * 1024 * 1024
DETECTOR_MAX_COMMANDS = 128
DETECTOR_MAX_SNAPSHOTS = 64
DETECTOR_MAX_OPTIONS = 8192


def detector_help_catalog(root, path):
    from docflags import parse_help
    from docflags_discovery import safe_name, OPAQUE_NAME
    from docflags_io import read_text, reject_duplicate_keys
    root = Path(root)
    if root.is_symlink():
        raise ValueError("scan root must not be a symlink")
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("scan root must be a directory")
    total = 0

    def safe_file(candidate):
        candidate = Path(candidate)
        safe_path_text(candidate)
        if not candidate.is_absolute():
            candidate = root / candidate
        if not candidate.is_relative_to(root):
            raise ValueError("help catalog path outside scan root")
        relative = candidate.relative_to(root)
        if not relative.parts or any(p == ".." or p.casefold() == ".git" for p in relative.parts):
            raise ValueError("invalid help catalog path")
        current = root
        for part in relative.parts:
            current = current / part
            if current.is_symlink():
                raise ValueError("help catalog symlink")
        if not current.is_file():
            raise ValueError("help catalog input must be a regular file")
        return current

    def snapshot(candidate):
        nonlocal total
        real = safe_file(candidate)
        value = read_text(real, DETECTOR_MAX_BYTES - total)
        payload = value.encode("utf-8")
        total += len(payload)
        return value, hashlib.sha256(payload).hexdigest()

    manifest = safe_file(path)
    raw, digest = snapshot(manifest)
    doc = json.loads(raw, object_pairs_hook=reject_duplicate_keys)
    if not isinstance(doc, dict) or doc.get("schema") != SCHEMA:
        raise ValueError("detector requires an explicit hash-pinned help manifest")
    commands = doc.get("commands")
    if not isinstance(commands, dict) or not 1 <= len(commands) <= DETECTOR_MAX_COMMANDS:
        raise ValueError("help command count limit")
    versions, provenance = {}, {}
    count = 0
    for name, rows in commands.items():
        key = tuple(name.split(" "))
        if not 1 <= len(key) <= 16 or not all(safe_name(part) for part in key):
            raise ValueError("unsupported help command prefix")
        if not isinstance(rows, list) or not rows:
            raise ValueError("invalid help snapshot list")
        count += len(rows)
        if count > DETECTOR_MAX_SNAPSHOTS:
            raise ValueError("help snapshot count limit")
        for row in rows:
            if not isinstance(row, dict):
                raise ValueError("invalid help snapshot")
            version = row.get("version")
            if not isinstance(version, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.+_-]{0,63}", version):
                raise ValueError("unsupported declared version")
            if key[0] in versions and versions[key[0]] != version:
                raise ValueError("conflicting declared versions for executable")
            versions[key[0]] = version
            ref = row.get("path")
            if not isinstance(ref, str) or Path(ref).is_absolute():
                raise ValueError("help snapshot path must be relative")
        provenance[key] = {"kind": "operator-supplied-help", "declared_version": versions[key[0]],
                           "manifest_sha256": digest, "snapshot_sha256": [r.get("sha256") for r in rows],
                           "formats": sorted({r.get("format") for r in rows if isinstance(r.get("format"), str)}),
                           "version_verified": False, "completeness_verified": False}
    specs = parse_manifest(manifest, doc, parse_help, snapshot_reader=snapshot)
    if sum(map(len, specs.values())) > DETECTOR_MAX_OPTIONS:
        raise ValueError("help option count limit")
    for flags in specs.values():
        for spelling,(canonical,_) in flags.items():
            if any(not re.fullmatch(r"--?[A-Za-z0-9?.][A-Za-z0-9_.?-]{0,63}",name)
                   or OPAQUE_NAME.fullmatch(name.lstrip("-")) for name in (spelling,canonical)):
                raise ValueError("unsupported or sensitive help option spelling")
    return specs, provenance

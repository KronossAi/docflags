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


def parse_manifest(catalog_file, document, parse_help):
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
            text, actual = read_snapshot(path)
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

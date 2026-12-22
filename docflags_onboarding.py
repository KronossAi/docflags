"""Local catalog setup and opt-in Markdown directory discovery."""
import argparse
from fnmatch import fnmatchcase
import json
import os
from pathlib import Path
import re
import sys


COMMAND = re.compile(r"[A-Za-z0-9_./-]+(?: [A-Za-z0-9_./-]+)*\Z")
IGNORED = {".git", ".hg", ".svn", ".venv", "venv", "node_modules", "__pycache__", "build", "dist"}
MARKDOWN = {".md", ".markdown", ".mdown", ".mkd", ".mdx"}


def init_catalog(argv, parse_help):
    parser = argparse.ArgumentParser(
        prog="docflags init-catalog",
        description="Build a catalog pointing to existing UTF-8 CLI help files. No command is run.",
    )
    parser.add_argument("--output", "-o", type=Path, default=Path("cli-help.json"))
    parser.add_argument(
        "--entry", action="append", nargs=2, metavar=("COMMAND", "HELP_FILE"), required=True,
        help="exact command prefix and a trusted, versioned help snapshot; repeat for more commands",
    )
    args = parser.parse_args(argv)
    try:
        # Keep the requested filename without following a pre-existing output symlink.
        output = args.output.parent.resolve(strict=True) / args.output.name
        entries = {}
        for command, name in args.entry:
            if not COMMAND.fullmatch(command):
                raise ValueError(f"{command!r}: use literal command tokens separated by single spaces")
            if command in entries:
                raise ValueError(f"{command!r}: duplicate command")
            source = Path(name).resolve(strict=True)
            if not source.is_file():
                raise ValueError(f"{source}: expected an existing regular help file")
            try:
                parse_help(source.read_text(encoding="utf-8"))
            except ValueError as exc:
                raise ValueError(f"{source}: {exc}") from exc
            entries[command] = os.path.relpath(source, output.parent)
        with output.open("x", encoding="utf-8") as file:
            file.write(json.dumps(entries, indent=2, sort_keys=True) + "\n")
    except (OSError, ValueError, RuntimeError) as err:
        print(f"docflags init-catalog: {err}", file=sys.stderr)
        return 2
    print(f"Wrote {args.output} ({len(entries)} command(s)). Keep the referenced help files.")
    return 0


def markdown_files(paths, recursive=False, exclusions=()):
    """Expand directories only on opt-in, never following discovered symlinks."""
    if not recursive:
        return paths
    result, seen = [], set()

    def add(file):
        real = file.resolve(strict=True)
        if not real.is_file():
            raise ValueError(f"{file}: expected a regular file")
        if real not in seen:
            seen.add(real)
            result.append(file)

    def excluded(file, root):
        relative = file.relative_to(root).as_posix()
        return any(fnmatchcase(relative, pattern) or (
            "/" not in pattern and fnmatchcase(file.name, pattern)
        ) for pattern in exclusions)

    def fail(err):
        raise err

    for path in paths:
        if not path.is_dir():
            add(path)
            continue
        if path.is_symlink():
            raise ValueError(f"{path}: recursive scan roots cannot be symlinks")
        real_root = path.resolve(strict=True)
        for directory, names, files in os.walk(path, topdown=True, followlinks=False, onerror=fail):
            folder = Path(directory)
            names[:] = sorted(n for n in names
                              if n not in IGNORED and not n.startswith(".")
                              and not (folder / n).is_symlink()
                              and not excluded(folder / n, path))
            for name in sorted(files):
                file = folder / name
                if (file.suffix.lower() not in MARKDOWN or excluded(file, path)
                        or file.is_symlink() or not file.is_file()):
                    continue
                if not file.resolve(strict=True).is_relative_to(real_root):
                    raise ValueError(f"{file}: resolved outside the scan root")
                add(file)
    if not result:
        raise ValueError("no Markdown files discovered in the supplied paths")
    return result


def merge_presets(names, load_preset):
    """Combine explicitly selected catalogs, never resolve overlapping versions silently."""
    specs, owners = {}, {}
    for name in dict.fromkeys(names):
        for command, flags in load_preset(name).items():
            if command in owners:
                raise ValueError(f"{' '.join(command)!r}: presets {owners[command]!r} and {name!r} overlap")
            owners[command] = name
            specs[command] = flags
    return specs

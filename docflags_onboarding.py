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
MAX_SELECTION_ENTRIES=50_000
MAX_SELECTION_FILES=2048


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
                from docflags_io import read_text, MAX_HELP_BYTES
                parse_help(read_text(source, MAX_HELP_BYTES))
            except ValueError as exc:
                raise ValueError(f"{source}: {exc}") from exc
            entries[command] = Path(os.path.relpath(source, output.parent)).as_posix()
        with output.open("x", encoding="utf-8") as file:
            file.write(json.dumps(entries, indent=2, sort_keys=True) + "\n")
    except (OSError, ValueError, RuntimeError) as err:
        print(f"docflags init-catalog: {err}", file=sys.stderr)
        return 2
    print(f"Wrote {args.output} ({len(entries)} command(s)). Keep the referenced help files.")
    return 0


def markdown_files(paths, recursive=False, exclusions=(), include_formats=()):
    """Bound directory expansion before materializing large entry lists."""
    if len(paths)>MAX_SELECTION_FILES or len(exclusions)>128:
        raise ValueError('selection limit exceeded; narrow the selection')
    if not recursive:
        return paths
    from docflags_documents import selected_document,allowed_hidden_document
    result, seen = [], set()
    visited=0

    def add(file):
        from docflags_io import safe_path_text
        safe_path_text(file)
        real = file.resolve(strict=True)
        if not real.is_file():
            raise ValueError(f"{file}: expected a regular file")
        if real not in seen:
            if len(result)>=MAX_SELECTION_FILES:raise ValueError("document selection budget exceeded; narrow the selection")
            seen.add(real)
            result.append(file)

    def excluded(file, root):
        relative = file.relative_to(root).as_posix()
        return any(fnmatchcase(relative, pattern) or (
            "/" not in pattern and fnmatchcase(file.name, pattern)
        ) for pattern in exclusions)

    for path in paths:
        if not path.is_dir():
            add(path)
            continue
        if path.is_symlink():
            raise ValueError(f"{path}: recursive scan roots cannot be symlinks")
        real_root=path.resolve(strict=True);stack=[path]
        while stack:
            folder=stack.pop()
            if folder.is_symlink() or not folder.resolve(strict=True).is_relative_to(real_root):
                raise ValueError(f"{folder}: directory escaped the scan root")
            hidden_workflow='.github' in folder.relative_to(path).parts
            dirs=[];files=[]
            # os.walk first materializes the entire directory. Stop while
            # scanning each entry instead, even for excluded/non-doc names.
            with os.scandir(folder) as entries:
                for entry in entries:
                    visited+=1
                    if visited>MAX_SELECTION_ENTRIES:raise ValueError('directory entry budget exceeded; narrow the selection')
                    if entry.is_symlink():continue
                    file=folder/entry.name
                    if excluded(file,path):continue
                    if entry.is_dir(follow_symlinks=False):
                        n=entry.name
                        if n not in IGNORED and (not n.startswith('.') or (n=='.github' and 'github-workflow' in include_formats)) and (not hidden_workflow or folder.name=='.github' and n=='workflows'):
                            dirs.append(file)
                    elif selected_document(file,include_formats) and (not hidden_workflow or allowed_hidden_document(file,include_formats)) and entry.is_file(follow_symlinks=False):
                        files.append(file)
            for file in sorted(files):
                if file.is_symlink() or not file.resolve(strict=True).is_relative_to(real_root):
                    raise ValueError(f"{file}: resolved outside the scan root")
                add(file)
            stack.extend(sorted(dirs,reverse=True))
    if not result:
        raise ValueError("no Markdown files discovered in the supplied paths")
    return result


def merge_presets(names, load_preset):
    """Combine explicitly selected catalogs, never resolve overlapping versions silently."""
    from docflags_routes import RoutedCatalog

    specs, owners = RoutedCatalog(), {}
    for name in dict.fromkeys(names):
        catalog = load_preset(name)
        for command, flags in catalog.items():
            if command in owners:
                raise ValueError(f"{' '.join(command)!r}: presets {owners[command]!r} and {name!r} overlap")
            owners[command] = name
            specs[command] = flags
            specs.owners[command] = name
        specs.routes.update(getattr(catalog, "routes", {}))
        specs.drop_routes.update(getattr(catalog,"drop_routes",{}))
    # Docker plugins are invoked through the Docker root only when the caller
    # explicitly selects both versioned catalogs. Root-local flags have
    # different semantics from plugin-local and inherited flags.
    if "docker-27.5.1" in owners.values():
        from docflags_docker_source_presets import DOCKER_ROOT_OPTIONS
        for key,name in owners.items():
            if ((name=="compose-2.39.4" and key[:2]==("docker","compose"))
                    or (name.startswith("buildx-") and key[0]=="docker")):
                specs.drop_routes.setdefault(key,{})[1]=DOCKER_ROOT_OPTIONS.copy()
    return specs

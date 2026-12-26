"""Read-only, positive evidence from conventionally named CLI reference files."""
from collections import Counter
import hashlib
import os
from pathlib import Path
import re

from docflags_help import infer_format, parse_head, FlagSpecs
from docflags_io import read_text, safe_path_text, workspace_path

MAX_ENTRIES = 12_000
MAX_FILES = 64
MAX_FILE_BYTES = 256 * 1024
MAX_BYTES = 4 * 1024 * 1024
MAX_OPTIONS = 8192
MAX_SCOPES = 128
REFERENCE_DIRS = {"help", "cli-help", "helps", "man", "man1"}
SKIP = {"fixtures", "tests", "test", "testdata", "examples", "vendor", "target", "obj", "bin"}
HELP_NAME = re.compile(r"(.+?)(?:[._-]help)\.txt\Z", re.I)
FLAG = re.compile(r"--?[A-Za-z0-9?.][A-Za-z0-9_.?-]{0,63}\Z")


def reference_name(path):
    name = path.name
    if path.suffix == ".1":
        return path.stem, "man"
    match = HELP_NAME.fullmatch(name)
    if match:
        return match[1], "help"
    if path.parent.name.casefold() in REFERENCE_DIRS and path.suffix.casefold() == ".txt":
        return path.stem, "help"
    from docflags_completion_reference import candidate
    return candidate(path)


def usage_prefix(line, slug):
    """The name AND usage must agree; never guess lower-case positionals."""
    from docflags_discovery import safe_name
    words = line.strip().split()
    parts = []
    for i, word in enumerate(words[:16]):
        if not safe_name(word):
            break
        parts.append(word)
        if "-".join(parts) != slug:
            continue
        suffix = words[i+1:]
        if not suffix or suffix[0].startswith(("[", "<", "{", "...", "-")) or (
                re.fullmatch(r"[A-Z][A-Z0-9_+-]*", suffix[0]) and len(suffix[0]) > 1):
            return tuple(parts)
    return None


def plain_help(text, slug, parse_help):
    lines = text.splitlines()
    # Limit identity to one explicit usage declaration near the beginning.
    headers = [i for i, line in enumerate(lines[:100]) if re.match(r"^usage:\s*", line, re.I)]
    if len(headers) != 1:
        return None
    i = headers[0]
    usage = lines[i].split(":", 1)[1].strip()
    if not usage:
        if i+1 >= len(lines) or not lines[i+1].startswith((" ", "\t")):
            return None
        usage = lines[i+1].strip()
    key = usage_prefix(usage, slug)
    if not key:
        return None
    family = infer_format(text)
    flags = parse_help(text, help_format=family)
    return key, flags, family


def roff_text(line):
    """Decode only simple literal typeface and hyphen escapes; no roff execution."""
    line = re.sub(r"\\f(?:[BIRP]|\([A-Z]{2})", "", line).replace(r"\-", "-")
    if "\\" in line:
        return None
    if line.startswith((".B ", ".I ")):
        line = line[3:].strip()
    elif line.startswith("."):
        return None
    if line.startswith('"') and line.endswith('"'):
        line = line[1:-1]
    return line


def man_help(text, slug):
    """Recognize simple section-1 manuals and literal .TP option tags."""
    title = None
    section = None
    synopsis = []
    rows = []
    pending = False
    # Deliberately do not render roff or follow includes. Unknown requests
    # may change the document structure and therefore cause abstention.
    allowed = {"TH","SH","SS","TP","B","I","PP","P","LP","RS","RE","IP",
               "nh","ad","nf","fi","sp","br","BR","BI","IR","RB","SM"}
    for line in text.splitlines():
        if line.startswith(('.\\"', "'\\\"")):
            continue
        if line.startswith("'"):
            return None
        if line.startswith("."):
            request = line[1:].split(None, 1)[0] if line[1:].strip() else ""
            if request not in allowed:
                return None
            if request == "TH":
                match = re.fullmatch(r'\.TH\s+"?([A-Za-z0-9._-]+)"?\s+"?1"?(?:\s+.*)?', line)
                if title is not None or not match or match[1].casefold() != slug.casefold():
                    return None
                title = match[1]
            if request == "SH":
                match = re.fullmatch(r'\.SH\s+"?([A-Za-z ]+)"?', line)
                section = match[1].upper() if match else None
                pending = False
                continue
        if section == "SYNOPSIS" and line.strip():
            value = roff_text(line)
            if value is not None and value.strip():
                synopsis.append(value)
        if section in {"OPTIONS", "FLAGS", "GLOBAL OPTIONS"}:
            if line == ".TP" or re.fullmatch(r"\.TP\s+[0-9]+", line):
                pending = True
                continue
            if pending:
                pending = False
                value = roff_text(line)
                if value:
                    parsed = parse_head(value.strip(), "gnu")
                    if parsed:rows.append(parsed)
    if title is None or len(synopsis) != 1:
        return None
    key = usage_prefix(synopsis[0], slug)
    if not key:
        return None
    flags = {}
    for row in rows:
        for option, value in row.items():
            if option in flags and flags[option] != value:
                return None
            flags[option] = value
    return (key, FlagSpecs(flags), "roff-man1") if flags else None


def discover_help(root, *, exclusions=(), repository_root=None, boundaries=frozenset(), blocked_roots=frozenset()):
    from docflags import parse_help
    from docflags_discovery import excluded, OPAQUE_NAME
    from docflags_onboarding import IGNORED
    counts = Counter()
    sources = {}
    ambiguous = {}
    stack = [root]
    total_bytes = options = 0
    partial = False
    while stack and not partial:
        folder = stack.pop()
        try:
            with os.scandir(folder) as it:
                entries = []
                for entry in it:
                    counts["visited_entries"] += 1
                    if counts["visited_entries"] > MAX_ENTRIES:
                        partial = True
                        break
                    entries.append(entry)
            if partial:break
            for entry in sorted(entries, key=lambda e: e.name, reverse=True):
                path = Path(entry.path)
                if path in boundaries or entry.name.startswith(".") or excluded(path.relative_to(repository_root or root).as_posix(), entry.name, exclusions):
                    continue
                try:
                    if entry.is_symlink():continue
                    if entry.is_dir(follow_symlinks=False):
                        if entry.name.casefold() not in IGNORED | SKIP:
                            stack.append(path)
                        continue
                    candidate = reference_name(path)
                    if not candidate or not entry.is_file(follow_symlinks=False):continue
                    if counts["candidate_files"] >= MAX_FILES:
                        partial = True;break
                    counts["candidate_files"] += 1
                    relative = safe_path_text(path.relative_to(root).as_posix())
                    if len(relative)>512:raise ValueError("reference path too long")
                    real = workspace_path(root,path,file=True)
                    size = real.stat().st_size
                    if size>MAX_FILE_BYTES:
                        counts["oversized"] += 1;continue
                    if total_bytes+size>MAX_BYTES:
                        partial=True;break
                    value = read_text(real, min(MAX_FILE_BYTES, MAX_BYTES-total_bytes))
                    payload = value.encode("utf-8");total_bytes += len(payload)
                    slug, kind = candidate
                    completion=kind not in {"help","man"}
                    if completion:
                        from docflags_completion_reference import completion_specs
                        if kind=="bash-completion":
                            from docflags_generated_completions import cobra_header
                            if cobra_header(value,slug):kind="cobra-bash-v1"
                        parsed=completion_specs(value,slug,kind)
                        entries=[(key,flags,kind) for key,flags in (parsed or {}).items()]
                    else:
                        parsed = plain_help(value, slug, parse_help) if kind=="help" else man_help(value, slug)
                        entries=[parsed] if parsed else []
                    if not entries:
                        counts["unrecognized"] += 1;continue
                    digest = hashlib.sha256(payload).hexdigest()
                    rank=1 if completion else 2
                    for key,flags,family in entries:
                        if key[0] in blocked_roots:
                            counts["shadowed"] += 1;continue
                        if (not flags and not completion) or any(not FLAG.fullmatch(s) or OPAQUE_NAME.fullmatch(s.lstrip("-")) for pair in flags.items() for s in (pair[0],pair[1][0])):
                            counts["unrecognized"] += 1;continue
                        if key in ambiguous:
                            if ambiguous[key]>=rank:continue
                            ambiguous.pop(key)
                        if key in sources:
                            old_flags,old_provenance,old_rank=sources[key]
                            if old_rank>rank:continue
                            if old_rank==rank:
                                if old_provenance["snapshot_sha256"] != [digest]:
                                    options -= len(old_flags)
                                    sources.pop(key);ambiguous[key]=rank
                                continue
                            options-=len(old_flags);sources.pop(key)
                        if len(sources)>=MAX_SCOPES or options+len(flags)>MAX_OPTIONS:
                            partial=True;break
                        options+=len(flags)
                        sources[key] = (flags, {"kind":"repository-completion-reference" if completion else "repository-help-reference",
                                                 "source":{"file":relative,"sha256":digest},
                                                 "snapshot_sha256":[digest],"formats":[family],
                                                 "declared_version":None,"version_verified":False,"completeness_verified":False},rank)
                    if partial:break
                except (OSError,ValueError,RuntimeError):
                    counts["unreadable_or_unsupported"]+=1
        except OSError:
            partial=True
    # An incomplete enumeration cannot establish that a second conflicting
    # copy was absent. Abstain from all automatic reference bindings.
    if partial:
        sources.clear()
    report={"summary":dict(sorted(counts.items())), "partial":partial,
            "ambiguous_scopes":len(ambiguous),"recognized_scopes":len(sources),
            "option_spellings":sum(len(item[0]) for item in sources.values()),
            "completion_scopes":sum(row[2]==1 for row in sources.values()),
            "validation":"positive-evidence-only"}
    return {key:row[0] for key,row in sources.items()}, {key:row[1] for key,row in sources.items()}, report

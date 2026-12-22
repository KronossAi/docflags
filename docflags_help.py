"""Conservative parsing of plain-text non-Cobra help.

Only structured option rows are interpreted. A bare word in a description is
not inferred to be a metavar. Ambiguous forms are intentionally skipped.
"""
import re

FORMATS = ("auto", "cobra", "kubectl", "argparse", "click", "clap", "gnu")
OPTION = re.compile(r"^(--[A-Za-z0-9][\w-]*|-[A-Za-z0-9?])(?P<repeat>\.\.\.)?(?P<tail>.*)$")
METAVAR = re.compile(
    r'(?:<[A-Za-z0-9_][^<>\n]*>|\{[^{}\n]+\}|\[[^\[\]\n]+\]|'
    r'[A-Z][A-Z0-9_+./?-]*|[a-z][a-z0-9]*(?:\[\])?)'
    r'(?:\.\.\.)?\Z'
)
# Lower-case types used by typed parsers; not arbitrary English words.
TYPES = {"string", "str", "int", "float", "bool", "boolean", "duration",
         "path", "file", "dir", "strings", "integer", "number", "uint",
         "uint32", "uint64", "int32", "int64", "float32", "float64",
         "stringarray", "stringslice"}


def infer_format(text):
    """Recognize common help families, leaving legacy snapshots untouched."""
    if ("The following options can be passed to any command:" in text or
            re.search(r"^ {4}(?:-\w, )?--[\w-]+=\S+:$", text, re.M)):
        return "kubectl"
    if re.search(r"^usage:\s", text, re.M) and re.search(
            r"^(?:options|optional arguments):\s*$", text, re.M | re.I):
        return "argparse"
    if re.search(r"^Usage:\s", text, re.M):
        # GNU help is conventionally unsectioned, or grouped by descriptive
        # headings. Require a GNU marker rather than matching prose anywhere.
        if ("Mandatory arguments to long options" in text or
                re.search(r"GNU (?:grep|coreutils|sed|tar|findutils)|Report bugs to", text)):
            return "gnu"
        if re.search(r"^Options:\s*$", text, re.M):
            if re.search(r"^\s{2,6}(?:-\w,\s+)?--[\w-]+\s+<[^>]+>", text, re.M):
                return "clap"
            return "click"
    # Clap-like grouped options (e.g. rg) with uppercase USAGE.
    if re.search(r"^USAGE:\s*$", text, re.M) and re.search(
            r"^[A-Z][A-Z ]*OPTIONS:\s*$", text, re.M):
        return "clap"
    return "cobra"


def option_part(line):
    stripped = line.lstrip(" ")
    indent = len(line) - len(stripped)
    if not 1 <= indent <= 8 or not stripped.startswith("-"):
        return None
    # Option descriptions begin at a padded column. Some Clap options have
    # their entire description on the next line.
    head = re.split(r" {2,}|\t+", stripped, maxsplit=1)[0].rstrip().removesuffix(",")
    return indent, head


def parse_one(spelling, family):
    match = OPTION.fullmatch(spelling.strip())
    if not match:
        return None
    name, tail = match.group(1), match.group("tail")
    if not tail:
        return name, None
    if tail.startswith("[=") and tail.endswith("]"):
        return name, False  # optional attached value
    if tail.startswith("="):
        arg = tail[1:]
        if METAVAR.fullmatch(arg):
            return name, True
        return None
    if not tail.startswith(" "):
        return None
    arg = tail.strip()
    def metavar(value):
        return bool(METAVAR.fullmatch(value)) and not (
            re.fullmatch(r"[a-z][a-z0-9]*(?:\[\])?", value) and value not in TYPES)
    if not metavar(arg) and not all(metavar(part) for part in arg.split()):
        return None
    # argparse's [VALUE] is optional. Click's [a|b] and Clap's <X> are
    # typed required arguments. Optional separated nargs cannot be fully
    # represented by the historic boolean; never skip the next option.
    if arg.startswith("[") and family == "argparse":
        return name, False
    return name, True


def parse_head(head, family):
    groups = re.split(r"\s*/\s*(?=--[A-Za-z0-9])", head)
    parsed = {}
    for group in groups:
        parts = re.split(r",\s*(?=-)", group)
        # GNU sometimes documents a shorthand for a fixed long-option value,
        # e.g. ls -p, --indicator-style=slash. The shorthand consumes no
        # argument, while the long spelling does.
        if family == "gnu" and len(parts) == 2:
            fixed = re.fullmatch(r"(--[\w-]+)=[a-z][a-z0-9-]*", parts[1])
            simple = re.fullmatch(r"-[A-Za-z0-9?]", parts[0])
            if fixed and simple:
                parsed[parts[0]] = (fixed[1], False)
                parsed[fixed[1]] = (fixed[1], True)
                continue
        options = [parse_one(part, family) for part in parts]
        if any(item is None for item in options):
            return None
        arities = {value for _, value in options if value is not None}
        if len(arities) > 1:
            return None
        takes = next(iter(arities), False)
        # A slash in Click is typically a positive/negative pair; it must
        # not become an alias that means the opposite.
        canonical = next((name for name, _ in options if name.startswith("--")), options[0][0])
        for name, _ in options:
            parsed[name] = (canonical, takes)
    return parsed


def parse_plain_help(text, family):
    """Parse only recognized sections and option declaration indentation."""
    if family not in ("argparse", "click", "clap", "gnu"):
        raise ValueError(f"unsupported help format {family!r}")
    sections, rows, active = [], [], family == "gnu"
    for line in text.splitlines():
        if line and not line[0].isspace():
            if rows:
                sections.append(rows)
                rows = []
            heading = line.rstrip(":").lower()
            if family == "gnu":
                # GNU has section labels that do not mention "options".
                stop = heading.startswith(("report bugs", "full documentation",
                    "online help", "gnu coreutils", "copyright", "examples",
                    "exit status", "environment", "see also", "authors"))
                active = not stop and (line.rstrip().endswith(":") or
                    heading.startswith("mandatory arguments to long options"))
            else:
                active = (heading in {"options", "optional arguments", "flags"}
                          or heading.endswith(" options")
                          or (family == "clap" and heading in {"output modes", "other behaviors"}))
            continue
        if not active:
            continue
        part = option_part(line)
        if part is None:
            continue
        indent, head = part
        parsed = parse_head(head, family)
        if parsed:
            rows.append((indent, head, parsed))
    if rows:
        sections.append(rows)
    flags = {}
    for rows in sections:
        # Long-only options can be aligned four columns after short aliases.
        # Infer row indentation from the declarations in this section,
        # excluding deeper continuation rows for each spelling shape.
        minimum = {}
        for indent, head, _ in rows:
            shape = head.startswith("--")
            minimum[shape] = min(indent, minimum.get(shape, indent))
        for indent, head, parsed in rows:
            if indent != minimum[head.startswith("--")]:
                continue
            for key, value in parsed.items():
                if key in flags and flags[key] != value:
                    raise ValueError(f"conflicting declarations for {key}")
                flags[key] = value
    if not flags:
        raise ValueError("no option rows found in a recognized help section")
    return flags

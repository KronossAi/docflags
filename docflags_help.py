"""Conservative parsing of plain-text non-Cobra help.

Only structured option rows are interpreted. A bare word in a description is
not inferred to be a metavar. Ambiguous forms are intentionally skipped.
"""
import re

FORMATS = ("auto", "cobra", "kubectl", "argparse", "click", "clap", "gnu", "pip", "terraform")
OPTION = re.compile(r"^(--[A-Za-z0-9][\w-]*|-[A-Za-z0-9?.])(?P<repeat>\.\.\.)?(?P<tail>.*)$")
METAVAR = re.compile(
    r'(?:<[^\s<>][^<>\n]*>|\{[^{}\n]+\}|\[[^\[\]\n]+\]|\[-\][A-Z][A-Z0-9_]*|[A-Z][A-Z0-9_+./?-]*\[[^\[\]\n]+\]|'
    r'[A-Z][A-Z0-9_+./?-]*|[a-z][a-z0-9-]*(?:\[\])?)'
    r'(?:\.\.\.)?\Z'
)
# Lower-case types used by typed parsers; not arbitrary English words.
class FlagSpecs(dict):
    """Option arity plus independently attested Cobra/Go boolean spellings."""
    def __init__(self,*args,booleans=(),**kwargs):
        super().__init__(*args,**kwargs)
        self.booleans=frozenset(booleans)


TYPES = {"string", "str", "int", "float", "bool", "boolean", "duration",
         "path", "file", "dir", "strings", "integer", "number", "uint",
         "uint32", "uint64", "int32", "int64", "float32", "float64",
         "stringarray", "stringslice"}


def infer_format(text):
    """Recognize common help families, leaving legacy snapshots untouched."""
    if ("The following options can be passed to any command:" in text or
            re.search(r"^ {4}(?:-\w, )?--[\w-]+=\S+:$", text, re.M)):
        return "kubectl"
    if re.search(r"^Usage: terraform(?:\s|$)",text,re.M):
        return "terraform"
    if re.search(r"^General Options:\s*$",text,re.M) and re.search(r"\bpip(?:3)?\s+(?:[a-z][a-z-]+|<command>)", "\n".join(text.splitlines()[:16])):
        return "pip"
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
    if tail.endswith("]") and (tail.startswith("[=") or (family=="gnu" and tail.startswith("["))):
        return name, False  # optional attached value
    if tail.startswith("="):
        arg = tail[1:]
        if METAVAR.fullmatch(arg) or (family=="gnu" and 0<len(arg)<=128 and not any(c.isspace() for c in arg)):
            return name, True
        return None
    if not tail.startswith(" "):
        return None
    arg = tail.strip()
    def metavar(value):
        return bool(METAVAR.fullmatch(value)) and not (
            re.fullmatch(r"[a-z][a-z0-9-]*(?:\[\])?", value) and value not in TYPES and family!="gnu")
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
        # Rows may show a bare optional long option and fixed-value examples,
        # or several fixed alternatives for a dedicated short switch.
        if family=="gnu" and len(parts)>2:
            long_parts=[x for x in parts if x.startswith('--')]
            stems={x.partition('=')[0] for x in long_parts}
            if len(stems)==1 and len(long_parts)>1:
                stem=next(iter(stems));bare=stem in long_parts
                fixed=all(x==stem or re.fullmatch(re.escape(stem)+r'=[a-z][a-z0-9-]*',x) for x in long_parts)
                if fixed:
                    parsed[stem]=(stem,False)
                    for part in parts:
                        if re.fullmatch(r'-[A-Za-z0-9?.]',part):parsed[part]=(stem if bare else part,False)
                    continue
        # GNU sometimes documents a shorthand for a fixed long-option value,
        # e.g. ls -p, --indicator-style=slash. The shorthand consumes no
        # argument, while the long spelling does.
        if family == "gnu" and len(parts) == 2:
            fixed = re.fullmatch(r"(--[\w-]+)=[a-z][a-z0-9-]*", parts[1])
            simple = re.fullmatch(r"-[A-Za-z0-9?.]", parts[0])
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
    if family not in ("argparse", "click", "clap", "gnu", "pip"):
        raise ValueError(f"unsupported help format {family!r}")
    sections, rows, active = [], [], family == "gnu"
    for line in text.splitlines():
        if len(line)>16_384:
            raise ValueError("help contains a line longer than 16384 characters")
        heading_indent=len(line)-len(line.lstrip(" "))
        heading_like=(line and not line[0].isspace()) or (family=="gnu" and heading_indent==1 and not line.lstrip().startswith("-") and line.rstrip().endswith(":"))
        if heading_like:
            if rows:
                sections.append(rows)
                rows = []
            heading = line.strip().rstrip(":").lower()
            if family == "gnu":
                # GNU has section labels that do not mention "options".
                stop = heading.startswith(("report bugs", "full documentation",
                    "online help", "gnu coreutils", "copyright", "examples",
                    "exit status", "environment", "see also", "authors"))
                active = not stop and (active or line.rstrip().endswith(":") or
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
        # Some GNU declarations exceed the alignment column and use one
        # space before the description. An explicit attached metavar is
        # still unambiguous in the first token.
        if not parsed and family=="gnu" and re.match(r"^--[A-Za-z0-9][\w-]*=\S+ ",head):
            compact=head.split(maxsplit=1)[0];parsed=parse_head(compact,family)
            if parsed:head=compact
        if parsed:
            rows.append((indent, head, parsed))
    if rows:
        sections.append(rows)
    flags = {};declarations={}
    for rows in sections:
        # Long-only options can be aligned four columns after short aliases.
        # Infer row indentation from the declarations in this section,
        # excluding deeper continuation rows for each spelling shape.
        minimum = {}
        for indent, head, _ in rows:
            shape = head.startswith("--")
            minimum[shape] = min(indent, minimum.get(shape, indent))
        for indent, head, parsed in rows:
            base=minimum[head.startswith("--")]
            if indent != base and not (family=="gnu" and head.startswith("--") and base==2 and indent==6):
                continue
            for key, value in parsed.items():
                if key in flags and flags[key] != value:
                    previous=declarations[key]
                    optional_pair=(family=='gnu' and key.startswith('--') and flags[key][0]==value[0]==key
                                   and ((previous.strip()==key and head.startswith(key+'=')) or (head.strip()==key and previous.startswith(key+'='))))
                    if not optional_pair:raise ValueError(f"conflicting declarations for {key}")
                    value=(key,False)
                flags[key] = value;declarations[key]=head
    if not flags:
        raise ValueError("no option rows found in a recognized help section")
    return flags


def parse_terraform_help(text):
    """Terraform help uses single-dash words and example-valued declarations.

    Capture only top-level option declarations; prose about legacy flags is
    not interpreted. Source-backed presets supplement incomplete help.
    """
    flags={}
    for line in text.splitlines():
        if len(line)>16_384:raise ValueError('help contains a line longer than 16384 characters')
        if not re.match(r'^  -[A-Za-z]',line):continue
        head=re.split(r' {2,}|\t+',line.strip(),maxsplit=1)[0]
        m=re.fullmatch(r"(-[A-Za-z][A-Za-z0-9-]*)(?:=(\S+)| ('[^']+'|<[^>]+>|[A-Za-z][A-Za-z0-9_-]*))?",head)
        if not m:continue
        name,attached,separate=m.groups()
        required=bool(separate or (attached and attached not in {'true','false'}) or name=='-plugin-dir')
        flags[name]=(name,required)
    if not flags:raise ValueError('no Terraform option rows found')
    return flags

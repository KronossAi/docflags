"""Lint Markdown shell examples against captured CLI help, without running them."""
import argparse
import difflib
import json
import re
import shlex
import sys

__version__ = "1.6.0"

from pathlib import Path
from docflags_routes import route_words

FENCE = re.compile(r"^ {0,3}([~]{3,}|[`]{3,})(.*)$")
QUOTE_PREFIX = re.compile(r"^ {0,3}>[ \t]?")
LIST_MARKER = re.compile(r"^ {0,3}(?:[-+*]|[0-9]{1,9}[.)]) {1,4}(?! )")
HTML_RAW = re.compile(r"^<(pre|script|style|textarea)(?:[ \t>]|$)",re.I)
MAX_CONTAINER_DEPTH = 32
MAX_LOGICAL_LINE = 16384
MAX_CONTINUATIONS = 512
MKDOCS_CONTAINER = re.compile(r"^ {0,3}(?:=== [\"\'][^\"\']+[\"\']|(?:!!!|\?\?\?\+?) [A-Za-z0-9_-]+(?: [\"\'][^\"\']*[\"\'])?) *$")
FLAG_SECTIONS = {"FLAGS", "GLOBAL FLAGS", "INHERITED FLAGS", "OPTIONS"}
FLAG_ROW = re.compile(r"^\s+(?:(-[A-Za-z0-9]),\s+)?(--[a-zA-Z0-9][\w-]*)(\[=true\|false\])?(?:([ \t]+)(.*))?$")
# kubectl renders defaults on their own row and describes them on the next line.
# Older kubectl prints the description on the same row. The default may
# be quoted (and contain colons/spaces); never consume the description as arity.
KUBECTL_FLAG_ROW = re.compile(
    r"^\s+(?:(-[A-Za-z0-9]),\s+)?(--[a-zA-Z0-9][\w-]*)="
    r"('(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\"|[^ \t]*?):(?:[ \t].*)?$")
KUBECTL_GLOBAL_SECTION = "THE FOLLOWING OPTIONS CAN BE PASSED TO ANY COMMAND"
LONG = re.compile(r"--[a-zA-Z0-9][\w-]*\Z")
SINGLE_LONG = re.compile(r"-[a-zA-Z][a-zA-Z0-9-]+\Z")
BASH_CATALOG_LANGUAGES = {"bash", "sh", "shell", "console", "shell-session", "bash-session", "sh-session", "terminal"}
SHELL = {"bash", "sh", "shell", "zsh", "console", "shell-session", "azurecli", "azurecli-interactive"}
TRANSCRIPT_LANGUAGES = {"bash-session", "sh-session", "zsh-session", "terminal"}
from docflags_powershell import LANGUAGES as POWERSHELL_LANGUAGES
from docflags_alt_shells import LANGUAGES as ALT_SHELL_LANGUAGES
# These commands stop their option parser at the first payload/positional token.
PAYLOAD_BOUNDARIES = {
    ("docker", "run"), ("docker", "container", "run"),
    ("docker", "exec"), ("docker", "container", "exec"),
    ("docker","create"), ("docker","container","create"),
    ("docker","commit"), ("docker","container","commit"),
    ("docker","top"), ("docker","container","top"),
    ("docker","tag"), ("docker","image","tag"), ("docker","service","create"),
    ("uv", "run"), ("uv", "tool", "run"), ("uv", "tool", "uvx"), ("uvx",),
    ("docker","compose","run"), ("docker","compose","exec"),
    ("docker-compose","run"), ("docker-compose","exec"),
    ("pnpm","run"), ("pnpm","run-script"), ("pnpm","exec"),
    ("pnpm","dlx"), ("pnpm","create"),
    ("cargo","run"), ("cargo","r"),
    ("yarn","run"), ("yarn","dlx"), ("yarn","init"), ("yarn","create"),
    ("yarn","workspaces","foreach"), ("yarn","config"),
}
from docflags_git_expanded_presets import GIT_EXPANDED_PAYLOAD
from docflags_git_revision_presets import GIT_REVISION_NO_INDEX, GIT_REVISION_SHORT_OPTIONAL
from docflags_git_forward_presets import GIT_STASH_SHOW_ATTACHED_SHORTS, GIT_STASH_SHOW_REQUIRED_ATTACHED
from docflags_git_config_submodule_presets import GIT_SUBMODULE_ATTACHED_SHORTS
from docflags_git_inventory_presets import GIT_INVENTORY_PRESET, GIT_INVENTORY_OPTIONAL_SHORTS
PAYLOAD_BOUNDARIES.update(tuple(name.split()) for name in GIT_EXPANDED_PAYLOAD)


def parse_help(text, help_format="auto"):
    """Return flag spelling -> (canonical name, takes separate value)."""
    from docflags_help import FORMATS, infer_format, parse_plain_help, FlagSpecs

    if help_format not in FORMATS:
        raise ValueError(f"unknown help format {help_format!r}")
    family = infer_format(text) if help_format == "auto" else help_format
    if family == "terraform":
        from docflags_help import parse_terraform_help
        return parse_terraform_help(text)
    if family not in {"cobra", "kubectl"}:
        return parse_plain_help(text, family)
    flags, booleans, section = {}, set(), ""
    for line in text.splitlines():
        if len(line)>16_384:
            raise ValueError("help contains a line longer than 16384 characters")
        if line.strip() and not line[0].isspace():
            section = line.strip().rstrip(":").upper()
        if section not in FLAG_SECTIONS and section != KUBECTL_GLOBAL_SECTION:
            continue
        row = FLAG_ROW.match(line)
        native = KUBECTL_FLAG_ROW.match(line)
        if native:
            short, long, default = native.groups()
            # Unquoted true/false is the native boolean display. A string
            # default such as 'false' must still consume its separate value.
            takes_value = default not in {"true", "false"}
            is_boolean = not takes_value
        elif row:
            short, long, explicit_bool, gap, tail = row.groups()
            # Cobra pads descriptions. Its optional boolean suffix only
            # accepts an attached value.
            field=tail.split(maxsplit=1)[0] if tail and gap==" " else ""
            optional=bool(re.fullmatch(r"[^\s]+\[=[^\]]+\]",field))
            is_boolean=bool(explicit_bool or (not field and gap!=" ") or field=="bool")
            takes_value=bool(field and field not in {"bool","count"} and not explicit_bool and not optional)
        else:
            continue
        flags[long] = (long, takes_value)
        if is_boolean:booleans.add(long)
        else:booleans.discard(long)
        if short:
            flags[short] = (long, takes_value)
            if is_boolean:booleans.add(short)
            else:booleans.discard(short)
    if not flags:
        raise ValueError("no option rows found in a recognized help section")
    return FlagSpecs(flags,booleans=booleans)


def shell_lines(text, *, structured=False, prompted_fences=False, with_origins=False, with_language=False, with_literals=False, scope_events=None, target_events=None, fence_events=None, detector_mode=False):
    from docflags_shell import may_open_multiline_data, literal_heredoc, continues as bash_continues, leading_literal_names

    fence, active, console, pending, first = "", False, False, [], 0
    fence_depth = 0
    fence_list_indent = 0
    list_indents = []
    list_quote_depth = 0
    opaque_end = None
    opaque_depth = opaque_indent = 0
    heredoc = None
    ps_end=None
    powershell=False
    kind=""
    literal_state = None
    inactive_reason = "unsupported-fence-lines"
    def excluded(reason):
        if scope_events is not None:
            scope_events[reason] += 1
    def abandoned():
        excluded("unclosed-powershell-data" if ps_end else "abandoned-continuations")
        if detector_mode:
            # Preserve the physical start, never route or expose a partial argv.
            record = (first, None, []) if with_origins else (first, None)
            if with_literals:record=(*record,frozenset())
            label = "unclosed-powershell-data" if ps_end else kind
            yield (*record,label) if with_language else record
    origins, pending_size = [], 0
    for lineno, line in enumerate(text.splitlines(), 1):
        original = line
        quote_depth = 0
        while quote_depth<MAX_CONTAINER_DEPTH and (prefix := QUOTE_PREFIX.match(line)):
            quote_depth += 1
            line = line[prefix.end():]
        if quote_depth==MAX_CONTAINER_DEPTH and QUOTE_PREFIX.match(line):
            if fence:
                if pending or ps_end:yield from abandoned()
                ps_end=None
                active=False;pending=[];origins=[];pending_size=0
                inactive_reason="suppressed-shell-lines"
            continue
        if fence and quote_depth > fence_depth:
            # Additional > characters inside a fence are literal code.
            line = original
            for _ in range(fence_depth):
                line = line[QUOTE_PREFIX.match(line).end():]
        if fence and (quote_depth < fence_depth or (fence_list_indent and line.strip() and len(line)-len(line.lstrip(" "))<fence_list_indent)):
            # Leaving a blockquote or list item also ends its fence.
            if pending or ps_end:yield from abandoned()
            if fence_events is not None:fence_events("close",lineno,"")
            fence, pending = "", []
            origins,pending_size = [],0
            heredoc = None
            ps_end=None
        if fence and fence_list_indent:
            line=line[fence_list_indent:] if line.strip() else ''
        if not fence:
            if quote_depth!=list_quote_depth:
                list_indents=[];list_quote_depth=quote_depth
            # Most non-code document lines are plain unindented prose.
            if opaque_end is None and line and line[0] not in " \t`~<{=!? -+*0123456789":
                list_indents.clear()
                continue
            leading=len(line)-len(line.lstrip(' '))
            if opaque_end is not None:
                if quote_depth<opaque_depth or (opaque_indent and line.strip() and leading<opaque_indent):
                    opaque_end=None
                else:
                    if opaque_end.search(line):opaque_end=None
                    continue
            if line.strip():
                while list_indents and leading<list_indents[-1]:list_indents.pop()
            # Ordinary prose outside a list cannot open any supported
            # explicit container. Avoid further regex work on that hot path.
            if not list_indents and (leading>3 or line[leading:leading+1] not in {'`','~','<','{','=','!','?','-','+','*','0','1','2','3','4','5','6','7','8','9'}):
                continue
            container=list_indents[-1] if list_indents else 0
            relative=line[container:] if list_indents and leading>=container else line
            line=relative
            while len(list_indents)<MAX_CONTAINER_DEPTH and (marker:=LIST_MARKER.match(line)):
                container+=marker.end();list_indents.append(container)
                line=line[marker.end():]
            if len(list_indents)==MAX_CONTAINER_DEPTH and LIST_MARKER.match(line):
                continue
            if MKDOCS_CONTAINER.fullmatch(line):
                if len(list_indents)<MAX_CONTAINER_DEPTH:list_indents.append(container+len(line)-len(line.lstrip(' '))+4)
                continue
            # Explicit block comments and raw HTML/MDX regions are not shell
            # examples. Do not treat syntax inside active code fences as HTML.
            stripped=line.lstrip(' ')
            if len(line)-len(stripped)<=3:
                end=None
                if stripped.startswith('<!--'):
                    # Standalone top-level target metadata shares the existing
                    # fence/HTML/list/quote boundaries; never inspect a code or
                    # raw-content region as a directive.
                    if target_events is not None and not quote_depth and not container and line==original and re.match(r"<!-- docflags:target(?:[ \t]|-->|$)",stripped):
                        target_events(lineno,stripped)
                    end=re.compile(r'-->')
                elif stripped.startswith('{/*'):end=re.compile(r'\*/\}')
                elif (raw:=HTML_RAW.match(stripped)):
                    end=re.compile(r'</'+raw.group(1)+r'\s*>',re.I)
                if end is not None:
                    if not end.search(stripped):opaque_end=end;opaque_depth=quote_depth;opaque_indent=container
                    continue
        m = FENCE.match(line)
        if fence:
            if m and m[1][0] == fence[0] and len(m[1]) >= len(fence) and not m[2].strip():
                if pending or ps_end:yield from abandoned()
                if fence_events is not None:fence_events("close",lineno,"")
                fence, pending = "", []
                origins,pending_size = [],0
                heredoc = None
                ps_end=None
                continue
        elif m:
            if m[1][0]==chr(96) and chr(96) in m[2]:
                continue
            fence = m[1]
            heredoc = None
            ps_end=None
            fence_depth = quote_depth
            fence_list_indent = list_indents[-1] if list_indents else 0
            info = m[2].strip().lower().split()
            kind = info[0] if info else ""
            transcript = kind in TRANSCRIPT_LANGUAGES or (kind in SHELL and "docflags-transcript" in info[1:])
            transcript_conflict = transcript and "docflags-commands" in info[1:]
            if transcript:kind = "console"
            prompt_only = prompted_fences and kind in {"", "text", "plaintext"}
            powershell=kind in POWERSHELL_LANGUAGES
            if fence_events is not None:
                # Only a top-level explicit shell fence can introduce a local
                # version target. Every open/close still resets local state.
                fence_events("open",lineno,m[2].strip() if not fence_depth and not fence_list_indent and (kind in SHELL or powershell or kind in ALT_SHELL_LANGUAGES) else "")
            active = not transcript_conflict and (kind in SHELL or powershell or prompt_only or (structured and kind in ALT_SHELL_LANGUAGES))
            inactive_reason = "unsupported-fence-lines"
            console = prompt_only or kind in {"powershell-session","pwsh-session"} or (kind in {"console", "shell-session"} and "docflags-commands" not in info[1:])
            literal_state = frozenset() if with_literals and structured and not console and kind in {"bash", "sh", "shell", "azurecli", "azurecli-interactive"} else None
            continue
        else:
            continue
        if not active:
            if line.strip():excluded(inactive_reason)
            continue
        if powershell and ps_end is not None:
            if line.strip():excluded("multiline-data-lines")
            if ps_end=="#>" and "#>" in line:
                offset=line.index("#>")+2
                ps_end=None
                if not line[offset:].strip():continue
                line=" "*offset+line[offset:]
            else:
                if ps_end!="#>" and line.rstrip()==ps_end:ps_end=None
                continue
        if heredoc is not None:
            if line.strip():excluded("multiline-data-lines")
            delimiter, strip_tabs = heredoc
            if (line.lstrip("\t") if strip_tabs else line) == delimiter:
                heredoc = None
            continue
        base_col = len(original)-len(line)+1
        cmd = line
        if not pending:
            prompt = cmd.lstrip(" \t")
            if powershell:
                from docflags_powershell import PROMPT
                match=PROMPT.match(prompt)
                if console and not match:
                    if prompt:excluded("console-output-lines")
                    continue
                if match:
                    base_col+=len(cmd)-len(prompt)+match.end();cmd=prompt[match.end():]
            elif kind not in ALT_SHELL_LANGUAGES:
                if console and not prompt.startswith("$ "):
                    if prompt:excluded("console-output-lines")
                    continue
                if prompt.startswith("$ "):
                    literal_state = None
                    base_col += len(cmd)-len(prompt)+2
                    cmd = prompt[2:]
            first = lineno
        # Bound both content and physical-location accumulators before the
        # lexer runs; an overlong input cannot create millions of pending rows.
        if pending_size+len(cmd)>MAX_LOGICAL_LINE or len(pending)>=MAX_CONTINUATIONS:
            record=(first,'',[]) if with_origins else (first,'')
            if with_literals:record=(*record,frozenset())
            yield (*record,kind) if with_language else record
            active=False;pending=[];origins=[];pending_size=0
            inactive_reason="suppressed-shell-lines"
            excluded("logical-limit-events")
            continue
        if detector_mode and not pending:
            # Only standalone layout is inert. A blank prompt, a continuation
            # body or an unsupported parse can still require evidence.
            if not prompt:
                continue
            if (kind in SHELL or powershell) and prompt.startswith("#") and "\0" not in prompt:
                if not powershell or not prompt.lower().startswith("#requires"):
                    continue
        if kind in ALT_SHELL_LANGUAGES:
            from docflags_alt_shells import comment,multiline_boundary
            if comment(cmd,kind):
                excluded('alternate-shell-comment-lines');continue
            record=(lineno,cmd,[(0,lineno,base_col)]) if with_origins else (lineno,cmd)
            if with_literals:record=(*record,frozenset())
            yield (*record,kind) if with_language else record
            if multiline_boundary(cmd,kind):
                active=False;inactive_reason='suppressed-alternate-shell-lines'
            continue
        if powershell:
            if pending and console and (continuation:=re.match(r"^ *>>[ \t]+",cmd)):
                base_col+=continuation.end();cmd=cmd[continuation.end():]
            from docflags_powershell import here_terminator,leading_comments,may_open_multiline_data as ps_multiline,continues as ps_continues
            if not pending and cmd.lstrip().startswith('<#'):
                cmd=leading_comments(cmd)
                if cmd is None or not cmd.strip():
                    excluded('multiline-data-lines')
                    if cmd is None:ps_end='#>'
                    continue
            logical=''.join([*pending,cmd])
            if terminator:=here_terminator(logical):
                excluded('multiline-data-lines')
                ps_end=terminator;pending=[];origins=[];pending_size=0;continue
            if with_origins:origins.append((pending_size,lineno,base_col))
            if cmd.endswith("`") and ps_continues(logical):
                pending.append(cmd+'\n');pending_size+=len(cmd)+1;continue
            record=(first,logical,origins) if with_origins else (first,logical)
            if with_literals:record=(*record,frozenset())
            yield (*record,kind) if with_language else record
            if ps_multiline(logical):
                active=False
                inactive_reason="suppressed-shell-lines"
        elif structured:
            if with_origins:
                origins.append((pending_size,lineno,base_col))
            if cmd.endswith(chr(92)) and bash_continues("".join([*pending,cmd])):
                pending.append(cmd + "\n")
                pending_size += len(cmd)+1
                continue
            logical = "".join([*pending, cmd])
            record=(first,logical,origins) if with_origins else (first,logical)
            if with_literals:
                literal_state, names = leading_literal_names(logical,literal_state)
                record=(*record,names)
            yield (*record,kind) if with_language else record
            heredoc = literal_heredoc(logical)
            if heredoc is None and may_open_multiline_data(logical):
                active = False
                inactive_reason="suppressed-shell-lines"
        else:
            if cmd.endswith(chr(92)) and bash_continues("".join([*pending,cmd])):
                pending.append(cmd[:-1]);pending_size+=len(cmd)
                continue
            logical = "".join([*pending, cmd])
            yield (first,logical,kind) if with_language else (first,logical)
            # The conservative tokenizer also must not mistake heredoc bodies
            # or multiline quoted text for independent shell examples.
            heredoc = literal_heredoc(logical)
            if heredoc is None and may_open_multiline_data(logical):
                active = False
                inactive_reason="suppressed-shell-lines"
        pending = []
        origins,pending_size=[],0

    if pending or ps_end:yield from abandoned()

def tokenize(line, *, reasons=None):
    # Skip expansions and shell control syntax rather than guessing their meaning.
    def reject(reason):
        if reasons is not None:
            reasons.append(reason)
        return []
    if len(line)>16_384 or "\0" in line or "\r" in line:
        return reject("input-limit-or-control-character")
    if "$" in line or chr(96) in line:
        return reject("conservative-expansion-marker")
    parser = shlex.shlex(line, posix=True, punctuation_chars=True)
    parser.whitespace_split = True
    try:
        tokens = list(parser)
    except ValueError:
        return reject("malformed-quoting-or-escape")
    return reject("unsupported-shell-operator") if any(re.fullmatch(r"[();<>|&]+", t) for t in tokens) else tokens


def normalize_catalog(catalog_file):
    from docflags_io import read_text, MAX_CATALOG_BYTES, MAX_HELP_BYTES, reject_duplicate_keys
    catalog = json.loads(read_text(catalog_file, MAX_CATALOG_BYTES), object_pairs_hook=reject_duplicate_keys)
    if isinstance(catalog,dict) and catalog.get("schema") == "docflags-dotnet-source-catalog/v1":
        from docflags_dotnet import load_verified
        return load_verified(catalog_file,catalog)
    if isinstance(catalog,dict) and catalog.get("schema") == "docflags-yargs-source-catalog/v1":
        from docflags_yargs import load_verified
        return load_verified(catalog_file,catalog)
    if isinstance(catalog,dict) and catalog.get("schema") == "docflags-java-source-catalog/v1":
        from docflags_picocli import load_verified
        return load_verified(catalog_file,catalog)
    if isinstance(catalog,dict) and catalog.get("schema") == "docflags-rust-source-catalog/v1":
        from docflags_clap import load_verified
        return load_verified(catalog_file,catalog)
    if isinstance(catalog,dict) and catalog.get("schema") == "docflags-javascript-source-catalog/v1":
        from docflags_commander import load_verified
        return load_verified(catalog_file,catalog)
    if isinstance(catalog,dict) and catalog.get("schema") == "docflags-go-source-catalog/v1":
        from docflags_cobra import load_verified
        return load_verified(catalog_file,catalog)
    if isinstance(catalog,dict) and catalog.get("schema") == "docflags-python-source-catalog/v1":
        from docflags_source_catalog import load_verified
        return load_verified(catalog_file,catalog)
    if isinstance(catalog, dict) and (catalog.get("schema") == "docflags-help-catalog/v1"
            or isinstance(catalog.get("commands"), dict)):
        from docflags_catalog import parse_manifest

        return parse_manifest(catalog_file, catalog, parse_help)
    if not isinstance(catalog, dict) or not catalog:
        raise ValueError("catalog must be a non-empty JSON object")
    result = {}
    for command, path in catalog.items():
        key = tuple(command.split())
        if not key or not isinstance(path, str):
            raise ValueError("catalog values must be help file paths")
        try:
            result[key] = parse_help(read_text(catalog_file.parent / path, MAX_HELP_BYTES))
        except (OSError, ValueError) as err:
            raise ValueError(f"{command}: {err}") from err
    return result


def flag_polarity(name):
    """Distinguish common semantic prefixes before offering typo suggestions."""
    return next((prefix for prefix in ("no-", "enable-", "disable-")
                 if name.startswith(prefix)), "")


class ScanPlan:
    """Derived immutable-for-the-scan catalog metadata, built once per audit."""
    def __init__(self,specs,shell_mode):
        if shell_mode not in {'conservative','structured','usage'}:
            raise ValueError(f'unknown shell mode: {shell_mode}')
        self.specs=specs;self.shell_mode=shell_mode
        self.owners=getattr(specs,'owners',{})
        lengths={}
        for key in specs:
            if key:lengths.setdefault(key[0],set()).add(len(key))
        self.lengths={root:sorted(ns,reverse=True) for root,ns in lengths.items()}
        self.source_contract_roots=frozenset(key[0] for key,flags in specs.items() if len(key)==1 and hasattr(flags,"argparse_contract"))
        self.single_long={key for key,flags in specs.items() if self.owners.get(key,'').startswith(('terraform-','go-'))
                          or (key not in self.owners and any(SINGLE_LONG.fullmatch(f) for f in flags))}
        self.terraform_prefix=shell_mode=='structured' and any(v.startswith('terraform-') for v in self.owners.values())
        self.aws_rst_examples=shell_mode=='structured' and any(v.startswith('awscli-') for v in self.owners.values())
        self.buildx_forwarding = (shell_mode == 'structured'
            and self.owners.get(('docker','buildx','build')) == 'buildx-0.39.1'
            and any(v == 'docker-27.5.1' for v in self.owners.values()))
        if shell_mode=='structured':
            from docflags_routes import route_index
            self.routing=route_index(specs)
        else:self.routing={}
    def lookup(self,tokens):
        if not tokens:return None
        for length in self.lengths.get(tokens[0],()):
            if length<=len(tokens) and (key:=tuple(tokens[:length])) in self.specs:return key
        return None


def compile_scan(specs,shell_mode):
    return ScanPlan(specs,shell_mode)


def _scan_plan(specs,shell_mode,scan_plan):
    if scan_plan is None:return compile_scan(specs,shell_mode)
    if scan_plan.specs is not specs or scan_plan.shell_mode!=shell_mode:
        raise ValueError('scan plan must match the current catalog and parser mode')
    return scan_plan


def route_record(tokens, plan, *, structured=False):
    """Route one already-tokenized literal record using exactly one catalog plan."""
    # Terraform consumes one literal attached working-directory option
    # before its subcommand; never treat it as a leaf flag.
    if (plan.terraform_prefix and len(tokens)>2 and tokens[0]=="terraform"
            and tokens[1].startswith("-chdir=") and len(tokens[1])>7):
        candidate = tokens[:1]+tokens[2:]
        routed = plan.lookup(candidate)
        if routed is not None and plan.owners.get(routed, "").startswith("terraform-"):
            tokens = candidate
    key=plan.lookup(tokens)
    if structured and tokens and tokens[0] in plan.lengths:
        tokens, key = route_words(tokens, plan.routing, key)
    if key and plan.owners.get(key) == 'azure-cli-2.94.1':
        from docflags_presets import AZURE_GROUP_HELP
        if ' '.join(key) in AZURE_GROUP_HELP and list(tokens[len(key):]) not in [['-h'],['--help']]:
            # Native group help accepts unknown flags when -h is present;
            # no complete parser contract is claimed beyond the exact call.
            key = None
    if key == ("git", "bisect") and plan.owners.get(key) == "git-2.56.1" and len(tokens) > 2 and not tokens[2].startswith("-"):
        # State names may be configured dynamically; opaque commands
        # (including visualize/view) are not checked by the root.
        key = None
    return tokens,key


class ContractWords(list):
    """Retain original POSIX argv for source contracts even if routing drops parent flags."""
    def __init__(self,routed,original):
        super().__init__(routed)
        self.original=original


def route_for_language(tokens,plan,language,*,structured=True):
    """Apply the same shell-specific catalog constraints for an isolated plan."""
    if (structured and language in POWERSHELL_LANGUAGES and tokens and str(tokens[0]).casefold()=='move-item'
            and plan.owners.get(('Move-Item',))=='powershell-windows-7.6.11'):
        tokens=['Move-Item',*tokens[1:]]
    tokens,key=route_record(tokens,plan,structured=structured)
    if plan.owners.get(key)=='powershell-windows-7.6.11' and (not structured or language not in POWERSHELL_LANGUAGES):key=None
    if plan.owners.get(key)=='curl-windows-8.21.0' and (not structured or language not in POWERSHELL_LANGUAGES|{'cmd','batch','bat'}):key=None
    if plan.owners.get(key)=='choco-windows-2.8.0' and (not structured or language not in POWERSHELL_LANGUAGES|{'cmd','batch','bat'} or len(tokens)!=3 or not (tokens[2]=='--help' or re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,99}',tokens[2]))):key=None
    if plan.owners.get(key)=="bash-5.2.37" and language not in BASH_CATALOG_LANGUAGES:key=None
    return tokens,key


def command_records(text, specs, *, shell_mode="conservative", document_format="markdown", prompted_fences=False, quoted_variables=False, scan_plan=None, with_diagnostics=False, scope_events=None, target_events=None, fence_events=None, with_prefix_evidence=False, with_route_context=False, detector_mode=False):
    """Yield (line, words, catalog key); empty words mark unsupported input.

    Audit callers may request a fourth field with a bounded reason code.
    No token content is copied into the reason.
    """
    from docflags_io import validate_document_shape
    validate_document_shape(text)
    plan=_scan_plan(specs,shell_mode,scan_plan)
    if quoted_variables and shell_mode != "structured":
        raise ValueError("quoted variables require structured shell mode")
    if shell_mode == "structured":
        from docflags_shell import command_segments
    from docflags_documents import document_shell_lines
    structured = shell_mode == "structured"
    usage = shell_mode == "usage"
    if usage and document_format in {"dockerfile","github-workflow"}:
        if scope_events is not None:scope_events["usage-excluded-file-formats"]+=1
        return
    if (with_prefix_evidence or with_route_context) and not with_diagnostics:raise ValueError("prefix/route evidence requires diagnostics")
    def describe(lineno, tokens, key, reason=None,evidence=(),route_context=None):
        if not with_diagnostics:
            return lineno, tokens, key
        if key is not None:
            reason = None
        elif tokens:
            from docflags_shell import OPAQUE
            reason = ("opaque-executable" if OPAQUE in tokens[0] else
                      "unmatched-command-prefix" if tokens[0] in plan.lengths else "uncatalogued-executable")
        else:
            reason = reason or "empty-or-unparsed-record"
        row=(lineno,tokens,key,reason)
        if with_prefix_evidence:row=(*row,evidence)
        return (*row,route_context or {}) if with_route_context else row

    home_path_roots={key[0] for key,owner in plan.owners.items() if owner in {"coreutils-9.7","kustomize-5.4.2"}} if structured else ()
    reader = shell_lines
    if detector_mode:
        from functools import partial
        reader = partial(shell_lines, detector_mode=True)
    for record in document_shell_lines(text, document_format, structured or usage, reader, prompted_fences, structured or usage, with_language=True, with_literals=structured, scope_events=scope_events, aws_rst_examples=plan.aws_rst_examples, target_events=target_events, fence_events=fence_events):
        lineno, line = record[:2]
        if line is None:
            reason="unclosed-powershell-data" if record[-1]=="unclosed-powershell-data" else "abandoned-continuation"
            yield describe(lineno, [], None, reason)
            continue
        if usage:
            from docflags_shell import usage_words
            # This mode is dedicated to explicitly labelled shell templates,
            # never PowerShell, console sessions, or prompted output.
            if record[-1] not in SHELL or record[-1] in {"console", "shell-session"}:
                if scope_events is not None:scope_events["usage-excluded-records"] += 1
                continue
            prefix, options = usage_words(line, record[2])
            key = tuple(prefix)
            if plan.owners.get(key)=="bash-5.2.37" and record[-1] not in BASH_CATALOG_LANGUAGES:key=None
            if plan.owners.get(key) in {'curl-windows-8.21.0','powershell-windows-7.6.11','choco-windows-2.8.0'}:key=None
            if key and plan.owners.get(key)=='azure-cli-2.94.1':
                from docflags_presets import AZURE_GROUP_HELP
                if ' '.join(key) in AZURE_GROUP_HELP:key=None
            yield describe(lineno, prefix + options, key if key in specs else None, "not-supported-usage-template")
            continue
        reasons = [] if with_diagnostics else None
        if record[-1]=='dockerfile-exec':
            from docflags_dockerfile import exec_tokens
            segments=[exec_tokens(line,positions=structured,origins=record[2] if structured else None,reasons=reasons)]
        elif record[-1].startswith(('dockerfile-','workflow-')):
            segments=[[]]
            if reasons is not None:reasons.append(record[-1])
        elif record[-1] in ALT_SHELL_LANGUAGES:
            from docflags_alt_shells import tokens as alt_tokens
            segments=[alt_tokens(line,record[-1],positions=structured,origins=record[2] if structured else None,reasons=reasons)]
        elif record[-1] in POWERSHELL_LANGUAGES:
            from docflags_powershell import tokens as ps_tokens
            segments=[ps_tokens(line,positions=structured,origins=record[2] if structured else None, reasons=reasons)]
        else:
            segments = command_segments(line, quoted_variables=quoted_variables, literal_variables=record[-2], positions=True, origins=record[2], reasons=reasons,locate_roots=plan.source_contract_roots,home_path_roots=home_path_roots,allow_home_pipeline=with_prefix_evidence) if structured else [tokenize(line, reasons=reasons)]
        recovered_for_plan=False
        if structured and not quoted_variables and not segments and record[-1] in SHELL:
            from docflags_shell import verified_quoted_values
            recovered=verified_quoted_values(line,specs,plan,origins=record[2])
            if recovered is not None:
                segments=[recovered];recovered_for_plan=True
                if reasons is not None:reasons[:]=[None]
        if record[-1]=="aws-rst-example" and (len(segments)>1 or (segments and segments[0] and segments[0][0]!="aws")):
            yield describe(lineno, [], None, "unsupported-aws-rst-compound")
            continue
        raw_segments=segments
        if plan.buildx_forwarding and record[-1] in SHELL and len(segments) == 1:
            # Exact Docker 27.5.1 + Buildx 0.39.1 native help-only evidence.
            # Do not infer the environment or rewrite an unqualified alias.
            candidate = re.match(r"^[ \t]*DOCKER_BUILDKIT=1[ \t]+docker[ \t]+(build|image[ \t]+build|builder[ \t]+build)(?=[ \t]|$)", line)
            if candidate:
                prefix = ['docker', *candidate[1].split()]
                if list(segments[0][:len(prefix)]) == prefix:
                    segments = [['docker','buildx','build',*segments[0][len(prefix):]]]
        for index, tokens in enumerate(segments or [[]]):
            original=tokens
            tokens,key=route_for_language(tokens,plan,record[-1],structured=structured)
            if structured and record[-1] in SHELL and original and (not specs or
                    hasattr(specs.get((original[0],)),"argparse_contract") or hasattr(specs.get(key),"enum_contract")):
                tokens=ContractWords(tokens,original)
            reason=reasons[index] if reasons and index<len(reasons) else None
            evidence=()
            if with_prefix_evidence and not tokens and record[-1] in SHELL and reason in {"unresolved-expansion","unsupported-glob-or-tilde-marker","unsupported-shell-operator"}:
                from docflags_shell import leading_command_evidence,literal_docker_prefix_before_opaque
                evidence=literal_docker_prefix_before_opaque(line,origins=record[2]) or leading_command_evidence(line)
            context=({"words":raw_segments[index] if index<len(raw_segments) else [],
                     "language":record[-1],"recovered_for_plan":recovered_for_plan,
                     # Local dependency shims require a literal, unwrapped path
                     # at the start of one simple shell record.
                     "literal_local_lock_path":len(raw_segments)==1 and bool(re.match(
                        r"^[ \t]*(?:\./)?node_modules/\.bin/(?:npm|pnpm)(?=[ \t]|$)",line)),
                     "literal_locked_wrapper":len(raw_segments)==1 and bool(re.match(
                        r"^[ \t]*(?:pnpm[ \t]+exec[ \t]+(?:--[ \t]+)?(?:npm|pnpm)|"
                        r"uv[ \t]+run[ \t]+(?:--locked(?:[ \t]+--exact)?|--exact[ \t]+--locked)"
                        r"[ \t]+(?:--[ \t]+)?(?:uv|pip))(?=[ \t]|$)",line))}
                     if with_route_context else None)
            yield describe(lineno,tokens,key,reason,evidence,context)


def source_lint(text, specs, *, shell_mode="conservative", records=None, strict_options=False, document_format="markdown", prompted_fences=False, quoted_variables=False, scan_plan=None, on_check_status=None, on_check_record=None):
    if shell_mode == "structured":
        from docflags_shell import short_cluster, conditional_short_cluster
    from docflags_shell import OPAQUE
    from docflags_guidance import lookup as get_guidance
    plan = _scan_plan(specs,shell_mode,scan_plan)
    owners = plan.owners
    single_long = plan.single_long

    findings, matched = [], 0
    if records is None:
        records = command_records(text, specs, shell_mode=shell_mode, document_format=document_format, prompted_fences=prompted_fences, quoted_variables=quoted_variables, scan_plan=plan)
    for lineno, tokens, key in records:
        if key is None:
            continue
        if owners.get(key)=='azure-cli-2.94.1' and len(key)==2:
            from docflags_presets import AZURE_GROUP_HELP
            if ' '.join(key) in AZURE_GROUP_HELP and (shell_mode=='usage' or list(tokens[len(key):]) not in [['-h'],['--help']]):
                continue
        flags = specs[key]
        if owners.get(key)=='choco-windows-2.8.0':
            if len(tokens)!=3 or not (tokens[2]=='--help' or re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,99}',tokens[2])):continue
            matched+=1
            status='early-exit-option' if tokens[2]=='--help' else 'positional-payload-boundary'
            if on_check_status is not None:on_check_status(lineno,status)
            if on_check_record is not None:on_check_record(key,status,0)
            continue
        if owners.get(key)=='powershell-windows-7.6.11':
            from docflags_powershell import filesystem_move_item
            status,bad=filesystem_move_item(tokens,flags)
            matched+=1
            if bad is not None:
                findings.append({'line':lineno,'command':'Move-Item','flag':str(bad),'suggestion':None,'kind':'unknown-option',**getattr(bad,'location',{})})
            if on_check_status is not None:on_check_status(lineno,status)
            if on_check_record is not None:on_check_record(key,status,int(bad is not None))
            continue
        git_revision = owners.get(key) == "git-2.56.1" and key in {
            ("git","log"), ("git","show"), ("git","diff"), ("git","rev-list"),
            ("git","stash","list"), ("git","stash","show"), ("git","reflog"), ("git","reflog","show")}
        git_shell_wrapper = owners.get(key) == "git-2.56.1" and key[:2] == ("git", "submodule") and key[-1] != "absorbgitdirs"
        git_legacy_config = owners.get(key) == "git-2.56.1" and key == ("git", "config")
        git_bisect = owners.get(key) == "git-2.56.1" and key[:2] == ("git", "bisect")
        git_update_index = owners.get(key) == "git-2.56.1" and key == ("git", "update-index")
        git_inventory = owners.get(key) == "git-2.56.1" and " ".join(key) in GIT_INVENTORY_PRESET["commands"]
        git_no_index = False
        if git_revision and key == ("git","diff") and shell_mode != "usage":
            # Git chooses the no-index parser only when the literal switch
            # precedes its first non-option word (builtin/diff.c).
            for initial in tokens[len(key):]:
                if initial == "--" or not initial.startswith("-"):
                    break
                if initial == "--no-index":
                    git_no_index = True
                    break
            if git_no_index:
                flags = {name:flags[name] for name in GIT_REVISION_NO_INDEX if name in flags}
            else:
                # Normal git diff does not dispatch internal --help-all.
                flags = {name:spec for name,spec in flags.items() if name != "--help-all"}
        stash_show = git_revision and key == ("git","stash","show")
        optional_shorts = GIT_STASH_SHOW_ATTACHED_SHORTS if stash_show else GIT_REVISION_SHORT_OPTIONAL if git_revision else GIT_INVENTORY_OPTIONAL_SHORTS.get(" ".join(key), ()) if git_inventory else ()
        go_flags = owners.get(key, "").startswith("go-")
        curl_flags = owners.get(key) in {"curl-8.14.1", "curl-windows-8.21.0"}
        coreutils_flags = owners.get(key) == "coreutils-9.7"
        python_venv = owners.get(key) == "python-3.13.5"
        procps = owners.get(key) == "procps-4.0.4"
        bash_builtin = owners.get(key) == "bash-5.2.37"
        dpkg_flags = owners.get(key) == "dpkg-1.22.22"
        if dpkg_flags and key==("dpkg",):
            dpkg_backend_flags=set(specs.get(("dpkg-deb",),{}))|set(specs.get(("dpkg-query",),{}))
        if coreutils_flags:
            from docflags_coreutils_presets import COREUTILS_PRESETS
            coreutils_optional = COREUTILS_PRESETS["coreutils-9.7"]["optional_attached"][" ".join(key)]
        npm_flags = owners.get(key, "").startswith("npm-")
        pnpm12_flags = owners.get(key, "").startswith("pnpm-12.")
        if npm_flags:
            from docflags_npm_presets import NPM_REJECTED_SINGLE_HYPHEN
        matched += 1
        before_findings = len(findings)
        contract_partial=False
        if strict_options and isinstance(tokens,ContractWords):
            from docflags_contracts import argparse_contracts, native_enum_choices
            if hasattr(flags,"enum_contract"):
                outcome,item=native_enum_choices(lineno,tokens,key,flags)
            else:outcome,item=argparse_contracts(lineno,tokens.original,specs)
            if outcome=="contract-abstained":contract_partial=True
            elif outcome:
                if item:findings.append(item)
                if on_check_status is not None:on_check_status(lineno,outcome)
                if on_check_record is not None:on_check_record(key,outcome,len(findings)-before_findings)
                continue
        python_possible_help=False
        if python_venv and shell_mode!="usage":
            for value in tokens[len(key):]:
                if value=="--":break
                if value=="--help" or re.fullmatch(r"-h+",value):
                    python_possible_help=True;break
        status = "scanned-to-parser-end"
        args = iter(tokens[len(key):])
        bisect_run_first = True
        def strict_finding(name, kind, token, extra=None):
            location = dict(getattr(token,"location",{}))
            if name != token.partition("=")[0]:location.pop("end_column",None)
            findings.append({"line": lineno, "command": " ".join(key),
                             "flag": name, "suggestion": None, "kind": kind, **location, **(extra or {})})
        for token in args:
            if token == "--" or ((git_revision or git_inventory) and shell_mode != "usage" and token == "--end-of-options"):
                status = "explicit-end-of-options"
                break
            name, sep, _ = token.partition("=")
            if shell_mode!="usage":
                if owners.get(key)=='azure-cli-2.94.1' and key and len(key)==2 and token in {'-h','--help'}:
                    from docflags_presets import AZURE_GROUP_HELP
                    if ' '.join(key) in AZURE_GROUP_HELP:
                        status='early-exit-option';break
                if bash_builtin and token=="--help":
                    status="early-exit-option";break
                if dpkg_flags:
                    if key==("dpkg",) and name not in flags and (name in dpkg_backend_flags or name.startswith(("--force-","--no-force-","--refuse-","--assert-","--validate-"))):
                        status="delegated-or-dynamic-option-unresolved";break
            if shell_mode != "usage" and not sep and ((python_venv and name in {"-h","--help"}) or (procps and name in {"-h","--help","-d","-V","--version"})):
                status="early-exit-option";break
            if coreutils_flags and shell_mode != "usage":
                if sep and name.startswith("--") and name in flags and not flags[name][1] and name not in coreutils_optional:
                    if strict_options:strict_finding(name,"invalid-option-syntax",token)
                    status="invalid-option-syntax";break
                if not sep and name in {"--help","--version"}:
                    status="early-exit-option";break
            if owners.get(key)=="curl-8.14.1" and shell_mode != "usage" and sep and name.startswith("--") and name in flags:
                strict_finding(name,"invalid-option-syntax",token,{"guidance":"curl long options take separate values, not an attached equals sign.","reference":"https://github.com/curl/curl/blob/fdb8a789d2b446b77bd7cdd2eff95f6cbc814cf4/src/tool_getparam.c"})
                status="invalid-option-syntax";break
            if curl_flags and shell_mode != "usage" and name in {"--help","-h","--manual","-M","--version","-V"}:
                status="early-exit-option";break
            if name in getattr(flags,"conditional_options",{}) or (shell_mode == "structured" and conditional_short_cluster(token, flags)):
                # Source-attested parsing does not prove availability or runtime semantics.
                # Do not infer the documentation environment or claim a clean parse.
                status = "conditional-option-unverified"
                break
            if git_bisect and key[-1] == "run":
                # Only the very first optional reset switch belongs to the
                # bisect parser. Everything else names an arbitrary command.
                if bisect_run_first and name == "--reset-when-found":
                    bisect_run_first = False
                    continue
                status = "positional-payload-boundary"
                break
            if git_update_index and shell_mode != "usage":
                if name in {"--stdin", "--index-info", "--unresolve", "--again", "-g"}:
                    # stdin/index-info must terminate; again/unresolve take
                    # the remainder as filenames, not update-index switches.
                    status = "positional-payload-boundary"
                    break
                if name == "--cacheinfo":
                    # The low-level parser consumes either one comma tuple
                    # or three separate words. Attached = syntax is forbidden.
                    first = None if sep else next(args, None)
                    if first is None:
                        status = "missing-terminal-value"
                        if strict_options:
                            strict_finding(name, "missing-option-value", token, {
                                "guidance": "Use a separate mode,object,path tuple or three separate arguments; --cacheinfo= is not accepted.",
                                "reference": "https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/update-index.c"})
                        break
                    if re.fullmatch(r"[0-7]+,(?:[0-9a-fA-F]{40}|[0-9a-fA-F]{64}),.+", first):
                        continue
                    if not re.fullmatch(r"[0-7]+", first):
                        status = "opaque-argument"
                        break
                    oid, path = next(args, None), next(args, None)
                    if oid is None or path is None:
                        status = "missing-terminal-value"
                        if strict_options:strict_finding(name, "missing-option-value", token)
                        break
                    if not re.fullmatch(r"[0-9a-fA-F]{40}|[0-9a-fA-F]{64}", oid):
                        status = "opaque-argument"
                        break
                    continue

            # Opaque quoted variables can be consumed as a known option value,
            # but an unknown option name or positional word can change arity.
            if pnpm12_flags and name.startswith("--config."):
                # Dotted configuration keys are deliberately opaque. The
                # native pre-parser may accept keys not yet implemented.
                status = "opaque-argument" if shell_mode != "usage" else "unresolved-usage-option"
                if shell_mode == "usage":
                    continue
                break
            if OPAQUE in name:
                status = "opaque-argument"
                break
            if git_revision and not git_no_index and re.fullmatch(r"-[0-9]+",token):
                # Git revision parser accepts -<count> as shorthand for -n.
                continue
            if name in flags:
                if stash_show and strict_options and shell_mode != "usage" and not sep and name in GIT_STASH_SHOW_REQUIRED_ATTACHED:
                    # stash show extracts non-dash words as stash references,
                    # so a required forwarded value must be attached.
                    syntax = name + ("=VALUE" if name.startswith("--") else "VALUE")
                    strict_finding(name, "missing-option-value", token, {
                        "guidance": f"Git stash show forwards only dash-prefixed arguments. Attach the required value as {syntax}; a separate word is interpreted as a stash reference.",
                        "reference": "https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/stash.c"})
                if shell_mode != "usage" and flags[name][1] and not sep:
                    value = next(args, None)
                    if value is None:
                        status = "missing-terminal-value"
                        if strict_options:strict_finding(name, "missing-option-value",token)
            elif npm_flags and name in NPM_REJECTED_SINGLE_HYPHEN:
                findings.append({"line": lineno, "command": " ".join(key), "flag": name,
                                 "suggestion": "-" + name if "-" + name in flags else None,
                                 **getattr(token,"location",{})})
                if shell_mode == "usage":
                    continue
                status = "unknown-option"
                break
            elif (npm_flags or owners.get(key, "").startswith("pnpm-11.")) and name.startswith("--no-no-"):
                base_name = name[2:]
                while base_name.startswith("no-"):
                    base_name = base_name[3:]
                if "--" + base_name not in flags:
                    findings.append({"line": lineno, "command": " ".join(key), "flag": name,
                                     "suggestion": None, **getattr(token,"location",{})})
                    if shell_mode != "usage":
                        status = "unknown-option"
                        break
            elif not git_shell_wrapper and not (git_bisect and len(key) == 3) and (getattr(flags,"allows_abbrev",False) or owners.get(key, "").startswith(("git-", "awscli-", "ansible-core-", "pnpm-11.", "azure-cli-", "coreutils-", "python-", "procps-"))) and LONG.fullmatch(name) and any(
                    flag.startswith(name) for flag in flags if flag.startswith("--")):
                # These pinned CLI parsers permit abbreviated long spellings.
                # Do not mistake a prefix for a stale flag; stop rather than
                # invent the resolved option or its argument arity.
                status = "abbreviated-option" if shell_mode != "usage" else "unresolved-usage-option"
                if shell_mode == "usage":
                    continue
                break
            elif python_venv and python_possible_help and token.startswith("-") and token!="-":
                # argparse may execute its help action before it reports
                # previously collected unknown options. Don't diagnose a
                # spelling that this exact invocation may never reject.
                status="early-parser-ambiguity";break
            elif LONG.fullmatch(name) or (curl_flags and re.fullmatch(r"--[A-Za-z0-9][A-Za-z0-9.-]*",name)) or (key in single_long and SINGLE_LONG.fullmatch(name)
                    and (go_flags or not (name[:2] in flags and (shell_mode != "structured" or short_cluster(token, flags, optional_shorts) is not None)))):
                positive = name.removeprefix("--no-")
                case_matches=[f for f in flags if f.casefold()==name.casefold() and f not in getattr(flags,"conditional_options",{})]
                if len(case_matches)==1:
                    suggestion=case_matches[0]
                elif (name.startswith("--no-") and "--"+positive in flags and not flags["--"+positive][1]
                      and ("--"+positive in getattr(flags,"booleans",())
                           or (owners.get(key,"").startswith("gh-") and key==("gh","ruleset","view") and positive=="parents"))):
                    suggestion = "--" + positive + "=false"
                else:
                    # Spelling similarity alone must not invert the requested behavior.
                    prefix = "--" if name.startswith("--") else "-"
                    polarity = flag_polarity(name[len(prefix):])
                    candidates = [flag[len(prefix):] for flag in flags if (LONG if prefix == "--" else SINGLE_LONG).fullmatch(flag)
                                  and flag_polarity(flag[len(prefix):]) == polarity and flag not in getattr(flags,"conditional_options",{})]
                    close = difflib.get_close_matches(name[len(prefix):], candidates, n=1, cutoff=.77)
                    suggestion = prefix + close[0] if close else None
                guidance = get_guidance(owners.get(key), key, name)
                if guidance:
                    suggestion = None  # semantic change needs human review
                findings.append({"line": lineno, "command": " ".join(key),
                                 "flag": name, "suggestion": suggestion, **getattr(token,"location",{}), **guidance})
                # Usage alternatives are independently declared, not arguments
                # of the preceding option. An unknown actual argument still
                # stops ordinary invocation analysis.
                if shell_mode == "usage":
                    continue
                status = "unknown-option"
                break
            elif token.startswith("-") and token != "-":
                # Unknown shorts may consume a following word; do not guess.
                consume = short_cluster(token, flags, optional_shorts) if shell_mode == "structured" and not go_flags else None
                if curl_flags and shell_mode == "structured":
                    from docflags_shell import curl_short_cluster
                    consume,early=curl_short_cluster(token,flags)
                    if early:status="early-exit-option";break
                if dpkg_flags and len(token)>2:
                    # Suite action dispatch and compact short forms are not a
                    # proven uniform getopt cluster grammar.
                    consume=None
                if git_shell_wrapper:
                    # Shell case arms accept only explicitly attached value
                    # aliases; unlike parse-options, they do not split clusters.
                    attached = GIT_SUBMODULE_ATTACHED_SHORTS.get(" ".join(key), ())
                    consume = False if len(token) > 2 and token[:2] in attached else None
                if git_update_index and shell_mode != "usage" and consume is not None and "g" in token[1:]:
                    status = "positional-payload-boundary"
                    break
                if consume is None:
                    # In strict mode only a literal single alphabetic short
                    # spelling is certain enough to report. Negative numbers,
                    # clusters of unknown arity and positional payloads aren't.
                    if strict_options and re.fullmatch(r"-[A-Za-z]", token) and not (owners.get(key)=="coreutils-9.7" and key==("chmod",) and token[1] in "rwxXstugoae"):
                        strict_finding(str(token), "unknown-short-option",token)
                    status = "unresolved-short-option" if shell_mode != "usage" else "unresolved-usage-option"
                    if shell_mode == "usage":
                        continue
                    break
                if consume and shell_mode != "usage":
                    value = next(args, None)
                    if value is None:
                        status = "missing-terminal-value"
                        if strict_options:strict_finding("-" + token[-1], "missing-option-value",token)
            elif getattr(flags,"source_parent",False) or git_shell_wrapper or git_legacy_config or git_bisect or (git_inventory and key == ("git", "for-each-repo")) or key in PAYLOAD_BOUNDARIES or procps or bash_builtin or dpkg_flags or key[0] == "terraform" or go_flags or (pnpm12_flags and key[1] in {"install-test", "it"}):
                # The first positional token is IMAGE/CONTAINER. All subsequent
                # tokens are part of the command inside the container.
                status = "positional-payload-boundary"
                break
        if contract_partial and (status=="scanned-to-parser-end" or
                (status=="explicit-end-of-options" and hasattr(flags,"argparse_contract"))):
            status="contract-abstained"
        if on_check_status is not None:
            on_check_status(lineno, status)
        if on_check_record is not None:
            on_check_record(key, status, len(findings) - before_findings)
    return findings, matched


def finding_message(item, *, short_label="flag"):
    kind = item.get("kind")
    if kind == "missing-option-value":
        text = f"{item['command']}: missing value for {item['flag']}"
    elif kind == "unknown-subcommand":
        text = f"{item['command']}: subcommand absent from verified parser"
    elif kind == "missing-subcommand":
        text = f"{item['command']}: required subcommand missing"
    elif kind == "missing-required-option":
        text = f"{item['command']}: required option {item['flag']} missing"
    elif kind == "conflicting-options":
        text = f"{item['command']}: {item['flag']} conflicts with {', '.join(item.get('related_options',[]))}"
    elif kind == "missing-required-option-group":
        text = f"{item['command']}: requires one of {', '.join(item.get('related_options',[]))}"
    elif kind == "invalid-option-syntax":
        text = f"{item['command']}: invalid option syntax for {item['flag']}"
    elif kind == "invalid-option-type":
        text = f"{item['command']}: value for {item['flag']} is not a valid {item.get('expected_type','number')}"
    elif kind == "invalid-option-value":
        text = f"{item['command']}: value for {item['flag']} is outside the verified choices"
    elif kind == "unknown-short-option":
        text = f"{item['command']}: short option {item['flag']} absent from captured help"
    else:
        text = f"{item['command']}: unknown {short_label} {item['flag']}"
    if item["suggestion"]:
        text += f" (possible fix: {item['suggestion']})"
    if item.get("guidance"):
        text += " — " + item["guidance"] + " Reference: " + item["reference"]
    return text


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    argv = list(argv)
    if argv == ["--version"]:
        print(f"docflags {__version__}")
        return 0
    if argv[:1] == ["review"]:
        from docflags_review import main as review_main
        return review_main(argv[1:])
    if argv[:1] == ["check"]:
        from docflags_config import check_main
        return check_main(argv[1:],main)
    if argv[:1] == ["source-catalog"]:
        from docflags_source_catalog import main as source_main
        return source_main(argv[1:])
    if argv[:1] in (["discover"], ["detect-commands"]):
        from docflags_discovery import main as discover_main
        return discover_main(argv[1:],detect=argv[0]=="detect-commands")
    if argv[:1] == ["suggest-presets"]:
        from docflags_suggest import main as suggest_main
        return suggest_main(argv[1:])
    if argv[:1] == ["codequality"]:
        from docflags_report import codequality_main
        return codequality_main(argv[1:])
    if argv[:1] == ["audit-targets"]:
        from docflags_target_audit import main as target_audit_main
        return target_audit_main(argv[1:])
    if argv[:1] == ["init-config"]:
        from docflags_config import init_main
        return init_main(argv[1:])
    if argv[:1] in (["compare-catalogs"], ["migrate"]):
        from docflags_migration import main as migration_main

        return migration_main(argv[1:], migration=argv[0] == "migrate")
    if argv[:1] == ["import-catalog"]:
        from docflags_catalog import import_catalog

        return import_catalog(argv[1:], parse_help)
    if argv[:1] == ["audit"]:
        from docflags_report import audit_main

        return audit_main(argv[1:], source_lint=source_lint, command_records=command_records,
                          normalize_catalog=normalize_catalog)
    if argv[:1] == ["init-catalog"]:
        from docflags_onboarding import init_catalog

        return init_catalog(argv[1:], parse_help)
    if argv == ["--mcp"]:
        try:
            from docflags_mcp import main as mcp_main
        except ModuleNotFoundError as err:
            if err.name != "mcp":
                raise
            print("docflags: MCP requires pip install 'docflags[mcp]'", file=sys.stderr)
            return 2
        return mcp_main()

    from docflags_presets import PRESETS, load_preset, preset_inventory

    cli = argparse.ArgumentParser(
        description=__doc__, epilog="Setup: docflags detect-commands --help; docflags discover --help; docflags source-catalog --help; docflags suggest-presets --help; docflags init-catalog --help; docflags import-catalog --help; docflags audit --help; docflags audit-targets --help; docflags codequality --help; docflags migrate --help; docflags compare-catalogs --help; docflags review --help"
    )
    catalog_choice = cli.add_mutually_exclusive_group(required=True)
    catalog_choice.add_argument("--catalog", type=Path, help="command -> captured help file (JSON)")
    catalog_choice.add_argument("--preset", choices=sorted(PRESETS), action="append",
                                help="versioned built-in catalog; repeat for distinct commands")
    catalog_choice.add_argument("--list-presets", action="store_true", help="show built-in command coverage")
    cli.add_argument("--preset-name", help="list only this exact preset (requires --list-presets)")
    cli.add_argument("--command-prefix", help="filter literal command prefixes (requires --list-presets)")
    cli.add_argument("--summary-only", action="store_true", help="omit detailed command lists and sources (requires --list-presets)")
    cli.add_argument("--shell-mode", choices=("conservative", "structured", "usage"), default="conservative",
                     help="structured: static simple shell commands; usage: bracketed option templates only")
    cli.add_argument("--format", choices=("text", "json", "github"), default="text")
    cli.add_argument("--coverage-diagnostics", action="store_true", help="include coverage diagnostics in single-file JSON output")
    cli.add_argument("--workspace-root", type=Path, help="confine documentation/catalog/help inputs to this workspace")
    cli.add_argument("--quoted-variables", action="store_true", help="structured mode: allow simple quoted variable values without expanding them")
    cli.add_argument("--prompted-fences", action="store_true", help="also inspect literal $ prompts in unlabelled or text Markdown fences")
    cli.add_argument("--strict-options", action="store_true", help="also flag missing terminal values, unknown single-letter short options and verified source or versioned contracts")
    cli.add_argument("--require-match", action="store_true", help="fail if no supported example matched")
    cli.add_argument("--include-format", choices=("rst", "asciidoc", "dockerfile", "github-workflow"), action="append", default=[], help="also discover this documentation format recursively")
    cli.add_argument("--recursive", action="store_true", help="discover Markdown in directory arguments")
    cli.add_argument("--exclude", action="append", default=[], metavar="GLOB",
                     help="exclude discovered entries by root-relative path or basename; repeatable")
    cli.add_argument("files", nargs="*", type=Path)
    args = cli.parse_args(argv)
    if args.quoted_variables and args.shell_mode != "structured":
        cli.error("--quoted-variables requires --shell-mode structured")
    if args.include_format and not args.recursive:
        cli.error("--include-format requires --recursive")
    if args.exclude and not args.recursive:
        cli.error("--exclude requires --recursive")
    if not args.list_presets and (args.preset_name is not None or args.command_prefix is not None or args.summary_only):
        cli.error("inventory filters require --list-presets")
    if args.coverage_diagnostics and (args.format != "json" or args.list_presets or args.recursive or len(args.files) != 1):
        cli.error("--coverage-diagnostics requires --format json and one explicit file")
    if args.list_presets:
        if args.files or args.recursive:
            cli.error("--list-presets does not accept files")
        try:
            inventory = list(preset_inventory(args.preset_name, args.command_prefix))
        except ValueError as exc:
            cli.error(str(exc))
        if args.format == "json":
            rows = []
            for name, metadata, commands in inventory:
                flags = load_preset(name)
                rows.append({"name": name, "commands": [] if args.summary_only else commands,
                             "command_count": len(commands),
                             "option_spelling_count": sum(len(flags[tuple(c.split())]) for c in commands),
                             "sources": {} if args.summary_only else {c: metadata['sources'][c] for c in commands}})
            print(json.dumps({"version": __version__, "presets": rows}, indent=2))
        else:
            for name, _, commands in inventory:
                print(f"{name}: {len(commands)} command prefixes" if args.summary_only else f"{name}: {', '.join(commands)}")
        return 0
    if not args.files:
        cli.error("the following arguments are required: files")
    findings, matched = [], 0
    extra = {}
    try:
        from docflags_onboarding import markdown_files, merge_presets
        from docflags_documents import format_for_path
        from docflags_io import DocumentBudget, validate_workspace, workspace_path
        workspace = validate_workspace(args.workspace_root, args.files, catalog=args.catalog) if args.workspace_root else None

        specs = merge_presets(args.preset, load_preset) if args.preset else normalize_catalog(args.catalog)
        scan_plan = compile_scan(specs,args.shell_mode)
        budget=DocumentBudget()

        for file in markdown_files(args.files, args.recursive, args.exclude, args.include_format):
            if workspace is not None:
                workspace_path(workspace,file,file=True)
            text = budget.read(file)
            options = dict(shell_mode=args.shell_mode, strict_options=args.strict_options,
                           document_format=format_for_path(file), prompted_fences=args.prompted_fences,
                           quoted_variables=args.quoted_variables, scan_plan=scan_plan)
            if args.coverage_diagnostics:
                from docflags_report import DEFINITION, inspect_document
                report = inspect_document(text, specs, source_lint_fn=source_lint,
                                          command_records_fn=command_records,budget=budget, **options)
                items, count = report["findings"], report["summary"]["checked"]
                extra = {"coverage": {**report["summary"], "definition": DEFINITION},
                         "coverage_diagnostics": report["coverage_diagnostics"]}
            else:
                def bounded_records():
                    record_options={k:v for k,v in options.items() if k!='strict_options'}
                    for record in command_records(text,specs,**record_options):
                        budget.observe_records();yield record
                items,count=source_lint(text,specs,records=bounded_records(),on_check_record=lambda _,status,n:budget.observe_findings(n),**options)
            matched += count
            findings += [{"file": str(file), **item} for item in items]
        if args.require_match and not matched:
            raise ValueError("no supported example matched the catalog")
    except (OSError, ValueError) as err:
        print(f"docflags: {err}", file=sys.stderr)
        return 2
    if args.format == "json":
        print(json.dumps({"matched_examples": matched, "findings": findings, **extra}, indent=2))
    elif args.format == "github":
        def escape(value, prop=False):
            value = value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
            return value.replace(":", "%3A").replace(",", "%2C") if prop else value

        for i in findings:
            location = escape(Path(i["file"]).as_posix(), prop=True)
            message = finding_message(i)
            pos = f"line={i.get('flag_line',i['line'])}"
            if i.get("column") is not None:pos += f",col={i['column']}"
            print(f"::error file={location},{pos}::{escape(message)}")
        print(f"DocFlags: {matched} example(s) checked; {len(findings)} finding(s).")
    else:
        for i in findings:
            print(f"{i['file']}:{i.get('flag_line',i['line'])}: {finding_message(i)}")
        print(f"DocFlags: {matched} example(s) checked; {len(findings)} finding(s).")
    return int(bool(findings))


if __name__ == "__main__":
    raise SystemExit(main())

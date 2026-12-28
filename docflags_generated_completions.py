"""Static extraction from generated Cobra Bash v1 and Zsh argument tables.

These are suggestion inventories, not evidence that a running parser accepts
an option. No shell is started, no helper functions or callbacks are invoked.
"""
import re
import shlex
from docflags_help import FlagSpecs

MAX_SCOPES = 128
MAX_OPTIONS = 8192
MAX_ROWS = 1024
FLAG = re.compile(r"--?[A-Za-z0-9?.][A-Za-z0-9_.?-]{0,63}\Z")
IDENT = re.compile(r"[A-Za-z][A-Za-z0-9_.-]{0,127}\Z")
ARRAYS = {"commands","command_aliases","flags","two_word_flags","local_nonpersistent_flags",
          "flags_with_completion","flags_completion","must_have_one_flag","must_have_one_noun","noun_aliases"}
APPEND = re.compile(r'([a-z_]+)\+=\("((?:[^"\\\r\n]|\\.)*)"\)\Z')
ALIAS = re.compile(r'aliashash\["([^"\\]+)"\]="([^"\\]+)"\Z')
ALIAS_IF = re.compile(r'if \[\[ -z "\$\{BASH_VERSION(?::-)?\}" \|\| "\$\{BASH_VERSINFO\[0\](?::-)?\}" -gt 3 \]\]; then\Z')


def _table_text(text):
    """Decode CRLF in suggestion tables only. Keep source bytes for provenance."""
    if "\r" not in text:
        return text
    normalized = text.replace("\r\n", "\n")
    return None if "\r" in normalized else normalized


def cobra_header(text,slug):
    return bool(re.match(r"^# bash completion for "+re.escape(slug)+r" +-\*- shell-script -\*-\s*\n",text))


def cobra_table(body,identifier):
    """Parse only the generated assignment-only table, not the preamble."""
    from docflags_discovery import safe_name
    lines=[line.strip() for line in body.splitlines() if line.strip()]
    if not lines or lines[0]!=f'last_command="{identifier}"' or len(lines)>MAX_ROWS:return None
    arrays={};aliases={};condition=False;disabled=False
    for line in lines[1:]:
        if line=="flag_parsing_disabled=1":disabled=True;continue
        if line=="has_completion_function=1":continue
        if ALIAS_IF.fullmatch(line):
            if condition:return None
            condition=True;continue
        if line=="fi":
            if not condition:return None
            condition=False;continue
        alias=ALIAS.fullmatch(line)
        if alias:
            if not condition or not all(safe_name(x) for x in alias.groups()) or alias[1] in aliases:return None
            aliases[alias[1]]=alias[2];continue
        reset=re.fullmatch(r"([a-z_]+)=\(\)",line)
        if reset:
            if condition or reset[1] not in ARRAYS or reset[1] in arrays:return None
            arrays[reset[1]]=[];continue
        row=APPEND.fullmatch(line)
        if not row or row[1] not in arrays or (condition and row[1]!="command_aliases"):return None
        arrays[row[1]].append(row[2])
    if condition or not {"commands","flags","two_word_flags"}.issubset(arrays):return None
    children=arrays["commands"]
    if len(set(children))!=len(children) or not all(safe_name(x) for x in children):return None
    if set(arrays.get("command_aliases",[]))!=set(aliases) or set(aliases)&set(children) or not set(aliases.values())<=set(children):return None
    flags={}
    if not disabled:
        for array in ("flags","two_word_flags"):
            for raw in arrays[array]:
                flag=raw.removesuffix("=")
                if not FLAG.fullmatch(flag):return None
                needs_value=(array=="two_word_flags" or raw.endswith("="))
                flags[flag]=(flag,True if needs_value or flags.get(flag,(None,None))[1] is True else None)
    return flags,children,aliases


def cobra_bash_specs(text,slug):
    from docflags_discovery import safe_name
    text=_table_text(text)
    if text is None or not safe_name(slug) or not cobra_header(text,slug):return None
    # V1 has a literal dispatcher binding. V2 delegates to __complete and
    # has no generated command table; never try to run it.
    if not re.search(r"^\s*complete -o default(?: -o nospace)? -F __start_"+re.escape(slug)+r" "+re.escape(slug)+r"\s*$",text,re.M):
        return None
    functions={}
    pattern=re.compile(r"^_([A-Za-z0-9_.-]+)\(\)\s*\n\{\n(.*?)^\}\s*$",re.M|re.S)
    for match in pattern.finditer(text):
        fn=match[1]
        # Only exact generated functions directly beginning with a literal
        # last_command may contribute any data.
        body=match[2]
        first=next((x.strip() for x in body.splitlines() if x.strip()),"")
        identity=re.fullmatch(r'last_command="([A-Za-z0-9_.-]+)"',first)
        if not identity:continue
        ident=identity[1]
        if not IDENT.fullmatch(ident) or fn!=(slug+"_root_command" if ident==slug else ident):continue
        if ident in functions or len(functions)>=MAX_SCOPES:return None
        row=cobra_table(body,ident)
        if row is None:return None
        functions[ident]=row
    if slug not in functions:return None
    output={};canonical_paths={};option_count=0
    def walk(identifier,key,canonical,depth=0):
        nonlocal option_count
        if depth>16 or identifier not in functions or key in output or len(output)>=MAX_SCOPES:
            raise ValueError("unresolved generated command path")
        previous=canonical_paths.setdefault(identifier,canonical)
        if previous!=canonical:raise ValueError("ambiguous generated function name")
        flags,children,aliases=functions[identifier]
        option_count+=len(flags)
        if option_count>MAX_OPTIONS:raise ValueError("option limit")
        output[key]=FlagSpecs(flags)
        for child in children:
            walk(identifier+"_"+child,(*key,child),(*canonical,child),depth+1)
        for alias,child in aliases.items():
            walk(identifier+"_"+child,(*key,alias),(*canonical,child),depth+1)
    walk(slug,(slug,),(slug,))
    # Unreachable tables could reflect name collisions or noncanonical scopes.
    if set(canonical_paths)!=set(functions):return None
    return output


def zsh_option(spec):
    """Recognize literal _arguments options and brace aliases only."""
    # Exclusion groups and repetition markers are completion mechanics, not
    # a proof of runtime mutual exclusion or repeated arguments.
    if spec.startswith("("):
        end=spec.find(")")
        if end<0:return None
        group=spec[1:end]
        if not re.fullmatch(r"[A-Za-z0-9_.*:?!\- ]*",group):return None
        spec=spec[end+1:]
    if spec.startswith("*"):spec=spec[1:]
    if spec.startswith("{"):
        end=spec.find("}")
        if end<0:return None
        names=spec[1:end].split(",");tail=spec[end+1:]
    else:
        match=re.match(r"(--[A-Za-z0-9][A-Za-z0-9_.?-]{0,63}|-[A-Za-z0-9?])",spec)
        if not match:return None
        names=[match[1]];tail=spec[match.end():]
    if not names or len(names)>16 or len(set(names))!=len(names) or not all(FLAG.fullmatch(n) and not n.endswith("-") for n in names):return None
    requires=tail.startswith(("=","+"))
    if requires:tail=tail[1:]
    # A description is structurally separate from the flag spelling.
    if tail.startswith("["):
        end=re.search(r"(?<!\\)\]",tail)
        if not end:return None
        tail=tail[end.end():]
    if tail.startswith(":"):requires=True
    elif tail:return None
    canonical=next((x for x in names if x.startswith("--")),names[0])
    return {name:(canonical,True if requires else None) for name in names}


def zsh_specs(text,slug):
    from docflags_discovery import safe_name
    text=_table_text(text)
    if text is None or not safe_name(slug) or not re.match(r"^#compdef "+re.escape(slug)+r"\s*\n",text):return None
    # Root-only generated Clap-style function. Nested state-based forms
    # have multiple _arguments calls; abstain rather than conflate scopes.
    fn=re.compile(r"^_"+re.escape(slug)+r"\(\)\s*\{\n(.*?)^\}\s*$",re.M|re.S)
    matches=list(fn.finditer(text))
    if len(matches)!=1:return None
    body=matches[0][1].splitlines()
    calls=[i for i,line in enumerate(body) if re.match(r"^\s*_arguments(?:\s|$)",line)]
    if len(calls)!=1:return None
    start=calls[0]
    # Accept only the standard static _arguments invocation and its
    # literal per-line arguments. Never expand arrays or evaluate actions.
    if not re.fullmatch(r'\s*_arguments\s+(?:(?:-s|-S|-C)\s+|["]\$\{_arguments_options\[@\]\}["]\s+|:\s+)*\\\s*',body[start]):return None
    flags={}
    for line in body[start+1:]:
        line=line.strip()
        if line.startswith("&& ret=0"):break
        continuation=line.endswith("\\")
        literal=line[:-1].rstrip() if continuation else line
        if not literal:break
        if not literal.startswith(("'",'"')):return None
        try:words=shlex.split(literal,posix=True)
        except ValueError:return None
        if len(words)!=1:return None
        option=zsh_option(words[0])
        if option:
            for name,value in option.items():
                if name in flags and flags[name]!=value:return None
                flags[name]=value
        if not continuation:break
        if len(flags)>MAX_OPTIONS:return None
    return {(slug,):FlagSpecs(flags)} if flags else None

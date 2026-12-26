"""Proof-limited local POSIX getopts parser recognition; never execute scripts."""
from hashlib import sha256
from pathlib import Path
import re

from docflags_io import read_text, workspace_path
from docflags_shell import OPAQUE, _SPECIAL_VARIABLES

MAX_BYTES = 128 * 1024
MAX_OPTIONS = 52
SHEBANG = {"#!/bin/sh", "#!/bin/bash", "#!/usr/bin/bash", "#!/usr/bin/env bash", "#!/usr/bin/env sh"}
HEADER = re.compile(r"""while[ \t]+getopts[ \t]+(['"])(:?[A-Za-z:]{1,104})\1[ \t]+([A-Za-z_][A-Za-z0-9_]*)[ \t]*;[ \t]*do\Z""")
ARM = re.compile(r"""([A-Za-z])\)[ \t]*([A-Za-z_][A-Za-z0-9_]*)=(?:[A-Za-z0-9_./-]+|"\$OPTARG"|"\$\{OPTARG\}"|\$OPTARG|\$\{OPTARG\})[ \t]*;;\Z""")
REJECT = re.compile(r"""(?:\\\?\|:|:\|\\\?)\)[ \t]*exit[ \t]+([1-9][0-9]?)[ \t]*;;\Z""")
IDENTITY = re.compile(r"[A-Za-z][A-Za-z0-9._-]{0,63}\Z")
SENSITIVE = {"OPTARG", "OPTIND", "IFS", "PATH", "CDPATH", "ENV", "SHELLOPTS", "BASHOPTS",
             "BASH_ENV", "HOME", "PWD", "OLDPWD", "UID", "EUID", "PPID"}


def _safe_var(name):
    return name not in (SENSITIVE | _SPECIAL_VARIABLES | {"OPTERR"}) and not name.startswith(("BASH", "ZSH"))


def _read_local(root, executable):
    """Read one bounded, root-relative text source without following symlinks."""
    if not isinstance(executable, str) or not executable.startswith("./"):
        return None
    parts = executable[2:].split("/")
    if not 1 <= len(parts) <= 4 or not all(IDENTITY.fullmatch(x) for x in parts):
        return None
    file = root
    try:
        for part in parts:
            file = file / part
            if file.is_symlink():
                return None
        file = workspace_path(root, file, file=True)
        text = read_text(file, MAX_BYTES)
    except (OSError, ValueError, RuntimeError):
        return None
    return file, text


def describe_local_file(root, executable):
    """Existence and source digest only; no inferred parser or runtime validity."""
    loaded=_read_local(root,executable)
    if loaded is None:return None
    file,text=loaded
    first=text.split("\n",1)[0]
    language="shell" if first in SHEBANG else "other-or-unrecognized"
    return {"source":{"file":file.relative_to(root).as_posix(),"sha256":sha256(text.encode("utf-8")).hexdigest()},"source_kind":language}


def local_getopts(root, executable):
    """Recognize only a closed, leading literal getopts loop.

    Each recognized arm may assign a single ordinary variable, and unknown or
    missing options must explicitly exit nonzero. Any preceding statement,
    dynamic registration, source/include, or side-effecting arm abstains.
    Subsequent script behavior and runtime environment are not validated.
    """
    loaded=_read_local(root,executable)
    if loaded is None:return None
    file,text=loaded
    lines = text.split("\n")
    if not lines or lines[0] not in SHEBANG or "\r" in text or "\0" in text:
        return None
    # Fixed count; never scan an arbitrary heredoc or search inside strings.
    if any(line.endswith(chr(92)) for line in lines[1:200]):
        return None
    leading = [(i, s.strip(" \t")) for i, s in enumerate(lines[1:200], 2)
               if s.strip(" \t") and not s.lstrip(" \t").startswith("#")]
    if len(leading) < 5:
        return None
    start, line = leading[0]
    match = HEADER.fullmatch(line)
    if not match or not _safe_var(match[3]) or not match[2].startswith(":"):
        return None
    optstring, variable = match[2][1:], match[3]
    options = {}
    i = 0
    while i < len(optstring):
        flag = optstring[i]
        if not flag.isalpha() or not flag.isascii() or flag in options or len(options) >= MAX_OPTIONS:
            return None
        takes = i+1 < len(optstring) and optstring[i+1] == ":"
        options[flag] = takes
        i += 2 if takes else 1
    if not options:
        return None
    if leading[1][1] not in {f'case "${variable}" in', f'case "${{{variable}}}" in'}:
        return None
    seen = set(); rejected = False; end = None
    for index in range(2, len(leading)):
        _, line = leading[index]
        if line == "esac":
            end = index
            break
        if REJECT.fullmatch(line):
            if rejected:
                return None
            rejected = True
            continue
        arm = ARM.fullmatch(line)
        if not arm or arm[1] not in options or arm[1] in seen or not _safe_var(arm[2]) or arm[2] == variable:
            return None
        seen.add(arm[1])
    if end is None or end+1 >= len(leading) or leading[end+1][1] != "done" or seen != set(options) or not rejected:
        return None
    return {"source": {"file": file.relative_to(root).as_posix(), "sha256": sha256(text.encode("utf-8")).hexdigest(), "line": start},
            "options": {"-"+name: takes for name, takes in options.items()}}


def check_getopts(words, options):
    """Return one proof-backed initial option-parser outcome and optional flag."""
    index = 1
    while index < len(words):
        word = str(words[index])
        if OPAQUE in word:
            return "opaque-argument", None
        if word == "--":
            return "explicit-end-of-options", None
        if word == "-" or not word.startswith("-"):
            return "positional-payload-boundary", None
        if word.startswith("--"):
            name = word.split("=", 1)[0]
            return "unknown-option", name if re.fullmatch(r"--[A-Za-z0-9][A-Za-z0-9_-]{0,63}", name) else "<redacted>"
        for pos, char in enumerate(word[1:], 2):
            flag = "-" + char
            if flag not in options:
                return "unknown-short-option", flag if re.fullmatch(r"-[A-Za-z]", flag) else "<redacted>"
            if options[flag]:
                if pos == len(word):
                    index += 1
                    if index >= len(words):
                        return "missing-option-value", flag
                break
        index += 1
    return "scanned-to-parser-end", None

# A bounded grammar for the common, hand-written POSIX/Bash option loop.
# This is intentionally a proof of an initial parser, not general shell
# evaluation; any unrecognized statement abandons the closed contract.
_CASE_WHILE_POSIX=re.compile(r'''while[ \t]+\[[ \t]+(?:"\$#"|\$#)[ \t]+(?:-gt|-ne)[ \t]+0[ \t]+\][ \t]*;[ \t]*do\Z''')
_CASE_WHILE_BASH=re.compile(r'''while[ \t]+(?:\[\[[ \t]+(?:"\$#"|\$#)[ \t]+(?:-gt|-ne)[ \t]+0[ \t]+\]\]|\(\([ \t]*\$#[ \t]*(?:>[ \t]*0[ \t]*)?\)\))[ \t]*;[ \t]*do\Z''')
_CASE_HEADER=re.compile(r'''case[ \t]+(?:"\$1"|"\$\{1\}"|\$1|\$\{1\})[ \t]+in\Z''')
_CASE_FLAG=re.compile(r'''(?:-[A-Za-z0-9]|--[A-Za-z0-9][A-Za-z0-9_-]{0,62})(?:=\*)?\Z''')
_CASE_ASSIGN=re.compile(r'''([A-Za-z_][A-Za-z0-9_]*)=(?:[A-Za-z0-9_./-]+|"[A-Za-z0-9_./-]*"|'[A-Za-z0-9_./-]*')\Z''')
_CASE_VALUE=re.compile(r'''([A-Za-z_][A-Za-z0-9_]*)="(?:\$2|\$\{2\})"\Z''')
_CASE_ATTACHED=re.compile(r'''([A-Za-z_][A-Za-z0-9_]*)="\$\{1#\*=\}"\Z''')
_CASE_GUARD_POSIX=re.compile(r'''\[[ \t]+(?:"\$#"|\$#)[ \t]+-ge[ \t]+2[ \t]+\][ \t]*\|\|[ \t]*exit[ \t]+[1-9][0-9]?\Z''')
_CASE_GUARD_BASH=re.compile(r'''\[\[[ \t]+(?:"\$#"|\$#)[ \t]+-ge[ \t]+2[ \t]+\]\][ \t]*\|\|[ \t]*exit[ \t]+[1-9][0-9]?\Z''')
_CASE_EXIT=re.compile(r'exit[ \t]+([0-9]{1,2})\Z')
_CASE_SHIFT=re.compile(r'shift(?:[ \t]+1)?\Z')


def _case_dialect(first, interpreter):
    if interpreter not in {None,'bash','sh'}:return None
    if first.startswith('#!'):
        if first not in SHEBANG:return None
        shebang='bash' if first.endswith('bash') else 'sh'
        if interpreter=='sh' and shebang=='bash':return None
        return interpreter or shebang
    return interpreter  # absent shebang is only valid for explicit interpreter calls


def local_case_parser(root, executable, interpreter=None):
    """Prove common closed `while/case "$1"` option-dispatch grammars.

    Supports exact aliases, separate required values, explicit attached values,
    shift/exit/break, and an explicit rejecting wildcard. No functions, sourced
    files, eval, command substitution, external commands or implicit catch-all
    acceptance are inferred. The source is never executed.
    """
    loaded=_read_local(root,executable)
    if loaded is None:return None
    file,text=loaded;lines=text.split('\n')
    if not lines or '\r' in text or '\0' in text:return None
    dialect=_case_dialect(lines[0],interpreter)
    if dialect is None:return None
    offset=1 if lines[0].startswith('#!') else 0
    if any(line.endswith(chr(92)) for line in lines[offset:offset+400]):return None
    leading=[(i+1,row.strip(' \t')) for i,row in enumerate(lines[:offset+400]) if i>=offset and row.strip(' \t') and not row.lstrip(' \t').startswith('#')]
    i=0
    # A few inert scalar initializers and the standard shell error modes.
    while i<len(leading) and i<16:
        _,row=leading[i];assignment=_CASE_ASSIGN.fullmatch(row)
        if row in {'set -e','set -u','set -eu','set -ue'} or (dialect=='bash' and row in {'set -euo pipefail','set -o pipefail'}):i+=1;continue
        if assignment and _safe_var(assignment[1]):i+=1;continue
        break
    if i+2>=len(leading):return None
    start,header=leading[i]
    if not (_CASE_WHILE_POSIX.fullmatch(header) or dialect=='bash' and _CASE_WHILE_BASH.fullmatch(header)):return None
    i+=1
    if not _CASE_HEADER.fullmatch(leading[i][1]):return None
    i+=1
    options={};canonical={};modes={};required_guard=set();early=set();terminator=False;reject=False;position=None;arms=0
    while i<len(leading):
        _,row=leading[i]
        if row=='esac':break
        if arms>=MAX_OPTIONS or position is not None:return None
        arm=re.fullmatch(r'([^()]+)\)[ \t]*(.*)',row)
        if not arm:return None
        pattern,body=arm[1].strip(),arm[2];i+=1;arms+=1
        parts=[body] if body else []
        # Only a final `;;` terminates an arm; the body grammar below admits
        # no nested constructs, arbitrary commands or shell text.
        while not parts or not parts[-1].endswith(';;'):
            if i>=len(leading) or len(parts)>=8:return None
            parts.append(leading[i][1]);i+=1
        parts[-1]=parts[-1][:-2].rstrip()
        statements=[segment.strip() for part in parts for segment in part.split(';') if segment.strip()]
        if not statements:return None
        if pattern in {'*','-*'}:
            if len(statements)==1 and (m:=_CASE_EXIT.fullmatch(statements[0])) and int(m[1])!=0:
                if reject:return None
                reject=True
                if pattern=='*':position='rejected'
            elif pattern=='*' and reject and statements==['break']:
                position='payload-boundary'
            else:return None
            continue
        if reject:return None # rejecting wildcard must be the final option arm
        if pattern=='--':
            if terminator or len(statements)!=2 or not _CASE_SHIFT.fullmatch(statements[0]) or statements[1]!='break':return None
            terminator=True;continue
        labels=[]
        for label in pattern.split('|'):
            label=label.strip()
            if len(label)>2 and label[0]==label[-1] and label[0] in "'\"":
                # Quoted *= is literal, not a pattern. Do not silently interpret it.
                label=label[1:-1]
                if label.endswith('=*'):return None
            if not _CASE_FLAG.fullmatch(label):return None
            from docflags_discovery import OPAQUE_NAME
            if OPAQUE_NAME.fullmatch(label.removesuffix('=*').lstrip('-')):return None
            labels.append(label)
        attached=all(x.endswith('=*') for x in labels)
        if any(x.endswith('=*') for x in labels)!=attached:return None
        names=[x[:-2] if attached else x for x in labels]
        if len(set(names))!=len(names) or len(options)+len(names)>MAX_OPTIONS:return None
        if not attached and len(statements)==1 and statements[0]=='exit 0':
            mode='early-exit';guarded=False
        elif attached:
            if len(statements)!=2 or not _CASE_SHIFT.fullmatch(statements[1]):return None
            assignment=_CASE_ATTACHED.fullmatch(statements[0])
            if not assignment or not _safe_var(assignment[1]):return None
            mode='attached-value';guarded=True
        elif len(statements) in {2,3} and statements[-1]=='shift 2':
            assignment=_CASE_VALUE.fullmatch(statements[-2]);guarded=len(statements)==3
            if not assignment or not _safe_var(assignment[1]):return None
            if guarded and not (_CASE_GUARD_POSIX.fullmatch(statements[0]) or dialect=='bash' and _CASE_GUARD_BASH.fullmatch(statements[0])):return None
            mode='separate-value'
        else:
            if not _CASE_SHIFT.fullmatch(statements[-1]) or len(statements)>2:return None
            if len(statements)==2 and (not (assignment:=_CASE_ASSIGN.fullmatch(statements[0])) or not _safe_var(assignment[1])):return None
            mode='switch';guarded=False
        identity=next((x for x in names if x.startswith('--')),names[0])
        for name in names:
            pair=(name,mode)
            if name in modes:
                # One spelling can have both exact and attached arms, but
                # neither may overwrite a switch, early exit or other arm.
                if set(modes[name])|{mode}!={'attached-value','separate-value'} or canonical[name]!=identity:return None
                modes[name].append(mode)
            else:
                modes[name]=[mode];canonical[name]=identity
            options[name]=mode in {'attached-value','separate-value'}
            if mode=='separate-value' and guarded:required_guard.add(name)
            if mode=='early-exit':early.add(name)
    if i+1>=len(leading) or leading[i][1]!='esac' or leading[i+1][1]!='done' or not reject or position is None or not options:return None
    return {'source':{'file':file.relative_to(root).as_posix(),'sha256':sha256(text.encode()).hexdigest(),'line':start},
            'framework':'shell-case-argv','scope_kind':'initial-case-argv-parser','dialect':dialect,
            'options':options,'canonical':canonical,'modes':{n:sorted(v) for n,v in modes.items()},
            'guarded_values':sorted(required_guard),'early_options':sorted(early),'terminator':terminator,'positional':position}


def check_case_parser(words,contract):
    """Check only the proved initial positional dispatch, never execute it."""
    index=1;modes=contract['modes'];guarded=set(contract['guarded_values'])
    while index<len(words):
        token=str(words[index]);name,sep,_=token.partition('=')
        if OPAQUE in token:return 'opaque-argument',None
        if token=='--' and contract['terminator']:return 'explicit-end-of-options',None
        if not token.startswith('-'):
            return ('positional-payload-boundary' if contract['positional']=='payload-boundary' else 'positional-argument-rejected'),None
        available=modes.get(name,())
        if sep:
            if 'attached-value' in available:index+=1;continue
        elif 'early-exit' in available:return 'early-exit-option',None
        elif 'switch' in available:index+=1;continue
        elif 'separate-value' in available:
            index+=1
            if index>=len(words):return ('missing-option-value',name) if name in guarded else ('missing-option-value-unverified',None)
            if OPAQUE in str(words[index]):return 'opaque-argument',None
            index+=1;continue
        from docflags_discovery import OPAQUE_NAME
        safe=name if (name in {'-','--'} or re.fullmatch(r'--?[A-Za-z0-9][A-Za-z0-9_-]{0,63}',name)) and not OPAQUE_NAME.fullmatch(name.lstrip('-')) else '<redacted>'
        return 'unknown-option',safe
    return 'scanned-to-parser-end',None


def local_script_contract(root,executable,interpreter=None):
    """Select a proven parser from the source, without inferring the shell."""
    if interpreter is not None:
        loaded=_read_local(root,executable)
        if loaded is None or _case_dialect(loaded[1].split('\n',1)[0],interpreter) is None:return None
    old=local_getopts(root,executable)
    if old is not None:return {**old,'framework':'shell-getopts','scope_kind':'initial-getopts-parser'}
    return local_case_parser(root,executable,interpreter)

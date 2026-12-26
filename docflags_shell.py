"""Conservative, non-executing lexer for a subset of Bourne shell command lists."""

import re

_ASSIGNMENT = re.compile(r"[A-Za-z_][A-Za-z_0-9]*=")
_RESERVED = {
    "if", "then", "elif", "else", "fi", "for", "while", "until", "do", "done",
    "case", "esac", "in", "function", "select", "time", "coproc", "!",
}
_MAX_LINE = 16_384
_MAX_WORDS = 2_048
_MAX_SEGMENTS = 256
# NUL is excluded from all input; it safely marks an opaque scalar value.
OPAQUE = "\0"
_SIMPLE_VARIABLE = re.compile(r"\$(?:\{[A-Za-z_][A-Za-z_0-9]*\}|[A-Za-z_][A-Za-z_0-9]*)")
# Only an initial run of literal, ASCII alphanumeric assignments is tracked.
# Do not assume values of special shell variables or alter the shell state.
_LITERAL_ASSIGNMENT = re.compile(r"([A-Za-z_][A-Za-z_0-9]*)=(?:([A-Za-z0-9_][A-Za-z0-9_./:@%+=,-]*)|'([A-Za-z0-9_][A-Za-z0-9_./:@%+=,-]*)'|\"([A-Za-z0-9_][A-Za-z0-9_./:@%+=,-]*)\")(?:[ \t]+#.*)?[ \t]*$")
_SPECIAL_VARIABLES = {"IFS", "PATH", "CDPATH", "ENV", "SHELLOPTS", "BASHOPTS",
                      "GLOBIGNORE", "PROMPT_COMMAND", "RANDOM", "SRANDOM", "SECONDS",
                      "LINENO", "PWD", "OLDPWD", "UID", "EUID", "PPID", "GROUPS",
                      "DIRSTACK", "FUNCNAME", "PIPESTATUS", "OPTIND", "OPTARG",
                      "SHLVL", "_", "EPOCHSECONDS", "EPOCHREALTIME", "MACHTYPE", "OSTYPE", "HOSTTYPE", "HISTFILE", "HISTCONTROL", "HISTIGNORE",
                      "PS0", "PS1", "PS2", "PS3", "PS4", "ZDOTDIR", "ZSH_NAME"}


def leading_literal_names(line, state):
    """Return (next_state, names for one following command), never values.

    State is None after any non-literal statement. No assignments propagate
    through commands, unsupported constructs or block boundaries.
    """
    if state is None:
        return None, frozenset()
    stripped = line.strip()
    if not stripped or stripped.startswith('#'):
        return state, frozenset()
    match = _LITERAL_ASSIGNMENT.fullmatch(stripped)
    if match:
        name = match[1]
        if (name in _SPECIAL_VARIABLES or name.startswith(('BASH', 'ZSH'))
                or len(state) >= 128):
            return None, frozenset()
        return state | {name}, frozenset()
    # Reject any ambiguous assignment instead of letting stale bindings survive.
    if _ASSIGNMENT.match(stripped):
        return None, frozenset()
    return None, frozenset(state)



class LocatedWord(str):
    """Decoded option token with its start offset in the logical source line."""
    def __new__(cls,value,start,end,source=None):
        obj=super().__new__(cls,value)
        obj.start_offset=start;obj.end_offset=end;obj.source=source
        return obj

    @property
    def location(self):
        if self.source is None:return {}
        from bisect import bisect_right
        line,origins,offsets=self.source
        if not offsets:return {}
        offset,physical,column=origins[bisect_right(offsets,self.start_offset)-1]
        column+=self.start_offset-offset
        result={"flag_line":physical,"column":column}
        name=self.partition("=")[0]
        if line.startswith(name,self.start_offset):result["end_column"]=column+len(name)
        return result


def command_segments(line, *, quoted_variables=False, literal_variables=(), positions=False, origins=None, reasons=None, locate_roots=(), home_path_roots=(), allow_home_pipeline=False):
    """Return decoded words per segment; return [] for unsupported syntax.

    No expansion is attempted. One trailing literal stdout redirect or one
    simple literal stdin redirect is excluded from argv. Other redirections,
    grouping, expansions, globbing,
    unsupported operators, and malformed logical lines are rejected atomically.
    Quoted operator characters are preserved as literal word content.
    """
    def reject(reason):
        if reasons is not None:
            reasons[:] = [reason]
        return []

    if len(line) > _MAX_LINE or any(c in line for c in "\r\0"):
        return reject("input-limit-or-control-character")
    segments, words = [], []
    word = None
    word_start = 0
    assignment = False
    quote = None
    i = size = 0
    last_separator = None
    used_literal = False
    used_stdin = False
    used_home = False
    nonpipe_separator = False

    def flush():
        nonlocal word, size
        if word is not None:
            words.append(("".join(word), assignment, word_start, i))
            word = None
            size += 1
        return size <= _MAX_WORDS

    while i < len(line):
        char = line[i]
        following = line[i + 1:i + 2]
        if char == "\n":
            return reject("unsupported-multiline-syntax")
        if quote != "'" and char == "\\" and following == "\n":
            # Actual Bash line splicing removes both characters completely.
            i += 2
            continue
        if quote == "'":
            if char == "'":
                quote = None
            else:
                word.append(char)
            i += 1
            continue
        if quote == '"':
            if char == '"':
                quote = None
            elif char == "$" and (quoted_variables or literal_variables):
                match = _SIMPLE_VARIABLE.match(line, i)
                if match is None or (not quoted_variables and match[0][1:].strip('{}') not in literal_variables):
                    return reject("unresolved-expansion")
                if not quoted_variables:
                    used_literal = True
                word.append(OPAQUE)
                i = match.end()
                continue
            elif char in "`$":
                return reject("unresolved-expansion")
            elif char == "\\" and following and following in '"\\`$':
                word.append(following)
                i += 1
            else:
                word.append(char)
            i += 1
            continue

        if char in " \t":
            if not flush():
                return reject("input-limit-or-control-character")
            i += 1
            continue
        if char == "#" and word is None:
            break
        if char == "$" and literal_variables:
            match = _SIMPLE_VARIABLE.match(line, i)
            if match is None or match[0][1:].strip('{}') not in literal_variables:
                return reject("unresolved-expansion")
            if word is None:
                word, word_start, assignment = [], i, False
            word.append(OPAQUE)
            used_literal = True
            i = match.end()
            continue
        # Literal Git revision suffixes are not shell expansions: HEAD~1,
        # HEAD^{tree}, and HEAD@{1} are ordinary arguments. Admit only these
        # narrow shapes inside an already identified Git command. Home-directory
        # tilde expansion, brace lists/ranges and other globbing remain rejected.
        if char in "~{" and word and len(word) <= 512 and not assignment and words:
            prefix = _unwrap(words)
            left = "".join(word)
            if prefix and prefix[0] == "git" and re.fullmatch(r"[A-Za-z0-9_@][A-Za-z0-9_./@^~{}-]*", left):
                if char == "~" and (not following or following.isascii() and following.isdigit() or following in " \t;|&^~."):
                    word.append(char)
                    i += 1
                    continue
                if char == "{" and left.endswith(("^", "@")):
                    pattern = r"\{(?:commit|tree|blob|tag|object)?\}" if left.endswith("^") else r"\{(?:-?[0-9]+|upstream|u|push)\}"
                    match = re.match(pattern, line[i:])
                    if match:
                        word.append(match[0])
                        i += len(match[0])
                        continue
        # POSIX home-directory tilde expansion is a single protected word,
        # not field splitting or globbing. Its unknown value can still look
        # like an option, so retain an opaque marker and let the scanner stop.
        # Only enable this for explicitly selected exact catalog scopes.
        if char == "~" and word is None and following == "/" and words and home_path_roots:
            prefix = _unwrap(words)
            if prefix and prefix[0] in home_path_roots and re.match(r"~/[A-Za-z0-9_./-]+(?=[ \t]|$)", line[i:]):
                word, word_start, assignment = [OPAQUE], i, False
                used_home = True
                if not allow_home_pipeline:used_literal = True
                i += 1
                continue
        if char == "<" and word is None and words and not segments and not last_separator and not used_stdin:
            if not any(not w[1] for w in words) or any(OPAQUE in w[0] for w in words):
                return reject("unsupported-shell-operator")
            match = re.match(r"<[ \t]+[A-Za-z0-9_./-]+(?=[ \t]|$)", line[i:])
            if match is None:
                return reject("unsupported-shell-operator")
            # Consume the file name as a redirect operand, not argv.
            used_stdin = True
            i += match.end()
            continue
        if char == ">" and word is None and words and not segments and not last_separator and not used_stdin:
            if not any(not w[1] for w in words) or any(OPAQUE in w[0] for w in words):
                return reject("unsupported-shell-operator")
            if not re.fullmatch(r">{1,2}[ \t]+[A-Za-z0-9_./-]+(?:[ \t]+#.*)?[ \t]*",line[i:]):
                return reject("unsupported-shell-operator")
            i=len(line);break
        if char in "`$<>(){}*?[]~":
            return reject("unresolved-expansion" if char in "`$" else "unsupported-glob-or-tilde-marker" if char in "*?[]~" else "unsupported-shell-operator")
        if char in ";|&":
            separator = char + following if char in "|&" and following == char else char
            if (separator not in {";", "|", "||", "&&"} or not flush()
                    or not words or len(segments) >= _MAX_SEGMENTS):
                return reject("unsupported-shell-operator-or-limit")
            segments.append(words)
            words = []
            last_separator = separator
            if separator!="|":nonpipe_separator=True
            i += len(separator)
            continue

        if word is None:
            word = []
            word_start = i
            assignment = bool(_ASSIGNMENT.match(line, i))
        if char in "'\"":
            quote = char
        elif char == "\\":
            if not following:
                return reject("malformed-quoting-or-escape")
            word.append(following)
            i += 1
        else:
            word.append(char)
        i += 1

    if quote or not flush():
        return reject("malformed-quoting-or-limit")
    if words:
        segments.append(words)
    elif last_separator not in {None, ";"}:
        return reject("unsupported-shell-operator")
    if len(segments) > _MAX_SEGMENTS or (used_literal and (len(segments) != 1 or last_separator is not None)) or (used_stdin and (len(segments) != 1 or last_separator is not None)) or (used_home and nonpipe_separator):
        return reject("unsupported-shell-operator-or-limit")
    if used_literal and any(word.startswith('-') and OPAQUE in word.partition('=')[0]
                            for word,_,_,_ in segments[0]):
        return reject("unresolved-expansion")

    source=(line,origins,[item[0] for item in origins]) if positions and origins else None
    output = []
    for segment in segments:
        # Keep unsupported reserved-word syntax from being split into apparently
        # independent simple commands.
        if segment[0][0] in _RESERVED:
            return reject("unsupported-shell-control-flow")
        result = _unwrap(segment, positions, source, locate_roots)
        output.append(result)
        if reasons is not None:
            reasons.append(None if result else "noncommand-assignment" if all(w[1] for w in segment)
                           else "unsupported-wrapper-or-control-flow")
    return output



def verified_quoted_values(line, specs, plan, *, origins=None):
    """Recover a simple Docker/Buildx argv only when scalar slots are proven.

    The opt-in general quoted-variable mode is unchanged. This narrower default
    admits no opaque command names, subcommands, option names or payload words.
    It does not evaluate variables, prove their values, or assume an installed
    version. Only the exact native catalog's required scalar arities are used.
    """
    if not specs or not line.lstrip().startswith("docker") or '"' not in line or "$" not in line:
        return None
    segmented = command_segments(line, quoted_variables=True, positions=True, origins=origins)
    if len(segmented) != 1 or not segmented[0]:
        return None
    words = segmented[0]
    key = plan.lookup(words)
    owner = plan.owners.get(key)
    if owner not in {"docker-27.5.1", "buildx-0.20.1", "buildx-0.39.1"} or not key or words[0] != "docker":
        return None
    prefix = r"[ \t]+".join(re.escape(part) for part in key)
    if not re.match(r"^[ \t]*" + prefix + r"(?:[ \t]|$)", line):
        return None
    opaque = [i for i, word in enumerate(words) if OPAQUE in word]
    if not opaque or opaque[0] < len(key):
        return None
    flags = specs[key]
    conditional = getattr(flags, "conditional_options", {})
    last = opaque[-1]
    i = len(key)
    while i <= last:
        token = words[i]
        name, sep, _ = token.partition("=")
        if OPAQUE in name or name in conditional or token == "--" or not token.startswith("-"):
            return None
        if name in flags:
            takes = flags[name][1]
            if sep:
                if takes is not True:
                    return None
                i += 1
                continue
        else:
            if sep or conditional_short_cluster(token, flags):
                return None
            takes = short_cluster(token, flags)
            if takes is None or OPAQUE in token:
                return None
        if takes is True:
            i += 1
            if i >= len(words):
                return None
        elif takes is not False:
            return None
        i += 1
    return words


def _unwrap(words, positions=False,source=None,locate_roots=()):
    """Strip only prefixes with no ambiguity about the executable boundary."""
    i = 0
    while i < len(words) and words[i][1]:
        i += 1
    while i < len(words):
        wrapper = words[i][0]
        if wrapper not in {"env", "sudo"}:
            break
        i += 1
        allowed = {"-i", "--ignore-environment"} if wrapper == "env" else {"-n", "--non-interactive"}
        while i < len(words) and words[i][0] in allowed:
            i += 1
        if i < len(words) and words[i][0] == "--":
            i += 1
        if wrapper == "env":
            while i < len(words) and _ASSIGNMENT.match(words[i][0]):
                i += 1
        if i >= len(words) or words[i][0].startswith("-"):
            return []
    if i < len(words) and words[i][0] in _RESERVED:
        return []
    locate_all=i<len(words) and words[i][0] in locate_roots
    return [LocatedWord(word,start,end,source) if positions and (locate_all or word.startswith("-")) else word
            for word, _, start, end in words[i:]]


def continues(line):
    """A terminal unescaped backslash outside a single quote/comment splices."""
    if not line.endswith(chr(92)) or (len(line)-len(line.rstrip(chr(92))))%2==0:return False
    quote=None;boundary=True;i=0
    while i<len(line):
        c=line[i]
        if quote=="'":
            if c=="'":quote=None
            i+=1;continue
        if c==chr(92):
            if i+1==len(line):return True
            i+=2;boundary=False;continue
        if quote=='"':
            if c=='"':quote=None
            i+=1;continue
        if c=='#' and boundary:return False
        if c in "'\"":quote=c;boundary=False
        else:boundary=c.isspace() or c in ';&|()<>'
        i+=1
    return False

def conditional_short_cluster(token, flags):
    """Stop at a conditional short before a possible attached value."""
    conditional = getattr(flags, "conditional_options", {})
    if not conditional or not token.startswith("-") or token.startswith("--") or len(token) < 3:
        return False
    for char in token[1:]:
        name = "-" + char
        if name in conditional:
            return True
        if name not in flags or flags[name][1]:
            return False
    return False


def short_cluster(token, flags, optional_attached=()):
    """Return whether a known short cluster consumes the next word, or None.

    Stop at the first value-taking alias: any remaining letters are its
    attached value. Optional-attached aliases also end a cluster without
    consuming another word. Unknown aliases before that boundary are not guessed.
    """
    if len(token) < 3 or token.startswith("--"):
        return None
    for index, letter in enumerate(token[1:], 2):
        if not letter.isascii() or not letter.isalnum():
            return None
        spec = flags.get("-" + letter)
        if spec is None:
            return None
        if "-" + letter in optional_attached:
            return False  # optional value, attached only, ends the cluster
        if spec[1]:
            return index == len(token)
    return False


def may_open_multiline_data(line):
    """Stop reading the fence after possible multiline code or here-doc data."""
    if not any(marker in line for marker in ("\"", "'", "`", "(", "<<")):
        return False
    quote = None
    escaped = False
    boundary = True
    skip_until = -1
    for i, char in enumerate(line):
        if i <= skip_until:
            continue
        if escaped:
            escaped = False
            boundary = False
            continue
        if quote == "'":
            if char == "'":
                quote = None
            continue
        if char == "\\":
            # In double quotes a backslash only quotes these special bytes.
            if quote is None or line[i + 1:i + 2] in {'"', '`', '$', '\\', '\n'}:
                escaped = True
            boundary = False
            continue
        if char in "`(" and (quote is None or line[max(0, i - 1):i] == "$"
                              or char == "`"):
            # A simple, completely closed single-line substitution/group is
            # still unsupported by the lexer, but it cannot contain a later
            # multiline body. Never treat its contents as a command. Complex
            # nested constructs remain conservative and end the fence scan.
            closing = '`' if char == '`' else ')'
            end = line.find(closing, i + 1)
            if end < 0 or not re.fullmatch(r"[A-Za-z0-9_./ :+@%=-]*", line[i + 1:end]):
                return True
            skip_until = end
            boundary = False
            continue
        if quote:
            if char == quote:
                quote = None
            continue
        if char == "#" and boundary:
            break
        if char in "'\"":
            quote = char
        elif char == "<" and line[i + 1:i + 2] == "<":
            return True
        boundary = char in " \t;|&"
    return quote is not None


def literal_heredoc(line):
    """Detect only one simple literal here-document header with terminal delimiter.

    Return (delimiter, strip_tabs). More complex headers (multiple documents,
    nested constructs, arbitrary delimiter syntax) are not guessed.
    """
    if "<<" not in line:
        return None
    quote = None
    escaped = False
    boundary = True
    for i,c in enumerate(line):
        if escaped:
            escaped=False;boundary=False;continue
        if quote == "'":
            if c == "'":quote=None
            continue
        if c=='\\':
            escaped=True;boundary=False;continue
        if quote:
            if c==quote:quote=None
            continue
        if c=='#' and boundary:
            return None
        if c in ('"',"'"):
            quote=c;boundary=False;continue
        if line.startswith('<<',i):
            if may_open_multiline_data(line[:i]):return None
            m=re.fullmatch(r"<<(-?)[ \t]*(['\"]?)([A-Za-z_][A-Za-z_0-9.-]*)\2(?:[ \t]+#.*)?[ \t]*",line[i:])
            if m:return m[3],bool(m[1])
            return None
        boundary=c in ' \t;|&'
    return None


# Usage templates are a separate language, not executable shell expressions.
_USAGE_PREFIX = re.compile(r"[A-Za-z0-9_./]+(?:-[A-Za-z0-9_./]+)*(?:[ \t]+[A-Za-z0-9_./]+(?:-[A-Za-z0-9_./]+)*)*")
_USAGE_GROUP = re.compile(r"\[([^\[\]\r\n]+)\]")
_USAGE_PLACEHOLDER = re.compile(r"[A-Za-z_][A-Za-z0-9_.-]*")
_USAGE_OPTION = re.compile(r"(--[A-Za-z0-9][A-Za-z0-9_-]*|-[A-Za-z])(?:(?:[ \t]+|=)[A-Za-z_][A-Za-z0-9_.-]*)?")


def usage_words(line, origins=None):
    """Parse only a command prefix followed by explicit bracketed groups.

    Return the exact command prefix separately from the independently declared
    options. Positional placeholders are not invocations or option values.
    Reject mixed shell syntax, nested groups, ambiguous alternatives, and
    templates without at least one explicitly named option.
    """
    if len(line) > _MAX_LINE:
        return [], []
    stripped=line.lstrip(" \t")
    prefix = re.match(r"python3(?:\.13)?[ \t]+-m[ \t]+venv(?=[ \t]|$)",stripped) or _USAGE_PREFIX.match(stripped)
    if prefix is None:
        return [], []
    offset = len(line) - len(line.lstrip(" \t"))
    i = offset + prefix.end()
    commands = prefix.group().split()
    if not commands or len(commands) > _MAX_WORDS:
        return [], []
    source = (line, origins, [item[0] for item in origins]) if origins else None
    options = []
    while i < len(line):
        start = i
        while i < len(line) and line[i] in " \t":
            i += 1
        if i == len(line):
            break
        if i == start:
            return [], []
        group = _USAGE_GROUP.match(line, i)
        if group is None:
            return [], []
        i = group.end()
        content = group.group(1)
        if _USAGE_PLACEHOLDER.fullmatch(content.strip()):
            continue
        position = group.start(1)
        for arm in content.split("|"):
            leading = len(arm) - len(arm.lstrip(" \t"))
            match = _USAGE_OPTION.fullmatch(arm.strip(" \t"))
            if match is None:
                return [], []
            name = match.group(1)
            begin = position + leading
            options.append(LocatedWord(name, begin, begin + len(name), source))
            if len(options) + len(commands) > _MAX_WORDS:
                return [], []
            position += len(arm) + 1
    return (commands, options) if options else ([], [])



def literal_docker_prefix_before_opaque(line, *, origins=None):
    """Return completed literal argv before the first uncertain shell word.

    Only a directly written Docker invocation is eligible. Nothing after the
    boundary is parsed, and an earlier compound operator or redirect is not
    crossed. Intended for partial detector evidence, not a complete lint record.
    """
    if len(line)>_MAX_LINE or not re.match(r"^[ \t]*docker[ \t]+",line):
        return ()
    quote=None
    start=None
    i=0
    boundary=None
    while i<len(line):
        char=line[i];following=line[i+1:i+2]
        if quote=="'":
            if char=="'":quote=None
            i+=1;continue
        if quote=='"':
            if char=='"':quote=None
            elif char=="\\" and following and following in '"\\`$':i+=2;continue
            elif char in "$`":boundary=start;break
            i+=1;continue
        if char in " \t":
            start=None;i+=1;continue
        if char=="#" and start is None:return ()
        if char in ";|&" or char in "<>" and start is None:return ()
        if start is None:start=i
        if char in "'\"":quote=char
        elif char=="\\":
            if not following:return ()
            i+=2;continue
        elif char in "`$<>(){}*?[]~":
            boundary=start;break
        i+=1
    if boundary is None or boundary<=0:return ()
    segments=command_segments(line[:boundary],positions=True,origins=origins)
    if len(segments)!=1 or not segments[0] or segments[0][0]!="docker":return ()
    return tuple(segments[0])


_LEADING_EVIDENCE_WORD = re.compile(r"(?:\./[A-Za-z][A-Za-z0-9._/-]{0,127}|[A-Za-z][A-Za-z0-9._-]{0,63})(?=[ \t]|$)")
def leading_command_evidence(line):
    """Leading literal candidates only; never full argv or runtime validation."""
    stripped=line.lstrip(" \t")
    if stripped.startswith("> "):
        inner=leading_command_evidence(stripped[2:]) if not stripped[2:].lstrip().startswith(">") else ()
        return ("<ambiguous-prompt>",*inner) if inner and not inner[0].startswith("<") else ()
    if re.match(r"^\./(?:[A-Za-z][A-Za-z0-9._-]{0,63}/){0,3}<[A-Za-z][A-Za-z0-9_-]{0,63}>[A-Za-z0-9._-]{0,32}(?=[ \t]|$)",stripped):return ("<relative-template>",)
    words=[];i=0
    for _ in range(8):
        while i<len(line) and line[i] in " \t":i+=1
        m=_LEADING_EVIDENCE_WORD.match(line,i)
        if m is None:break
        token=m[0]
        if not words and token in _RESERVED:return ()
        words.append(token);i=m.end()
    return tuple(words)


def curl_short_cluster(token,flags):
    if not token.startswith('-') or token.startswith('--') or len(token)<3:return None,False
    for index,letter in enumerate(token[1:],2):
        name='-'+letter
        if name not in flags or name in getattr(flags,'conditional_options',{}):return None,False
        if name in {'-h','-M','-V'}:return False,True
        if flags[name][1]:return index==len(token),False
    return False,False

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


def command_segments(line):
    """Return decoded words per segment; return [] for unsupported syntax.

    No expansion is attempted. Redirections, grouping, expansions, globbing,
    unsupported operators, and malformed logical lines are rejected atomically.
    Quoted operator characters are preserved as literal word content.
    """
    if len(line) > _MAX_LINE or any(c in line for c in "\r\0"):
        return []
    segments, words = [], []
    word = None
    assignment = False
    quote = None
    i = size = 0
    last_separator = None

    def flush():
        nonlocal word, size
        if word is not None:
            words.append(("".join(word), assignment))
            word = None
            size += 1
        return size <= _MAX_WORDS

    while i < len(line):
        char = line[i]
        following = line[i + 1:i + 2]
        if char == "\n":
            return []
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
            elif char in "`$":
                return []
            elif char == "\\" and following and following in '"\\`$':
                word.append(following)
                i += 1
            else:
                word.append(char)
            i += 1
            continue

        if char in " \t":
            if not flush():
                return []
            i += 1
            continue
        if char == "#" and word is None:
            break
        if char in "`$<>(){}*?[]~":
            return []
        if char in ";|&":
            separator = char + following if char in "|&" and following == char else char
            if (separator not in {";", "|", "||", "&&"} or not flush()
                    or not words or len(segments) >= _MAX_SEGMENTS):
                return []
            segments.append(words)
            words = []
            last_separator = separator
            i += len(separator)
            continue

        if word is None:
            word = []
            assignment = bool(_ASSIGNMENT.match(line, i))
        if char in "'\"":
            quote = char
        elif char == "\\":
            if not following:
                return []
            word.append(following)
            i += 1
        else:
            word.append(char)
        i += 1

    if quote or not flush():
        return []
    if words:
        segments.append(words)
    elif last_separator not in {None, ";"}:
        return []
    if len(segments) > _MAX_SEGMENTS:
        return []

    output = []
    for segment in segments:
        # Keep unsupported reserved-word syntax from being split into apparently
        # independent simple commands.
        if segment[0][0] in _RESERVED:
            return []
        output.append(_unwrap(segment))
    return output


def _unwrap(words):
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
    return [word for word, _ in words[i:]]


def short_cluster(token, flags):
    """Return whether a known short cluster consumes the next word, or None.

    Stop at the first value-taking alias: any remaining letters are its
    attached value. Unknown aliases before that boundary are not guessed.
    """
    if len(token) < 3 or token.startswith("--"):
        return None
    for index, letter in enumerate(token[1:], 2):
        if not letter.isascii() or not letter.isalnum():
            return None
        spec = flags.get("-" + letter)
        if spec is None:
            return None
        if spec[1]:
            return index == len(token)
    return False


def may_open_multiline_data(line):
    """Stop reading the fence after possible multiline code or here-doc data."""
    quote = None
    escaped = False
    boundary = True
    for i, char in enumerate(line):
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
            return True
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

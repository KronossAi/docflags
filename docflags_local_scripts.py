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

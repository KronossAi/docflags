"""Recognize root-project task declarations without running build tools or scripts.

Definitions establish literal declarations, not installed programs or successful
execution. Dynamic task creation and implicit targets are deliberately opaque.
"""
from collections import defaultdict
from hashlib import sha256
import os
import re

from docflags_io import read_text, workspace_path
from docflags_suggest import decode_json

MAX_BYTES = 256 * 1024
MAX_TASKS = 256
MAX_EVENTS = 20000
MAX_DEPTH = 32
MAX_ROOT_ENTRIES = 30_000
PACKAGE_FILES = ("package.json",)
MAKEFILES = ("GNUmakefile", "makefile", "Makefile")
JUSTFILES = ("justfile", "Justfile", ".justfile")
TASKFILES = ("Taskfile.yml", "Taskfile.yaml", "taskfile.yml", "taskfile.yaml",
             "Taskfile.dist.yml", "Taskfile.dist.yaml")
SAFE_BODY = re.compile(r"[A-Za-z][A-Za-z0-9._-]{0,63}(?: +[A-Za-z][A-Za-z0-9._-]{0,63}){0,31}\Z")


def _read(root, name):
    path = root / name
    if path.is_symlink():
        raise ValueError("symbolic link")
    return read_text(workspace_path(root, path, file=True), MAX_BYTES)


def _choose(root, names, *, precedence=False):
    found = [n for n in names if (root / n).exists() or (root / n).is_symlink()]
    if not found:
        return None
    # Case-insensitive lookups can report the same entry for two spellings.
    # Check directory names, not inode equality: two distinct hard links
    # still count as two candidates. Preserve the runner's search order.
    folded = {name.lower() for name in found}
    if len(folded) < len(found):
        actual = set()
        with os.scandir(root) as entries:
            for index, entry in enumerate(entries):
                if index >= MAX_ROOT_ENTRIES:
                    raise ValueError("task directory limit")
                if entry.name in found:
                    actual.add(entry.name)
        if {name.lower() for name in actual} != folded:
            raise ValueError("unverified task filename")
        found = [name for name in found if name in actual]
    if len(found) > 1 and not precedence:
        raise ValueError("ambiguous task file")
    return found[0]


def _make(text, safe_name):
    # No make -p / -n: either may evaluate shell expansions, includes or
    # recursive recipes. Track only balanced top-level conditional boundaries.
    # Literal rules outside those boundaries remain declarations; conditional
    # rules, dynamic target names and recipe contents are never interpreted.
    lines=text.splitlines()
    if any(len(line)>4096 for line in lines):
        raise ValueError("make line limit")
    for line in lines:
        if line.startswith("\t") or line.lstrip().startswith("#"):
            continue
        if re.match(r"^\s*(?:(?:override\s+|export\s+)*define(?:\s|$)|endef(?:\s|$)|(?:override\s+|export\s+)*\.RECIPEPREFIX\s*[:+?!]*=|(?:-?include|sinclude)(?:\s|$))",line) or re.search(r"\$[({]eval(?:\s|$)",line):
            raise ValueError("dynamic make grammar")
    result = {}
    continuation = False
    depth = 0
    saw_conditional = False
    for i, line in enumerate(lines, 1):
        previous, continuation = continuation, line.endswith("\\")
        if previous or line.startswith("\t") or line.lstrip().startswith("#"):
            continue
        directive=re.match(r"^ *(ifeq|ifneq|ifdef|ifndef|else|endif)(?=[ \t]|$)",line)
        if directive:
            if continuation:
                raise ValueError("continued make conditional")
            saw_conditional=True
            kind=directive[1]
            if kind in {"ifeq","ifneq","ifdef","ifndef"}:
                depth+=1
                if depth>32:raise ValueError("make conditional nesting limit")
            elif kind=="else":
                if depth==0:raise ValueError("unbalanced make conditional")
            else:
                if depth==0:raise ValueError("unbalanced make conditional")
                depth-=1
            continue
        if depth or continuation:
            continue
        match = re.fullmatch(r" *([A-Za-z][A-Za-z0-9_.-]*(?: +[A-Za-z][A-Za-z0-9_.-]*)*)\s*:(?![:=])([^\n]*)", line)
        if not match or re.match(r"\s*[^#;]*?(?::=|\+=|\?=|::=|(?<![=])=)", match[2]):
            continue
        for target in match[1].split():
            if safe_name(target):
                result.setdefault(target, {"line": i})
        if len(result) > MAX_TASKS:
            raise ValueError("task limit")
    if depth or (saw_conditional and not result):
        raise ValueError("unresolved make conditional inventory")
    return result


def _just(text, safe_name):
    # Only ordinary top-level recipe declarations; imports, modules, aliases,
    # attributes and parameterized recipes may add names or alter invocation.
    result = {}
    for i, line in enumerate(text.splitlines(), 1):
        match = re.fullmatch(r"([A-Za-z][A-Za-z0-9_-]*):(?:[ \t].*)?", line)
        if match and safe_name(match[1]):
            result.setdefault(match[1], {"line": i})
        if len(result) > MAX_TASKS:
            raise ValueError("task limit")
    return result


def _taskfile(text, safe_name):
    import yaml
    depth = docs = 0
    for index, event in enumerate(yaml.parse(text, Loader=yaml.BaseLoader)):
        if index >= MAX_EVENTS or isinstance(event, yaml.events.AliasEvent) or getattr(event, "anchor", None) is not None or getattr(event, "tag", None) is not None:
            raise ValueError("ambiguous YAML")
        if isinstance(event, yaml.events.DocumentStartEvent):
            docs += 1
            if docs > 1 or event.version or event.tags:
                raise ValueError("multiple documents or directives")
        if isinstance(event, (yaml.events.MappingStartEvent, yaml.events.SequenceStartEvent)):
            depth += 1
            if depth > MAX_DEPTH:
                raise ValueError("nesting limit")
        elif isinstance(event, (yaml.events.MappingEndEvent, yaml.events.SequenceEndEvent)):
            depth -= 1
    root = yaml.compose(text, Loader=yaml.BaseLoader)

    def visit(node):
        if isinstance(node, yaml.nodes.MappingNode):
            out = {}
            for k, v in node.value:
                if not isinstance(k, yaml.nodes.ScalarNode) or k.value == "<<" or k.value in out:
                    raise ValueError("ambiguous mapping")
                out[k.value] = visit(v)
            return out
        if isinstance(node, yaml.nodes.SequenceNode):
            return [visit(v) for v in node.value]
        if isinstance(node, yaml.nodes.ScalarNode):
            return node.value
        raise ValueError("invalid YAML node")

    data = visit(root)
    if not isinstance(data, dict) or data.get("version") not in {"3", "3.0"} or not isinstance(data.get("tasks"), dict):
        raise ValueError("not a supported Taskfile")
    # Only explicitly defined, externally invocable tasks. Includes may
    # introduce other names: never treat absence as a rejected command.
    candidates = defaultdict(list)
    for k, v in data["tasks"].items():
        if not safe_name(k, script=True) or not isinstance(v, (dict, list)):
            continue
        if isinstance(v, dict) and "internal" in v:
            # BaseLoader returns strings; avoid guessing boolean expressions.
            if v["internal"] != "false":
                continue
        candidates[k].append({"canonical": k})
        aliases = v.get("aliases", []) if isinstance(v, dict) else []
        if isinstance(aliases, list):
            for alias in aliases:
                if safe_name(alias, script=True):
                    candidates[alias].append({"canonical": k})
        if len(candidates) > MAX_TASKS:
            raise ValueError("task limit")
    return {k: v[0] for k, v in candidates.items() if len(v) == 1}


class ProjectTasks:
    def __init__(self, root, safe_name):
        self.safe_name = safe_name
        self.entries = {}
        self.sources = []
        self.bodies = {}
        for family, files, parser in (
            ("package-script", PACKAGE_FILES, None),
            ("make-target", MAKEFILES, _make),
            ("just-recipe", JUSTFILES, _just),
            ("taskfile-task", TASKFILES, _taskfile),
        ):
            name = None
            try:
                name = _choose(root, files, precedence=family == "make-target")
                if not name:
                    continue
                text = _read(root, name)
                if family == "package-script":
                    manifest = decode_json(text)
                    scripts = manifest.get("scripts", {})
                    if not isinstance(scripts, dict):
                        raise ValueError("invalid scripts")
                    values = {k: {} for k, v in scripts.items() if safe_name(k, script=True) and isinstance(v, str)}
                    if len(values) > MAX_TASKS:
                        raise ValueError("task limit")
                    # Forward only to a literal bare command prefix. No shell
                    # metacharacters, arguments, interpolation, paths or alias
                    # expansion. Keep body tokens internal and never report them
                    # until matched to a known catalog/source prefix.
                    self.bodies = {k: v.split() for k, v in scripts.items()
                                   if k in values and isinstance(v, str) and SAFE_BODY.fullmatch(v)}
                else:
                    values = parser(text, safe_name)
                digest = sha256(text.encode("utf-8")).hexdigest()
                self.entries[family] = {
                    k: {"file": name, "sha256": digest, **v} for k, v in values.items()
                }
                self.sources.append({"kind": family, "file": name, "status": "read", "declarations": len(values)})
            except ImportError:
                self.sources.append({"kind": family, "status": "optional-yaml-reader-unavailable"})
            except (ValueError, OSError, RuntimeError, TypeError, RecursionError):
                self.sources.append({"kind": family, "status": "unresolved"})
            except Exception as exc:
                if family != "taskfile-task":
                    raise
                import yaml
                if not isinstance(exc, yaml.YAMLError):
                    raise
                self.sources.append({"kind": family, "status": "unresolved"})

    def inventory(self):
        return [{"kind": family, "name": name, "source": entry}
                for family, entries in sorted(self.entries.items())
                for name, entry in sorted(entries.items())]

    def _candidate(self, words):
        if not words:
            return None
        root = str(words[0])
        if root in {"npm", "pnpm", "yarn"} and len(words) >= 3 and words[1] in {"run", "run-script"}:
            # run-script is npm's spelling; do not assume other runners alias it.
            if root != "npm" and words[1] != "run":
                return None
            family, name, prefix = "package-script", str(words[2]), tuple(words[:3])
        elif root == "npm" and len(words) >= 2 and words[1] in {"start", "stop", "test", "restart"}:
            family, name, prefix = "package-script", str(words[1]), tuple(words[:2])
        elif root in {"make", "just", "task"} and len(words) >= 2 and not words[1].startswith("-"):
            family = {"make": "make-target", "just": "just-recipe", "task": "taskfile-task"}[root]
            name, prefix = str(words[1]), tuple(words[:2])
        else:
            return None
        if not self.safe_name(name, script=family in {"package-script", "taskfile-task"}):
            return None
        return root, family, name, prefix

    def missing(self, words):
        candidate = self._candidate(words)
        if candidate is None:
            return None
        root, family, name, prefix = candidate
        if family in self.entries and name not in self.entries[family]:
            # Do not echo arbitrary documentation arguments or turn absence
            # from a partial root manifest into a runtime rejection.
            return {"runner": " ".join(prefix[:-1]), "family": family,
                    "reason": "not-in-root-task-inventory",
                    "known_tasks": sorted(self.entries[family])[:32]}
        return None

    def resolve(self, words):
        candidate = self._candidate(words)
        if candidate is None:
            return None
        root, family, name, prefix = candidate
        entry = self.entries.get(family, {}).get(name)
        if not entry:
            return None
        return {"command": " ".join(prefix), "family": family, "name": name,
                "source": entry, "prefix_length": len(prefix),
                "forwardable": root == "npm" and len(prefix) == 3 and name in self.bodies}

"""Portable source archive policy. Keep the executable list in sync with Git."""

EXECUTABLES = frozenset({
    "mega-linter-plugin-docflags/tests/test-plugin.sh",
    "tests/vscode-host/bin/docflags",
})


def file_mode(relative):
    return 0o755 if relative in EXECUTABLES else 0o644


def check_modes(archive, prefix):
    found = set()
    for member in archive:
        if not member.isfile():
            continue
        path = member.name.removeprefix(prefix)
        if any(part in {"", ".", ".."} for part in path.split("/")) or "\\" in path:
            raise ValueError(f"noncanonical sdist path: {path}")
        expected = file_mode(path)
        if member.mode != expected:
            raise ValueError(f"sdist mode mismatch: {path} {member.mode:04o} != {expected:04o}")
        found.add(path)
    if not EXECUTABLES <= found:
        raise ValueError(f"sdist missing executables: {sorted(EXECUTABLES - found)}")

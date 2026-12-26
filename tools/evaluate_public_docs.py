"""Reproduce the pinned public-doc coverage comparison without running examples.

Download the exact source files listed in the manifest into a separate directory,
using repo/path as the relative filename. The evaluator is intentionally offline.
Use --engine-root to compare against an extracted, checksum-verified older wheel.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys

STABLE = ["kubectl-1.35", "gh-2.108.0", "helm-3.17.3", "docker-27.5.1",
          "compose-2.39.4", "pip-26.3", "uv-0.13.15", "ripgrep-15.2.0", "terraform-1.11.4"]
EXPANDED = STABLE + ["git-2.56.1", "awscli-2.44.8", "ansible-core-2.21.7",
                     "pnpm-11.25.0", "go-1.27.5", "cargo-1.101.0", "yarn-4.19.0",
                     "npm-12.2.3", "gcloud-596.0.2", "azure-cli-2.94.1"]
SENTINEL = "--docflags-benchmark-unknown-option"
MODES = (("structured", False), ("structured", True), ("usage", False))


def manifest_paths(manifest, root):
    paths = []
    for row in manifest["sources"]:
        repo, revision, path = row["repo"], row["revision"], row["path"]
        if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo) or not re.fullmatch(r"[a-f0-9]{40}", revision):
            raise ValueError("invalid pinned repository or revision")
        relative = PurePosixPath(repo, path)
        if relative.is_absolute() or ".." in relative.parts or "\\" in str(relative):
            raise ValueError("invalid source path")
        file = (root / relative).resolve(strict=True)
        if not file.is_relative_to(root) or not file.is_file() or file.stat().st_size > 1024 * 1024:
            raise ValueError("source outside corpus or too large")
        raw = file.read_bytes()
        if len(raw) != row["size"] or hashlib.sha256(raw).hexdigest() != row["sha256"]:
            raise ValueError(f"source hash mismatch: {relative}")
        if file in paths:
            raise ValueError("duplicate source")
        paths.append(file)
    return paths


def findings_public(report):
    return [{k: row[k] for k in ("file", "line", "flag_line", "column", "command", "flag", "kind", "suggestion")
             if k in row} for row in report["findings"]]


def mutation_controls(paths, root, specs, clean_files):
    from docflags import command_records, compile_scan, source_lint
    from docflags_documents import format_for_path
    plan = compile_scan(specs, "structured")
    assert not any(SENTINEL in flags for flags in specs.values())
    controls = []
    for path in paths:
        rel = path.relative_to(root).as_posix()
        if rel not in clean_files:
            continue
        text = path.read_text(encoding="utf-8")
        lines = text.splitlines(keepends=True)
        fmt = format_for_path(path)
        # One independent mutation per document, selected deterministically:
        # first matched record with a known literal long option as its first
        # post-prefix argument, at an exact physical source location.
        for _, tokens, key in command_records(text, specs, shell_mode="structured",
                                              document_format=fmt, scan_plan=plan):
            if key is None or len(tokens) <= len(key):
                continue
            token = tokens[len(key)]
            flag = token.partition("=")[0]
            loc = getattr(token, "location", {})
            if not re.fullmatch(r"--[A-Za-z0-9][A-Za-z0-9-]*", flag) or flag not in specs[key]:
                continue
            line, col = loc.get("flag_line"), loc.get("column")
            if not isinstance(line, int) or not isinstance(col, int) or line < 1 or col < 1:
                continue
            if line > len(lines) or lines[line-1][col-1:col-1+len(flag)] != flag:
                continue
            modified = lines.copy()
            original = lines[line-1]
            modified[line-1] = original[:col-1] + SENTINEL + original[col-1+len(flag):]
            findings, _ = source_lint("".join(modified), specs, shell_mode="structured",
                                      document_format=fmt, scan_plan=plan)
            detected = (len(findings) == 1 and findings[0]["flag"] == SENTINEL
                        and findings[0].get("flag_line") == line
                        and findings[0].get("column") == col
                        and findings[0]["command"] == " ".join(key))
            controls.append({"file": rel, "line": line, "column": col, "command": " ".join(key),
                             "original_flag": flag, "detected_exactly": detected,
                             "finding_count": len(findings)})
            break
    return {"definition": "One deterministic known-option replacement per finding-free eligible document; synthetic mutation of real text, not an independent accuracy sample.",
            "sentinel": SENTINEL, "tested": len(controls),
            "detected_exactly": sum(row["detected_exactly"] for row in controls),
            "controls": controls}


def evaluate(manifest, root, engine, pnpm_preset=None, skip_mutation_controls=False):
    sys.path.insert(0, str(engine))
    from docflags import source_lint, command_records, __version__
    from docflags_report import audit_files, catalog_scope
    from docflags_presets import PRESETS, load_preset
    from docflags_onboarding import merge_presets
    paths = manifest_paths(manifest, root)
    names = EXPANDED if "awscli-2.44.8" in PRESETS else STABLE
    if pnpm_preset is not None:
        if "pnpm-11.25.0" not in names or pnpm_preset not in PRESETS or not pnpm_preset.startswith("pnpm-"):
            raise ValueError("unavailable pnpm version sensitivity preset")
        names=[pnpm_preset if name=="pnpm-11.25.0" else name for name in names]
    specs = merge_presets(names, load_preset)
    result = {"version": __version__, "presets": names, "modes": {}}
    scopes={}
    for mode, prompted in MODES:
        if mode not in scopes:scopes[mode]=catalog_scope(specs,mode)
        report = audit_files(paths, root, specs, source_lint, command_records, Counter(),
                             mode, scopes[mode], prompted_fences=prompted)
        name = mode + ("-prompted" if prompted else "")
        result["modes"][name] = {
            "summary": report["summary"],
            "files": [{k: row[k] for k in ("file", "read", "checked", "uncatalogued", "ignored", "findings")}
                      for row in report["files"]],
            "findings": findings_public(report)}
        if "coverage_diagnostics" in report:
            result["modes"][name]["coverage_diagnostics"] = report["coverage_diagnostics"]
        if name == "structured" and "coverage_diagnostics" in report and not skip_mutation_controls:
            clean = {row["file"] for row in report["files"] if row["findings"] == 0}
            result["mutation_controls"] = mutation_controls(paths, root, specs, clean)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--corpus", type=Path, required=True)
    parser.add_argument("--engine-root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--pnpm-preset", help="explicit alternative pnpm preset for version sensitivity only")
    parser.add_argument("--skip-mutation-controls", action="store_true", help="audit-only timing without synthetic mutations")
    args = parser.parse_args()
    data = json.loads(args.manifest.read_text())
    result = evaluate(data, args.corpus.resolve(strict=True), args.engine_root.resolve(strict=True),args.pnpm_preset,args.skip_mutation_controls)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()

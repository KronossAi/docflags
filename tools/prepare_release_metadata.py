"""Synchronize release metadata after Development supplies a stable version and changelog."""

import argparse
import json
from pathlib import Path
import re

from tools.release_candidate import VERSION
from tools.release_preflight import check_readme_version, project_version, require, version_literal
from tools.render_pypi_readme import render


ROOT = Path(__file__).resolve().parents[1]


def prepare(root):
    version = project_version(root / "pyproject.toml")
    require(re.fullmatch(VERSION, version) and version_literal(root / "docflags.py") == version,
            "Development must provide matching stable project and engine versions first")
    changes = {}

    def read(name):
        return (root / name).read_text(encoding="utf-8")

    def update_json(name, edit):
        value = json.loads(read(name))
        edit(value)
        if value != json.loads(read(name)):
            changes[name] = json.dumps(value, indent=2, ensure_ascii=False) + "\n"

    changelog = read("CHANGELOG.md")
    draft = re.search(r"^## Unreleased[ \t]*\n(.*?)(?=^## |\Z)", changelog, re.M | re.S)
    if draft:
        require(not re.search(rf"^## {re.escape(version)}[ \t]*$", changelog, re.M),
                "changelog has both Unreleased and the requested stable section")
        require(draft.group(1).lstrip().startswith("- "), "Unreleased needs reviewed changelog entries")
        changes["CHANGELOG.md"] = changelog[:draft.start()] + f"## {version}\n" + draft.group(1) + changelog[draft.end():]
    section = re.search(rf"^## {re.escape(version)}[ \t]*\n(.*?)(?=^## |\Z)",
                        changes.get("CHANGELOG.md", changelog), re.M | re.S)
    require(section and section.group(1).strip(), "missing stable changelog section")
    notes = f".github/releases/v{version}.md"
    if not (root / notes).exists():
        changes[notes] = f"# DocFlags {version}\n\n{section.group(1).strip()}\n"

    for name in ("README.md", "docs/reference-overview.md", "docs/mcp.md"):
        before = read(name)
        after = re.sub(r"^(?:\*\*|>\s+\*\*)This development checkout[^\n]*\n\n",
                       "", before, flags=re.M)
        after = re.sub(rf"(pip install --only-binary=:all: docflags==){VERSION}",
                       lambda match: match[1] + version, after)
        after = re.sub(rf"(uses: KronossAi/docflags@v){VERSION}", lambda match: match[1] + version, after)
        after = re.sub(rf"(uvx --from 'docflags\[mcp\]==){VERSION}(?=' docflags --mcp)",
                       lambda match: match[1] + version, after)
        after = re.sub(rf"^If {VERSION} is not yet available on PyPI,[^\n]*",
                       "Check the exact version on PyPI. Use a reviewed checkout while publication is pending.", after, flags=re.M)
        after = re.sub(rf"(https://pypi\.org/project/docflags/){VERSION}/",
                       lambda match: match[1] + version + "/", after)
        after = re.sub(rf"^For {VERSION}, once the package is available on PyPI, the portable launch command is:",
                       f"For {version}, check PyPI availability before using the portable launch command:", after, flags=re.M)
        if name == "README.md":
            release_summary = (f"> **Release {version}** · [Changelog](CHANGELOG.md). "
                               "Check the version on each distribution channel.")
            if re.search(rf"^> \*\*(?:Version|Release) {VERSION}", after, re.M):
                after = re.sub(rf"^> \*\*(?:Version|Release) {VERSION}[^\n]*",
                               release_summary, after, count=1, flags=re.M)
            else:
                marker = "## "
                at = after.index(marker)
                after = after[:at] + release_summary + "\n\n" + after[at:]
        if name == "docs/reference-overview.md":
            after = re.sub(rf"^This reference describes {VERSION},[^\n]*",
                           "See the changelog for release scope and check each distribution for its actual version.",
                           after, flags=re.M)
        require("This development checkout" not in after, f"review the development notice in {name}")
        if after != before:
            changes[name] = after

    def registry(value):
        require(len(value["packages"]) == 1, "review the registry package inventory")
        package = value["packages"][0]
        require(package["identifier"] == "docflags" and package["registryType"] == "pypi",
                "review the registry package identity")
        pins = [arg for arg in package["runtimeArguments"] if arg["name"] == "--from"]
        require(len(pins) == 1, "review the registry runtime arguments")
        old = value["version"]
        require(re.fullmatch(VERSION, old) and tuple(map(int, old.split("."))) <= tuple(map(int, version.split("."))),
                "registry version would move backwards")
        value["version"] = package["version"] = version
        pins[0]["value"] = f"docflags[mcp]=={version}"

    update_json("server.json", registry)
    for name in ("plugin.json", ".claude-plugin/plugin.json"):
        update_json(name, lambda value: value.update(version=version))

    def claude_marketplace(value):
        plugins = value["plugins"]
        require(len(plugins) == 1 and plugins[0]["name"] == "docflags", "review the Claude marketplace inventory")
        plugins[0]["version"] = version

    update_json(".claude-plugin/marketplace.json", claude_marketplace)
    skill = "skills/docflags/SKILL.md"
    skill_before = read(skill)
    skill_after, count = re.subn(rf'^  version: "{VERSION}"$', f'  version: "{version}"', skill_before, flags=re.M)
    require(count == 1, "review the agent skill version")
    if skill_after != skill_before:
        changes[skill] = skill_after

    presentation = "docs/presentation-platforms.md"
    before = read(presentation)
    editor = json.loads(read("integrations/vscode/package.json"))["version"]
    require(re.fullmatch(VERSION, editor), "invalid VS Code version")
    block = ("<!-- release-candidate:start -->\n"
             f"Reviewed source targets DocFlags {version}, the MCP manifest {version} "
             f"and VS Code {editor}. See the [changelog](../CHANGELOG.md) for scope. "
             "Confirm the public version separately for every channel.\n"
             "<!-- release-candidate:end -->")
    if "<!-- release-candidate:start -->" in before:
        after = re.sub(r"<!-- release-candidate:start -->.*?<!-- release-candidate:end -->",
                       lambda _: block, before, count=1, flags=re.S)
    else:
        title, gap, body = before.partition("\n\n")
        require(bool(gap), "missing presentation heading")
        after = title + gap + block + gap + body
    if before != after:
        changes[presentation] = after

    readme = changes.get("README.md", read("README.md"))
    check_readme_version(readme, version, development=False)
    generated = render(root, source=readme)
    if read("README.pypi.md") != generated:
        changes["README.pypi.md"] = generated
    for name, value in changes.items():
        (root / name).write_text(value, encoding="utf-8", newline="\n")
    print(f"Prepared {version}: {', '.join(changes) or 'metadata already synchronized'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        prepare(ROOT)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"Release metadata: {error}\n")

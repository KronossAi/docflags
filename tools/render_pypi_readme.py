"""Generate PyPI's Markdown from the canonical repository README.

GitHub resolves repository-relative links; package registries do not.
No network request, example execution or release action is performed.
"""
from pathlib import Path
import argparse
import re

ROOT = Path(__file__).resolve().parents[1]
REPO = "https://github.com/KronossAi/docflags"
RAW = "https://raw.githubusercontent.com/KronossAi/docflags/main"
LINK = re.compile(r"(!?\[[^\]\n]+\]\()([^\s)]+)(\))")
BADGE_OUTER = re.compile(r"(\)\]\()([^\s)]+)(\))")


def render(root=ROOT, *, source=None):
    if source is None:
        source = (root / "README.md").read_text(encoding="utf-8")
    def replace(match):
        prefix, url, suffix = match.groups()
        if url.startswith(("https://", "http://", "mailto:", "#")):
            # Local anchors work on both GitHub and PyPI.
            return match.group(0)
        path, sep, fragment = url.partition("#")
        target = root / path
        if not target.exists() or target.resolve().is_relative_to(root.resolve()) is False:
            raise ValueError(f"README local target missing or outside repository: {path}")
        if prefix.startswith("!"):
            base = RAW
        else:
            base = REPO + ("/tree/main" if target.is_dir() else "/blob/main")
        return prefix + base + "/" + path + sep + fragment + suffix
    return "<!-- Generated from README.md. Run python tools/render_pypi_readme.py. -->\n\n" + BADGE_OUTER.sub(replace, LINK.sub(replace, source))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    output = ROOT / "README.pypi.md"
    text = render()
    if args.check:
        if not output.is_file() or output.read_text(encoding="utf-8") != text:
            parser.error("README.pypi.md is stale; regenerate it")
    else:
        output.write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()

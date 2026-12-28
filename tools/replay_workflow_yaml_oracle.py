"""Compare controlled extracted run scalar values with independent Go YAML v3 parser."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from docflags_workflows import blocks
from tools.verified_probe import replay, require
LITERAL_STYLE = 8  # gopkg.in/yaml.v3 LiteralStyle
FIXTURE='''name: test
on: push
jobs:
  linux:
    runs-on: ubuntu-latest
    steps:
      - run: gh pr list --state open
      - run: "gh pr list --state closed"
      - run: |-
          gh pr list --state merged
          gh pr list --state all
      - run: >
          gh pr list
          --state open
      - run: gh pr list --state ${{ inputs.state }}
  windows:
    runs-on: windows-latest
    steps:
      - run: gh pr list --state open
      - run: gh pr list --state closed
        shell: cmd
  dynamic:
    runs-on: ${{ matrix.os }}
    steps:
      - run: gh pr list --state open
'''


def compare(native):
    found = list(blocks(FIXTURE))
    require(len(native) == len(found) == 8, "unexpected workflow inventory")
    checked = abstained = 0
    previous = 0
    for (line, language, values, indent), row in zip(found, native):
        start = row.get("line")
        require(type(start) is int and previous < start <= len(FIXTURE.splitlines()),
                "invalid or duplicate workflow line")
        previous = start
        require(type(row.get("value")) is str and type(row.get("style")) is int,
                "invalid workflow scalar")
        if language.startswith("workflow-"):
            require(line == start, f"abstention line mismatch at {line}")
            abstained += 1
            continue
        require("\n".join(values) == row["value"], f"scalar mismatch at {line}")
        require(line == start + (1 if row["style"] == LITERAL_STYLE else 0), f"workflow line mismatch at {line}")
        checked += 1
    require((checked, abstained) == (5, 3), "unexpected workflow counts")
    return {"literal_run_matches": checked, "explicit_abstentions": abstained}


def main():
    return replay(ROOT / "tools/workflow_yaml_oracle", "gopkg.in/yaml.v3", FIXTURE, compare)


if __name__ == "__main__":
    raise SystemExit(main())

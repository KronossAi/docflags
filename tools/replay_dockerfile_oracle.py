"""Compare controlled RUN extraction against the checksummed BuildKit parser.

Supply the pinned parser probe built from tools/dockerfile_oracle, not a Docker
engine. It only parses fixture text and never pulls images or executes RUN.
"""
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from docflags_dockerfile import records,exec_tokens
from tools.verified_probe import replay, require

FIXTURE='''FROM alpine
RUN gh pr list --unverified
SHELL ["/bin/sh","-c"]
RUN gh pr list \\
  --bad
RUN ["gh","pr","list","--search","$LITERAL"]
RUN --mount=type=cache,target=/tmp gh pr list --bad-mount
RUN <<EOF
RUN not-a-command
EOF
RUN gh pr list --after
FROM other
RUN gh pr list --reset
# docflags:shell=sh
RUN gh pr list --declared
'''


def compare(native):
    runs = {}
    limit = len(FIXTURE.splitlines())
    for row in native:
        start, end = row.get("start"), row.get("end")
        require(type(start) is int and type(end) is int and 1 <= start <= end <= limit,
                "invalid Dockerfile line numbers")
        require(type(row.get("instruction")) is str and type(row.get("json")) is bool,
                "invalid Dockerfile instruction")
        for field in ("args", "flags"):
            value = row.get(field)
            if field == "flags" and value is None:
                continue
            require(type(value) is list and all(type(x) is str for x in value), f"invalid {field}")
        if row["instruction"].upper() == "RUN":
            require(start not in runs, f"duplicate RUN at line {start}")
            runs[start] = row
    checked = skipped = 0
    for line, body, origins, lang in records(FIXTURE):
        require(line in runs, f"missing RUN at line {line}")
        row = runs.pop(line)
        if lang == "dockerfile-exec":
            require(row["json"] and row["args"] == exec_tokens(body), f"exec mismatch at line {line}")
        elif lang.startswith("dockerfile-"):
            skipped += 1
            continue
        else:
            require(not row["json"] and row["args"] == [body], f"shell mismatch at line {line}")
        checked += 1
    require(not runs and (checked, skipped) == (5, 3), "unexpected RUN inventory")
    return {"literal_RUN_matches": checked, "explicit_abstentions": skipped}


def main():
    return replay(ROOT / "tools/dockerfile_oracle", "github.com/moby/buildkit", FIXTURE, compare)


if __name__ == "__main__":
    raise SystemExit(main())

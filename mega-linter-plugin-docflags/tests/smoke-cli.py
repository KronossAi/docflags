"""Smoke test the exact plugin CLI against DocFlags 1.3.0's public wheel."""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

DESCRIPTOR = Path(__file__).resolve().parents[1] / "docflags.megalinter-descriptor.yml"
config = yaml.safe_load(DESCRIPTOR.read_text())
linter = config["linters"][0]
executable = [sys.executable, "-m", "docflags"]
assert subprocess.check_output(executable + ["--version"], text=True).strip() == "docflags 1.3.0"
cases = {
    "good": ("helm install sample ./chart", 0, "1 checked", 0),
    "bad": ("helm install --name sample ./chart", 1, "1 checked", 1),
    "unmatched": ("echo hi", 0, "1 uncatalogued", 0),
    "missing-policy": ("helm install sample ./chart", 2, "docflags check:", None),
    "coverage-gate": ("echo hi", 2, "Coverage gates:", 0),
}
for name, (example, status, expected, count) in cases.items():
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        (root / "README.md").write_text(f"# Fixture\n\n```sh\n{example}\n```\n")
        if name != "missing-policy":
            policy = {
                "schema": "docflags-project/v1",
                "presets": ["helm-3.17.3"],
                "paths": ["README.md"],
                "shell_mode": "structured",
                "require_match": name != "unmatched",
            }
            if name == "coverage-gate":
                policy["require_match"] = True
            (root / ".docflags.json").write_text(json.dumps(policy))
        result = subprocess.run(
            executable + linter["cli_lint_extra_args"], cwd=root,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        )
        assert result.returncode == status, (name, result.returncode, result.stdout)
        assert expected in result.stdout, (name, result.stdout)
        match = re.search(linter["cli_lint_errors_regex"], result.stdout)
        assert (int(match[1]) if match else None) == count, (name, result.stdout)
        print(f"PASS {name}: exit {status}, matching new findings {count}")

# Check the actual SARIF CLI invoked by MegaLinter, including repeated --format.
with tempfile.TemporaryDirectory() as work:
    root = Path(work)
    (root / "README.md").write_text("# Fixture\n\n```sh\nhelm install --name sample ./chart\n```\n")
    (root / ".docflags.json").write_text(json.dumps({
        "schema": "docflags-project/v1",
        "presets": ["helm-3.17.3"],
        "paths": ["README.md"],
        "shell_mode": "structured",
    }))
    result = subprocess.run(
        executable + linter["cli_lint_extra_args"] + linter["cli_sarif_args"], cwd=root,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )
    assert result.returncode == 1, result.stderr
    report = json.loads(result.stdout)
    assert report["version"] == "2.1.0", report
    findings = [item for run in report["runs"] for item in run["results"]]
    assert len(findings) == 1, findings
    assert "--name" in findings[0]["message"]["text"], findings
    location = findings[0]["locations"][0]["physicalLocation"]
    assert location["artifactLocation"]["uri"] == "README.md", findings
    assert location["region"]["startLine"] == 4, findings
    print("PASS sarif: exit 1, 1 finding at README.md:4")

"""Replay source-observation evidence on clean, pinned public checkouts.

No example, target project code, installer or help executable is run. Supply a
corpus directory containing black/, typer/, pip-audit/ and semantic-release/ at recorded commits.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from docflags_discovery import discover


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--corpus",type=Path,required=True)
    args=p.parse_args()
    fixtures=json.loads((ROOT/"fixtures/benchmark/source-observation-smoke.json").read_text())
    for row in fixtures["repositories"]:
        workspace=(args.corpus/row["checkout"]).resolve(strict=True)
        command=["git","-c","core.fsmonitor=false","-C",str(workspace)]
        head=subprocess.check_output([*command,"rev-parse","HEAD"],text=True,timeout=10).strip()
        if head!=row["commit"] or subprocess.check_output([*command,"status","--porcelain","--untracked-files=all"],text=True,timeout=10).strip():
            raise ValueError("different revision or modified checkout: "+row["checkout"])
        report=discover(workspace,include_source=True);observed=report["source_observations"]
        encoded=json.dumps(observed,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()
        actual={"documents_read":report["summary"]["documents_read"],"documentation_partial":report["partial"],
                "authoritative_python_prefixes":report["source_discovery"]["summary"]["exportable_prefixes"],
                "indexed_source_scopes":observed["indexed_source_scopes"],"distinct_observations":len(observed["observations"]),
                "summary":observed["summary"],"stop_reasons":observed["stop_reasons"],"observations_sha256":hashlib.sha256(encoded).hexdigest()}
        if "authoritative_yargs_prefixes" in row:
            actual["authoritative_yargs_prefixes"]=report["yargs_source_discovery"]["summary"]["exportable_prefixes"]
        if any(row[key]!=value for key,value in actual.items()):raise ValueError("evidence replay mismatch: "+row["checkout"])
        print(row["checkout"],actual["summary"],"digest matched")


if __name__=="__main__":main()

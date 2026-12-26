"""Replay pinned document-version evidence against an exact local corpus.

Provide the two repositories' selected files at corpus/owner/repo/path, using
only the recorded immutable revisions and SHA-256 digests. No target code runs.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from docflags_version_targets import scan_documents
from docflags_target_audit import audit_targets
from docflags_io import read_text, workspace_path


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--corpus",type=Path,required=True)
    args=p.parse_args()
    fixture=json.loads((ROOT/"fixtures/benchmark/document-version-evidence-smoke.json").read_text())
    for row in fixture["repositories"]:
        workspace=(args.corpus/row["repository"]).resolve(strict=True)
        for source in row["sources"]:
            path=workspace/source["path"]
            if any(part.is_symlink() for part in (path,*path.parents) if part!=workspace and part.is_relative_to(workspace)):raise ValueError("unsafe corpus file")
            real=workspace_path(workspace,path,file=True)
            if hashlib.sha256(read_text(real,2*1024*1024).encode()).hexdigest()!=source["sha256"]:raise ValueError("corpus hash mismatch: "+source["path"])
        report=scan_documents(workspace)
        digest=hashlib.sha256(json.dumps(report,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()
        if digest!=row["report_sha256"] or report["target_status_counts"]!=row["target_status_counts"] or report["summary"]!=row["summary"] or report["partial"]!=row["partial"]:
            raise ValueError("different version evidence: "+row["repository"])
        if "target_audit" in row:
            audit=audit_targets(workspace,prompted_fences=True)
            if any(audit[key]!=value for key,value in row["target_audit"].items()):raise ValueError("different targeted audit: "+row["repository"])
        print(row["repository"],report["target_status_counts"],"digest matched")


if __name__=="__main__":main()

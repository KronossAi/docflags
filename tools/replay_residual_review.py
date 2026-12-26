"""Reconcile the manually reviewed residual ledger with exact frozen inputs."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from docflags import command_records,compile_scan
from docflags_documents import format_for_path
from docflags_onboarding import merge_presets
from docflags_presets import load_preset
from docflags_report import comment_or_blank
from tools.evaluate_public_docs import manifest_paths


def replay(corpus, *, allow_resolved=False):
    base=ROOT/"fixtures/benchmark"
    raw=(base/"heldout-public-docs-manifest.json").read_bytes()
    manifest=json.loads(raw)
    ledger=json.loads((base/"heldout-residual-review.json").read_text())
    if hashlib.sha256(raw).hexdigest()!=ledger["manifest_sha256"]:
        raise ValueError("review does not match frozen manifest")
    paths=manifest_paths(manifest,corpus)
    if {p for p in corpus.rglob("*") if p.is_file() or p.is_symlink()}!=set(paths) or any(p.is_symlink() for p in corpus.rglob("*")):
        raise ValueError("unexpected frozen corpus files")
    presets=json.loads((base/"heldout-system-development-replay.json").read_text())["real_coverage_expanded"]["presets"]
    specs=merge_presets(presets,load_preset);plan=compile_scan(specs,"structured")
    actual=[];total=0
    for source,file in zip(manifest["sources"],paths):
        doc=file.read_text();lines=doc.splitlines();c=Counter()
        for line,words,key,reason in command_records(doc,specs,shell_mode="structured",
                scan_plan=plan,document_format=format_for_path(file),with_diagnostics=True):
            if not words and comment_or_blank(lines[line-1]):continue
            total+=1;c[line]+=1
            if key is not None:continue
            actual.append({k:source[k] for k in ("repo","path","revision")}|{
                "line":line,"record_at_line":c[line],"reason":reason,
                "line_sha256":hashlib.sha256(lines[line-1].encode()).hexdigest()})
    expected=[{k:v for k,v in item.items() if k not in {"id","category","review"}} for item in ledger["records"]]
    if allow_resolved:
        # A later engine may resolve former residuals, but never silently add
        # unreviewed residuals or change the historical denominator.
        if any(row not in expected for row in actual) or total!=ledger["raw_records"]:
            raise ValueError("unreviewed residual or changed raw denominator")
        if actual != [row for row in expected if row in actual]:
            raise ValueError("residual record order changed")
    elif actual!=expected or total!=ledger["raw_records"] or total-len(actual)!=ledger["matched_records"]:
        raise ValueError("baseline changed; manually review the ledger rather than silently relabeling cases")
    counts=Counter(x["category"] for x in ledger["records"])
    if dict(counts)!=ledger["categories"] or sum(counts.values())!=ledger["unmatched_records"]:
        raise ValueError("review labels fail reconciliation")
    result={"raw_records":total,"matched_records":total-len(actual),"unmatched_records":len(actual),"categories":dict(counts)}
    if allow_resolved:
        result['resolved_record_ids']=[row['id'] for row,identity in zip(ledger['records'],expected) if identity not in actual]
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus",type=Path,required=True)
    parser.add_argument("--allow-resolved",action="store_true",help="report resolved original cases without rewriting their labels")
    args=parser.parse_args()
    print(json.dumps(replay(args.corpus.resolve(strict=True),allow_resolved=args.allow_resolved),indent=2,sort_keys=True))


if __name__=="__main__":
    main()

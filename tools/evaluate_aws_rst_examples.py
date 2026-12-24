"""Replay the exact pinned AWS RST sample, offline and without running examples."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

from evaluate_public_docs import manifest_paths


def replay(manifest, root, engine, mutate):
    sources = [row for row in manifest["sources"] if row["repo"]=="aws/aws-cli"]
    paths = manifest_paths({"sources":sources}, root)
    sys.path.insert(0,str(engine))
    from docflags_presets import load_preset
    from docflags_report import inspect_document
    from docflags_documents import rst_blocks
    spec = load_preset("awscli-2.44.8")
    totals, outcomes, reasons, events = Counter(), Counter(), Counter(), Counter()
    results, mutations = [], []
    for row, path in zip(sources,paths):
        raw=path.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=row["sha256"]:
            raise ValueError("source changed after manifest validation")
        text=raw.decode("utf-8")
        report=inspect_document(text,spec,shell_mode="structured",document_format="rst")
        counts={key:report["summary"][key] for key in ("read","checked","uncatalogued","ignored")}
        findings=[{k:f[k] for k in ("line","flag_line","column","command","flag") if k in f}
                  for f in report["findings"]]
        counts["findings"]=len(findings)
        totals.update(counts)
        diagnostics=report["coverage_diagnostics"]
        outcomes.update(diagnostics["check_outcomes"]);reasons.update(diagnostics["record_reasons"]);events.update(diagnostics["scope_events"])
        results.append({k:row[k] for k in ("repo","revision","path","sha256")} |
                       counts | {"finding_locations":findings,"check_outcomes":diagnostics["check_outcomes"]})
        if not mutate:
            continue
        lines=text.splitlines(keepends=True)
        for line,label,_ in rst_blocks(text,aws_examples=True):
            if label!="aws-rst-example":
                continue
            original=lines[line-1]
            prefix=re.match(r"    aws[ \t]+[a-z0-9-]+[ \t]+[a-z0-9-]+",original)
            if not prefix:
                continue
            sentinel="--docflags-rst-mutation-unknown"
            if sentinel in text:
                raise ValueError("mutation sentinel already present")
            lines[line-1]=original[:prefix.end()]+" "+sentinel+original[prefix.end():]
            modified=inspect_document("".join(lines),spec,shell_mode="structured",document_format="rst")
            hits=[f for f in modified["findings"] if f["flag"]==sentinel]
            exact=(len(hits)==1 and hits[0]["flag_line"]==line and hits[0]["column"]==prefix.end()+2
                   and len(modified["findings"])==len(findings)+1)
            mutations.append({"path":row["path"],"source_line":line,
                              "flag_column":prefix.end()+2,"detected_exactly":exact})
            break
    return {"sources":results,"totals":dict(totals),"check_outcomes":dict(outcomes),
            "record_reasons":dict(reasons),"scope_events":dict(events),"mutations":mutations}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest",type=Path,required=True)
    parser.add_argument("--corpus",type=Path,required=True)
    parser.add_argument("--engine-root",type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument("--mutate",action="store_true",help="insert one invented flag per eligible document in memory")
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    result=replay(json.loads(args.manifest.read_text()),args.corpus.resolve(strict=True),
                  args.engine_root.resolve(strict=True),args.mutate)
    args.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")


if __name__=="__main__":
    main()

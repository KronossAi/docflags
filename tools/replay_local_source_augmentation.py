"""Reproduce the separate source-aware evidence replay without executing code."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from docflags_discovery import discover
from tools.evaluate_public_docs import manifest_paths


def replay(root):
    base=ROOT/"fixtures/benchmark"
    docs=json.loads((base/"heldout-public-docs-manifest.json").read_text())
    source=json.loads((base/"heldout-local-source-manifest.json").read_text())
    paths=manifest_paths(docs,root)+manifest_paths(source,root)
    if {p for p in root.rglob("*") if p.is_file() or p.is_symlink()}!=set(paths) or any(p.is_symlink() for p in root.rglob("*")):
        raise ValueError("unexpected source-enriched corpus files")
    presets=json.loads((base/"heldout-system-development-replay.json").read_text())["real_coverage_expanded"]["presets"]
    output=[]
    for repo in sorted({s["repo"] for s in source["sources"]}):
        report=discover(root/repo,presets=presets,interpret=True)
        definitions=report["interpretation"]["definitions"]
        expected=[s for s in source["sources"] if s["repo"]==repo]
        for s in expected:
            name="make install" if s["path"]=="Makefile" else "./"+s["path"]
            row=next((x for x in definitions if x["command"]==name),None)
            if row is None or row.get("provenance",{}).get("source",{}).get("sha256")!=s["sha256"]:
                raise ValueError("source definition not established: "+name)
            output.append({"repository":repo,"revision":s["revision"],"documented_command":name,
                           "source":row["provenance"]["source"],"scope_kind":row["scope_kind"],
                           "argument_contract":row.get("argument_contract","unresolved"),
                           "runtime_behavior":row["runtime_behavior"]})
    return {"schema":"docflags-local-source-augmentation/v1",
            "definition":"Eight formerly source-absent local references now have fresh, pinned declaration evidence. No full flag check or execution claim. Separate from original raw coverage benchmark.",
            "source_manifest_sha256":hashlib.sha256((base/"heldout-local-source-manifest.json").read_bytes()).hexdigest(),
            "references":len(output),"source_definitions_established":len(output),
            "complete_argument_contracts":sum(x["argument_contract"] not in {"not-established","declaration-only","unresolved"} for x in output),
            "definitions":output}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    a=parser.parse_args()
    result=replay(a.corpus.resolve(strict=True))
    a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print({k:result[k] for k in ("references","source_definitions_established","complete_argument_contracts")})


if __name__=="__main__":
    main()

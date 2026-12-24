"""Reproduce the pinned public-metadata suggestion smoke test offline."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from docflags_suggest import FILES, scan
from evaluate_public_docs import manifest_paths


def replay(evidence, corpus):
    rows=[row for row in evidence["sources"] if row.get("status")!="retrieval-failed"]
    paths=manifest_paths({"sources":rows},corpus)
    for row,path in zip(rows,paths):
        if row["path"] not in FILES:
            raise ValueError("unexpected source filename")
        # Isolate each one-file sample: other metadata in the checkout
        # must not silently change the historical evidence.
        with tempfile.TemporaryDirectory() as work:
            root=Path(work)
            (root/row["path"]).write_bytes(path.read_bytes())
            result=scan(root)
        for key in ("tools","suggested_presets"):
            if result[key]!=row[key]:
                raise ValueError(f"{row['repo']}/{row['path']}: {key} differs")
        print(f"{row['repo']}/{row['path']}: verified")
    print(f"{len(rows)} pinned metadata samples verified")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence",type=Path,required=True)
    parser.add_argument("--corpus",type=Path,required=True)
    args=parser.parse_args()
    replay(json.loads(args.evidence.read_text()),args.corpus.resolve(strict=True))


if __name__=="__main__":
    main()

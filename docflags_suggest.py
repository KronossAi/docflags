"""Read-only, bounded version-declaration discovery for catalog suggestions."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
import sys

from docflags_io import read_text, reject_duplicate_keys, workspace_path
from docflags_presets import PRESETS

SCHEMA = "docflags-preset-suggestions/v1"
MAX_BYTES = 256 * 1024
MAX_EVIDENCE_PER_FILE = 128
FILES = ("package.json", ".tool-versions", ".terraform-version", ".go-version",
         "go.mod", "requirements.txt", "requirements-dev.txt", "requirements-ci.txt", ".docflags.json")
FAMILIES = {name.rsplit("-", 1)[0] for name in PRESETS}
TOOL_NAMES = {name:name for name in FAMILIES} | {
    "golang":"go", "github-cli":"gh", "docker-compose":"compose", "docker-buildx":"buildx",
    "google-cloud-sdk":"gcloud", "aws-cli":"awscli", "rg":"ripgrep",
}
EXACT = re.compile(r"(?:0|[1-9][0-9]{0,5})(?:\.(?:0|[1-9][0-9]{0,5})){1,2}\Z")
MANAGER = re.compile(r"(npm|pnpm|yarn)@(.{1,160})\Z")
INTEGRITY = re.compile(r"\+sha(224|256|384|512)\.([0-9a-fA-F]+)\Z")
REQ = re.compile(r"(?i)^(pip|ansible-core|awscli|uv|azure-cli)\s*(.*?)\s*$")
# The short kubectl preset name represents the exact captured v1.35.0 binary.
# A minor-only declaration does not prove that patch version.
EXACT_PRESETS = {name.rsplit("-",1)[0]: {} for name in PRESETS}
for name in PRESETS:
    family, version = name.rsplit("-",1)
    EXACT_PRESETS[family]["1.35.0" if name=="kubectl-1.35" else version] = name
DEFINITION = ("Suggestions describe exact version declarations, not installed or runtime versions. "
              "Ranges, conflicting declarations and unavailable versions are not guessed. "
              "No files are modified, no commands run, and no network requests are made.")


def exact_version(value, family):
    if not isinstance(value,str):
        return None
    if family=="go" and value.startswith("go"):
        value=value[2:]
    if value.startswith("v"):
        value=value[1:]
    if not EXACT.fullmatch(value):
        return None
    # npm-family and most native CLIs use three-part versions.
    # pip uses PEP 440 releases with two components too.
    if value.count(".")==1 and family not in {"pip","coreutils"}:
        return None
    return value


def evidence(family, value, file, field, kind="pin", line=None):
    """Report only validated version strings and fixed field names, never raw values."""
    row={"family":family,"file":file,"field":field,"kind":kind,
         "version":(value if kind=="minimum" and family=="go" and isinstance(value,str) and EXACT.fullmatch(value) else exact_version(value,family))}
    if line is not None:
        row["line"]=line
    return row


def manager_version(value):
    """Ignore a well-formed Corepack integrity suffix, without exposing it."""
    if not isinstance(value,str):
        return None
    match=INTEGRITY.search(value)
    if match and len(match[2])==int(match[1])//4:
        return value[:match.start()]
    return value


def decode_json(text):
    def bad_constant(_):
        raise ValueError("invalid JSON constant")
    value=json.loads(text,object_pairs_hook=reject_duplicate_keys,parse_constant=bad_constant)
    if not isinstance(value,dict):
        raise ValueError("expected JSON object")
    return value


def package_evidence(text, file):
    doc=decode_json(text)
    rows=[]
    pm=doc.get("packageManager")
    if isinstance(pm,str) and (match:=MANAGER.fullmatch(pm)):
        rows.append(evidence(match[1],manager_version(match[2]),file,"packageManager"))
    elif isinstance(pm,str):
        family=pm.partition("@")[0]
        if family in {"npm","pnpm","yarn"}:
            rows.append(evidence(family,None,file,"packageManager"))
    dev=doc.get("devEngines")
    if isinstance(dev,dict):
        manager=dev.get("packageManager")
        if isinstance(manager,dict) and manager.get("name") in ("npm","pnpm","yarn"):
            rows.append(evidence(manager["name"],manager_version(manager.get("version")),file,"devEngines.packageManager"))
        # Arrays or other policies are not a single declared selected version.
        elif isinstance(manager,list):
            for value in manager:
                if isinstance(value,dict) and value.get("name") in ("npm","pnpm","yarn"):
                    if len(rows) >= MAX_EVIDENCE_PER_FILE:
                        raise ValueError("too many version declarations")
                    rows.append(evidence(value["name"],None,file,"devEngines.packageManager"))
    volta=doc.get("volta")
    if isinstance(volta,dict):
        for family in ("npm","pnpm","yarn"):
            if family in volta:
                rows.append(evidence(family,volta[family],file,"volta."+family))
    engines=doc.get("engines")
    if isinstance(engines,dict):
        for family in ("npm","pnpm","yarn"):
            if family in engines:
                rows.append(evidence(family,engines[family],file,"engines."+family,"constraint"))
    return rows


def line_evidence(text,file):
    rows=[]
    if file in (".terraform-version",".go-version"):
        family="terraform" if file==".terraform-version" else "go"
        meaningful=[(i,line.strip()) for i,line in enumerate(text.splitlines(),1) if line.strip()]
        if meaningful:
            line,value=meaningful[0]
            rows.append(evidence(family,value if len(meaningful)==1 else None,file,"version",line=line))
        return rows
    for i,raw in enumerate(text.splitlines(),1):
        if file==".tool-versions":
            words=raw.partition("#")[0].split()
            if words and words[0] in TOOL_NAMES:
                family=TOOL_NAMES[words[0]]
                if len(rows)+max(1,len(words)-1)>MAX_EVIDENCE_PER_FILE:
                    raise ValueError("too many version declarations")
                for value in words[1:] or [None]:
                    rows.append(evidence(family,value,file,"tool-version",line=i))
        elif file=="go.mod":
            # "go" is a minimum language/toolchain version; only an explicit
            # "toolchain goX.Y.Z" names a preferred toolchain version.
            line=raw.partition("//")[0].rstrip()
            if (match:=re.fullmatch(r"toolchain[ \t]+(\S+)",line)):
                rows.append(evidence("go",match[1],file,"toolchain","preferred-toolchain",i))
            elif (match:=re.fullmatch(r"go[ \t]+(\S+)",line)):
                rows.append(evidence("go",match[1],file,"go","minimum",i))
        elif file.startswith("requirements"):
            # Never follow -r/-c, URLs, markers, extras or environment data.
            line=raw.strip()
            if not line or line.startswith("#"):
                continue
            match=REQ.fullmatch(line.partition(" #")[0].rstrip())
            if not match:
                continue
            family,rest=match[1].lower(),match[2]
            # Do not mistake packages like pip-tools or uvicorn for CLI pins.
            if rest and not rest.startswith(("==","~","<",">","!","[",";","@","=")):
                continue
            value=rest[2:].strip() if rest.startswith("==") and not rest.startswith("===") else None
            rows.append(evidence(family,value,file,"requirement","dependency-pin",i))
        if len(rows)>MAX_EVIDENCE_PER_FILE:
            raise ValueError("too many version declarations")
    return rows


def extract_metadata(text, file):
    """Parse one supported literal document without touching the filesystem."""
    configured = []
    if file == ".docflags.json":
        doc = decode_json(text)
        if doc.get("schema") != "docflags-project/v1":
            raise ValueError("unrecognized project configuration schema")
        values = doc.get("presets", [])
        if not isinstance(values, list) or len(values) > MAX_EVIDENCE_PER_FILE:
            raise ValueError("invalid configured presets")
        configured = sorted({x for x in values if isinstance(x, str) and x in PRESETS})
        extracted = []
    else:
        extracted = package_evidence(text, file) if file == "package.json" else line_evidence(text, file)
    if len(extracted) > MAX_EVIDENCE_PER_FILE:
        raise ValueError("too many version declarations")
    return extracted, configured


def suggest_from_metadata(metadata):
    """Accept only literal, allowlisted metadata; never resolve a supplied path."""
    if not isinstance(metadata, dict) or not 1 <= len(metadata) <= len(FILES):
        raise ValueError("provide a nonempty mapping of supported metadata filenames to text")
    if any(not isinstance(file, str) or file not in FILES for file in metadata):
        raise ValueError("unsupported metadata filename; use only the fixed root filenames")
    total = 0
    for value in metadata.values():
        if not isinstance(value, str) or len(value) > MAX_BYTES:
            raise ValueError("metadata must be bounded UTF-8 text")
        try:
            size = len(value.encode("utf-8"))
        except UnicodeError:
            raise ValueError("metadata must be valid UTF-8 text") from None
        total += size
        if total > MAX_BYTES:
            raise ValueError(f"combined metadata must not exceed {MAX_BYTES} UTF-8 bytes")
    rows = []
    sources = []
    configured = []
    for file in FILES:
        if file not in metadata:
            continue
        try:
            extracted, selected = extract_metadata(metadata[file], file)
            rows.extend(extracted)
            configured.extend(selected)
            sources.append({"file": file, "status": "read", "declarations": len(extracted)})
        except (ValueError, TypeError, RecursionError, RuntimeError):
            sources.append({"file": file, "status": "skipped-invalid-or-unreadable"})
    return summarize(rows, sources, configured)


def scan(root):
    root=Path(root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("root must be a directory")
    rows=[];sources=[];configured=[]
    for file in FILES:
        path=root/file
        try:
            if path.is_symlink():
                sources.append({"file":file,"status":"skipped-symlink"})
                continue
            if not path.exists():
                continue
            resolved=workspace_path(root,path,file=True)
            text=read_text(resolved,MAX_BYTES)
            if path.is_symlink():
                raise ValueError("symbolic link input")
            extracted, selected = extract_metadata(text, file)
            rows.extend(extracted)
            configured.extend(selected)
            sources.append({"file":file,"status":"read","declarations":len(extracted)})
        except (OSError,ValueError,TypeError,RecursionError,RuntimeError):
            # Never disclose arbitrary malformed fields, credentials, absolute
            # paths or file contents in the report.
            sources.append({"file":file,"status":"skipped-invalid-or-unreadable"})
    return summarize(rows,sources,configured)


def summarize(rows,sources,configured):
    groups=defaultdict(list)
    for row in rows:
        groups[row["family"]].append(row)
    result=[];suggested=[]
    for family,values in sorted(groups.items()):
        pins=[x for x in values if x["kind"] not in {"constraint","minimum"}]
        constraints=[x for x in values if x["kind"]=="constraint"]
        versions={x["version"] for x in pins if x["version"] is not None}
        exact_constraints={x["version"] for x in constraints if x["version"] is not None}
        row={"family":family,"declared_versions":sorted(versions),"evidence":values,
             "available_presets":sorted(EXACT_PRESETS[family].values()),"suggested_preset":None}
        if len(versions)>1 or (versions and exact_constraints-versions):
            row["status"]="conflicting-versions"
        elif not pins:
            row["status"]="constraint-only"
        elif any(x["version"] is None for x in pins):
            row["status"]="unresolved-version"
        elif len(versions)==1:
            version=next(iter(versions));preset=EXACT_PRESETS[family].get(version)
            # A Go language minimum higher than the declared toolchain is
            # contradictory; a non-exact minimum is not itself a toolchain pin.
            minimums=[x["version"] for x in values if x["kind"]=="minimum" and x["version"]]
            if family=="go" and any(tuple(map(int,x.split(".")))>tuple(map(int,version.split("."))) for x in minimums):
                row["status"]="conflicting-versions"
            elif preset is None:
                row["status"]="catalog-unavailable"
            else:
                row["status"]="exact-declaration"
                row["suggested_preset"]=preset
                row["command_count"]=len(PRESETS[preset]["commands"])
                suggested.append(preset)
        else:
            row["status"]="unresolved-version"
        row["configured_presets"]=[p for p in configured if p.rsplit("-",1)[0]==family]
        if row["configured_presets"] and row["suggested_preset"] and row["configured_presets"]!=[row["suggested_preset"]]:
            row["configured_version_mismatch"]=True
        result.append(row)
    return {"schema":SCHEMA,"definition":DEFINITION,"sources":sources,
            "tools":result,"suggested_presets":sorted(suggested),
            "configured_presets":configured}


def main(argv):
    parser=argparse.ArgumentParser(prog="docflags suggest-presets",
                                   description="Suggest exact bundled catalogs from local, explicitly declared tool versions.")
    parser.add_argument("--root",type=Path,default=Path("."))
    parser.add_argument("--format",choices=("text","json"),default="text")
    parser.add_argument("--documents",action="store_true",help="report explicit per-document target directives and contextual version candidates")
    parser.add_argument("--exclude",action="append",default=[],metavar="GLOB",help="exclude documents from --documents scan")
    args=parser.parse_args(argv)
    if args.exclude and not args.documents:parser.error("--exclude requires --documents")
    try:
        report=scan(args.root)
        if args.documents:
            from docflags_version_targets import scan_documents
            report["document_versions"]=scan_documents(args.root,exclusions=args.exclude)
    except (OSError,ValueError,RuntimeError):
        print("docflags suggest-presets: invalid or inaccessible root",file=sys.stderr)
        return 2
    if args.format=="json":
        print(json.dumps(report,indent=2))
    else:
        print(DEFINITION)
        for row in report["tools"]:
            version=", ".join(row["declared_versions"]) or "no exact pin"
            print(f"{row['family']}: {version} — {row['status']}")
            if row["suggested_preset"]:
                print(f"  suggested: {row['suggested_preset']} ({row['command_count']} prefixes)")
            for item in row["evidence"]:
                location=f":{item['line']}" if "line" in item else ""
                print(f"  {item['file']}{location} [{item['field']}; {item['kind']}]")
            if row.get("configured_version_mismatch"):
                print("  configured preset differs from the declared version")
        for source in report["sources"]:
            if source["status"]!="read":
                print(f"{source['file']}: {source['status']}")
        if "document_versions" in report:
            version_report=report["document_versions"]
            print("Document targets (explicit only; project metadata is contextual):")
            for row in version_report["documents"]:
                target=row["target"];context=row["project_context"] or {}
                print(f"  {row['file']}:{row['lines'][0]} {','.join(row['families'])} [{target['status']}]"
                      + (" " + target["preset"] if target["preset"] else "")
                      + (" (project candidate: " + context["candidate_preset"] + ")" if context.get("candidate_preset") else ""))
            if version_report["partial"]:print("Partial document inventory; inspect JSON limits.")
        if report["suggested_presets"]:
            print("Review before use: "+" ".join("--preset "+x for x in report["suggested_presets"]))
        else:
            print("No exact catalog suggestion. Choose explicit versions manually.")
    return 0

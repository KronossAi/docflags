"""Read-only per-document/region version evidence for documented CLI examples.

An explicit top-level Markdown directive selects a documented target, not a
runtime version. Ancestor tool/package metadata is contextual evidence only.
This module does not run commands, guess versions or modify configuration.
"""
from collections import Counter
from pathlib import Path
import re

from docflags_io import read_text, workspace_path
from docflags_suggest import EXACT_PRESETS, exact_version, scan

SCHEMA="docflags-document-version-evidence/v1"
MAX_DOCUMENTS=512
MAX_RECORDS=20000
MAX_ROWS=1000
MAX_DIRECTIVES=128
MAX_CONTEXT_DIRS=64
MAX_CONTEXT_DEPTH=16
MAX_LOCATIONS=3
DIRECTIVE=re.compile(r"<!-- docflags:target[ \t]+([^<>\r\n]+?)[ \t]*-->[ \t]*\Z")
# Only these package versions have verified npm registry bin metadata and a
# matching bundled catalog. The pnpm 12 npm package pins the native binary.
# See fixtures/benchmark/pinned-npm-invocation-evidence.json.
PINNED_PACKAGE_PRESETS={('pnpm','11.25.0'):'pnpm-11.25.0',('pnpm','12.30.1'):'pnpm-12.30.1',('npm','12.2.3'):'npm-12.2.3'}
DEFINITION=("Explicit Markdown target directives, code-fence targets and supported literal exact npm package invocations describe the intended target version. "
            "Project metadata is a contextual candidate, never proof of a documented or installed version. "
            "Missing, conflicting, malformed and unsupported declarations are not guessed. "
            "No command, installer, project code or network request is run.")


def family_of(preset):
    return preset.rsplit("-",1)[0]


class Targets:
    def __init__(self,file):
        self.file=file;self.states={};self.fence_states={};self.fence_blocked_line=None
        self.count=0;self.malformed=0;self.blocked_line=None

    def record(self,line,text):
        self.count+=1
        if self.count>MAX_DIRECTIVES:
            self.states.clear();self.blocked_line=line;return
        match=DIRECTIVE.fullmatch(text) if len(text)<=1024 else None
        tokens=match[1].split() if match else []
        groups={}
        valid=bool(tokens) and len(tokens)<=16
        if valid:
            for token in tokens:
                family,sep,value=token.partition("=")
                if not sep or family not in EXACT_PRESETS or not value:
                    valid=False;break
                groups.setdefault(family,[]).append(exact_version(value,family))
        if not valid:
            self.malformed+=1;self.states.clear();self.blocked_line=line;return
        self.apply(groups,self.states,line,"document-directive")

    def apply(self,groups,destination,line,kind):
        for family,values in groups.items():
            versions=sorted({x for x in values if x is not None});preset=None
            if len(versions)>1 or versions and None in values:status="conflicting-document-targets"
            elif not versions:status="unresolved-document-target"
            else:
                preset=EXACT_PRESETS[family].get(versions[0])
                status="exact-document-target" if preset else "target-catalog-unavailable"
            destination[family]={"status":status,"versions":versions,"preset":preset,
                "source":{"kind":kind,"file":self.file,"line":line}}

    def fence_event(self,event,line,info):
        self.fence_states.clear();self.fence_blocked_line=None
        if event!="open" or not info:return
        tokens=[x for x in info.split()[1:] if x=="docflags-target" or x.startswith("docflags-target=")]
        if not tokens:return
        self.count+=1
        if self.count>MAX_DIRECTIVES:
            self.states.clear();self.blocked_line=line;return
        valid=len(tokens)<=16 and len(info)<=1024;groups={}
        if valid:
            for token in tokens:
                key,sep,spec=token.partition("=");family,at,value=spec.partition("@")
                if not sep or not at or not value or family not in EXACT_PRESETS:valid=False;break
                groups.setdefault(family,[]).append(exact_version(value,family))
        if not valid:
            self.malformed+=1;self.fence_blocked_line=line;return
        self.apply(groups,self.fence_states,line,"code-fence-target")

    def state(self,family):
        if self.count<=MAX_DIRECTIVES:
            if family in self.fence_states:return self.fence_states[family]
            if self.fence_blocked_line is not None:
                return {"status":"malformed-target-context","versions":[],"preset":None,
                        "source":{"kind":"blocked-code-fence-target","file":self.file,"line":self.fence_blocked_line}}
        if family in self.states:return self.states[family]
        if self.blocked_line is not None:
            status="document-directive-limit" if self.count>MAX_DIRECTIVES else "malformed-target-context"
            return {"status":status,"versions":[],"preset":None,
                "source":{"kind":"blocked-document-directive","file":self.file,"line":self.blocked_line}}
        return {"status":"no-document-target","versions":[],"preset":None,"source":None}


class Contexts:
    """Bound nearest-ancestor contextual metadata discovery, cached per scan."""
    def __init__(self,root):
        self.root=root;self.cache={};self.limited=False

    def get(self,directory):
        if directory not in self.cache:
            if len(self.cache)>=MAX_CONTEXT_DIRS:self.limited=True;return None
            self.cache[directory]=scan(directory)
        return self.cache[directory]

    def candidate(self,directory,family):
        for depth in range(MAX_CONTEXT_DEPTH):
            metadata=self.get(directory)
            if metadata is None:return {"status":"context-limit","candidate_preset":None}
            group=next((x for x in metadata["tools"] if x["family"]==family),None)
            configured=[x for x in metadata["configured_presets"] if family_of(x)==family]
            incomplete=any(source["status"]!="read" for source in metadata["sources"])
            if group or configured or incomplete:
                loc=directory.relative_to(self.root).as_posix()
                values=group["declared_versions"] if group else []
                candidate=None
                reason="incomplete-context" if incomplete else group["status"] if group else "configured-candidate"
                if not incomplete:
                    suggestion=group["suggested_preset"] if group else None
                    if len(configured)>1 or configured and suggestion and configured!=[suggestion]:reason="conflicting-context"
                    elif suggestion:candidate=suggestion
                    elif group and group["status"]=="lockfile-resolved-candidate" and len(group.get("locked_presets",[]))==1:
                        locked=group["locked_presets"][0]
                        if configured and configured!=[locked]:reason="conflicting-context"
                        else:candidate=locked
                    elif group and group["status"]=="lockfile-manager-resolved-candidate" and len(group.get("locked_manager_presets",[]))==1:
                        manager=group["locked_manager_presets"][0]
                        if configured and configured!=[manager]:reason="conflicting-context"
                        else:candidate=manager
                    elif group and group["status"]=="project-release-candidate" and len(group.get("project_release_presets",[]))==1:
                        release=group["project_release_presets"][0]
                        if configured and configured!=[release]:reason="conflicting-context"
                        else:candidate=release
                    elif not group and len(configured)==1:candidate=configured[0]
                evidence=[]
                for item in (group["evidence"] if group else [])[:MAX_LOCATIONS]:
                    row={key:item[key] for key in ("file","field","kind","version","line") if key in item}
                    row["file"]=(directory/item["file"]).relative_to(self.root).as_posix();evidence.append(row)
                return {"status":reason,"directory":loc,"declared_versions":values,
                        "configured_presets":configured,"candidate_preset":candidate,"evidence":evidence}
            if directory==self.root:return {"status":"no-project-context","candidate_preset":None}
            directory=directory.parent
        self.limited=True
        return {"status":"context-depth-limit","candidate_preset":None}


def command_families(words,prefixes,lengths,roots):
    """Known literal CLI-family identity, without guessing shared-root routing."""
    if not words or words[0] not in roots:return []
    matching=next((tuple(words[:n]) for n in lengths[words[0]] if n<=len(words) and tuple(words[:n]) in prefixes),None)
    root_families={family_of(p) for p in roots[words[0]]}
    # A shared executable may carry global options before its actual leaf.
    if len(root_families)>1 and len(words)>1 and (matching is None or len(matching)==1):return sorted(root_families)
    return sorted({family_of(p) for p in (prefixes[matching] if matching else roots[words[0]])})


def literal_package_invocation(words):
    """Recognize the narrow documented npm-exec/npx positional package grammar.

    We never run the wrapper or infer a version from a tag/range. Unsupported
    wrapper options and other packages remain opaque. The exact declared package
    must have independently attested bin identity before any catalog can lint.
    """
    if not words:return None
    if words[0]=="npx":
        i=1;wrapper="npx"
        if i<len(words) and words[i] in {"--yes","-y"}:i+=1
        if i<len(words) and words[i]=="--":i+=1
    elif tuple(words[:3])==("npm","exec","--"):
        i=3;wrapper="npm exec"
    else:return None
    if i>=len(words):return None
    package,separator,spec=str(words[i]).partition("@")
    if not separator or package not in {"npm","pnpm"}:return None
    version=exact_version(spec,package)
    preset=PINNED_PACKAGE_PRESETS.get((package,version))
    if version is None:status="unresolved-invocation-target"
    elif preset is None and version in EXACT_PRESETS[package]:status="unverified-package-binary"
    elif preset is None:status="target-catalog-unavailable"
    else:status="exact-invocation-target"
    # The package spec is discarded; only its proven family and validated
    # version are retained. The downstream flag token positions are intact.
    return package,version,preset,status,wrapper,[package,*words[i+1:]]


def resolve_record_target(words,targets,prefixes,lengths,roots,line):
    invocation=literal_package_invocation(words)
    if invocation is not None:
        family,version,preset,status,wrapper,downstream=invocation
        declared=targets.state(family)
        state={"status":status,"versions":[version] if version else [],"preset":preset,
               "source":{"kind":"literal-package-invocation","file":targets.file,"line":line,"wrapper":wrapper}}
        if declared["status"]!="no-document-target":
            state["document_source"]=declared["source"]
            if not version or declared["versions"]!=[version] or declared["status"] not in {"exact-document-target","target-catalog-unavailable"}:
                state["status"]="conflicting-invocation-target";state["preset"]=None
                state["versions"]=sorted(set(state["versions"]+declared["versions"]))
        return [family],state,downstream
    families=command_families(words,prefixes,lengths,roots)
    if not families:return [],None,words
    if len(families)!=1:return families,{"status":"ambiguous-command-family","versions":[],"preset":None,"source":None},words
    return families,targets.state(families[0]),words


def scan_documents(root, *, exclusions=()):
    from docflags import command_records, compile_scan
    from docflags_discovery import catalog_index, documents, MAX_FILE_BYTES, MAX_TOTAL_BYTES
    from docflags_documents import format_for_path
    from docflags_routes import RoutedCatalog
    root=Path(root)
    if root.is_symlink():raise ValueError("symbolic link root")
    root=root.resolve(strict=True)
    if not root.is_dir() or len(exclusions)>128:raise ValueError("invalid document root or exclusions")
    prefixes,lengths,roots=catalog_index()
    contexts=Contexts(root);specs=RoutedCatalog();plan=compile_scan(specs,"structured")
    counts=Counter();rows={};statuses=Counter()
    for path in documents(root,exclusions,counts):
        if counts["documents_read"]>=MAX_DOCUMENTS:counts["document_limit"]=1;break
        try:
            real=workspace_path(root,path,file=True)
            size=real.stat().st_size
            if size>MAX_FILE_BYTES:counts["skipped_oversized"]+=1;continue
            if counts["bytes_read"]+size>MAX_TOTAL_BYTES:counts["byte_limit"]=1;break
            text=read_text(real,MAX_FILE_BYTES)
            if path.is_symlink():counts["skipped_symlinks"]+=1;continue
            size=len(text.encode("utf-8"))
            if counts["bytes_read"]+size>MAX_TOTAL_BYTES:counts["byte_limit"]=1;break
            counts["bytes_read"]+=size;counts["documents_read"]+=1
            relative=real.relative_to(root).as_posix();targets=Targets(relative)
            for line,words,key,reason in command_records(text,specs,shell_mode="structured",document_format=format_for_path(real),
                    prompted_fences=True,scan_plan=plan,with_diagnostics=True,target_events=targets.record,fence_events=targets.fence_event):
                if counts["records"]>=MAX_RECORDS:counts["record_limit"]=1;break
                counts["records"]+=1
                candidates,target,_=resolve_record_target(words,targets,prefixes,lengths,roots,line)
                if not candidates:counts["unrecognized_records"]+=1;continue
                context=contexts.candidate(real.parent,candidates[0]) if len(candidates)==1 else None
                status=target["status"];statuses[status]+=1;counts["recognized_records"]+=1
                group=(relative,tuple(candidates),status,tuple(target["versions"]),target["source"]["line"] if target["source"] else None)
                if group not in rows:
                    if len(rows)>=MAX_ROWS:counts["unlisted_records"]+=1;continue
                    rows[group]={"file":relative,"families":candidates,"target":target,"project_context":context,"occurrences":0,"lines":[]}
                row=rows[group];row["occurrences"]+=1
                if line not in row["lines"] and len(row["lines"])<MAX_LOCATIONS:row["lines"].append(line)
            counts["directive_count"]+=targets.count;counts["malformed_directives"]+=targets.malformed
            if targets.count>MAX_DIRECTIVES:counts["directive_limit"]=1
            if counts["record_limit"]:break
        except (OSError,ValueError,RuntimeError,RecursionError):counts["skipped_unreadable"]+=1
    partial=contexts.limited or any(counts[x] for x in ("traversal_limit","document_limit","record_limit","byte_limit","directive_limit","unlisted_records","skipped_oversized","skipped_unreadable"))
    return {"schema":SCHEMA,"definition":DEFINITION,"partial":partial,"summary":dict(sorted(counts.items())),
            "target_status_counts":dict(sorted(statuses.items())),"documents":sorted(rows.values(),key=lambda x:(x["file"],x["lines"][0],x["families"]))}

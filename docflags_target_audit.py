"""Check explicit document-version targets with isolated catalog routing.

This mode deliberately has its own report schema. A document directive selects
an intended version, but missing/ambiguous targets cannot produce findings.
Project metadata is not consulted to select catalogs.
"""
import argparse
from collections import Counter
from fnmatch import fnmatchcase
from pathlib import Path
import json
import hashlib
import re
import sys

from docflags_discovery import catalog_index, documents, MAX_FILE_BYTES, MAX_TOTAL_BYTES
from docflags_documents import format_for_path, FORMAT_EXTENSIONS
from docflags_io import read_text, workspace_path, MAX_BASELINE_BYTES, reject_duplicate_keys
from docflags_onboarding import merge_presets, IGNORED, MARKDOWN
from docflags_presets import load_preset
from docflags_report import _ExactDocumentCache, catalog_scope, comment_or_blank, percentage, cell, fingerprint, logical_context, sarif as ordinary_sarif
from docflags_routes import RoutedCatalog
from docflags_version_targets import Targets, resolve_record_target, MAX_DOCUMENTS, MAX_RECORDS, MAX_DIRECTIVES

SCHEMA="docflags-target-audit/v1"
FINGERPRINT_SCOPE="docflags-target-fingerprint/v1"
DEFINITION=("Structured shell records are checked only against an exact bundled catalog explicitly selected "
            "by an active top-level document or code-fence target, or a verified literal npm package version invocation. Every catalog is routed separately; "
            "project/build metadata never selects targets. A checked record is not proof of runtime success.")


def target_fingerprint(file,item,context,preset,digest):
    fields=[FINGERPRINT_SCOPE,preset,digest,fingerprint(file,item,context)]
    return hashlib.sha256(json.dumps(fields,separators=(',',':')).encode()).hexdigest()


def read_target_baseline(root,path,strict_options,prompted_fences,include_formats):
    if path is None:return Counter()
    p=Path(path)
    if '..' in p.parts:raise ValueError('baseline parent traversal')
    if not p.is_absolute():p=root/p
    if any(part.is_symlink() for part in (p.absolute(),*p.absolute().parents) if part!=root and part.is_relative_to(root)):
        raise ValueError('baseline symlink')
    p=workspace_path(root,p,file=True)
    data=json.loads(read_text(p,MAX_BASELINE_BYTES),object_pairs_hook=reject_duplicate_keys)
    if not isinstance(data,dict) or data.get('schema')!=SCHEMA or data.get('fingerprint_scope')!=FINGERPRINT_SCOPE or data.get('shell_mode')!='structured':
        raise ValueError('baseline must be a version-target report with matching fingerprint scope')
    if data.get('partial') is not False or not isinstance(data.get('checks'),dict) or data['checks'].get('failures')!=[]:
        raise ValueError('partial or failed target baseline')
    if type(data.get('strict_options')) is not bool or data['strict_options']!=strict_options or type(data.get('prompted_fences')) is not bool or data['prompted_fences']!=prompted_fences or data.get('include_formats')!=sorted(set(include_formats)):
        raise ValueError('target baseline scan settings differ')
    catalogs=data.get('catalogs');rows=data.get('findings')
    if not isinstance(catalogs,list) or len(catalogs)>256 or not isinstance(rows,list) or len(rows)>MAX_RECORDS*16:
        raise ValueError('invalid target baseline rows')
    digests={}
    for row in catalogs:
        if not isinstance(row,dict) or not isinstance(row.get('preset'),str) or row['preset'] in digests or not isinstance(row.get('digest'),str):raise ValueError('invalid target baseline catalog')
        preset=row['preset'];digest=catalog_scope(merge_presets([preset],load_preset),'structured')['digest']
        if row['digest']!=digest:raise ValueError('target baseline catalog changed')
        digests[preset]=digest
    counts=Counter()
    for row in rows:
        if not isinstance(row,dict) or not isinstance(row.get('fingerprint'),str) or not re.fullmatch(r'[0-9a-f]{64}',row['fingerprint']) or not isinstance(row.get('preset'),str) or row['preset'] not in digests or row.get('catalog_digest')!=digests[row['preset']]:raise ValueError('invalid version-bound finding')
        counts[(row['preset'],row['catalog_digest'],row['fingerprint'])]+=1
    if not isinstance(data.get('summary'),dict) or type(data['summary'].get('findings')) is not int or data['summary']['findings']!=len(rows):raise ValueError('target baseline count mismatch')
    return counts


class _TargetAuditState:
    """Shared, filesystem-free target record analysis and report assembly."""

    def __init__(self, *, strict_options, prompted_fences, prior, cache=False, cache_stats=None):
        from docflags import compile_scan
        prefixes,lengths,roots=catalog_index()
        empty=RoutedCatalog();empty_plan=compile_scan(empty,"structured")
        prepared={};digests={};counts=Counter();reasons=Counter();outcomes=Counter();samples={};files=[];findings=[];catalog_counts={}
        def plan_for(preset):
            if preset not in prepared:
                specs=merge_presets([preset],load_preset)
                prepared[preset]=(specs,compile_scan(specs,"structured"));digests[preset]=catalog_scope(specs,"structured")["digest"]
            return prepared[preset]
        self.strict_options=strict_options;self.prompted_fences=prompted_fences;self.prior=prior
        self.prefixes,self.lengths,self.roots=prefixes,lengths,roots
        self.empty,self.empty_plan=empty,empty_plan
        self.prepared,self.digests,self.counts=prepared,digests,counts
        self.reasons,self.outcomes,self.samples=reasons,outcomes,samples
        self.files,self.findings,self.catalog_counts=files,findings,catalog_counts
        self.plan_for=plan_for
        # All version plans/digests are owned by this single scan state. The
        # exact document bytes contain every version declaration; no project
        # metadata or path participates in version selection.
        self.memo=_ExactDocumentCache((SCHEMA,FINGERPRINT_SCOPE,strict_options,prompted_fences,id(prepared)),cache,cache_stats)

    def _append_finding(self,relative,lines,item):
        preset=item['preset'];digest=item['catalog_digest']
        fp=target_fingerprint(relative,item,logical_context(lines,item['line']),preset,digest)
        identity=(preset,digest,fp);existing=self.prior[identity]>0
        if existing:self.prior[identity]-=1
        self.counts['existing_findings' if existing else 'new_findings']+=1
        self.findings.append({"file":relative,**item,"fingerprint":fp,"baseline_state":"existing" if existing else "new"})

    def scan(self,text,relative,document_format):
        # Never reuse an analysis that is incomplete, nor let cache hits bypass
        # the same whole-audit record budget or the file-specific baseline.
        key,cached=self.memo.lookup(text,document_format)
        if cached is not None and (self.counts['records']+cached['counts'].get('records',0)<=MAX_RECORDS
                and all(self.digests.get(preset)==digest for preset,digest in cached['digests'].items())):
            self.counts.update(cached['counts']);self.reasons.update(cached['reasons']);self.outcomes.update(cached['outcomes'])
            for preset,delta in cached['catalogs'].items():self.catalog_counts.setdefault(preset,Counter()).update(delta)
            for reason,locations in cached['samples'].items():
                entries=self.samples.setdefault(reason,[])
                entries.extend({"file":relative,"line":line} for line in locations[:3-len(entries)])
            lines=text.splitlines()
            for item in cached['findings']:self._append_finding(relative,lines,item)
            self.files.append({"file":relative,**cached['file']})
            return bool(self.counts['record_limit'])
        if cached is not None:
            self.memo.stats["hits"]-=1;self.memo.stats["misses"]+=1
        if key is None:return self._scan_uncached(text,relative,document_format)
        before=self.counts.copy();reasons=self.reasons.copy();outcomes=self.outcomes.copy()
        sample_lengths={reason:len(rows) for reason,rows in self.samples.items()}
        catalogs={preset:stats.copy() for preset,stats in self.catalog_counts.items()}
        start=len(self.findings);file_start=len(self.files)
        stopped=self._scan_uncached(text,relative,document_format)
        if (stopped or len(self.files)!=file_start+1 or self.files[-1]['partial']
                or self.counts['directive_limit'] or self.counts['record_limit']):return stopped
        delta=self.counts-before
        for name in ('new_findings','existing_findings'):delta.pop(name,None)
        used={preset:stats-catalogs.get(preset,Counter()) for preset,stats in self.catalog_counts.items() if stats!=catalogs.get(preset,Counter())}
        # Cache only context-free rows. Recompute file names/fingerprints and
        # baseline consumption for each occurrence, including exact duplicates.
        self.memo.remember(key,{'counts':delta,'reasons':self.reasons-reasons,'outcomes':self.outcomes-outcomes,
            'catalogs':used,'digests':{preset:self.digests[preset] for preset in used},
            'samples':{reason:[row['line'] for row in rows[sample_lengths.get(reason,0):]] for reason,rows in self.samples.items() if len(rows)>sample_lengths.get(reason,0)},
            'findings':[{k:v for k,v in row.items() if k not in ('file','fingerprint','baseline_state')} for row in self.findings[start:]],
            'file':{k:v for k,v in self.files[-1].items() if k!='file'}})
        return stopped

    def _scan_uncached(self,text,relative,document_format):
        from docflags import command_records, route_record, source_lint, ContractWords
        strict_options,prompted_fences,prior=self.strict_options,self.prompted_fences,self.prior
        prefixes,lengths,roots=self.prefixes,self.lengths,self.roots
        empty,empty_plan=self.empty,self.empty_plan
        counts,digests=self.counts,self.digests
        reasons,outcomes,samples=self.reasons,self.outcomes,self.samples
        files,findings,catalog_counts=self.files,self.findings,self.catalog_counts
        plan_for=self.plan_for
        local=None;start=len(findings);targets=None
        try:
            from docflags_io import validate_document_shape
            local=Counter();local_reasons=Counter()
            validate_document_shape(text)
            targets=Targets(relative);lines=text.splitlines()
            def skipped(reason,line,recognized=False,ignored=False):
                field="ignored" if ignored else "uncatalogued"
                counts[field]+=1;local[field]+=1;reasons[reason]+=1;local_reasons[reason]+=1
                if recognized:counts["recognized_unchecked"]+=1;local["recognized_unchecked"]+=1
                entries=samples.setdefault(reason,[])
                if len(entries)<3:entries.append({"file":relative,"line":line})
            for line,words,_,reason in command_records(text,empty,shell_mode="structured",document_format=document_format,
                    prompted_fences=prompted_fences,scan_plan=empty_plan,with_diagnostics=True,target_events=targets.record,fence_events=targets.fence_event):
                if not words and comment_or_blank(lines[line-1]):continue
                if counts["records"]>=MAX_RECORDS:counts["record_limit"]=1;break
                counts["records"]+=1;local["read"]+=1
                if not words:skipped(reason or "unparsed-record",line,ignored=True);continue
                families,target,downstream=resolve_record_target(words,targets,prefixes,lengths,roots,line)
                if not families:skipped("uncatalogued-executable",line);continue
                counts["recognized_records"]+=1;local["recognized_records"]+=1
                preset=target["preset"]
                if not preset or target["status"] not in {"exact-document-target","exact-invocation-target"}:skipped(target["status"],line,recognized=True);continue
                specs,plan=plan_for(preset)
                routed,key=route_record(downstream,plan,structured=True)
                if key is None:skipped("unmatched-versioned-prefix",line,recognized=True);continue
                if isinstance(words,ContractWords) and hasattr(specs.get(key),"enum_contract"):
                    routed=ContractWords(routed,downstream)
                checked,matched=source_lint(text,specs,shell_mode="structured",records=[(line,routed,key)],
                    strict_options=strict_options,scan_plan=plan,on_check_status=lambda _,state:outcomes.update([state]))
                if matched!=1:raise ValueError("targeted record did not reconcile with linter")
                counts["checked"]+=1;local["checked"]+=1
                used=catalog_counts.setdefault(preset,Counter());used["checked"]+=1;used["findings"]+=len(checked)
                for item in checked:
                    self._append_finding(relative,lines,{**item,"preset":preset,"target_version":target["versions"][0],
                        "target_declaration_line":target["source"]["line"],"target_source_kind":target["source"]["kind"],
                        "catalog_digest":digests[preset]})
            counts["directive_count"]+=targets.count;counts["malformed_directives"]+=targets.malformed
            if targets.count>MAX_DIRECTIVES:counts["directive_limit"]=1
            files.append({"file":relative,"document_format":document_format,"partial":False,"read":local["read"],"checked":local["checked"],
                "uncatalogued":local["uncatalogued"],"ignored":local["ignored"],"recognized_unchecked":local["recognized_unchecked"],
                "findings":len(findings)-start,"record_reasons":dict(sorted(local_reasons.items()))})
            return bool(counts["record_limit"])
        except (OSError,ValueError,RuntimeError,RecursionError):
            # Refuse to claim completeness even if earlier records in this
            # file were checked. Preserve any already proven findings.
            counts["skipped_unreadable"]+=1
            if local is not None:
                missing=local["read"]-local["checked"]-local["uncatalogued"]-local["ignored"]
                if missing>0:
                    counts["ignored"]+=missing;local["ignored"]+=missing
                    reasons["analysis-error"]+=missing;local_reasons["analysis-error"]+=missing
                if targets is not None:
                    counts["directive_count"]+=targets.count;counts["malformed_directives"]+=targets.malformed
                files.append({"file":relative,"document_format":document_format,"partial":True,"read":local["read"],"checked":local["checked"],
                              "uncatalogued":local["uncatalogued"],"ignored":local["ignored"],"recognized_unchecked":local["recognized_unchecked"],
                              "findings":len(findings)-start,"record_reasons":dict(sorted(local_reasons.items()))})
        return bool(counts["record_limit"])

    def report(self, *, include_formats, require_targets, minimum, scan_scope=None, empty_changed=False):
        counts,reasons,outcomes=self.counts,self.reasons,self.outcomes
        samples,catalog_counts,digests=self.samples,self.catalog_counts,self.digests
        files,findings=self.files,self.findings
        strict_options,prompted_fences=self.strict_options,self.prompted_fences
        partial=any(counts[x] for x in ("traversal_limit","document_limit","record_limit","byte_limit","directive_limit","skipped_oversized","skipped_unreadable"))
        read=counts["records"];checked=counts["checked"]
        if not partial and (read!=checked+counts["uncatalogued"]+counts["ignored"] or sum(reasons.values())!=counts["uncatalogued"]+counts["ignored"] or sum(outcomes.values())!=checked):
            raise ValueError("target audit coverage does not reconcile")
        catalogs=[]
        for preset,stats in sorted(catalog_counts.items()):
            catalogs.append({"preset":preset,"digest":digests[preset],"checked":stats["checked"],"findings":stats["findings"]})
        failures=[]
        if partial:failures.append("The audit encountered a resource limit or unreadable input.")
        if not checked and not empty_changed:failures.append("No records matched an explicit supported version target.")
        if counts["malformed_directives"] or reasons["conflicting-document-targets"] or reasons["target-catalog-unavailable"] or reasons["conflicting-invocation-target"] or reasons["unverified-package-binary"]:
            failures.append("A malformed, conflicting or unavailable explicit target requires review.")
        if require_targets and counts["recognized_unchecked"]:failures.append("Some recognized records could not be checked against an explicit supported target.")
        if minimum is not None and not empty_changed and (not read or checked*100<minimum*read):failures.append(f"Coverage did not meet {minimum}%.")
        return {"schema":SCHEMA,"definition":DEFINITION,"shell_mode":"structured","strict_options":strict_options,
                "fingerprint_scope":FINGERPRINT_SCOPE,"include_formats":sorted(set(include_formats)),
                "prompted_fences":prompted_fences,"partial":partial,
                "summary":{"documents_read":counts["documents_read"],"read":read,"checked":checked,"uncatalogued":counts["uncatalogued"],
                    "ignored":counts["ignored"],"recognized_records":counts["recognized_records"],"recognized_unchecked":counts["recognized_unchecked"],
                    "coverage_percent":round(100*checked/read,2) if read else None,"findings":len(findings),
                    "new_findings":counts["new_findings"],"existing_findings":counts["existing_findings"],
                    "directive_count":counts["directive_count"],"malformed_directives":counts["malformed_directives"]},
                "limits":dict(sorted((k,v) for k,v in counts.items() if k.endswith("_limit") or k.startswith("skipped_"))),
                "record_reasons":dict(sorted(reasons.items())),"check_outcomes":dict(sorted(outcomes.items())),"sample_locations":dict(sorted(samples.items())),
                "catalogs":catalogs,"files":files,"findings":findings,
                "checks":{"require_targets":require_targets,"minimum_coverage_percent":str(minimum) if minimum is not None else None,"failures":failures,
                          **({"skipped_empty_changed_scope":True} if empty_changed else {})},
                **({"scan_scope":scan_scope} if scan_scope is not None else {})}


def audit_targets(root, *, paths=(), exclusions=(), strict_options=False, prompted_fences=False,
                  include_formats=(), require_targets=False, minimum=None, baseline=None, changed_since=None, worktree=False, cache=True, cache_stats=None):
    root=Path(root)
    if root.is_symlink():raise ValueError("symbolic link audit root")
    root=root.resolve(strict=True)
    if not root.is_dir() or len(exclusions)>128 or len(paths)>128:raise ValueError("invalid audit root or selections")
    prior=read_target_baseline(root,baseline,strict_options,prompted_fences,include_formats)
    selected=[]
    for value in paths:
        p=Path(value)
        if ".." in p.parts:raise ValueError("parent traversal in audit selection")
        if not p.is_absolute():p=root/p
        if p.is_symlink():raise ValueError("explicit audit selection is a symlink")
        real=workspace_path(root,p)
        if any(part.is_symlink() for part in (p.absolute(),*p.absolute().parents) if part!=root and part.is_relative_to(root)):
            raise ValueError("symlink in explicit audit selection")
        selected.append(real)
    if worktree and not changed_since:raise ValueError('worktree requires changed-since')
    scan_scope=None
    if changed_since:
        from docflags_git import changed_documents
        selected,scan_scope=changed_documents(root,changed_since,selected,exclusions,include_formats,worktree=worktree)
    empty_changed=scan_scope is not None and not selected
    state=_TargetAuditState(strict_options=strict_options,prompted_fences=prompted_fences,prior=prior,cache=cache,cache_stats=cache_stats)
    counts=state.counts
    # For exact saved-file / changed-file selections, never traverse unrelated
    # workspace trees. Preserve the same hidden/exclusion boundaries as discovery.
    if scan_scope is not None or (selected and all(p.is_file() for p in selected)):
        candidates=[]
        for path in sorted(set(selected)):
            relative=path.relative_to(root).as_posix()
            if path.suffix.casefold() not in MARKDOWN|set().union(*(FORMAT_EXTENSIONS[k] for k in ('rst','asciidoc') if k in include_formats)):continue
            if any(part.startswith('.') or part in IGNORED for part in path.relative_to(root).parts):continue
            if any(fnmatchcase(relative,pattern) or ('/' not in pattern and fnmatchcase(path.name,pattern)) for pattern in exclusions):continue
            candidates.append(path)
    else:candidates=documents(root,exclusions,counts)
    for path in candidates:
        if selected and not any(path==p or p.is_dir() and path.is_relative_to(p) for p in selected):continue
        document_format=format_for_path(path)
        if document_format!="markdown" and document_format not in include_formats:continue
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
            relative=real.relative_to(root).as_posix()
        except (OSError,ValueError,RuntimeError,RecursionError):
            counts["skipped_unreadable"]+=1;continue
        if state.scan(text,relative,document_format):break
    return state.report(include_formats=include_formats,require_targets=require_targets,minimum=minimum,scan_scope=scan_scope,empty_changed=empty_changed)


def audit_target_document(text, *, document_format="markdown", strict_options=False, prompted_fences=False, require_targets=True):
    """Audit only supplied literal text; no workspace, path, baseline or I/O.

    Use a fixed synthetic identity for parity with file-based findings. The
    file-oriented CLI is the separate interface for version-bound baselines.
    """
    if not isinstance(text,str) or len(text.encode("utf-8"))>MAX_FILE_BYTES:
        raise ValueError("invalid or oversized document text")
    if document_format not in ("markdown","rst","asciidoc"):
        raise ValueError("unsupported target document format")
    virtual_name={"markdown":"document.md","rst":"document.rst","asciidoc":"document.adoc"}[document_format]
    state=_TargetAuditState(strict_options=strict_options,prompted_fences=prompted_fences,prior=Counter())
    state.counts["documents_read"]=1;state.counts["bytes_read"]=len(text.encode("utf-8"))
    state.scan(text,virtual_name,document_format)
    include=() if document_format=="markdown" else (document_format,)
    return state.report(include_formats=include,require_targets=require_targets,minimum=None)


def markdown(report):
    from docflags import finding_message
    s=report["summary"]
    lines=["# DocFlags document-target audit","",f"Checked **{s['checked']} / {s['read']}** records; {s['findings']} findings. "
           f"New findings: {s['new_findings']}; existing: {s['existing_findings']}. Recognized but unchecked: {s['recognized_unchecked']}.","",report["definition"],""]
    if report["checks"].get("skipped_empty_changed_scope"):lines.extend(["No selected changed documentation files; no examples validated.",""])
    if report["checks"]["failures"]:
        lines.extend(["## Audit gates",*["- "+cell(x) for x in report["checks"]["failures"]],""])
    if report["catalogs"]:
        lines.extend(["## Versioned catalogs","| Preset | Checked | Findings |","| --- | ---: | ---: |",
                      *[f"| {cell(x['preset'])} | {x['checked']} | {x['findings']} |" for x in report["catalogs"]],""])
    new=[item for item in report['findings'] if item['baseline_state']=='new']
    if new:
        lines.extend(["## New findings","| Location | Target | Finding |","| --- | --- | --- |"])
        for item in new:
            location=f"{item['file']}:{item['line']}"
            lines.append(f"| {cell(location)} | {cell(item['preset'])} | {cell(finding_message(item))} |")
    if report["record_reasons"]:
        lines.extend(["","## Unchecked records",*[f"- {cell(reason)}: {count}" for reason,count in report["record_reasons"].items()]])
    return "\n".join(lines)


def sarif(report):
    # Reuse the standard rule/location renderer, while retaining isolated target
    # identities rather than pretending multiple versions form a merged catalog.
    scope={'kind':'isolated-document-targets','catalogs':report['catalogs']}
    output=ordinary_sarif({**report,'catalog_scope':scope,'coverage_diagnostics':{'record_reasons':report['record_reasons'],'check_outcomes':report['check_outcomes']}})
    run=output['runs'][0];run['properties']['docflagsTargetAudit']={'schema':SCHEMA,'fingerprintScope':FINGERPRINT_SCOPE,'partial':report['partial'],'includeFormats':report['include_formats']}
    new=[item for item in report['findings'] if item['baseline_state']=='new']
    for result,item in zip(run['results'],new):
        result['message']['text']=f"[{item['preset']}] "+result['message']['text']
        result['partialFingerprints']={'docflagsTargetFingerprint/v1':item['fingerprint']}
        result['properties']={'targetPreset':item['preset'],'catalogDigest':item['catalog_digest'],'targetDeclarationLine':item['target_declaration_line'],'targetSourceKind':item['target_source_kind']}
    return output


def github(report):
    from docflags import finding_message
    from docflags_config import _escape
    for item in report['findings']:
        if item['baseline_state']!='new':continue
        pos=f"line={item.get('flag_line',item['line'])}"
        if item.get('column') is not None:pos+=f",col={item['column']}"
        print(f"::error file={_escape(item['file'],True)},{pos}::{_escape('['+item['preset']+'] '+finding_message(item))}")
    for failure in report['checks']['failures']:print('::error::'+_escape(failure))
    if report['checks'].get('skipped_empty_changed_scope'):print('DocFlags: no selected changed documentation files; no examples validated.')
    else:
        s=report['summary'];print(f"DocFlags: {s['checked']} version-target examples checked; {s['new_findings']} new findings; {s['recognized_unchecked']} recognized but unchecked.")


def main(argv):
    p=argparse.ArgumentParser(prog="docflags audit-targets",description=DEFINITION)
    p.add_argument("--root",type=Path,default=Path("."))
    p.add_argument("--format",choices=("markdown","json","sarif","github"),default="markdown")
    p.add_argument("--exclude",action="append",default=[],metavar="GLOB")
    p.add_argument("--include-format",choices=("rst","asciidoc"),action="append",default=[])
    p.add_argument("--strict-options",action="store_true")
    p.add_argument("--prompted-fences",action="store_true")
    p.add_argument("--require-targets",action="store_true",help="fail if any recognized CLI record lacks a matching explicit target")
    p.add_argument("--no-cache",action="store_true",help="disable audit-local identical-document caching")
    p.add_argument("--min-coverage",type=percentage)
    p.add_argument("--baseline",type=Path,help="prior complete version-target JSON report")
    p.add_argument("--changed-since",help="existing Git ref or SHA; audit only changed documentation files")
    p.add_argument("--worktree",action="store_true",help="include staged, modified and untracked files with --changed-since")
    p.add_argument("paths",type=Path,nargs="*")
    args=p.parse_args(argv)
    try:
        report=audit_targets(args.root,paths=args.paths,exclusions=args.exclude,include_formats=args.include_format,
            strict_options=args.strict_options,prompted_fences=args.prompted_fences,require_targets=args.require_targets,minimum=args.min_coverage,baseline=args.baseline,changed_since=args.changed_since,worktree=args.worktree,cache=not args.no_cache)
    except (OSError,RuntimeError,ValueError,TypeError,RecursionError):
        print("docflags audit-targets: invalid input or workspace",file=sys.stderr);return 2
    if args.format=='github':github(report)
    else:print(json.dumps(report if args.format=='json' else sarif(report),indent=2) if args.format in ('json','sarif') else markdown(report))
    return 2 if report["checks"]["failures"] else int(bool(report["summary"]["new_findings"]))

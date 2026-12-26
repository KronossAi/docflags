"""Read-only deprecation review and explicitly attested patch previews."""
import argparse
import json
from pathlib import Path
import sys

from docflags import command_records, source_lint, compile_scan, ContractWords
from docflags_migration import used_options
from docflags_onboarding import markdown_files, merge_presets
from docflags_presets import PRESETS, load_preset
from docflags_documents import format_for_path
from docflags_io import DocumentBudget, read_text, workspace_path, validate_document_shape

# Source-attested rules use exact spellings, not canonical names: a
# normalized deprecated alias must never make its current spelling deprecated.
def _rule(guidance,reference,replacement=None,conflicts=()):
    return (guidance,reference,replacement,frozenset(conflicts))


_GH='https://github.com/cli/cli/blob/v2.108.0/pkg/cmd/repo/'
_COMPOSE='https://github.com/docker/compose/blob/v2.39.4/cmd/compose/'
_DOCKER='https://github.com/docker/cli/blob/v27.5.1/cli/command/container/update.go'
_VISIBILITY=('--public','--private','--visibility')
_DEPRECATED={
    ('gh-2.108.0',('gh','repo','list')):{
        '--public': _rule('Use --visibility=public instead.',_GH+'list/list.go','--visibility=public',_VISIBILITY),
        '--private': _rule('Use --visibility=private instead.',_GH+'list/list.go','--visibility=private',_VISIBILITY),
    },
    ('gh-2.108.0',('gh','repo','create')):{
        '--confirm': _rule('Supply a repository name and intended visibility when using noninteractive creation; review the workflow.',_GH+'create/create.go'),
        '--enable-issues': _rule('Issues are enabled by default; review the meaning of the old boolean before using --disable-issues.',_GH+'create/create.go'),
        '--enable-wiki': _rule('Wiki is enabled by default; review the meaning of the old boolean before using --disable-wiki.',_GH+'create/create.go'),
    },
}
_DEPRECATED[('gh-2.108.0',('gh','repo','create'))]['-y']=_DEPRECATED[('gh-2.108.0',('gh','repo','create'))]['--confirm']
for prefix in (('docker','compose'),('docker-compose',)):
    for command in ('up','create','publish'):
        _DEPRECATED[('compose-2.39.4',prefix+(command,))]={
            '--y':_rule('Use --yes instead.',_COMPOSE+command+'.go','--yes',('--y','--yes','-y')),
        }
    _DEPRECATED[('compose-2.39.4',prefix+('down',))]={
        '--volume':_rule('Use --volumes instead.',_COMPOSE+'down.go','--volumes',('--volume','--volumes','-v')),
    }
    _DEPRECATED[('compose-2.39.4',prefix+('build',))]={
        name:_rule('This build option is marked deprecated upstream; review the intended build behaviour.',_COMPOSE+'build.go')
        for name in ('--parallel','--compress','--force-rm','--no-rm')
    }
    _DEPRECATED[('compose-2.39.4',prefix+('pull',))]={
        name:_rule('This pull option is deprecated and ignored. Review root-level --parallel N if a concurrency limit is intended.',_COMPOSE+'pull.go')
        for name in ('--parallel','--no-parallel')
    }
for prefix in (('docker','update'),('docker','container','update')):
    _DEPRECATED[('docker-27.5.1',prefix)]={
        '--kernel-memory':_rule('Kernel-memory limiting is deprecated for API v1.42 and later; review the intended resource policy.',_DOCKER),
    }
LIMITATIONS=('Review covers only explicitly evidenced deprecations in selected presets. '
             'Preview is read-only and limited to exact, literal, nonconflicting options with unchanged strict check outcomes. '
             'It is a static candidate, not proof of runtime behaviour. No files are modified or commands executed.')


def review_scope(specs):
    owners=getattr(specs,'owners',{})
    return sorted(' '.join(key) for key in specs if (owners.get(key),key) in _DEPRECATED)


def review_document(text,specs,*,document_format='markdown',prompted_fences=False,quoted_variables=False,scan_plan=None,budget=None):
    if scan_plan is None:scan_plan=compile_scan(specs,'structured')
    if budget is None:budget=DocumentBudget()
    owners=getattr(specs,'owners',{});findings=[];matched=reviewed=0
    validate_document_shape(text)
    lines=text.splitlines(keepends=True)
    edits=[]
    for line,tokens,key in command_records(text,specs,shell_mode='structured',document_format=document_format,prompted_fences=prompted_fences,quoted_variables=quoted_variables,scan_plan=scan_plan):
        budget.observe_records()
        if key is None:continue
        matched+=1; rules=_DEPRECATED.get((owners.get(key),key),{})
        if not rules:continue
        reviewed+=1
        recognised=list(used_options(tokens,key,specs[key],True))
        outcomes=[]
        command_findings,_=source_lint('',specs,shell_mode='structured',strict_options=True,records=[(line,tokens,key)],scan_plan=scan_plan,
                                       on_check_status=lambda _,state:outcomes.append(state))
        for name,token in recognised:
            if name not in rules:continue
            guidance,reference,replacement,conflicts=rules[name]
            position=dict(getattr(token,'location',{}))
            if name!=token.partition('=')[0]:position.pop('end_column',None)
            record={'line':line,'command':' '.join(key),'flag':name,'kind':'deprecated-option','guidance':guidance,
                    'reference':reference,**position}
            # Count both recognised spellings (including short clusters) and
            # raw token names conservatively. Never rewrite competing aliases.
            recognised_count=sum(opt in conflicts for opt,_ in recognised)
            literal_count=sum(t.partition('=')[0] in conflicts for t in tokens[len(key):])
            if not replacement:record['preview_status']='manual-review'
            elif recognised_count!=1 or literal_count!=1:record['preview_status']='competing-options'
            elif any(opt in {'--help','-h'} for opt,_ in recognised):record['preview_status']='early-help'
            elif command_findings or outcomes!=['scanned-to-parser-end']:record['preview_status']='incomplete-or-invalid-record'
            elif replacement.partition('=')[0] not in specs[key]:record['preview_status']='replacement-not-in-catalog'
            else:
                record['preview_status']='unverified-literal-span'
                row=position.get('flag_line',0)-1;start=position.get('column',0)-1;end=position.get('end_column',0)-1
                if (name==token and getattr(token,'end_offset',0)-getattr(token,'start_offset',0)==len(name)
                        and 0<=row<len(lines) and 0<=start<end<=len(lines[row]) and lines[row][start:end]==name):
                    record['preview_replacement']=replacement
                    record['preview_status']='pending-validation'
                    edits.append((row,start,end,replacement))
            budget.observe_findings(1)
            findings.append(record)
    ordered=sorted(edits)
    if any(a[0]==b[0] and a[2]>b[1] for a,b in zip(ordered,ordered[1:])):
        edits=[]  # overlapping or duplicate physical edits are not safe
    new_lines=list(lines)
    for row,start,end,replacement in sorted(edits,reverse=True):
        new_lines[row]=new_lines[row][:start]+replacement+new_lines[row][end:]
    candidate=''.join(new_lines)
    if edits:
        opts=dict(shell_mode='structured',strict_options=True,document_format=document_format,prompted_fences=prompted_fences,quoted_variables=quoted_variables,scan_plan=scan_plan)
        before_states=[];after_states=[]
        before,before_n=_bounded_recheck(text,specs,opts,before_states)
        after,after_n=_bounded_recheck(candidate,specs,opts,after_states)
        signature=lambda items:[(x['line'],x.get('flag_line'),x['command'],x['flag'],x.get('kind'),x.get('expected_type'),x.get('related_options')) for x in items]
        if before_n!=after_n or before_states!=after_states or signature(before)!=signature(after):
            candidate=text;edits=[]
    for finding in findings:
        if finding.get('preview_status')=='pending-validation':
            finding['preview_status']='strict-static-recheck-passed' if edits else 'strict-static-recheck-rejected'
            if not edits:finding.pop('preview_replacement',None)
    return {'matched_examples':matched,'reviewed_examples':reviewed,'review_rule_prefixes':review_scope(specs),'findings':findings,'preview_edits':len(edits)},candidate



def _choice_edit(lines, token, value_offset, value, choices):
    """Return exact raw value range and unique case-only choice; never echo input."""
    from bisect import bisect_right
    matches=[choice for choice in choices if choice.casefold()==value.casefold()]
    if len(matches)!=1:return None,'no-unique-case-match'
    source=getattr(token,'source',None)
    if source is None:return None,'unverified-literal-span'
    raw,origins,offsets=source
    start,end=token.start_offset,token.end_offset
    if raw[start:end]!=str(token) or end-start!=len(token):return None,'unverified-literal-span'
    left=start+value_offset;right=left+len(value)
    if raw[left:right]!=value or right!=end or not offsets:return None,'unverified-literal-span'
    first,last=bisect_right(offsets,left)-1,bisect_right(offsets,right-1)-1
    if first<0 or first!=last:return None,'unverified-literal-span'
    offset,physical,column=origins[first]
    row=physical-1;col=column+left-offset-1
    if not (0<=row<len(lines) and 0<=col<col+len(value)<=len(lines[row]) and lines[row][col:col+len(value)]==value):
        return None,'unverified-literal-span'
    return (row,col,col+len(value),matches[0]),'pending-validation'


def review_source_choices(text,specs,*,document_format='markdown',prompted_fences=False,quoted_variables=False,budget=None):
    """Review only source-verified case-sensitive literal choices, without executing source."""
    from docflags_contracts import argparse_contracts
    if budget is None:budget=DocumentBudget()
    validate_document_shape(text)
    lines=text.splitlines(keepends=True);plan=compile_scan(specs,'structured')
    opts=dict(shell_mode='structured',strict_options=True,document_format=document_format,
              prompted_fences=prompted_fences,quoted_variables=quoted_variables,scan_plan=plan)
    findings=[];edits=[];changed=set();record_index=0;reviewed=0
    before_rows=[];after_rows=[]
    def signature(items):
        return [(x['line'],x.get('flag_line'),x['command'],x['flag'],x.get('kind'),x.get('expected_type'),x.get('related_options')) for x in items]
    for line,tokens,key in command_records(text,specs,shell_mode='structured',document_format=document_format,
            prompted_fences=prompted_fences,quoted_variables=quoted_variables,scan_plan=plan):
        budget.observe_records()
        if key is None:continue
        index=record_index;record_index+=1
        if not isinstance(tokens,ContractWords):continue
        if not any(getattr(specs.get(key[:i]),'argparse_contract',{}).get('literal_choices') for i in range(1,len(key)+1)):continue
        reviewed+=1
        candidate=[]
        def capture(option,value_token,offset,value,choices):
            candidate.append(_choice_edit(lines,value_token,offset,value,choices))
        state,item=argparse_contracts(line,tokens.original,specs,on_choice_mismatch=capture)
        if state!='invalid-option-value' or not candidate:continue
        edit,status=candidate[0]
        record={**item,'preview_status':status,'evidence':'verified-local-argparse-literal-choices'}
        if edit:
            row,start,end,replacement=edit
            record.update(preview_replacement=replacement,value_line=row+1,value_column=start+1,value_end_column=end+1)
            edits.append(edit);changed.add(index)
        budget.observe_findings(1)
        findings.append(record)
    ordered=sorted(edits)
    if any(a[0]==b[0] and a[2]>b[1] for a,b in zip(ordered,ordered[1:])):edits=[]
    result=list(lines)
    for row,start,end,replacement in sorted(edits,reverse=True):result[row]=result[row][:start]+replacement+result[row][end:]
    preview=''.join(result)
    if edits:
        before,before_n=_bounded_recheck(text,specs,opts,before_rows)
        after,after_n=_bounded_recheck(preview,specs,opts,after_rows)
        expected=[(key,'scanned-to-parser-end',0) if i in changed else (key,state,n) for i,(key,state,n) in enumerate(before_rows)]
        remaining=[];offset=0
        for i,(key,state,n) in enumerate(before_rows):
            if i not in changed:remaining.extend(before[offset:offset+n])
            offset+=n
        if before_n!=after_n or before_n!=record_index or expected!=after_rows or signature(remaining)!=signature(after):
            edits=[];preview=text
    for finding in findings:
        if finding['preview_status']=='pending-validation':
            finding['preview_status']='strict-static-recheck-passed' if edits else 'strict-static-recheck-rejected'
            if not edits:
                for key in ('preview_replacement','value_line','value_column','value_end_column'):finding.pop(key,None)
    return {'matched_examples':record_index,'reviewed_examples':reviewed,'findings':findings,'preview_edits':len(edits)},preview


def _bounded_recheck(text,specs,opts,rows):
    budget=DocumentBudget()
    def observe(*row):
        budget.observe_records();budget.observe_findings(row[-1]);rows.append(row)
    return source_lint(text,specs,**opts,on_check_record=observe)


MAX_PATCH_BYTES=8*1024*1024

def unified_patch(original,candidate,label):
    """Linear, exact same-line replacement diff (no fuzzy matching).

    Preview rules only replace literal spans; they cannot insert or delete
    physical lines. Reject a changed line count instead of inferring an edit.
    Count LF-delimited lines as Git does, preserving CRLF and final EOF.
    """
    validate_document_shape(original);validate_document_shape(candidate)
    def physical(text):
        parts=text.split('\n')
        return [line+'\n' for line in parts[:-1]]+([parts[-1]] if parts[-1] else [])
    before,after=physical(original),physical(candidate)
    if len(before)!=len(after):raise ValueError('diff preview changed physical line count')
    hunks=[]
    for i,(old,new) in enumerate(zip(before,after)):
        if old==new:continue
        start,end=max(0,i-3),min(len(before),i+4)
        if hunks and start<=hunks[-1][1]:hunks[-1][1]=end
        else:hunks.append([start,end])
    if not hunks:return
    yield '--- a/'+label+'\n';yield '+++ b/'+label+'\n'
    def row(prefix,value):
        yield prefix+value if value.endswith('\n') else prefix+value+'\n\\ No newline at end of file\n'
    for start,end in hunks:
        yield f'@@ -{start+1},{end-start} +{start+1},{end-start} @@\n'
        i=start
        while i<end:
            if before[i]==after[i]:
                yield from row(' ',before[i]);i+=1;continue
            j=i+1
            while j<end and before[j]!=after[j]:j+=1
            for old in before[i:j]:yield from row('-',old)
            for new in after[i:j]:yield from row('+',new)
            i=j


def main(argv):
    p=argparse.ArgumentParser(prog='docflags review',description=LIMITATIONS)
    selected=p.add_mutually_exclusive_group(required=True)
    selected.add_argument('--preset',choices=sorted(PRESETS),action='append')
    selected.add_argument('--catalog',type=Path,help='verified Python source catalog; review literal choice case corrections')
    p.add_argument('--root',type=Path,default=Path('.'))
    p.add_argument('--format',choices=('text','json','diff'),default='text')
    p.add_argument('--include-format',choices=('rst','asciidoc','dockerfile','github-workflow'),action='append',default=[])
    p.add_argument('--exclude',action='append',default=[])
    p.add_argument('--prompted-fences',action='store_true');p.add_argument('--quoted-variables',action='store_true')
    p.add_argument('--require-match',action='store_true');p.add_argument('--fail-on-review',action='store_true')
    p.add_argument('paths',nargs='*',type=Path)
    args=p.parse_args(argv)
    try:
        root=args.root.resolve(strict=True)
        if not root.is_dir():raise ValueError('--root must be a directory')
        if args.catalog:
            catalog=workspace_path(root,root/args.catalog,file=True)
            from docflags_io import MAX_CATALOG_BYTES,reject_duplicate_keys
            from docflags_source_catalog import load_verified
            raw=json.loads(read_text(catalog,MAX_CATALOG_BYTES),object_pairs_hook=reject_duplicate_keys)
            if not isinstance(raw,dict):raise ValueError('expected a verified Python source catalog')
            specs=load_verified(catalog,raw)
        else:specs=merge_presets(args.preset,load_preset)
        paths=args.paths or [Path('.')]
        scan_plan=compile_scan(specs,'structured')
        scoped=[workspace_path(root,root/path) for path in paths]
        docs=markdown_files(scoped,True,args.exclude,args.include_format)
        results=[];patches=[];matched=reviewed=edits=findings=patch_bytes=0
        budget=DocumentBudget()
        for doc in docs:
            path=workspace_path(root,doc,file=True);label=path.relative_to(root).as_posix()
            original=budget.read(path)
            if args.catalog:
                result,candidate=review_source_choices(original,specs,document_format=format_for_path(path),prompted_fences=args.prompted_fences,quoted_variables=args.quoted_variables,budget=budget)
                result['review_rule_prefixes']=[]
            else:result,candidate=review_document(original,specs,document_format=format_for_path(path),prompted_fences=args.prompted_fences,quoted_variables=args.quoted_variables,scan_plan=scan_plan,budget=budget)
            matched+=result['matched_examples'];reviewed+=result['reviewed_examples'];edits+=result['preview_edits'];findings+=len(result['findings'])
            results.append({'file':label,**result})
            if candidate!=original and (args.format=='diff' or args.format=='json' and not args.catalog):
                for patch_line in unified_patch(original,candidate,label):
                    patch_bytes+=len(patch_line.encode('utf-8'))
                    if patch_bytes>MAX_PATCH_BYTES:raise ValueError('diff preview byte budget exceeded; narrow the selection')
                    patches.append(patch_line)
        if args.require_match and not reviewed:raise ValueError('no examples matched a supported review rule' if args.catalog else 'no examples matched a supported deprecation rule')
    except (OSError,ValueError) as err:
        print(f'docflags review: {err}',file=sys.stderr);return 2
    if args.catalog:
        if args.format=='json':print(json.dumps({'schema_version':1,'review_mode':'source-choices','matched_examples':matched,'reviewed_examples':reviewed,'findings':findings,'preview_edits':edits,'files':results,'patch_included':False},indent=2))
        elif args.format=='diff':sys.stdout.write(''.join(patches))
        else:
            for file in results:
                for item in file['findings']:print(f"{file['file']}:{item.get('flag_line',item['line'])}: {item['flag']}: {item['preview_status']}")
            print(f'{matched} examples matched; {findings} invalid literal choices; {edits} preview edits. No files changed.')
        return int(args.fail_on_review and bool(findings))
    if args.format=='json':
        print(json.dumps({'schema_version':1,'catalogs':args.preset,'limitations':LIMITATIONS,'matched_examples':matched,'reviewed_examples':reviewed,'review_rule_prefixes':review_scope(specs),'findings':findings,'preview_edits':edits,'files':results,'patch':''.join(patches)},indent=2))
    elif args.format=='diff':sys.stdout.write(''.join(patches))
    else:
        for file in results:
            for f in file['findings']:
                print(f"{file['file']}:{f.get('flag_line',f['line'])}: {f['flag']}: {f['guidance']} Reference: {f['reference']}")
        print(f'{matched} examples matched; {reviewed} had deprecation rules; {findings} deprecated options; {edits} preview edits. No files changed.')
    return int(args.fail_on_review and bool(findings))

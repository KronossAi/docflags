"""Capture rev-list, stash list/show and reflog forwarding in Git 2.56.1.

Use the verified shared parser inventory, exact forwarding sources, and fixed
read-only probes in a disposable two-commit repository with a synthetic stash.
"""
import argparse
import json
from pathlib import Path
import pprint
import re
import subprocess
import tempfile
from capture_git_revision_catalog import (COMMIT,SHA,URL,ROOT,digest,capture as capture_revision,help_rows,encode)

FILES=('builtin/rev-list.c','builtin/stash.c','builtin/reflog.c','builtin/log.c','revision.c','diff.c','usage.c',
       'Documentation/git-rev-list.adoc','Documentation/git-stash.adoc','Documentation/git-reflog.adoc','Documentation/rev-list-options.adoc')
REQUIRED={
 '--stat-width':'20','--stat-name-width':'20','--stat-graph-width':'20','--stat-count':'1',
 '--ws-error-highlight':'new','--src-prefix':'a/','--dst-prefix':'b/','--line-prefix':'sample',
 '--inter-hunk-context':'1','--output-indicator-new':'X','--output-indicator-old':'Y','--output-indicator-context':'Z',
 '-l':'10','--ignore-matching-lines':'first','--diff-algorithm':'myers','--anchored':'first',
 '--word-diff-regex':'.','--color-moved-ws':'no','-S':'first','-G':'first','-O':'order.txt',
 '--rotate-to':'file.txt','--skip-to':'file.txt','--diff-filter':'M','--max-depth':'2','--output':'probe-output.txt',
 '--after':'2000-01-01','--before':'2030-01-01','--since':'2000-01-01','--since-as-filter':'2000-01-01',
 '--until':'2030-01-01','--author':'DocFlags','--committer':'DocFlags','--date':'iso','--default':'HEAD',
 '--diff-merges':'off','--encoding':'UTF-8','--exclude':'refs/heads/missing','--exclude-hidden':'fetch',
 '--glob':'refs/heads/*','--grep':'first','--grep-reflog':'first','--max-age':'0','--max-count':'1',
 '--min-age':'2000000000','--skip':'1',
}
ATTACHED={'--max-count-oldest':'1','--max-parents':'1','--min-parents':'0','--format':'oneline',
          '--graph-lane-limit':'2','--filter':'blob:none','--missing':'print','--progress':'fixture'}
# These require repository conditions beyond a two-commit fixture. Their
# explicit source registrations are retained, not treated as rejected.
CONTEXT_ONLY={'--merge':'requires unmerged paths and MERGE_HEAD',
              '--test-bitmap':'requires a suitable bitmap index'}
# Native Git help is handled separately; rev-list --help-all is standalone only.
HELP={'--help':('--help',False),'-h':('--help',False),'--help-all':('--help-all',False)}


def decoded(result,name):
    flags={}
    for word in result['commands'][name].split():
        takes=word.endswith('='); spelling=word.removesuffix('=')
        spelling=spelling if spelling.startswith('-') else '--'+spelling
        flags[spelling]=(spelling,takes)
    for spelling,canonical in result['aliases'][name].items():flags[spelling]=flags[canonical]
    return flags


def capture(binary,source):
    base,_,optional,prior=capture_revision(binary,source)
    subprocess.check_call([str(binary),'-C',str(source),'diff','--quiet','HEAD','--',*FILES])
    rev_source=(source/'builtin/rev-list.c').read_text().split('int cmd_rev_list(',1)[1]
    extras=set(re.findall(r'!strcmp\(arg,\s*\(?"(-{1,2}[A-Za-z0-9][A-Za-z0-9-]*)"\)?\)',rev_source))
    extras.update(re.findall(r'skip_prefix\(arg,\s*"(--[A-Za-z0-9-]+)=?"',rev_source))
    assert {'--missing','--missing-only','--disk-usage','--progress','--exclude-promisor-objects','--bisect-all','--header','-z'}<=extras
    if '.allow_exclude_promisor_objects = 1' not in rev_source or 'rev-list does not support display of notes' not in rev_source:
        raise ValueError('Unexpected rev-list parser gates')
    # The log-specific local parser is not part of rev-list. Reuse shared
    # source registrations only, then verify every ordinary spelling itself.
    candidates={k:tuple(v) for row in prior['diff_table_declarations'] for k,v in row['spellings'].items()}
    candidates.update({k:tuple(v) for k,v in prior['manual_revision_specs'].items()})
    candidates.update({name:(name,False) for name in extras if name not in candidates})
    candidates.pop('--no-index')
    for flag in prior['excluded_broken']:candidates.pop(flag,None)
    stash_source=(source/'builtin/stash.c').read_text()
    stash_list=stash_source.split('static int list_stash(',1)[1].split('static int git_stash_config(',1)[0]
    stash_show=stash_source.split('static int show_stash(',1)[1].split('\nstatic ',1)[0]
    reflog_source=(source/'builtin/reflog.c').read_text()
    if not all(x in stash_list for x in ('PARSE_OPT_KEEP_UNKNOWN_OPT','"log", "--format=%gd: %gs", "-g"','strvec_pushv(&cp.args, argv)')):
        raise ValueError('Stash list dispatch changed')
    if not all(x in stash_show for x in ("argv[i][0] != '-'",'strvec_push(&stash_args, argv[i])','strvec_push(&revision_args, argv[i])','setup_revisions_from_strvec(&revision_args')):
        raise ValueError('Stash show forwarding/splitting changed')
    if 'return cmd_log_reflog(argc, argv, prefix, the_repository)' not in reflog_source or 'return cmd_log_reflog(argc, argv, prefix, repository)' not in reflog_source:
        raise ValueError('Reflog dispatch changed')
    with tempfile.TemporaryDirectory() as work:
        env={'HOME':work,'PATH':'/usr/local/bin:/usr/bin:/bin','LC_ALL':'C','GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null',
             'GIT_TERMINAL_PROMPT':'0','GIT_OPTIONAL_LOCKS':'0','GIT_PAGER':'cat','GIT_NO_LAZY_FETCH':'1','GIT_ALLOW_PROTOCOL':'',
             'GIT_AUTHOR_DATE':'2000-01-02T00:00:00+00:00','GIT_COMMITTER_DATE':'2000-01-02T00:00:00+00:00'}
        def git(*args):return subprocess.run([str(binary),*args],cwd=work,env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=10)
        def checked(*args):
            r=git(*args)
            if r.returncode:raise ValueError(f'Fixture setup failed: {args}: {r.stderr[:150]}')
            return r
        checked('init','-q','-b','main')
        config=('-c','user.name=DocFlags','-c','user.email=docflags@example.invalid','-c','commit.gpgsign=false','-c','core.hooksPath=/dev/null')
        fixture=Path(work)/'file.txt';fixture.write_text('first\n');checked('add','file.txt');checked(*config,'commit','-qm','first')
        fixture.write_text('second\n');checked('add','file.txt');checked(*config,'commit','-qm','second')
        fixture.write_text('stash change\n');(Path(work)/'untracked.txt').write_text('untracked\n')
        checked(*config,'stash','push','-u','-qm','fixture')
        (Path(work)/'order.txt').write_text('file.txt\n')
        oid=checked('rev-parse','HEAD:file.txt').stdout.decode().strip()
        required={**REQUIRED,'--find-object':oid}
        local_proof={}; local={}
        for name in ('stash list','stash show','reflog show'):
            r=git(*name.split(),'--help-all');raw=(r.stdout+r.stderr).decode()
            if not raw.startswith('usage: git '+name.split()[0]):raise ValueError(f'Wrong help: {name}')
            flags,rows,shorts=help_rows(raw)
            if shorts:raise ValueError(f'Unexpected optional short option: {name}')
            local[name]=flags;local_proof[name]={'help_sha256':digest(raw.encode()),'declarations':rows}
        if set(local['stash show'])!={'-u','--include-untracked','--no-include-untracked','--only-untracked'} or local['stash list'] or local['reflog show']:
            raise ValueError('Unexpected local forwarding flags')
        accepted={}; probe_proof={}
        for spelling,(canonical,takes) in sorted(candidates.items()):
            if spelling in CONTEXT_ONLY:
                accepted[spelling]=(canonical,takes);probe_proof[spelling]={'source_context':CONTEXT_ONLY[spelling]};continue
            args=[];tail=['HEAD'];pre=[]
            if takes:
                value=required.get(canonical)
                if value is None:raise ValueError(f'No safe value for {spelling}')
                args=[spelling,value] if spelling=='--default' else [spelling+'='+value if spelling.startswith('--') else spelling+value]
            elif spelling in ATTACHED:
                args=[spelling+'='+ATTACHED[spelling]]
            else:args=[spelling]
            if spelling in {'--grep-reflog'}:pre=['-g']
            if spelling in {'--ancestry-path','--left-only','--right-only','--left-right','--cherry','--cherry-mark','--cherry-pick','--bisect','--bisect-all','--bisect-vars'}:tail=['HEAD~1...HEAD']
            if spelling=='--not':pre=['HEAD'];tail=['HEAD~1']
            if spelling=='--exclude-hidden':tail=['--all']
            if spelling in {'--filter','--filter-print-omitted','--filter-provided-objects'}:pre=['--objects']+(['--filter=blob:none'] if spelling!='--filter' else [])
            if spelling in {'--missing','--missing-only','--object-names','--no-object-names'}:pre=['--objects']+(['--missing=print'] if spelling=='--missing-only' else [])
            if spelling in {'--graph-lane-limit','--graph-indent','--no-graph-indent'}:pre=['--graph']
            if spelling=='--follow':tail=['HEAD','--','file.txt']
            r=git('--no-pager','rev-list',*pre,*args,*tail)
            accepted_flag=r.returncode==0
            # Retain exact source-attested spelling even if a fixture lacks
            # its prerequisite only when the explicit context is recorded.
            if accepted_flag:accepted[spelling]=(canonical,takes)
            stderr=r.stderr.decode(errors='replace');first=stderr.splitlines()[0] if stderr else ''
            # Keep stable status/class, never temporary paths or object IDs.
            probe_proof[spelling]={'args':pre+args+tail,'exit_status':r.returncode,'accepted':accepted_flag,
                                  'diagnostic': 'usage' if first.startswith('usage:') else 'fatal/error' if first.startswith(('fatal:','error:')) else 'other' if first else 'none'}
        # If a short alias succeeded but its long target did not, preserve it
        # as an independently attested spelling rather than referencing a gap.
        for spelling,(canonical,takes) in list(accepted.items()):
            if canonical not in accepted:accepted[spelling]=(spelling,takes)
        accepted.update(HELP)
        fixed=[(('rev-list','--count','HEAD'),True), (('rev-list','--disk-usage=human','HEAD'),True),
               (('rev-list','--objects','--filter=blob:none','HEAD'),True),
               (('rev-list','--exclude-promisor-objects','HEAD'),True), (('rev-list','--stat','HEAD'),False),
               (('rev-list','--notes','HEAD'),False), (('rev-list','--help-all','HEAD'),False), (('rev-list','--help-all'),True),
               (('rev-list','--graph','--no-graph-indent','HEAD'),True),
               (('stash','list','--format=%gd','-1'),True), (('stash','show','--diff-filter=M'),True),
               (('stash','show','--diff-filter','M'),False), (('stash','show','-M90%','--patch'),True),
               (('stash','show','--only-untracked','--name-only'),True),
               (('stash','show','--no-index'),False), (('stash','show','--docflags-sentinel-unknown'),False),
               (('stash','list','--docflags-sentinel-unknown'),False),
               (('reflog','show','--format=%gs','-1'),True), (('reflog','--date=iso','-1'),True),
               (('reflog','show','--docflags-sentinel-unknown'),False)]
        fixed_proof=[]
        for args,ok in fixed:
            r=git('--no-pager',*args)
            if (r.returncode==0)!=ok:raise ValueError(f'Fixed probe failed: {args}: {r.returncode}')
            fixed_proof.append({'args':args,'exit_status':r.returncode,'accepted':ok})
    # Reflog and stash list forward the entire log parser. Stash show instead
    # puts non-dash words into stash_args, so only attached forwarded values
    # are consumed, even when the underlying parser normally accepts detached.
    log=decoded(base,'git log');diff=decoded(base,'git diff')
    dispatch=set(prior['diff_dispatch'])-{'-h'}
    stash={k:(canonical,False) for k,(canonical,takes) in diff.items() if k not in dispatch and k not in {'--no-index','--default'}}
    stash.update(local['stash show']);stash['-h']=('--help',False)
    attached_shorts=sorted({k for k,(canonical,takes) in diff.items() if k in stash and k.startswith('-') and not k.startswith('--') and (takes or k in optional)})
    required_attached=sorted({k for k,(canonical,takes) in diff.items() if k in stash and takes}|{'--format','--max-count-oldest','--graph-lane-limit','--min-parents','--max-parents','--filter'})
    catalogs={'git rev-list':accepted,'git stash list':{**log,**local['stash list']},'git stash show':stash,'git reflog show':{**log,**local['reflog show']},'git reflog':log.copy()}
    result={'commands':{},'aliases':{},'sources':{}}
    for name,flags in catalogs.items():
        result['commands'][name],result['aliases'][name]=encode(flags)
        family=name.split()[1]
        result['sources'][name]=(URL+f'Documentation/git-{family}.adoc',URL+f'builtin/{family}.c',URL+'revision.c',URL+'diff.c')+((URL+'builtin/log.c',) if name in {'git stash list','git reflog','git reflog show'} else ())
    proof={'source_commit':COMMIT,'binary_sha256':SHA,'source_sha256':{f:digest((source/f).read_bytes()) for f in FILES},
           'local_help':local_proof,'rev_list_source_extras':sorted(extras),'rev_list_probes':probe_proof,'rev_list_context_only':CONTEXT_ONLY,
           'fixed_probes':fixed_proof,'excluded_broken':prior['excluded_broken'],'stash_show_attached_shorts':attached_shorts,'stash_show_required_attached':required_attached,'counts':{k:len(v) for k,v in catalogs.items()}}
    return result,attached_shorts,required_attached,proof


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--git',type=Path,default=Path('/usr/local/bin/git'));p.add_argument('--root',type=Path,default=ROOT);args=p.parse_args()
    result,shorts,required,proof=capture(args.git.resolve(),args.source.resolve())
    module='"""Git 2.56.1 revision and stash forwarding scopes."""\n\nGIT_FORWARD_PRESET = '+pprint.pformat(result,width=110,sort_dicts=True)+'\n\nGIT_STASH_SHOW_ATTACHED_SHORTS = '+pprint.pformat(shorts)+'\n\nGIT_STASH_SHOW_REQUIRED_ATTACHED = '+pprint.pformat(required)+'\n'
    (args.root/'docflags_git_forward_presets.py').write_text(module)
    (args.root/'fixtures/presets/git-forward-provenance.json').write_text(json.dumps(proof,indent=2,sort_keys=True)+'\n')
    print(proof['counts'],sum(proof['counts'].values()))
    print('rev-list rejected:',[k for k,v in proof['rev_list_probes'].items() if v.get('accepted') is False])

if __name__=='__main__':main()

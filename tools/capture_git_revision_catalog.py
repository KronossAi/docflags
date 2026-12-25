"""Capture Git log/show/diff secondary revision and diff parser metadata.

The shared diff option table is exposed by the real no-index help path.
Manual revision switches are extracted from their exact source registrations;
only fixed synthetic read-only probes run in a disposable, isolated repository.
"""
import argparse
import hashlib
import json
from pathlib import Path
import pprint
import re
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
COMMIT='03b41523c576f26ad34085378717a0c1b287470f'
SHA='97544cf49c1d8cd7e4963e396bea2b7a54c408992c7afbea6ecee013fe51a755'
URL=f'https://github.com/git/git/blob/{COMMIT}/'
LONG=re.compile(r'(?:(-[A-Za-z0-9?]), )?--(\[no-\])?([A-Za-z0-9-]+)(.*)\Z')
SHORT=re.compile(r'(-[A-Za-z0-9?])(.*)\Z')
REQUIRED=re.compile(r' (<[^>]+>)(?= |$)')
# Full diff --help-all emits one nonstandard required metavar from the
# diff_opt_diff_filter callback; its registration has no OPTARG/NOARG.
DIFF_FILTER=' [(A|C|D|M|R|T|U|X|B)...[*]]'
FILES=('revision.c','diff.c','diff-merges.c','diff-no-index.c','builtin/log.c','builtin/diff.c','parse-options.c',
       'Documentation/git-log.adoc','Documentation/git-show.adoc','Documentation/git-diff.adoc',
       'Documentation/rev-list-options.adoc','Documentation/diff-options.adoc')


def digest(raw):return hashlib.sha256(raw).hexdigest()


def balanced_optional(tail):
    if not tail.startswith('[='):return 0
    level=0
    for i,c in enumerate(tail):
        if c=='[':level+=1
        elif c==']':
            level-=1
            if not level:return i+1
    raise ValueError(f'Unclosed optional metavar: {tail}')


def help_rows(raw):
    flags={}; rows=[]; optional_shorts=[]
    for line in raw.splitlines():
        if not re.match(r'^    -',line):continue
        row=line.strip(); m=LONG.fullmatch(row)
        if m:short,neg,long,tail=m.groups(); canonical='--'+long
        else:
            m=SHORT.fullmatch(row)
            if not m:raise ValueError(f'Unexpected help row: {row}')
            short,tail=m.groups();canonical=short;neg=False
        takes=False;optional=balanced_optional(tail)
        if optional:
            rest=tail[optional:]
            if short:optional_shorts.append(short)
        elif canonical=='--diff-filter' and tail.startswith(DIFF_FILTER):
            takes=True;rest=tail[len(DIFF_FILTER):]
        elif marker:=REQUIRED.match(tail):
            takes=True;rest=tail[marker.end():]
        else:rest=tail
        if rest and not rest.startswith(' '):raise ValueError(f'Unsupported metavar: {row}')
        if rest.startswith(' ') and not rest.startswith('  ') and len(row)-len(rest)<20:
            raise ValueError(f'Ambiguous declaration: {row}')
        specs={canonical:(canonical,takes)}
        if short:specs[short]=(canonical,takes)
        if neg:specs['--no-'+long]=('--no-'+long,False)
        for k,v in specs.items():
            if k in flags and flags[k]!=v:raise ValueError(f'Conflicting spelling {k}')
            flags[k]=v
        rows.append({'declaration':row[:len(row)-len(rest)] if rest else row,'spellings':specs})
    return flags,rows,sorted(set(optional_shorts))


def manual_options(source):
    # Restrict extraction to exact option comparisons/parse functions, not
    # arbitrary strings in the usage text, diagnostics, or documentation.
    revision=(source/'revision.c').read_text()
    handle=revision.split('static int handle_revision_opt(',1)[1].split('\nvoid parse_revision_opt(',1)[0]
    pseudo=revision.split('static int handle_revision_pseudo_opt(',1)[1].split('\nstatic void read_revisions_from_stdin(',1)[0]
    setup=revision.split('int setup_revisions(',1)[1].split('\nvoid setup_revisions_from_strvec(',1)[0]
    merges=(source/'diff-merges.c').read_text().split('int diff_merges_parse_opts(',1)[1].split('\nvoid diff_merges_suppress(',1)[0]
    specs={}; evidence={}
    for label,body in [('revision',handle),('pseudo',pseudo),('setup',setup),('diff-merges',merges)]:
        for flag in re.findall(r'!strcmp\(arg,\s*\(?"(-{1,2}[A-Za-z0-9][A-Za-z0-9-]*)"\)?\)',body):
            specs.setdefault(flag,(flag,False));evidence.setdefault(flag,set()).add(label+':exact')
        for name in re.findall(r'parse_long_opt\("([A-Za-z0-9-]+)",\s*argv,',body):
            flag='--'+name;specs[flag]=(flag,True);evidence.setdefault(flag,set()).add(label+':required')
        for flag in re.findall(r'(?:skip_prefix|starts_with)\(arg,\s*\(?"(--[A-Za-z0-9-]+)="\)?',body):
            specs.setdefault(flag,(flag,False));evidence.setdefault(flag,set()).add(label+':attached')
    if not {'--max-count','--max-count-oldest','--glob','--format','--diff-merges','--filter','--stdin','--end-of-options'}<=specs.keys():
        raise ValueError('Incomplete manual revision extraction')
    # --default and -n have explicit argc/argv consumption. The exact
    # max-count-oldest branch parses a detached argument but returns only one
    # consumed token; a real fixture verifies that only attached form works.
    specs['--default']=('--default',True);specs['--max-count-oldest']=('--max-count-oldest',False)
    for alias,canonical in {'-n':'--max-count','-g':'--walk-reflogs','-E':'--extended-regexp',
                            '-i':'--regexp-ignore-case','-F':'--fixed-strings','-P':'--perl-regexp'}.items():
        if alias not in specs or canonical not in specs:raise ValueError(f'Missing source alias {alias}')
        specs[alias]=specs[canonical]
    # Source explicitly gates this option on setup_revision_opt permission;
    # log/show do not enable it and diff supplies NULL. Only rev-list does.
    if '--exclude-promisor-objects' not in specs:raise ValueError('Missing gated source registration')
    del specs['--exclude-promisor-objects'];del evidence['--exclude-promisor-objects']
    return specs,{k:sorted(v) for k,v in evidence.items()}


def encode(flags):
    words=[]; aliases={}
    for spelling,(canonical,takes) in sorted(flags.items()):
        if spelling!=canonical:aliases[spelling]=canonical
        else:words.append((spelling[2:] if spelling.startswith('--') else spelling)+('=' if takes else ''))
    return ' '.join(words),aliases


def capture(binary,source):
    if digest(binary.read_bytes())!=SHA or subprocess.check_output([str(binary),'--version'],text=True).strip()!='git version 2.56.1':
        raise ValueError('Wrong Git binary')
    if subprocess.check_output([str(binary),'-C',str(source),'rev-parse','HEAD'],text=True).strip()!=COMMIT:
        raise ValueError('Wrong source commit')
    subprocess.check_call([str(binary),'-C',str(source),'diff','--quiet','HEAD','--',*FILES])
    manual,manual_proof=manual_options(source)
    diff_source=(source/'builtin/diff.c').read_text()
    diff_dispatch={x:(x,False) for x in ('--cached','--staged','--merge-base','--base','--ours','--theirs','-q','-h')}
    for flag in diff_dispatch:
        if '"'+flag+'"' not in diff_source:raise ValueError(f'Unverified diff dispatch option {flag}')
    with tempfile.TemporaryDirectory() as work:
        env={'HOME':work,'PATH':'/usr/local/bin:/usr/bin:/bin','LC_ALL':'C','GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null','GIT_TERMINAL_PROMPT':'0','GIT_OPTIONAL_LOCKS':'0','GIT_PAGER':'cat'}
        def git(*args):
            return subprocess.run([str(binary),*args],cwd=work,env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=10)
        if git('init','-q').returncode:raise ValueError('Fixture init failed')
        diff_raw=git('diff','--no-index','--help-all');diff_help=(diff_raw.stdout+diff_raw.stderr).decode()
        if not diff_help.startswith('usage: git diff --no-index '):raise ValueError('Unexpected diff help')
        diff_flags,diff_rows,optional=help_rows(diff_help)
        # The exact diff callback rejects negation unconditionally despite
        # the generated help row. A previous isolated rev-list probe
        # returned SIGABRT; do not repeat that crashing invocation.
        callback=(source/'diff.c').read_text().split('static int diff_opt_ignore_regex(',1)[1].split('\n}',1)[0]
        if 'BUG_ON_OPT_NEG(unset)' not in callback or '--no-ignore-matching-lines' not in diff_flags:
            raise ValueError('Unexpected negation callback registration')
        del diff_flags['--no-ignore-matching-lines']
        if not {'--no-index','--diff-filter','--output','--color','--word-diff','--name-only','--find-renames'}<=diff_flags.keys():raise ValueError('Partial diff table')
        local={}; local_proof={}
        for name in ('log','show'):
            result=git(name,'--help-all');raw=(result.stdout+result.stderr).decode()
            if not raw.startswith('usage: git log '):raise ValueError(f'Unexpected {name} help')
            flags,rows,shorts=help_rows(raw)
            if shorts:raise ValueError('Unexpected log optional shorthand')
            local[name]=flags;local_proof[name]={'help_sha256':digest(raw.encode()),'declarations':rows}
        if local['log']!=local['show']:raise ValueError('Log/show local options differ')
        # No example is executed: create two tiny local commits, then exercise
        # fixed read-only parser cases against that synthetic repository only.
        fixture=Path(work)/'sample.txt';fixture.write_text('first\n')
        if git('add','sample.txt').returncode or git('-c','user.name=DocFlags','-c','user.email=docflags@example.invalid','-c','commit.gpgsign=false','-c','core.hooksPath=/dev/null','commit','-qm','first').returncode:raise ValueError('Fixture commit failed')
        fixture.write_text('second\n')
        if git('add','sample.txt').returncode or git('-c','user.name=DocFlags','-c','user.email=docflags@example.invalid','-c','commit.gpgsign=false','-c','core.hooksPath=/dev/null','commit','-qm','second').returncode:raise ValueError('Fixture commit failed')
        probes=[(('log','--max-count-oldest=1'),True), (('log','--max-count-oldest','1'),False),
                (('log','--glob','refs/heads/*','--oneline','-1'),True),
                (('log','--format=oneline','--max-count','1'),True),
                (('log','--oneline','-1','--no-decorate'),True),
                (('show','-1','--stat','--format=short'),True),
                (('diff','--cached','--name-only'),True),
                (('diff','-M90%','-U3','HEAD~1','HEAD'),True),
                (('diff','--diff-filter','M','HEAD~1','HEAD'),True),
                (('diff','--no-index','--author=Fixture','sample.txt','sample.txt'),False),
                (('diff','--no-index','--color=never','sample.txt','sample.txt'),True),
                (('log','--docflags-sentinel-unknown'),False),
                (('show','--docflags-sentinel-unknown'),False),
                (('diff','--docflags-sentinel-unknown'),False)]
        proof=[]
        for args,accepted in probes:
            r=git('--no-pager',*args)
            if (r.returncode==0)!=accepted:raise ValueError(f'Fixture probe mismatch: {args}, status {r.returncode}')
            proof.append({'args':args,'exit_status':r.returncode,'accepted':accepted})
    # Shared diff table, followed by manually parsed revision flags; local
    # log/show options shadow the secondary parser. The no-index branch is
    # a distinct subset of the diff catalog, never a log/show option.
    help_flags={'--help':('--help',False),'--help-all':('--help-all',False),'-h':('-h',False),'--end-of-options':('--end-of-options',False)}
    no_index={**diff_flags,**help_flags}
    common={**diff_flags,**manual,**help_flags};del common['--no-index']
    commands={};aliases={};sources={};counts={}
    for name in ('log','show','diff'):
        flags={**common,**local[name]} if name in local else {**common,**diff_dispatch,'--no-index':('--no-index',False)}
        # -h is a short-only entry for diff dispatch, help for log and show.
        if name in local:flags['-h']=('--help',False)
        prefix='git '+name; commands[prefix],aliases[prefix]=encode(flags);counts[prefix]=len(flags)
        sources[prefix]=(URL+f'Documentation/git-{name}.adoc',URL+'revision.c',URL+'diff.c',URL+'diff-merges.c',URL+('builtin/diff.c' if name=='diff' else 'builtin/log.c'))
    evidence={'version':'2.56.1','binary_sha256':SHA,'source_commit':COMMIT,'source_sha256':{f:digest((source/f).read_bytes()) for f in FILES},
              'diff_table_help_sha256':digest(diff_help.encode()),'diff_table_declarations':diff_rows,'log_show_help':local_proof,
              'manual_revision_evidence':manual_proof,'manual_revision_specs':manual,'diff_dispatch':diff_dispatch,'fixture_probes':proof,
              'counts':counts,'no_index_spellings':sorted(no_index),'optional_shorts':optional,'excluded_gated':['--exclude-promisor-objects'], 'excluded_broken':{'--no-ignore-matching-lines':{'source':'diff.c:diff_opt_ignore_regex BUG_ON_OPT_NEG(unset)','observed_rev_list_probe_exit':-6}}}
    return {'commands':commands,'aliases':aliases,'sources':sources},sorted(no_index),optional,evidence


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--git',type=Path,default=Path('/usr/local/bin/git'));p.add_argument('--root',type=Path,default=ROOT);args=p.parse_args()
    result,no_index,optional,proof=capture(args.git.resolve(),args.source.resolve())
    module='"""Git 2.56.1 revision and diff option registries."""\n\n'
    for name,value in [('GIT_REVISION_PRESET',result),('GIT_REVISION_NO_INDEX',no_index),('GIT_REVISION_SHORT_OPTIONAL',optional)]:
        module+=name+' = '+pprint.pformat(value,width=110,sort_dicts=True)+'\n\n'
    (args.root/'docflags_git_revision_presets.py').write_text(module.rstrip()+'\n')
    (args.root/'fixtures/presets/git-revision-provenance.json').write_text(json.dumps(proof,indent=2,sort_keys=True)+'\n')
    print(proof['counts'],sum(proof['counts'].values()))

if __name__=='__main__':main()

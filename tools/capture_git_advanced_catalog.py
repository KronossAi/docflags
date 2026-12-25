"""Capture exact bisect and update-index parser metadata with isolated probes."""
import argparse
import json
from pathlib import Path
import pprint
import re
import subprocess
import tempfile
from capture_git_expanded_catalog import COMMIT, SHA, URL, ROOT, digest, encode, parse

FILES = ('builtin/bisect.c', 'builtin/update-index.c', 'parse-options.c',
         'Documentation/git-bisect.adoc', 'Documentation/git-update-index.adoc')


def capture(binary, source):
    if digest(binary.read_bytes()) != SHA or subprocess.check_output([str(binary), '-C', str(source), 'rev-parse', 'HEAD'], text=True).strip() != COMMIT:
        raise ValueError('Wrong Git binary or source')
    subprocess.check_call([str(binary), '-C', str(source), 'diff', '--quiet', 'HEAD', '--', *FILES])
    raw = (source/'builtin/bisect.c').read_text()
    start = raw.split('static enum bisect_error bisect_start(',1)[1].split('pathspec_pos = i;',1)[0]
    terms = raw.split('static int bisect_terms(',1)[1].split('static int bisect_append_log_quoted',1)[0]
    run = raw.split('static int bisect_run(',1)[1].split('if (!argc)',1)[0]
    start_flags = set(re.findall(r'!strcmp\(arg, "(--[a-z-]+)"\)',start))
    attached = set(re.findall(r'skip_prefix\(arg, "(--[a-z-]+)="',start))
    required = attached - {'--reset-when-found'}
    assert start_flags == {'--no-checkout','--first-parent','--reset-when-found','--term-good','--term-old','--term-bad','--term-new'}
    assert required == {'--term-good','--term-old','--term-bad','--term-new'}
    assert all(x in terms for x in required)
    assert 'argc && !strcmp(argv[0], "--reset-when-found")' in run
    assert 'argc && skip_prefix(argv[0], "--reset-when-found="' in run
    assert 'argc--;\n\t\targv++;' in run
    assert all('OPT_SUBCOMMAND("'+x+'"' in raw for x in ('start','terms','run','next','reset','replay','skip'))
    scopes = {
        'git bisect start': {x:(x,x in required) for x in start_flags},
        'git bisect terms': {x:(x,False) for x in required},
        'git bisect run': {'--reset-when-found':('--reset-when-found',False)},
        'git bisect': {'-h':('--help',False),'--help':('--help',False),'--help-all':('--help-all',False)},
    }
    # The source supplies the exact callback arities beyond generated help.
    idx = (source/'builtin/update-index.c').read_text()
    assert 'PARSE_OPT_NOARG | /* disallow --cacheinfo=<mode> form */' in idx
    assert 'ctx->argc -= 3;' in idx
    assert 'if (!parse_new_style_cacheinfo(ctx->argv[1]' in idx
    assert idx.count('ctx->argc != 1') == 2
    assert idx.count('ctx->argv += ctx->argc - 1') == 2
    with tempfile.TemporaryDirectory() as work:
        env = {'HOME':work,'PATH':'/usr/local/bin:/usr/bin:/bin','LC_ALL':'C',
               'GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null','GIT_TERMINAL_PROMPT':'0',
               'GIT_PAGER':'cat','GIT_EDITOR':'false','GIT_ALLOW_PROTOCOL':'','GIT_NO_LAZY_FETCH':'1',
               'GIT_AUTHOR_DATE':'2000-01-02T00:00:00+00:00','GIT_COMMITTER_DATE':'2000-01-02T00:00:00+00:00'}
        def run_git(*args):
            return subprocess.run([str(binary),'-c','core.hooksPath=/dev/null','-c','core.fsmonitor=false',
                  '-c','user.name=DocFlags','-c','user.email=docflags@example.invalid','-c','commit.gpgsign=false',*args],
                  cwd=work,env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=10)
        def checked(*args):
            result=run_git(*args)
            if result.returncode:raise ValueError(f'Fixture failed: {args}: {result.returncode}')
            return result
        checked('init','-q','-b','main')
        file=Path(work)/'fixture.txt'
        for i in range(3):
            file.write_text(f'{i}\n');checked('add','fixture.txt');checked('commit','-qm',str(i))
        help_run=run_git('update-index','--help-all')
        help_text=(help_run.stdout+help_run.stderr).decode()
        if not help_text.startswith('usage: git update-index '):raise ValueError('Wrong parser help')
        # Preserve the actual help hash; normalize only two source-verified
        # unusual metavars for the ordinary declaration reader.
        flags,rows=parse('update-index',help_text.replace('<mode>,<object>,<path>','<cacheinfo>').replace('(+|-)x','<mode>'))
        assert flags['--cacheinfo'][1] and flags['--chmod'][1]
        scopes['git update-index']=flags
        probes=[]
        oid=checked('rev-parse','HEAD:fixture.txt').stdout.decode().strip()
        cases = [
          (('update-index','--cacheinfo','100644,'+oid+',fixture.txt','--refresh'),True),
          (('update-index','--cacheinfo','100644',oid,'fixture.txt','--refresh'),True),
          (('update-index','--cacheinfo=100644,'+oid+',fixture.txt'),False),
          (('update-index','--cacheinfo','100644'),False),
          (('update-index','--chmod=+x','fixture.txt'),True),
          (('update-index','--chmod=-x','fixture.txt'),True),
          (('update-index','--stdin'),True),
          (('update-index','--stdin','--refresh'),False),
          (('update-index','--index-info'),True),
          (('update-index','--index-info','--refresh'),False),
          (('update-index','fixture.txt','--definitely-invalid-docflags'),False),
          (('bisect','start','--no-checkout','--term-old=clean','--term-new=broken'),True),
          (('bisect','terms','--term-old'),True),
          (('bisect','terms','--term-new'),True),
          (('bisect','terms','--term-good'),True),
          (('bisect','terms','--term-bad'),True),
          (('bisect','terms','--term-ol'),False),
          (('bisect','reset'),True),
          (('bisect','start','--first-parent','--reset-when-found=original'),True),
          (('bisect','reset'),True),
          (('bisect','start','--no-check'),False),
         ]
        for args,ok in cases:
            r=run_git(*args)
            if (r.returncode==0)!=ok:raise ValueError(f'Probe mismatch {args}: {r.returncode}')
            probes.append({'args':[x.replace(oid,'<fixture-oid>') for x in args],'exit_status':r.returncode})
    result={'commands':{},'aliases':{},'sources':{}}
    for key,flags in scopes.items():
        result['commands'][key],result['aliases'][key]=encode(flags)
        name=key.split()[1];result['sources'][key]=(URL+'builtin/'+name+'.c', URL+'Documentation/git-'+name+'.adoc')
    proof={'source_commit':COMMIT,'binary_sha256':SHA,'source_sha256':{f:digest((source/f).read_bytes()) for f in FILES},
           'bisect_start_switches':sorted(start_flags),'bisect_start_required_values':sorted(required),
           'bisect_run_prefix_only':['--reset-when-found'],'update_index_help_sha256':digest(help_text.encode()),
           'update_index_declarations':rows,'probes':probes,'counts':{k:len(v) for k,v in scopes.items()}}
    return result,proof


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--git',type=Path,default=Path('/usr/local/bin/git'));p.add_argument('--root',type=Path,default=ROOT);a=p.parse_args()
    result,proof=capture(a.git.resolve(),a.source.resolve())
    (a.root/'docflags_git_advanced_presets.py').write_text('"""Git 2.56.1 advanced callback and bisect scopes."""\n\nGIT_ADVANCED_PRESET = '+pprint.pformat(result,width=110,sort_dicts=True)+'\n')
    (a.root/'fixtures/presets/git-advanced-provenance.json').write_text(json.dumps(proof,indent=2,sort_keys=True)+'\n')
    print(proof['counts'],sum(proof['counts'].values()))


if __name__=='__main__':main()

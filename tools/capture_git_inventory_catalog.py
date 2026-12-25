"""Audit advertised Git 2.56.1 commands and capture safe parser help.

Do not execute command handlers, repository-supplied scripts, hooks, remote
operations, or examples. Guide/file-format headings are not CLI commands.
"""
import argparse
import json
from pathlib import Path
import pprint
import re
import subprocess
import sys
import tempfile
from capture_git_expanded_catalog import COMMIT, SHA, URL, ROOT, digest, encode, parse
from capture_git_revision_catalog import help_rows

NAMES = (
    'column','credential-cache','credential-store','for-each-repo',
    'hook list','hook run','repo info','repo structure',
    'history drop','history fixup','history reword','history split',
    'read-tree','rerere','show-branch','stripspace','update-server-info',
    'url-parse','send-pack','range-diff','pack-objects','version',
)
PAYLOAD = {'git for-each-repo'}
SOURCES = {'version':'help.c'}
GUIDE_HEADING = 'User-facing repository, command and file interfaces'


def official_commands(raw):
    commands, sep, guides = raw.partition(GUIDE_HEADING)
    if not sep or 'Developer-facing file formats, protocols and other interfaces' not in guides:
        raise ValueError('Unexpected help section layout')
    pattern = r'^   ([a-z0-9][a-z0-9-]*)\s{2,}\S'
    genuine = sorted(set(re.findall(pattern,commands,re.M)))
    not_commands = sorted(set(re.findall(pattern,guides,re.M)))
    if set(genuine)&set(not_commands) or len(genuine)!=154 or len(not_commands)!=19:
        raise ValueError('Unexpected command/guide inventory')
    return genuine, not_commands


def capture(binary,source):
    if digest(binary.read_bytes())!=SHA or subprocess.check_output([str(binary),'-C',str(source),'rev-parse','HEAD'],text=True).strip()!=COMMIT:
        raise ValueError('Wrong Git binary/source')
    files = {'git.c','diff.c','parse-options.c'}
    root_source = (source/'git.c').read_text()
    for name in NAMES:
        base=name.split()[0]; f=SOURCES.get(base,'builtin/'+base+'.c')
        files.add(f)
        if not re.search(r'\{\s*"'+re.escape(base)+r'",\s*cmd_',root_source):raise ValueError(f'No builtin registration: {base}')
        raw=(source/f).read_text()
        if 'parse_options(' not in raw:raise ValueError(f'No standard parse-options: {name}')
        if ' ' in name and not re.search(r'OPT_SUBCOMMAND\("'+re.escape(name.split()[1])+r'"',raw):
            raise ValueError(f'No subcommand registration: {name}')
    subprocess.check_call([str(binary),'-C',str(source),'diff','--quiet','HEAD','--',*sorted(files)])
    results={'commands':{},'aliases':{},'sources':{}}
    proof={}; optional={}
    with tempfile.TemporaryDirectory() as work:
        env={'HOME':work,'XDG_CONFIG_HOME':work,'PATH':'/usr/local/bin:/usr/bin:/bin',
             'LC_ALL':'C','GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null',
             'GIT_TERMINAL_PROMPT':'0','GIT_ALLOW_PROTOCOL':'','GIT_NO_LAZY_FETCH':'1','GIT_PAGER':'cat','GIT_EDITOR':'false','GIT_OPTIONAL_LOCKS':'0'}
        def run(*args):
            return subprocess.run([str(binary),'-c','core.hooksPath=/dev/null','-c','core.fsmonitor=false',*args],
                   cwd=work,env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=10)
        if run('init','-q').returncode:raise ValueError('Fixture init failed')
        inv=run('help','-a','--no-aliases','--no-external-commands')
        if inv.returncode:raise ValueError('Inventory failed')
        inventory, guides=official_commands(inv.stdout.decode())
        for name in NAMES:
            base=name.split()[0]
            if base not in inventory:raise ValueError(f'Unadvertised command {base}')
            response=run(*name.split(),'--help-all')
            raw=(response.stdout+response.stderr).decode()
            if response.returncode not in {0,129} or not raw.startswith('usage: git '+name+' '):
                raise ValueError(f'Wrong help path {name}: {response.returncode}, {raw[:100]}')
            normalized=raw
            if name=='read-tree':
                if 'N_("<subdirectory>/")' not in (source/'builtin/read-tree.c').read_text() and '"<subdirectory>/"' not in (source/'builtin/read-tree.c').read_text():
                    # Source uses untranslated literal subdirectory metavar.
                    if 'N_("subdirectory")' not in (source/'builtin/read-tree.c').read_text() and '"subdirectory>/"' not in (source/'builtin/read-tree.c').read_text():
                        raise ValueError('Read-tree metavar changed')
                normalized=raw.replace('<subdirectory>/','<subdirectory>')
            if name=='pack-objects':
                assert 'N_("<version>[,<offset>]")' in (source/'builtin/pack-objects.c').read_text()
                normalized=raw.replace('<version>[,<offset>]','<version-offset>')
            if name.startswith('history '):
                flags,rows=parse(name,normalized);shorts=[]
            else:
                flags,rows,shorts=help_rows(normalized)
                flags.update({'--help':('--help',False),'--help-all':('--help-all',False)})
                flags.setdefault('-h',('--help',False))
            if name=='range-diff':
                # Prior isolated Git 2.56.1 probe demonstrated a callback
                # abort on this advertised negation; never repeat that probe.
                assert '--no-ignore-matching-lines' in flags
                assert 'BUG_ON_OPT_NEG(unset)' in (source/'diff.c').read_text().split('static int diff_opt_ignore_regex(',1)[1].split('\n}',1)[0]
                del flags['--no-ignore-matching-lines']
            key='git '+name
            results['commands'][key],results['aliases'][key]=encode(flags)
            results['sources'][key]=(URL+SOURCES.get(base,'builtin/'+base+'.c'), URL+'parse-options.c')+((URL+'diff.c',) if name=='range-diff' else ())
            optional[key]=shorts
            proof[key]={'help_sha256':digest(raw.encode()),'help_exit':response.returncode,
                        'declarations':rows,'optional_shorts':shorts,'count':len(flags)}
    # Compute the actual coverage delta without counting Git's documentation
    # guides or treating a command family as complete leaf coverage.
    sys.path.insert(0,str(ROOT))
    from docflags_presets import load_preset
    tops={key[1] for key in load_preset('git-2.56.1') if len(key)>1}
    new_tops={name.split()[0] for name in NAMES}
    before=(tops-new_tops)&set(inventory)
    after=before|new_tops
    report={'source_commit':COMMIT,'binary_sha256':SHA,'source_sha256':{f:digest((source/f).read_bytes()) for f in sorted(files)},
            'inventory_help_sha256':digest(inv.stdout),'advertised_commands':inventory,'excluded_guides':guides,
            'covered_top_level_before':sorted(before),'covered_top_level_after':sorted(after),
            'remaining_top_level':sorted(set(inventory)-after),'new_scopes':proof,
            'excluded_broken':{'git range-diff':['--no-ignore-matching-lines']}}
    return results,optional,report


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('source',type=Path);parser.add_argument('--git',type=Path,default=Path('/usr/local/bin/git'));parser.add_argument('--root',type=Path,default=ROOT);args=parser.parse_args()
    result,optional,report=capture(args.git.resolve(),args.source.resolve())
    (args.root/'docflags_git_inventory_presets.py').write_text('"""Git 2.56.1 verified additional advertised command scopes."""\n\nGIT_INVENTORY_PRESET = '+pprint.pformat(result,width=110,sort_dicts=True)+'\n\nGIT_INVENTORY_OPTIONAL_SHORTS = '+pprint.pformat({k:v for k,v in optional.items() if v})+'\n')
    (args.root/'fixtures/presets/git-inventory-provenance.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(len(result['commands']),sum(x['count'] for x in report['new_scopes'].values()),len(report['covered_top_level_before']),len(report['covered_top_level_after']),len(report['remaining_top_level']))


if __name__=='__main__':main()

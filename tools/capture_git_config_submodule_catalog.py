"""Capture Git 2.56.1 legacy config and shell-wrapper submodule options.

Read exact parser registrations. Exercise only fixed synthetic commands in an
empty temporary repository, with network, editor and hooks disabled.
"""
import argparse
import json
from pathlib import Path
import pprint
import re
import subprocess
import tempfile
from capture_git_revision_catalog import COMMIT, SHA, URL, ROOT, digest, encode, help_rows

FILES = ('builtin/config.c', 'parse-options.h', 'git-submodule.sh',
         'git-sh-setup.sh', 'builtin/submodule--helper.c',
         'Documentation/git-config.adoc', 'Documentation/git-submodule.adoc')
HELP = {'-h': ('--help', False), '--help': ('--help', False)}
REG = re.compile(r'\b(OPT_(?:BOOL|STRING|CMDMODE|CALLBACK_VALUE|CALLBACK|BIT))\((0|\'[^\']\'),\s*"([a-z0-9-]+)"')
SUB_COMMANDS = ('add', 'foreach', 'init', 'deinit', 'update', 'set-branch',
                'set-url', 'status', 'summary', 'sync', 'absorbgitdirs')


def legacy_config(source):
    raw = (source / 'builtin/config.c').read_text()
    sections = {name: raw.split('#define '+name+'(', 1)[1].split('\n\n', 1)[0]
                for name in ('CONFIG_LOCATION_OPTIONS', 'CONFIG_DISPLAY_OPTIONS', 'CONFIG_TYPE_OPTIONS')}
    sections['cmd_config_actions'] = raw.split('static int cmd_config_actions(', 1)[1].split('OPT_END()', 1)[0]
    flags = {**HELP, '--help-all': ('--help-all', False)}
    proof = []
    for section, body in sections.items():
        for macro, short, name in REG.findall(body):
            canonical = '--'+name
            takes = macro in {'OPT_STRING', 'OPT_CALLBACK'}
            row = {canonical: (canonical, takes)}
            if short != '0':
                row['-'+short[1:-1]] = (canonical, takes)
            if macro not in {'OPT_CMDMODE', 'OPT_CALLBACK_VALUE'}:
                row['--no-'+name] = ('--no-'+name, False)
            if flags.keys() & row.keys():
                raise ValueError(f'Duplicate legacy declaration {name}')
            flags.update(row)
            proof.append({'section': section, 'macro': macro, 'spellings': row})
    if len(proof) != 36 or 'PARSE_OPT_STOP_AT_NON_OPTION' not in raw.split('static int cmd_config_actions(',1)[1].split('location_options_init',1)[0]:
        raise ValueError('Legacy config declaration/dispatch changed')
    return flags, proof


def wrapper_flags(body):
    flags = {}
    attached_shorts = set()
    for match in re.finditer(r'^\s*((?:-[A-Za-z0-9]|--[a-z][a-z-]+)(?:[| *=a-zA-Z0-9-]*))\)\s*\n(.*?)(?=^\s*;;)', body, re.M|re.S):
        case, actions = match.groups()
        # A literal case arm precedes its attached-value sibling. Values are
        # detected from the wrapper's explicit "$2" guard and shift.
        parts = [x.strip() for x in case.split('|')]
        literal = [p for p in parts if re.fullmatch(r'-[A-Za-z0-9]|--[a-z][a-z-]+', p)]
        for p in parts:
            if re.fullmatch(r'-[A-Za-z0-9]\*', p):
                attached_shorts.add(p[:2])
        if not literal:
            continue
        takes = 'case "$2"' in actions
        canonical = next((p for p in literal if p.startswith('--')), literal[0])
        for p in literal:
            target = canonical if p.startswith('-') and not p.startswith('--') else p
            flags[p] = (target, takes)
    return flags, sorted(attached_shorts)


def capture(binary, source):
    if digest(binary.read_bytes()) != SHA or subprocess.check_output([str(binary),'-C',str(source),'rev-parse','HEAD'],text=True).strip() != COMMIT:
        raise ValueError('Expected exact Git binary and source')
    subprocess.check_call([str(binary),'-C',str(source),'diff','--quiet','HEAD','--',*FILES])
    config, config_proof = legacy_config(source)
    raw = (source/'git-submodule.sh').read_text()
    if 'add | foreach | init | deinit | update | set-branch | set-url | status | summary | sync | absorbgitdirs)' not in raw:
        raise ValueError('Submodule wrapper dispatch changed')
    scopes = {'git config': config, 'git submodule': {**HELP, '-q': ('--quiet',False), '--quiet': ('--quiet',False), '--cached': ('--cached',False)}}
    wrapper = {}
    attached = {}
    for name in SUB_COMMANDS:
        if name == 'absorbgitdirs':
            continue
        body = raw.split('cmd_'+name.replace('-','_')+'()',1)[1].split('\n}',1)[0]
        parsed, shorts = wrapper_flags(body)
        prefix = 'git submodule '+name
        scopes[prefix] = {**HELP, **parsed}
        wrapper[prefix] = {'spellings':parsed,'attached_shorts':shorts}
        attached[prefix] = shorts
    # Explicitly forwarded native helper, unlike the shell's exact switches.
    with tempfile.TemporaryDirectory() as work:
        env = {'HOME': work, 'PATH':'/usr/local/bin:/usr/bin:/bin',
               'LC_ALL':'C','GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null',
               'GIT_TERMINAL_PROMPT':'0','GIT_OPTIONAL_LOCKS':'0','GIT_PAGER':'cat',
               'GIT_EDITOR':'false','GIT_ALLOW_PROTOCOL':'','GIT_NO_LAZY_FETCH':'1'}
        def run(*args):
            return subprocess.run([str(binary),'-c','core.hooksPath=/dev/null',*args],cwd=work,env=env,
                                  stdin=subprocess.DEVNULL,capture_output=True,timeout=10)
        assert run('init','-q','-b','main').returncode == 0
        assert run('config','--file','fixture.cfg','user.name','DocFlags').returncode == 0
        raw_help = run('submodule','absorbgitdirs','--help-all')
        help_text=(raw_help.stdout+raw_help.stderr).decode()
        if not help_text.startswith('usage: git submodule absorbgitdirs'):
            raise ValueError('Unexpected helper help')
        native, rows, shorts = help_rows(help_text)
        scopes['git submodule absorbgitdirs'] = {**HELP, '--help-all':('--help-all',False), **native}
        probes = []
        fixed = [
          (('config','--file','fixture.cfg','--get','user.name'),0),
          (('config','-f','fixture.cfg','--get-all','user.name'),0),
          (('config','--file=fixture.cfg','--no-show-origin','--get','user.name'),0),
          (('config','--file','fixture.cfg','--type=bool-or-str','--get','user.name'),0),
          (('config','--file','fixture.cfg','--no-type','--get','user.name'),0),
          (('config','--file','fixture.cfg','--list','--show-names'),0),
          (('config','get','--file','fixture.cfg','user.name'),0),
          (('config','--file','fixture.cfg','--docflags-invalid','user.name'),129),
          (('config','--file','fixture.cfg','--no-get','user.name'),129),
          (('submodule',),0), (('submodule','--cached'),0),
          (('submodule','--quiet','status','--recursive'),0),
          (('submodule','--cached','status'),0),
          (('submodule','--cached','init'),1),
          (('submodule','--recursive'),1),
          (('submodule','update','--init','--jobs=2','--recursive','--no-fetch'),0),
          (('submodule','update','--require-init','--no-recommend-shallow','--no-fetch'),0),
          (('submodule','update','--recur'),1),
          (('submodule','status','--recursiv'),1),
          (('submodule','status','--no-recursive'),1),
          (('submodule','status','-h'),1),
          (('submodule','sync','--recursive'),0),
          (('submodule','foreach','--recursive','true'),0),
          (('submodule','foreach','--','true'),1),
          (('submodule','absorbgitdirs'),0),
        ]
        for args, expected in fixed:
            result = run(*args)
            if result.returncode != expected:
                raise ValueError(f'Probe mismatch {args}: {result.returncode} != {expected}')
            probes.append({'args':args,'exit_status':result.returncode})
    for key, row in wrapper.items():
        if not row['spellings']:
            raise ValueError(f'Unexpected empty shell scope {key}')
    result = {'commands':{},'aliases':{},'sources':{}}
    for key, flags in scopes.items():
        result['commands'][key], result['aliases'][key] = encode(flags)
        result['sources'][key] = tuple(URL+f for f in (('builtin/config.c','parse-options.h','Documentation/git-config.adoc') if key=='git config'
                         else ('git-submodule.sh','builtin/submodule--helper.c','Documentation/git-submodule.adoc')))
    proof = {'source_commit':COMMIT,'binary_sha256':SHA,'source_sha256':{f:digest((source/f).read_bytes()) for f in FILES},
             'legacy_config':config_proof,'wrapper':wrapper,'native_absorbgitdirs_help_sha256':digest(help_text.encode()),
             'native_absorbgitdirs_declarations':rows,'probes':probes,'counts':{k:len(v) for k,v in scopes.items()}}
    return result, attached, proof


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('--git',type=Path,default=Path('/usr/local/bin/git'))
    parser.add_argument('--root',type=Path,default=ROOT)
    args=parser.parse_args()
    result, attached, proof = capture(args.git.resolve(), args.source.resolve())
    module='"""Exact Git 2.56.1 legacy config and submodule wrapper scopes."""\n\nGIT_CONFIG_SUBMODULE_PRESET = '+pprint.pformat(result,width=110,sort_dicts=True)+'\n\nGIT_SUBMODULE_ATTACHED_SHORTS = '+pprint.pformat(attached)+'\n'
    (args.root/'docflags_git_config_submodule_presets.py').write_text(module)
    (args.root/'fixtures/presets/git-config-submodule-provenance.json').write_text(json.dumps(proof,indent=2,sort_keys=True)+'\n')
    print(proof['counts'],sum(proof['counts'].values()))


if __name__=='__main__':main()

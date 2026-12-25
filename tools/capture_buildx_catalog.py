"""Capture the normal Buildx v0.20.1 help tree from a checksum-pinned binary."""
import argparse
import hashlib
import json
from pathlib import Path
import pprint
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from docflags import parse_help

SHA = '8c38f60308a895fa570f1410e453c5de11aafd65a99fa99965d96d24b6225a78'
COMMIT = '245093b99ab74aa2c729a496759afca0704d6470'
RELEASE = 'https://github.com/docker/buildx/releases/download/v0.20.1/'
URL = 'https://github.com/docker/buildx/blob/v0.20.1/'
FORWARD_SOURCE = 'https://github.com/docker/cli/blob/v27.5.1/cmd/docker/builder.go'
PARENT = 'history inspect'  # Source-attested callable despite having a child.
# Hidden, registered flags from the exact tagged sources. The values in probes
# are fixed literals and every probe short-circuits on help, never a build.
HIDDEN = {
    'build': {'--print': ('--print', True, 'outline'), '--compress': ('--compress', False, 'false'),
              '--isolation': ('--isolation', True, 'default'), '--security-opt': ('--security-opt', True, 'sample'),
              '--squash': ('--squash', False, 'false'), '--memory': ('--memory', True, '1g'),
              '-m': ('--memory', True, '1g'), '--memory-swap': ('--memory-swap', True, '2g'),
              '--cpu-shares': ('--cpu-shares', True, '1024'), '-c': ('--cpu-shares', True, '1024'),
              '--cpu-period': ('--cpu-period', True, '100000'), '--cpu-quota': ('--cpu-quota', True, '100000'),
              '--cpuset-cpus': ('--cpuset-cpus', True, '0'), '--cpuset-mems': ('--cpuset-mems', True, '0'),
              '--rm': ('--rm', False, 'false'), '--force-rm': ('--force-rm', False, 'false')},
    'bake': {'--list-targets': ('--list-targets', False, 'false'), '--list-variables': ('--list-variables', False, 'false')},
    'create': {'--config': ('--buildkitd-config', True, 'sample.toml')},
    'prune': {'--keep-storage': ('--reserved-space', True, '1gb')},
}
for name in ('create', 'ls', 'version'):
    HIDDEN.setdefault(name, {})['--builder'] = ('--builder', True, 'sample')
FORWARDED = {'docker build': 'build', 'docker image build': 'build',
             'docker builder build': 'build', 'docker builder prune': 'prune'}
ROW = re.compile(r'(?:(-[A-Za-z0-9]), )?(--[A-Za-z0-9][A-Za-z0-9-]*)(?: (\S+))?')


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def parse_rows(raw):
    section = ''; rows = []; flags = {}
    for line in raw.splitlines():
        if line.strip() and not line.startswith(' '):
            section = line.rstrip(':')
        if section not in {'Flags', 'Global Flags'} or not line.lstrip().startswith('-'):
            continue
        row = re.split(r' {2,}', line.strip(), maxsplit=1)[0]
        if not (match := ROW.fullmatch(row)):
            raise ValueError(f'Unexpected flag row: {row}')
        short, long, tail = match.groups(); spec = (long, bool(tail and tail not in {'bool', 'count'}))
        for spelling in (long, short):
            if spelling is None:
                continue
            if spelling in flags and flags[spelling] != spec:
                raise ValueError(f'Conflicting flag: {spelling}')
            flags[spelling] = spec
        rows.append(row)
    if flags != parse_help(raw, 'cobra'):
        raise ValueError('Independent declarations disagree with engine')
    return flags, rows


def encode(flags):
    words = []; aliases = {}
    for long, (canonical, takes) in sorted(flags.items()):
        if not long.startswith('--'):
            continue
        if canonical != long:
            aliases[long] = canonical
            continue
        shorts = [s for s, spec in flags.items() if not s.startswith('--') and spec[0] == long]
        if len(shorts) > 1:
            raise ValueError(f'Unrepresentable aliases: {long}')
        words.append((shorts[0][1:] + ':' if shorts else '') + long[2:] + ('=' if takes else ''))
    return ' '.join(words), aliases


def capture(binary, source):
    if digest(binary.read_bytes()) != SHA:
        raise ValueError('Wrong Buildx release binary')
    if subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'], text=True).strip() != COMMIT:
        raise ValueError('Wrong Buildx source tag')
    subprocess.check_call(['git', '-C', str(source), 'diff', '--quiet', 'HEAD', '--', 'commands', 'cmd/buildx', 'util/cobrautil'])
    with tempfile.TemporaryDirectory() as home:
        env = {'HOME': home, 'DOCKER_CONFIG': home, 'PATH': '/usr/bin:/bin', 'LC_ALL': 'C',
               'DOCKER_HOST': 'unix:///nonexistent-docflags.sock', 'BUILDX_EXPERIMENTAL': '0'}
        def help_only(*args):
            return subprocess.check_output([str(binary), *args, '--help'], env=env, cwd=home, timeout=10).decode().replace(str(binary), 'buildx').replace(home, '<HOME>')
        version = subprocess.check_output([str(binary), 'version'], env=env, cwd=home, timeout=10).decode()
        if 'v0.20.1 '+COMMIT not in version:
            raise ValueError('Unexpected Buildx version')
        pending = [()]; leaves = {}; groups = {}
        while pending:
            path = pending.pop(); raw = help_only(*path); active = False; children = []
            for line in raw.splitlines():
                if line == 'Available Commands:':
                    active = True; continue
                if not line.startswith('  '):
                    active = False
                if active and (m := re.match(r'^  ([a-z][a-z-]*)\s+\S', line)) and m[1] != 'help':
                    children.append(path+(m[1],))
            name = ' '.join(path)
            if children:
                groups[name] = raw; pending.extend(children)
            else:
                leaves[name] = raw
        if len(leaves) != 19 or PARENT not in groups or set(groups) != {'', 'history', 'imagetools', PARENT}:
            raise ValueError('Unexpected Buildx command tree')
        leaves_and_parent = {**leaves, PARENT: groups[PARENT]}
        global_flags, global_rows = parse_rows(groups[''])
        global_flags = {k:v for k,v in global_flags.items() if k not in {'--help','-h'}}
        # Verify persistent routing through the nested callable parent, and
        # ensure an unknown option is not swallowed by optional --check.
        if 'Usage:' not in help_only('--builder', 'sample', 'history', '--debug', 'inspect', 'attachment'):
            raise ValueError('Nested inherited flags not accepted')
        unknown = subprocess.run([str(binary),'build','--check','--docflags-sentinel-unknown','--help'],env=env,cwd=home,capture_output=True,timeout=10)
        if unknown.returncode == 0 or b'unknown flag: --docflags-sentinel-unknown' not in unknown.stderr + unknown.stdout:
            raise ValueError('Unexpected optional check parsing')
        proof = {}; catalog = {}; aliases = {}; sources = {}; routes = {}
        for name, raw in sorted(leaves_and_parent.items()):
            flags, rows = parse_rows(raw)
            for spelling, (canonical,takes,value) in HIDDEN.get(name,{}).items():
                opt = [spelling, value] if not spelling.startswith('--') and takes else [spelling+'='+value]
                probe = subprocess.run([str(binary), *name.split(), *opt, '--help'], env=env, cwd=home, capture_output=True, timeout=10)
                if probe.returncode != 0 or b'Usage:' not in probe.stdout:
                    raise ValueError(f'Hidden option not accepted: {name} {spelling}')
                flags[spelling] = canonical,takes
            # NoOptDefVal means --check never consumes the next token, while
            # --check=false is still an accepted attached argument.
            if name in {'build','bake'} and flags.get('--check') != ('--check',False):
                raise ValueError(f'Optional check flag mismatch: {name}')
            allowed = sorted(k for k,v in global_flags.items() if flags.get(k) == v)
            paths = ['docker buildx '+name]
            if name in {'build','bake'}:
                alias = {'build':'b','bake':'f'}[name]
                if f'  {name}, {alias}' not in raw or help_only(alias) != raw:
                    raise ValueError(f'Unexpected Buildx alias {name}')
                paths.append('docker buildx '+alias)
            paths.extend(p for p,target in FORWARDED.items() if target==name)
            encoded, long_aliases = encode(flags)
            for path in paths:
                catalog[path] = encoded; aliases[path] = long_aliases
                sources[path] = (RELEASE+'buildx-v0.20.1.linux-amd64', URL+'commands/root.go') + ((FORWARD_SOURCE,) if path in FORWARDED else ())
                # Buildx persistent flags route only after the explicit plugin
                # name. Docker root-local flags require a separate Docker preset.
                if path.startswith('docker buildx '):
                    routes[path] = {i:allowed for i in range(2,len(path.split()))}
            proof[name] = {'help_sha256':digest(raw.encode()), 'declarations':rows,
                           'hidden':HIDDEN.get(name,{}), 'option_spellings':len(flags), 'paths':paths}
    evidence = {'version':'0.20.1', 'binary_sha256':SHA, 'source_commit':COMMIT,
                'checksum_url':RELEASE+'checksums.txt', 'canonical_leaves':sorted(leaves),
                'callable_parents':[PARENT], 'group_help_sha256':{k:digest(v.encode()) for k,v in groups.items()},
                'root_declarations':global_rows, 'commands':proof, 'forwarding_source':FORWARD_SOURCE,
                'source_registration_sha256':{name:digest((source/name).read_bytes()) for name in (
                    'cmd/buildx/main.go','commands/root.go','commands/build.go','commands/bake.go','commands/create.go',
                    'commands/prune.go','commands/history/inspect.go','commands/ls.go','commands/version.go','util/cobrautil/cobrautil.go')}}
    return {'buildx-0.20.1':{'commands':catalog,'aliases':aliases,'sources':sources}},routes,evidence


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('binary',type=Path);p.add_argument('source',type=Path);p.add_argument('--root',type=Path,default=ROOT);args=p.parse_args()
    catalog,routes,evidence=capture(args.binary.resolve(),args.source.resolve())
    module='"""Exact Buildx v0.20.1 command and inherited-flag metadata."""\n\n'
    module+='BUILDX_PRESETS = '+pprint.pformat(catalog, width=110, sort_dicts=True)+'\n\n'
    module+='BUILDX_ROUTES = '+pprint.pformat(routes,width=110,sort_dicts=True)+'\n'
    (args.root/'docflags_buildx_presets.py').write_text(module)
    (args.root/'fixtures/presets/buildx-provenance.json').write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n')
    print(len(catalog['buildx-0.20.1']['commands']),len(evidence['canonical_leaves']))


if __name__=='__main__':
    main()

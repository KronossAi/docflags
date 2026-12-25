"""Capture Docker 27.5.1 generated references and verified Compose 2.39.4 help.

Never execute examples, contact a Docker daemon, or load user plugins.
"""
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
from docflags_presets import load_preset
from docflags import parse_help

DOCKER_COMMIT = '9f9e4058019a37304dc6572ffcbb409d529b59d8'
COMPOSE_SHA = '7af95166a730b87e172d4fc9aefea8725d3c6c7327d59149267b452114ddb7d4'
DOCKER_URL = 'https://github.com/docker/cli/blob/v27.5.1/'
COMPOSE_URL = 'https://github.com/docker/compose/releases/download/v2.39.4/docker-compose-linux-x86_64'
BASE_DOCKER = set('''docker ps|docker pull|docker push|docker images|docker login|docker logs|docker inspect|docker rm|docker rmi|docker stop|docker start|docker restart|docker run|docker exec|docker network create|docker network ls|docker volume create|docker volume ls|docker container inspect|docker create|docker image inspect|docker update|docker container create|docker container exec|docker container list|docker container logs|docker container ls|docker container ps|docker container remove|docker container restart|docker container rm|docker container run|docker container start|docker container stop|docker container update|docker image list|docker image ls|docker image pull|docker image push|docker image remove|docker image rm|docker image rmi|docker network list|docker remove|docker volume list'''.split('|'))
BASE_COMPOSE = set('build config cp create down events exec export images kill logs ls pause port ps publish pull push restart rm run scale start stats stop top unpause up version volumes wait watch'.split())
FORWARDED = {'docker build', 'docker image build', 'docker builder build', 'docker builder prune'}
ROW = re.compile(r'(?:(-[A-Za-z0-9]), )?(--[A-Za-z0-9][A-Za-z0-9-]*)(?: (\S+))?')


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(flags):
    entries = []
    for flag, (_, takes) in sorted(flags.items()):
        if not flag.startswith('--'):
            continue
        shorts = [s for s, spec in flags.items() if not s.startswith('--') and spec[0] == flag]
        if len(shorts) > 1:
            raise ValueError(f'Unrepresentable aliases: {flag}')
        entries.append((shorts[0][1:] + ':' if shorts else '') + flag[2:] + ('=' if takes else ''))
    return ' '.join(entries)


def generated(raw):
    return raw.decode().split('<!---MARKER_GEN_START-->', 1)[1].split('<!---MARKER_GEN_END-->', 1)[0]


def docker_capture(source):
    if subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'], text=True).strip() != DOCKER_COMMIT:
        raise ValueError('Wrong Docker CLI tag')
    subprocess.check_call(['git', '-C', str(source), 'diff', '--quiet', 'HEAD', '--', 'docs/reference/commandline', 'cli', 'cmd/docker'])
    root = source / 'docs/reference/commandline'
    pending = ['docker.md']; seen = {}; leaves = {}
    while pending:
        name = pending.pop()
        if name in seen:
            continue
        raw = (root / name).read_bytes(); body = generated(raw)
        seen[name] = digest(raw)
        if '### Subcommands' in body:
            group = body.split('### Subcommands', 1)[1].split('###', 1)[0]
            children = re.findall(r'\]\(([\w.-]+\.md)\)', group)
            if not children:
                raise ValueError(f'Empty group: {name}')
            pending.extend(children)
        else:
            leaves['docker ' + name.removesuffix('.md').replace('_', ' ')] = (name, body)
    if len(leaves) != 168:
        raise ValueError(f'Unexpected leaf inventory: {len(leaves)}')
    base = {' '.join(k): v for k, v in load_preset('docker-27.5.1').items() if ' '.join(k) in BASE_DOCKER}
    specs = {}; evidence = {}; aliases = {}; sources = {}
    for command, (file, body) in sorted(leaves.items()):
        names = {command}
        if '### Aliases\n\n' in body:
            names.update(re.findall(r'`(docker [^`]+)`', body.split('### Aliases\n\n', 1)[1].split('\n\n', 1)[0]))
        if command in FORWARDED:
            if not names <= FORWARDED:
                raise ValueError('Unexpected forwarded alias')
            continue
        flags = {'--help': ('--help', False)}; declarations = []
        for line in body.splitlines():
            if not re.match(r'^\| [\[`]', line):
                continue
            cells = line.split('|'); names_cell, type_cell = cells[1:3]
            spellings = re.findall(r'`(-{1,2}[\w-]+)`', names_cell)
            longs = [f for f in spellings if f.startswith('--')]
            if len(longs) != 1 or not re.fullmatch(r'`[A-Za-z][A-Za-z0-9-]*`', type_cell.strip()) or len(spellings) not in {1, 2}:
                raise ValueError(f'Unhandled declaration: {command}: {names_cell}, {type_cell}')
            spec = (longs[0], type_cell.strip() != '`bool`')
            for spell in spellings:
                if spell in flags and flags[spell] != spec:
                    raise ValueError(f'Conflicting flag: {command} {spell}')
                flags[spell] = spec
            declarations.append([spellings, type_cell.strip(' `')])
        # Root help shorthand is hidden/deprecated, but registered; a local
        # shorthand may shadow it (e.g. hostname on run/create).
        flags.setdefault('-h', ('--help', False))
        if command.startswith('docker stack '):
            flags['--orchestrator'] = ('--orchestrator', True)
        for name in sorted(names):
            if name in specs and specs[name] != flags:
                raise ValueError(f'Inconsistent reference alias {name}')
            specs[name] = flags
            sources.setdefault(name, []).append(DOCKER_URL + 'docs/reference/commandline/' + file)
        evidence[command] = {'sha256': seen[file], 'options': declarations, 'aliases': sorted(names)}
    # Preserve the reviewed historical flag overrides and apply exact aliases
    # to the same existing dictionaries, rather than losing hidden options.
    for command, data in evidence.items():
        existing = sorted(set(data['aliases']) & BASE_DOCKER)
        if existing:
            target = existing[0]
            if any(base[k] != base[target] for k in existing):
                raise ValueError(f'Differing existing alias scopes: {existing}')
            for name in data['aliases']:
                if name not in BASE_DOCKER:
                    aliases[name] = target
    added = {k: encode(v) for k,v in sorted(specs.items()) if k not in BASE_DOCKER and k not in aliases}
    assert BASE_DOCKER - set(specs) == {"docker remove", "docker image rmi"}
    assert FORWARDED.isdisjoint(added)
    return added, aliases, {k:tuple(v) for k,v in sources.items() if k not in BASE_DOCKER}, {
        'commit': DOCKER_COMMIT, 'reference_tree_sha256': digest(json.dumps(seen, sort_keys=True).encode()),
        'documented_leaf_paths': sorted(leaves), 'excluded_forwarded_paths': sorted(FORWARDED),
        'documented_alias_paths': sorted(set(specs)-set(leaves)), 'reference_evidence': evidence,
        'root_help_source': DOCKER_URL+'cli/cobra.go', 'stack_hidden_source': DOCKER_URL+'cli/command/stack/cmd.go',
        'builder_forwarding_source': DOCKER_URL+'cmd/docker/builder.go',
        'registration_sha256': {name: digest((source/name).read_bytes()) for name in (
            'cli/cobra.go', 'cli/command/stack/cmd.go', 'cmd/docker/builder.go',
            'cli/command/container/commit.go', 'cli/command/container/top.go',
            'cli/command/image/tag.go', 'cli/command/service/create.go')},
    }


def compose_capture(binary):
    if digest(binary.read_bytes()) != COMPOSE_SHA:
        raise ValueError('Wrong Compose release binary')
    with tempfile.TemporaryDirectory() as home:
        env = {'HOME': home, 'DOCKER_CONFIG': home, 'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'DOCKER_HOST': 'unix:///nonexistent-docflags.sock'}
        def help_only(*args):
            return subprocess.check_output([str(binary), *args, '--help'], env=env, cwd=home, timeout=10).decode()
        todo = [()]; leaves = {}; groups = {}; commands = {}; proof = {}
        while todo:
            path = todo.pop(); raw = help_only(*path); children = []; active = False
            for line in raw.splitlines():
                if line in {'Commands:', 'Management Commands:'}:
                    active = True; continue
                if not line.startswith('  '):
                    active = False
                if active and (m := re.match(r'^  ([a-z][a-z-]*)\s+\S', line)):
                    children.append(path+(m[1],))
            if children:
                groups[' '.join(path)] = digest(raw.encode()); todo.extend(children)
            else:
                leaves[' '.join(path)] = raw
        if len(leaves) != 37 or not BASE_COMPOSE <= leaves.keys():
            raise ValueError(f'Unexpected Compose help inventory: {len(leaves)} {sorted(leaves)} missing {BASE_COMPOSE-leaves.keys()}')
        # Prefix position evidence: only dry-run is persistent across bridge groups.
        for args, accepted in [(('-f', 'sample.yml', 'bridge', 'convert'), True),
                               (('bridge', '-f', 'sample.yml', 'convert'), False),
                               (('bridge', '--dry-run', 'transformations', 'list'), True),
                               (('bridge', 'transformations', '-f', 'sample.yml', 'list'), False)]:
            probe = subprocess.run([str(binary), *args, '--help'], env=env, cwd=home, capture_output=True, timeout=10)
            if (probe.returncode == 0) != accepted:
                raise ValueError(f'Unexpected Compose prefix scope: {args}')
        for name in sorted(leaves.keys() - BASE_COMPOSE):
            raw = leaves[name]; flags = {}; rows = []
            for line in raw.splitlines():
                if not line.lstrip().startswith('-'):
                    continue
                row = re.split(r' {2,}', line.strip(), maxsplit=1)[0]; m = ROW.fullmatch(row)
                if not m:
                    raise ValueError(f'Unexpected Compose row: {row}')
                short, long, tail = m.groups(); spec = (long, bool(tail and tail not in {'bool','count'}))
                flags[long] = spec
                if short: flags[short] = spec
                rows.append(row)
            # Docker-style Options: wrapped rows are verified independently.
            if parse_help(raw, 'cobra') != flags:
                raise ValueError(f'Compose parser mismatch for {name}')
            if subprocess.check_output([str(binary), *name.split(), '-h'], env=env, cwd=home, timeout=10).decode().removeprefix('Flag shorthand -h has been deprecated, use --help\n') != raw:
                raise ValueError(f'Unverified help shorthand: {name}')
            flags.update({'--help': ('--help', False), '-h': ('--help', False)})
            alias = {'bridge transformations list': 'bridge transformations ls'}.get(name)
            if alias and (f'docker compose {alias}' not in raw or help_only(*alias.split()) != raw):
                raise ValueError('Unexpected Compose alias')
            for path in [name] + ([alias] if alias else []):
                for prefix in ['docker compose', 'docker-compose']:
                    commands[prefix+' '+path] = encode(flags)
            proof[name] = {'help_sha256': digest(raw.encode()), 'declarations': rows, 'alias': alias, 'registered_option_spellings': len(flags)}
    return commands, {'binary_sha256': COMPOSE_SHA, 'canonical_leaves': sorted(leaves), 'group_help_sha256': groups, 'new_commands': proof}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('docker_source', type=Path); parser.add_argument('compose_binary', type=Path)
    parser.add_argument('--root', type=Path, default=ROOT); args = parser.parse_args()
    commands, aliases, sources, docker_proof = docker_capture(args.docker_source.resolve())
    compose, compose_proof = compose_capture(args.compose_binary.resolve())
    path = args.root / 'docflags_docker_expanded_presets.py'
    with path.open('w') as f:
        f.write('"""Additional exact-version Docker and Compose command metadata."""\n\n')
        for name, value in [('DOCKER_EXPANDED_COMMANDS', commands), ('DOCKER_EXPANDED_ALIASES', aliases), ('DOCKER_EXPANDED_SOURCES', sources), ('COMPOSE_EXPANDED_COMMANDS', compose)]:
            f.write(name + ' = ' + pprint.pformat(value, width=110, sort_dicts=True) + '\n\n')
    path.write_text(path.read_text().rstrip()+'\n')
    (args.root/'fixtures/presets/docker-expanded-provenance.json').write_text(json.dumps({'docker': docker_proof, 'compose': compose_proof}, indent=2, sort_keys=True)+'\n')
    print(len(commands), len(aliases), len(compose))


if __name__ == '__main__':
    main()

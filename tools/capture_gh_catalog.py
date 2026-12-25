"""Capture documented GitHub CLI 2.108.0 leaf options without executing commands."""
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
from docflags_presets import _EXTENDED_PRESETS

VERSION = '2.108.0'
ARCHIVE_SHA256 = '09e70fd99387e52be0194131aafbac111d3404970ccc0a936f77654bba5f691e'
BINARY_SHA256 = '2b97bfda7384af0f6015b4dbe90e5179e85d875e0f074d83b29a38c62ac11bba'
SOURCE = f'https://github.com/cli/cli/releases/tag/v{VERSION}'
EXCLUDED = {'gh copilot': 'delegates flags to external Copilot CLI',
            'gh extension exec': 'delegates arbitrary arguments to extensions'}
HEADING = re.compile(r'^#{2,4} (gh(?: [a-z][a-z0-9-]*)+)(?: |$)')
DECLARATION = re.compile(r'(?:(-[A-Za-z0-9]), )?(--[A-Za-z0-9][A-Za-z0-9-]*)(?:\[=true\|false\]| (\S+))?')


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def inventory(reference):
    names = {m[1] for line in reference.splitlines() if (m := HEADING.match(line))}
    names.discard('gh co')  # default alias, not a canonical leaf
    groups = {name for name in names if any(other.startswith(name+' ') for other in names)}
    return names-groups, groups


def declarations(help_text):
    """Independent strict inventory of printed flag rows and arity."""
    section = ''
    flags, inherited, rows = {}, {}, []
    for line in help_text.splitlines():
        if line.strip() and not line[0].isspace():
            section = line.strip()
        if section not in {'FLAGS', 'INHERITED FLAGS', 'GLOBAL FLAGS'} or not line.lstrip().startswith('-'):
            continue
        row = re.split(r' {2,}', line.strip(), maxsplit=1)[0]
        match = DECLARATION.fullmatch(row)
        if not match:
            raise ValueError(f'Unrecognised declaration: {row!r}')
        short, long, metavar = match.groups()
        consumes = bool(metavar and '[=' not in metavar)
        spec = (long, consumes)
        for spelling in (long, short):
            if not spelling:
                continue
            if spelling in flags and flags[spelling] != spec:
                raise ValueError(f'Conflicting spelling: {spelling}')
            flags[spelling] = spec
            if section == 'INHERITED FLAGS':
                inherited[spelling] = spec
        rows.append(row)
    if flags != parse_help(help_text, 'cobra') or '--help' not in flags:
        raise ValueError('Help parser and independent declaration inventory differ')
    return flags, inherited, rows


def encode(flags):
    parts = []
    for long, (_, consumes) in sorted(flags.items()):
        if not long.startswith('--'):
            continue
        shorts = sorted(name for name, spec in flags.items() if not name.startswith('--') and spec[0] == long)
        if len(shorts)>1:
            raise ValueError(f'Multiple short aliases for {long}')
        parts.append((shorts[0][1:]+':' if shorts else '') + long[2:] + ('=' if consumes else ''))
    return ' '.join(parts)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('binary', type=Path)
    p.add_argument('--root', type=Path, default=ROOT)
    args = p.parse_args()
    binary = args.binary.resolve(strict=True)
    if digest(binary.read_bytes()) != BINARY_SHA256:
        raise ValueError('Expected exact verified Linux amd64 release binary')
    with tempfile.TemporaryDirectory() as home:
        env = {'HOME': home, 'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'GH_CONFIG_DIR': home,
               'GH_PROMPT_DISABLED': '1', 'GH_NO_UPDATE_NOTIFIER': '1', 'GH_TELEMETRY': 'false'}
        def help_only(*words):
            return subprocess.check_output([str(binary), *words], env=env, cwd=home, timeout=10).decode('utf-8')
        if not help_only('--version').startswith(f'gh version {VERSION} '):
            raise ValueError('Version mismatch')
        reference = help_only('help', 'reference')
        leaves, groups = inventory(reference)
        old = set(_EXTENDED_PRESETS[f'gh-{VERSION}']['commands'])
        if len(leaves)!=207 or len(groups)!=35 or not old <= leaves or not EXCLUDED.keys() <= leaves:
            raise ValueError('Unexpected versioned command inventory')
        captures = {}
        for name in sorted((leaves | groups)-EXCLUDED.keys()):
            raw = help_only('help', *name.split()[1:])
            usage = re.search(r'^USAGE\n  (.+)$',raw,re.M)
            if not usage or not (usage[1]==name or usage[1].startswith(name+' ')):
                raise ValueError(f'Unexpected help for {name}')
            flags, inherited, rows = declarations(raw)
            captures[name] = (flags, inherited, rows, digest(raw.encode()))
    commands, routes, proof = {}, {}, {}
    for name in sorted(leaves-old-EXCLUDED.keys()):
        flags, inherited, rows, sha = captures[name]
        commands[name]=encode(flags)
        positions={}
        key=name.split()
        for i in range(2,len(key)):
            prefix=' '.join(key[:i])
            parent=captures[prefix][0]
            # Precisely route only shared, explicitly inherited --repo flags.
            shared={f for f in ('--repo','-R') if f in inherited and inherited[f]==parent.get(f)}
            if shared:positions[i]=sorted(shared)
        if positions:routes[name]=positions
        proof[name]={'help_sha256':sha,'declarations':rows,'option_spellings':len(flags),'routes':positions}
    metadata={'version':VERSION,'archive_sha256':ARCHIVE_SHA256,'binary_sha256':BINARY_SHA256,
              'reference_sha256':digest(reference.encode()),'source':SOURCE,'canonical_leaves':sorted(leaves),
              'group_prefixes':sorted(groups),'excluded':EXCLUDED,'preserved_existing':sorted(old),
              'new_commands':proof,'parent_help_sha256':{name:captures[name][3] for name in sorted(groups)}}
    module='"""Documented GitHub CLI 2.108.0 leaves from the verified release help."""\n\n'
    module+='GH_EXPANDED_COMMANDS = '+pprint.pformat(commands,width=115,sort_dicts=True)+'\n\n'
    module+='GH_EXPANDED_ROUTES = '+pprint.pformat(routes,width=115,sort_dicts=True)+'\n'
    (args.root/'docflags_gh_presets.py').write_text(module)
    (args.root/'fixtures/presets/gh-expanded-provenance.json').write_text(json.dumps(metadata,indent=2,sort_keys=True)+'\n')
    print(len(commands),sum(len(captures[name][0]) for name in commands))


if __name__=='__main__':main()

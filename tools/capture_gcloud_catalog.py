"""Capture selected GA Cloud SDK argparse registrations, without executing commands."""
import argparse
import hashlib
import json
from pathlib import Path

VERSION = '596.0.2'
CORE_SHA = 'e641ec00208b65a5772273f9d3e3f26d63b4718a01e25dd5d581813c6df1693d'
DEPS_SHA = '3f98c449ff799099e285ec716da69504a381b868a2e7801e77137cc9e2599d7f'
# No alpha/beta/preview, interactive shells or external program forwarding.
SCOPES = ('compute instances', 'compute disks', 'compute networks', 'compute firewall-rules',
          'storage', 'run', 'container', 'iam', 'projects', 'functions', 'artifacts',
          'pubsub', 'config', 'sql', 'dns', 'logging', 'secrets', 'builds',
          'scheduler', 'kms', 'redis', 'app')
SKIP = {'gcloud compute instances ssh', 'gcloud compute instances scp',
        'gcloud compute instances tail-serial-port', 'gcloud storage rsync'}


def flags(node):
    result = {}
    for action in node._parser._actions:
        names = [name for name in action.option_strings if not name.startswith('---')]
        if not names:
            continue
        canonical = next((name for name in names if name.startswith('--')), names[0])
        takes = action.nargs not in (0, '?', '*')
        for name in names:
            result[name] = (canonical, takes)
    return result


def encode(options):
    return ' '.join((canon[2:] if canon.startswith('--') else canon) + ('=' if takes else '')
                    for spelling, (canon, takes) in sorted(options.items()) if spelling == canon)


def capture():
    from googlecloudsdk import gcloud_main
    if (Path(gcloud_main.__file__).resolve().parents[2] / 'VERSION').read_text().strip() != VERSION:
        raise ValueError('Cloud SDK version mismatch')
    root = gcloud_main.CreateCLI([]).top_element
    leaves, parents, errors = {}, {}, {}

    def walk(node):
        name = ' '.join(node.GetPath())
        if node.IsHidden() or name in SKIP:
            return
        if node.is_group:
            parents[name] = flags(node)
            for child in sorted(node.AllSubElements()):
                try:
                    element = node.LoadSubElement(child)
                except Exception as exc:
                    errors[name + ' ' + child] = type(exc).__name__
                    continue
                if element is not None:
                    walk(element)
        else:
            leaves[name] = flags(node)
    for scope in SCOPES:
        node = root
        for part in scope.split():
            parents[' '.join(node.GetPath())] = flags(node)
            node = node.LoadSubElement(part)
        if node is not None:
            walk(node)
        print(scope, len(leaves), flush=True)
    return leaves, parents, errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path('.'))
    args = parser.parse_args()
    leaves, parents, errors = capture()
    # Compact common registrations and alias mappings by grouping identical sets.
    common = dict(leaves[next(iter(leaves))])
    common = {f: spec for f, spec in common.items() if all(v.get(f) == spec for v in leaves.values())}
    commands = {k: encode({f: spec for f, spec in v.items() if f not in common}) for k,v in sorted(leaves.items())}
    aliases = {k: {f: canon for f,(canon,_) in sorted(v.items()) if f != canon and f not in common} for k,v in sorted(leaves.items())}
    common_aliases = {f: canon for f,(canon,_) in sorted(common.items()) if f != canon}
    # Parent options are legal only in the positions actually registered.
    routes = {k: {f: spec for f, spec in sorted(v.items()) if f not in {'--help','-h','--document','--version','-v'}} for k,v in sorted(parents.items())}
    sources = (f'https://dl.google.com/dl/cloudsdk/channels/rapid/components/google-cloud-sdk-core-20261223164614.tar.gz',)
    data = '# Generated from pinned Google Cloud SDK registered parser options.\n\n'
    data += 'COMMON = '+repr(encode(common))+'\nCOMMON_ALIASES = '+repr(common_aliases)+'\n'
    for name,obj in [('LOCAL',commands),('ALIASES',aliases)]:
        data += name+' = {\n'+''.join(f'    {k!r}: {v!r},\n' for k,v in obj.items())+'}\n'
    unique = {}
    refs = {}
    for key, route in routes.items():
        sig = tuple(route.items())
        refs[key] = unique.setdefault(sig, len(unique))
    data += 'ROUTES = '+repr([dict(sig) for sig in unique])+'\n'
    data += 'ROUTE_IDS = '+repr(refs)+'\n'
    data += 'GCLOUD_PARENT_FLAGS = {k: ROUTES[i] for k,i in ROUTE_IDS.items()}\n'
    data += f'SOURCE = {sources!r}\nGCLOUD_PRESETS = {{"gcloud-{VERSION}": {{"commands": {{k: COMMON + " " + v for k,v in LOCAL.items()}}, "aliases": {{k: {{**COMMON_ALIASES, **v}} for k,v in ALIASES.items()}}, "sources": {{k: SOURCE for k in LOCAL}}}}}}\n'
    (args.root/'docflags_gcloud_presets.py').write_text(data)
    proof = {'version':VERSION,'core_sha256':CORE_SHA,'deps_sha256':DEPS_SHA,'scopes':SCOPES,'excluded':sorted(SKIP),'load_errors':errors,'commands':{k:len(v) for k,v in sorted(leaves.items())},'flag_inventory_sha256': hashlib.sha256(json.dumps(leaves,sort_keys=True,separators=(',',':')).encode()).hexdigest(),'capture':'GA parser construction only; no command handlers executed.'}
    (args.root/'fixtures/presets/gcloud-provenance.json').write_text(json.dumps(proof,indent=2,sort_keys=True)+'\n')
    print(len(leaves),sum(len(v) for v in leaves.values()),'errors',len(errors))


if __name__ == '__main__':
    main()

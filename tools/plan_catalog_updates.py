"""Read-only proposals from fixed official release metadata endpoints.

Never downloads artifacts, invokes target programs, or changes bundled catalogs.
Offline replay proves only what the supplied bytes report, not their authenticity.
"""
from __future__ import annotations

import argparse
import base64
from datetime import datetime, timezone
import hashlib
import json
import os
import stat
from pathlib import Path
import re
import sys
try:
    import tomllib
except ImportError:  # Python 3.10 core remains dependency-free.
    tomllib = None
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.error import HTTPError, URLError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from docflags_io import reject_duplicate_keys
from docflags_suggest import EXACT_PRESETS

SCHEMA = 'docflags-catalog-update-plan/v1'
MAX_METADATA = 16 * 1024 * 1024
VERSION = re.compile(r'(?:0|[1-9][0-9]{0,8})(?:\.(?:0|[1-9][0-9]{0,8})){1,3}\Z')
SHA = re.compile(r'[0-9a-f]{64}\Z')
ARTIFACT = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.+-]{0,199}\Z')
# A fixed identity, endpoint and explicit artifact naming rule, never URLs supplied by a repository.
GITHUB = {
    'gh': ('cli/cli', r'gh_{v}_linux_amd64\.tar\.gz'),
    'helm': ('helm/helm', None),  # published release links refer to get.helm.sh, not assets
    'uv': ('astral-sh/uv', r'uv-x86_64-unknown-linux-gnu\.tar\.gz'),
    'ripgrep': ('BurntSushi/ripgrep', r'ripgrep-{v}-x86_64-unknown-linux-musl\.tar\.gz'),
    'compose': ('docker/compose', r'docker-compose-linux-x86_64'),
    'buildx': ('docker/buildx', r'buildx-v{v}\.linux-amd64'),
    'kind': ('kubernetes-sigs/kind', r'kind-linux-amd64'),
    'task': ('go-task/task', r'task_linux_amd64\.tar\.gz'),
    'terraform': ('hashicorp/terraform', None),  # HashiCorp release index is separate
}
NPM = {'npm': 'npm', 'pnpm': 'pnpm', 'yarn': '@yarnpkg/cli-dist'}
PYPI = {'pip': 'pip', 'ansible-core': 'ansible-core', 'azure-cli': 'azure-cli', 'awscli-v1': 'awscli'}
ENDPOINTS = {k: f'https://api.github.com/repos/{repo}/releases/latest' for k, (repo, _) in GITHUB.items()}
ENDPOINTS.update({k: f'https://registry.npmjs.org/{name.replace("/", "%2f")}/latest' for k, name in NPM.items()})
ENDPOINTS.update({k: f'https://pypi.org/pypi/{name}/json' for k, name in PYPI.items()})
ENDPOINTS['go'] = 'https://go.dev/dl/?mode=json'
TAG_REPOS = {'docker': ('docker/cli', None), 'git': ('git/git', None), 'awscli-v2': ('aws/aws-cli', 2)}
ENDPOINTS.update({k: f'https://api.github.com/repos/{repo}/tags?per_page=100' for k, (repo, _) in TAG_REPOS.items()})
ENDPOINTS.update({'kubectl': 'https://dl.k8s.io/release/stable.txt',
                  'cargo': 'https://static.rust-lang.org/dist/channel-rust-stable.toml',
                  'gcloud': 'https://dl.google.com/dl/cloudsdk/channels/rapid/components-2.json'})
SOURCE_FAMILY = {k: ('awscli' if k.startswith('awscli-') else k) for k in ENDPOINTS}


def version_key(value):
    if not isinstance(value, str) or not VERSION.fullmatch(value):
        raise ValueError('not an exact stable numeric version')
    parts = tuple(map(int, value.split('.')))
    return parts + (0,) * (4 - len(parts))


class PlanError(ValueError):
    """A controlled diagnostic not containing upstream text."""


def require(condition, reason):
    if not condition:
        raise PlanError(reason)


def error_summary(exc):
    detail = {'error_type': type(exc).__name__}
    if isinstance(exc, PlanError): detail['reason'] = str(exc)
    elif isinstance(exc, HTTPError): detail['http_status'] = exc.code
    elif isinstance(exc, URLError): detail['reason'] = 'metadata network request failed or redirect refused'
    return detail


def artifact(name, url, algorithm, digest):
    require(isinstance(name, str) and ARTIFACT.fullmatch(name), 'invalid artifact name')
    return {'filename': name, 'url': url, 'algorithm': algorithm, 'digest': digest,
            'verification': 'published-not-downloaded'}


def parse_github(key, obj):
    repo, pattern = GITHUB[key]
    require(isinstance(obj, dict), 'invalid release object')
    require(obj.get('draft') is False and obj.get('prerelease') is False, 'draft or prerelease')
    tag = obj.get('tag_name')
    require(isinstance(tag, str), 'missing release tag')
    v = tag.removeprefix('v'); version_key(v)
    require(obj.get('html_url') == f'https://github.com/{repo}/releases/tag/{tag}', 'release identity mismatch')
    assets = obj.get('assets')
    require(isinstance(assets, list) and len(assets) <= 512, 'invalid release assets')
    if pattern is None:
        return [(v, None)]
    names = [a for a in assets if isinstance(a, dict) and isinstance(a.get('name'), str) and re.fullmatch(pattern.format(v=re.escape(v)), a['name'])]
    require(len(names) <= 1, 'ambiguous artifact')
    if not names:
        return [(v, None)]
    a = names[0]; name = a['name']; expected = f'https://github.com/{repo}/releases/download/{tag}/{name}'
    require(a.get('browser_download_url') == expected, 'artifact identity mismatch')
    d = a.get('digest')
    if d is None:
        return [(v, None)]
    require(isinstance(d, str) and d.startswith('sha256:') and SHA.fullmatch(d[7:]), 'invalid published checksum')
    return [(v, artifact(name, expected, 'sha256', d[7:]))]


def parse_npm(key, obj):
    name = NPM[key]
    require(isinstance(obj, dict) and obj.get('name') == name, 'package identity mismatch')
    v = obj.get('version'); version_key(v)
    dist = obj.get('dist')
    require(isinstance(dist, dict), 'missing package distribution')
    filename = f'{name.split("/")[-1]}-{v}.tgz'
    expected = f'https://registry.npmjs.org/{name}/-/{filename}'
    require(dist.get('tarball') == expected, 'tarball identity mismatch')
    integrity = dist.get('integrity')
    if integrity is None:
        return [(v, None)]
    require(isinstance(integrity, str) and integrity.startswith('sha512-') and len(integrity) == 95, 'invalid integrity')
    try:
        raw = base64.b64decode(integrity[7:], validate=True)
    except ValueError:
        raise ValueError('invalid integrity') from None
    require(len(raw) == 64 and base64.b64encode(raw).decode() == integrity[7:], 'invalid integrity')
    return [(v, artifact(filename, expected, 'sha512', raw.hex()))]


def parse_pypi(key, obj):
    name = PYPI[key]; info = obj.get('info') if isinstance(obj, dict) else None
    require(isinstance(info, dict) and info.get('name', '').lower().replace('_', '-') == name, 'package identity mismatch')
    v = info.get('version'); version_key(v)
    if key == 'awscli-v1':
        require(version_key(v)[0] == 1, 'AWS CLI v1 source must not identify v2')
    files = obj.get('urls')
    require(isinstance(files, list) and len(files) <= 512, 'invalid distribution files')
    prefix = f'{name.replace("-", "_")}-{v}-'
    wheels = [a for a in files if isinstance(a, dict) and a.get('packagetype') == 'bdist_wheel' and a.get('yanked') is False and isinstance(a.get('filename'), str) and a['filename'].startswith(prefix) and a['filename'].endswith('-none-any.whl')]
    require(len(wheels) <= 1, 'ambiguous universal wheel')
    if not wheels:
        require(any(isinstance(a, dict) and a.get('yanked') is False for a in files), 'no non-yanked distribution')
        return [(v, None)]
    a = wheels[0]; filename = a['filename']; url = a.get('url'); digest = a.get('digests', {}).get('sha256') if isinstance(a.get('digests'), dict) else None
    require(isinstance(url, str), 'missing wheel URL')
    u = urlsplit(url)
    require(u.scheme == 'https' and u.netloc == 'files.pythonhosted.org' and not u.query and not u.fragment and re.fullmatch(r'/packages/[0-9a-f]{2}/[0-9a-f]{2}/[0-9a-f]{60}/' + re.escape(filename), u.path), 'wheel identity mismatch')
    require(isinstance(digest, str) and SHA.fullmatch(digest), 'invalid wheel checksum')
    return [(v, artifact(filename, url, 'sha256', digest))]


def parse_go(obj):
    require(isinstance(obj, list) and 0 < len(obj) <= 64, 'invalid Go release list')
    result = []
    for item in obj:
        require(isinstance(item, dict), 'invalid Go release')
        if item.get('stable') is not True:
            continue
        tag = item.get('version'); require(isinstance(tag, str) and tag.startswith('go'), 'invalid Go release version')
        v = tag[2:]; version_key(v)
        files = item.get('files'); require(isinstance(files, list) and len(files) <= 512, 'invalid Go files')
        name = f'{tag}.linux-amd64.tar.gz'
        selected = [a for a in files if isinstance(a, dict) and a.get('filename') == name]
        require(len(selected) == 1, 'missing or ambiguous Go archive')
        a = selected[0]; d = a.get('sha256')
        require(a.get('version') == tag and a.get('os') == 'linux' and a.get('arch') == 'amd64' and a.get('kind') == 'archive' and isinstance(d, str) and SHA.fullmatch(d), 'invalid Go archive identity or checksum')
        result.append((v, artifact(name, f'https://go.dev/dl/{name}', 'sha256', d)))
    require(result and len({version_key(v) for v, _ in result}) == len(result), 'missing or ambiguous stable Go versions')
    return result


def parse_tags(key, obj):
    repo, major = TAG_REPOS[key]
    require(isinstance(obj, list) and 0 < len(obj) <= 100, 'invalid bounded tag list')
    by_version = {}
    for tag in obj:
        require(isinstance(tag, dict) and isinstance(tag.get('name'), str), 'invalid tag')
        name = tag['name']; v = name.removeprefix('v')
        if not VERSION.fullmatch(v) or (major is not None and version_key(v)[0] != major):
            continue
        revision = tag.get('commit'); require(isinstance(revision, dict), 'missing tag revision')
        sha = revision.get('sha')
        require(isinstance(sha, str) and re.fullmatch(r'[0-9a-f]{40}', sha) and revision.get('url') == f'https://api.github.com/repos/{repo}/commits/{sha}', 'tag revision identity mismatch')
        require(version_key(v) not in by_version, 'ambiguous tag version')
        by_version[version_key(v)] = (v, None, {'source_revision': sha, 'tag': name, 'observation_basis': 'highest-numeric-stable-tag-in-bounded-page-not-global-latest'})
    require(by_version, 'no stable version tag in bounded page')
    return [by_version[max(by_version)]]


def parse_cargo(raw):
    require(tomllib is not None, 'Cargo metadata requires Python 3.11 or newer')
    d = tomllib.loads(raw.decode('utf-8'))
    require(d.get('manifest-version') == '2', 'unsupported Rust channel manifest')
    date = d.get('date'); require(isinstance(date, str) and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', date), 'invalid Rust distribution date')
    datetime.fromisoformat(date)
    packages = d.get('pkg'); require(isinstance(packages, dict) and isinstance(packages.get('rust'), dict) and isinstance(packages.get('cargo'), dict), 'missing Rust or Cargo package')
    rust, cargo = packages['rust'], packages['cargo']
    label = rust.get('version'); require(isinstance(label, str), 'missing Rust channel version')
    v = label.split(' ', 1)[0]; version_key(v)
    cargo_label = cargo.get('version'); require(isinstance(cargo_label, str), 'missing Cargo internal version')
    cargo_internal = cargo_label.split(' ', 1)[0]; version_key(cargo_internal)
    target = cargo.get('target', {}).get('x86_64-unknown-linux-gnu'); require(isinstance(target, dict) and target.get('available') is True, 'Cargo target unavailable')
    name = f'cargo-{v}-x86_64-unknown-linux-gnu.tar.xz'; expected = f'https://static.rust-lang.org/dist/{date}/{name}'
    digest = target.get('xz_hash'); require(target.get('xz_url') == expected and isinstance(digest, str) and SHA.fullmatch(digest), 'Cargo archive identity mismatch')
    return [(v, artifact(name, expected, 'sha256', digest), {'observation_basis': 'rust-distribution-cargo-archive-label-executable-version-unverified','cargo_internal_version': cargo_internal})]


def parse_gcloud(obj):
    require(isinstance(obj, dict), 'invalid Cloud SDK component manifest')
    v = obj.get('version'); version_key(v)
    revision = obj.get('revision'); require(type(revision) is int and 10**13 <= revision < 10**14, 'invalid Cloud SDK revision')
    components = obj.get('components'); require(isinstance(components, list) and len(components) <= 2048, 'invalid components')
    archives = []
    for component_id in ('core', 'gcloud-deps'):
        selected = [a for a in components if isinstance(a, dict) and a.get('id') == component_id]
        require(len(selected) == 1, 'missing or ambiguous Cloud SDK component')
        a = selected[0]; data = a.get('data'); require(isinstance(data, dict) and data.get('type') == 'tar', 'invalid component data')
        source = data.get('source'); sha = data.get('checksum')
        require(isinstance(source, str) and re.fullmatch(r'components/google-cloud-sdk-' + re.escape(component_id) + r'-[0-9]{14}\.tar\.gz', source) and isinstance(sha, str) and SHA.fullmatch(sha), 'component identity mismatch')
        archives.append(artifact(source.split('/')[-1], 'https://dl.google.com/dl/cloudsdk/channels/rapid/' + source, 'sha256', sha))
    return [(v, archives[0], {'additional_artifacts': archives[1:], 'release_revision': str(revision), 'observation_basis': 'cloud-sdk-rapid-component-manifest'})]


def parse(key, raw):
    require(key in ENDPOINTS and len(raw) <= MAX_METADATA, 'invalid source or metadata size')
    if key == 'kubectl':
        v = raw.decode('ascii').strip(); require(v.startswith('v'), 'invalid Kubernetes stable marker'); v = v[1:]; version_key(v)
        return [(v, None)]
    if key == 'cargo': return parse_cargo(raw)
    data = json.loads(raw, object_pairs_hook=reject_duplicate_keys)
    if key in TAG_REPOS: return parse_tags(key, data)
    if key == 'gcloud': return parse_gcloud(data)
    if key in GITHUB: return parse_github(key, data)
    if key in NPM: return parse_npm(key, data)
    if key in PYPI: return parse_pypi(key, data)
    if key == 'go': return parse_go(data)
    raise ValueError('unknown source')


def proposal(key, raw, *, captured_at=None, transport='offline-unattested'):
    family = SOURCE_FAMILY[key]
    installed = EXACT_PRESETS[family]
    if key.startswith('awscli-'):
        major = 1 if key.endswith('v1') else 2
        installed = {v: p for v, p in installed.items() if version_key(v)[0] == major}
    observations = []
    for row in sorted(parse(key, raw), key=lambda row: version_key(row[0]), reverse=True):
        v, art = row[:2]
        extras = row[2] if len(row) == 3 else {}
        comparisons = sorted(installed, key=version_key, reverse=True)
        same_major = [old for old in comparisons if version_key(old)[0] == version_key(v)[0]]
        if v in installed:
            status = 'already-bundled'
        elif any(version_key(v) == version_key(old) for old in comparisons):
            status = 'ambiguous-version-spelling'
        elif same_major and version_key(v) > version_key(same_major[0]):
            status = 'newer-in-major-review-required'
        elif not same_major and version_key(v) > version_key(comparisons[0]):
            status = 'new-major-review-required'
        else:
            status = 'not-newer-than-known-line'
        observations.append({'version': v, 'status': status, 'comparison_version': (same_major or comparisons)[0], 'artifact': art, **extras})
    return {'source': key, 'family': family, 'metadata_url': ENDPOINTS[key], 'metadata_sha256': hashlib.sha256(raw).hexdigest(),
            'captured_at': captured_at, 'transport': transport, 'bundled_versions': sorted(installed, key=version_key), 'observations': observations,
            'catalog_change_authorized': False}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise URLError('unexpected metadata redirect')


def checksum_spec(key, version):
    version_key(version)
    if key == 'kubectl':
        url = f'https://dl.k8s.io/release/v{version}/bin/linux/amd64/kubectl'
        return ('kubectl', url, url + '.sha256')
    if key == 'helm':
        name = f'helm-v{version}-linux-amd64.tar.gz'; url = 'https://get.helm.sh/' + name
        return (name, url, url + '.sha256sum')
    if key == 'terraform':
        root = f'https://releases.hashicorp.com/terraform/{version}/'; name = f'terraform_{version}_linux_amd64.zip'
        return (name, root + name, root + f'terraform_{version}_SHA256SUMS')
    return None


def verify_checksum_metadata(key, item, raw, *, captured_at=None, transport='offline-unattested'):
    require(len(raw) <= 64 * 1024 and len(item['observations']) == 1, 'invalid supplemental checksum size or version')
    observation = item['observations'][0]; name, url, check_url = checksum_spec(key, observation['version'])
    content = raw.decode('ascii')
    if key == 'kubectl':
        d = content.strip(); require(SHA.fullmatch(d), 'invalid Kubernetes checksum')
    else:
        pattern = r'([0-9a-f]{64}) [ *]' + re.escape(name)
        candidates = [m.group(1) for line in content.splitlines() if (m := re.fullmatch(pattern, line))]
        require(len(candidates) == 1, 'missing or ambiguous exact archive checksum')
        d = candidates[0]
    observation['artifact'] = artifact(name, url, 'sha256', d)
    observation['checksum_metadata'] = {'url': check_url, 'sha256': hashlib.sha256(raw).hexdigest(), 'captured_at': captured_at, 'transport': transport}
    return item


def fetch_url(url, limit):
    supplemental = re.fullmatch(r'https://(?:dl\.k8s\.io/release/v([0-9.]+)/bin/linux/amd64/kubectl\.sha256|get\.helm\.sh/helm-v([0-9.]+)-linux-amd64\.tar\.gz\.sha256sum|releases\.hashicorp\.com/terraform/([0-9.]+)/terraform_\3_SHA256SUMS)', url)
    if url not in ENDPOINTS.values():
        require(supplemental is not None, 'metadata URL not allowlisted')
        version_key(next(v for v in supplemental.groups() if v is not None))
    request = Request(url, headers={'User-Agent': 'DocFlags-catalog-maintenance/1.0', 'Accept': 'application/json' if url in ENDPOINTS.values() and url not in (ENDPOINTS['cargo'], ENDPOINTS['kubectl']) else '*/*'})
    with build_opener(NoRedirect()).open(request, timeout=15) as response:
        require(response.geturl() == url and response.status == 200, 'unexpected metadata response')
        raw = response.read(limit + 1)
    require(len(raw) <= limit, 'metadata size exceeds limit')
    return raw, datetime.now(timezone.utc).isoformat(timespec='seconds')


def fetch(key):
    return fetch_url(ENDPOINTS[key], MAX_METADATA)


def local_bytes(path):
    require(not path.is_symlink() and path.is_file(), 'missing or unsafe metadata capture')
    fd = os.open(path, os.O_RDONLY | getattr(os, 'O_NONBLOCK', 0) | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_BINARY', 0))
    with os.fdopen(fd, 'rb') as stream:
        info = os.fstat(stream.fileno())
        require(stat.S_ISREG(info.st_mode) and info.st_size <= MAX_METADATA, 'invalid metadata capture file')
        raw = stream.read(MAX_METADATA + 1)
    require(len(raw) <= MAX_METADATA, 'metadata size exceeds limit')
    return raw


def write_capture(directory, key, raw, captured_at, *, checksum_url=None):
    digest = hashlib.sha256(raw).hexdigest()
    name = f'{key}.checksum' if checksum_url else key
    extension = '.txt' if checksum_url else '.json'
    with (directory / (name + extension)).open('xb') as stream: stream.write(raw)
    with (directory / f'{name}.capture.json').open('x', encoding='utf-8') as stream:
        json.dump({'source': key, 'url': checksum_url or ENDPOINTS[key], 'sha256': digest, 'captured_at': captured_at}, stream, sort_keys=True)


def read_capture(directory, key, *, checksum_url=None):
    name = f'{key}.checksum' if checksum_url else key
    extension = '.txt' if checksum_url else '.json'
    raw = local_bytes(directory / (name + extension)); header = directory / f'{name}.capture.json'
    if not header.exists(): return raw, None, 'offline-unattested'
    note = json.loads(local_bytes(header), object_pairs_hook=reject_duplicate_keys)
    require(isinstance(note, dict) and set(note) == {'source','url','sha256','captured_at'} and note['source'] == key and note['url'] == (checksum_url or ENDPOINTS[key]) and note['sha256'] == hashlib.sha256(raw).hexdigest(), 'capture metadata mismatch')
    t = note['captured_at']; require(isinstance(t, str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+00:00', t), 'invalid capture time')
    datetime.fromisoformat(t)
    return raw, t, 'offline-digest-matched'


def replay(directory, key):
    raw, t, transport = read_capture(directory, key)
    item = proposal(key, raw, captured_at=t, transport=transport)
    return item


def attach_supplement(key, item, *, directory=None, capture_dir=None):
    spec = checksum_spec(key, item['observations'][0]['version'])
    if not spec: return True
    _, _, url = spec
    try:
        if directory:
            raw, t, transport = read_capture(directory, key, checksum_url=url)
        else:
            raw, t = fetch_url(url, 64 * 1024); transport = 'https-official-endpoint'
        verify_checksum_metadata(key, item, raw, captured_at=t, transport=transport)
        if capture_dir: write_capture(capture_dir, key, raw, t, checksum_url=url)
    except (OSError, ValueError, UnicodeError, RecursionError, AttributeError, TypeError) as exc:
        item['observations'][0]['artifact'] = None
        item['observations'][0]['checksum_metadata'] = {'url': url, 'status': 'unverified', **error_summary(exc)}
        return False
    return True


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True); mode.add_argument('--fetch', action='store_true'); mode.add_argument('--metadata-dir', type=Path)
    p.add_argument('--source', choices=sorted(ENDPOINTS), action='append', required=True)
    p.add_argument('--save-captures', type=Path, help='new directory for live metadata bytes and digest sidecars')
    args = p.parse_args()
    if args.save_captures:
        if not args.fetch: p.error('--save-captures requires --fetch')
        args.save_captures.mkdir(parents=False, exist_ok=False)
    output = {'schema': SCHEMA, 'definition': 'Published metadata observations only; no artifact download, verification, installation or catalog change.', 'sources': [], 'unobserved_families': [], 'unobserved_sources': []}
    failures = 0
    for key in dict.fromkeys(args.source):
        try:
            if args.fetch:
                raw, t = fetch(key); item = proposal(key, raw, captured_at=t, transport='https-official-endpoint')
                if args.save_captures: write_capture(args.save_captures, key, raw, t)
            else: item = replay(args.metadata_dir, key)
            if not attach_supplement(key, item, directory=args.metadata_dir, capture_dir=args.save_captures): failures += 1
            output['sources'].append(item)
        except (OSError, ValueError, TypeError, RecursionError, AttributeError) as exc:
            failures += 1
            # Never include upstream HTML, arbitrary response text, or artifact contents.
            output['sources'].append({'source': key, 'family': SOURCE_FAMILY[key], 'metadata_url': ENDPOINTS[key], 'status': 'unverified', **error_summary(exc)})
    successful = {item['source'] for item in output['sources'] if 'observations' in item}
    output['unobserved_families'] = sorted(set(EXACT_PRESETS) - {SOURCE_FAMILY[key] for key in successful})
    output['unobserved_sources'] = sorted(set(ENDPOINTS) - successful)
    print(json.dumps(output, indent=2, sort_keys=True))
    return 2 if failures else 0


if __name__ == '__main__': raise SystemExit(main())

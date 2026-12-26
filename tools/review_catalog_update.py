"""Review a local exact-version catalog candidate against saved official metadata.

This does not download, extract, install or execute an upstream artifact. A hash
match is not signature verification or parser validation; a diff is not approval.
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
from pathlib import Path
import stat
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from docflags_io import read_text, reject_duplicate_keys
from docflags_migration import compare_catalogs
from docflags_presets import load_preset
from docflags_report import catalog_scope
from docflags_suggest import EXACT_PRESETS
from tools import catalog_snapshot, plan_catalog_updates as planner

SCHEMA = 'docflags-catalog-update-review/v1'
MAX_ARTIFACT_BYTES = 2 * 1024 * 1024 * 1024


def expected_artifacts(source, version, directory):
    report = planner.replay(directory, source)
    planner.require(report['transport'] == 'offline-digest-matched', 'verified metadata sidecar required')
    planner.require(planner.attach_supplement(source, report, directory=directory), 'published checksum metadata unavailable')
    rows = [o for o in report['observations'] if o['version'] == version]
    planner.require(len(rows) == 1, 'exact version absent from captured metadata')
    row = rows[0]
    if 'checksum_metadata' in row:
        planner.require(row['checksum_metadata'].get('transport') == 'offline-digest-matched', 'verified checksum sidecar required')
    planner.require(row.get('artifact') is not None, 'no published artifact digest for this source; source-only tag evidence needs independent review')
    artifacts = [row['artifact'], *row.get('additional_artifacts', [])]
    planner.require(len({a['filename'] for a in artifacts}) == len(artifacts), 'ambiguous artifact list')
    return report, row, artifacts


def verify_local_artifact(path, expected):
    """Stream only a regular local file, rejecting symlinks and oversized input."""
    planner.require(not path.is_symlink() and path.is_file(), 'missing or unsafe artifact path')
    algorithm = expected['algorithm']
    planner.require(algorithm in ('sha256', 'sha512'), 'unsupported artifact checksum')
    digest = hashlib.new(algorithm); total = 0
    fd = os.open(path, os.O_RDONLY | getattr(os,'O_NONBLOCK',0) | getattr(os,'O_NOFOLLOW',0) | getattr(os,'O_BINARY',0))
    with os.fdopen(fd, 'rb') as stream:
        info = os.fstat(stream.fileno())
        planner.require(stat.S_ISREG(info.st_mode) and 0 < info.st_size <= MAX_ARTIFACT_BYTES, 'artifact not a bounded regular file')
        while block := stream.read(1024 * 1024):
            total += len(block)
            planner.require(total <= MAX_ARTIFACT_BYTES, 'artifact exceeds size limit')
            digest.update(block)
        after = os.fstat(stream.fileno())
        planner.require(total == info.st_size == after.st_size and info.st_mtime_ns == after.st_mtime_ns and info.st_ctime_ns == after.st_ctime_ns, 'artifact changed while hashing')
    actual = digest.hexdigest()
    planner.require(hmac.compare_digest(actual, expected['digest']), 'artifact digest mismatch')
    return {'filename': expected['filename'], 'url': expected['url'], 'algorithm': algorithm, 'digest': actual, 'size_bytes': total, 'verification': 'local-bytes-match-captured-checksum'}


def changed_scopes(before, after):
    """Identify exact changed route/drop/contract scopes separately from flag diffs."""
    rows = []
    for key in sorted(set(before) & set(after)):
        changes = []
        for attribute in ('routes', 'drop_routes'):
            if getattr(before, attribute, {}).get(key, {}) != getattr(after, attribute, {}).get(key, {}): changes.append(attribute)
        for attribute in ('source_parent', 'allows_abbrev', 'argparse_contract', 'enum_contract', 'conditional_options'):
            if getattr(before[key], attribute, None) != getattr(after[key], attribute, None): changes.append(attribute)
        if changes: rows.append({'command': ' '.join(key), 'fields': changes})
    return rows


def historical_gate(previous, current, expected_preset, *, allow_existing=False):
    diff = catalog_snapshot.compare(previous, current)
    planner.require(not diff['removed_presets'], 'historical preset removed')
    planner.require(not diff['changed_existing_presets'], 'historical preset changed; separate correction review required')
    planner.require(not diff['removed_evidence_files'], 'historical evidence removed')
    planner.require(not diff['changed_evidence_files'], 'historical evidence changed; use a new version-specific evidence file')
    if allow_existing:
        planner.require(not diff['new_presets'], 'unexpected additional preset in existing-catalog replay')
    else:
        planner.require(diff['new_presets'] == [expected_preset], 'expected exactly one new preset')
    return diff


def review(source, version, directory, from_version, paths, previous, *, allow_existing=False):
    planner.version_key(version); planner.version_key(from_version)
    planner.require(planner.version_key(version) > planner.version_key(from_version), 'target must be numerically newer')
    family = planner.SOURCE_FAMILY[source]
    versions = EXACT_PRESETS[family]
    planner.require(from_version in versions and version in versions, 'source and target must be explicit bundled candidate versions')
    if source.startswith('awscli-'):
        major = 1 if source.endswith('v1') else 2
        planner.require(planner.version_key(from_version)[0] == major and planner.version_key(version)[0] == major, 'AWS CLI v1/v2 must remain separate')
    from_preset, to_preset = versions[from_version], versions[version]
    report, row, artifacts = expected_artifacts(source, version, directory)
    expected_names = {a['filename'] for a in artifacts}
    planner.require(set(paths) == expected_names, 'provide exactly the required artifact names')
    verified = [verify_local_artifact(paths[a['filename']], a) for a in artifacts]
    current = catalog_snapshot.snapshot()
    diff = historical_gate(previous, current, to_preset, allow_existing=allow_existing)
    before, after = load_preset(from_preset), load_preset(to_preset)
    changes = compare_catalogs(before, after)
    planner.require(changes['shared_commands'], 'no shared command scope for comparison')
    rows = changed_scopes(before, after)
    return {'schema': SCHEMA, 'source': source, 'family': family, 'from_preset': from_preset, 'to_preset': to_preset,
            'mode': 'existing-version-replay' if allow_existing else 'new-version-proposal', 'metadata_sha256': report['metadata_sha256'],
            'metadata_captured_at': report['captured_at'], 'checksum_metadata': row.get('checksum_metadata'), 'artifacts': verified,
            'preservation': diff, 'from_catalog_digest': catalog_scope(before,'structured')['digest'], 'to_catalog_digest': catalog_scope(after,'structured')['digest'],
            'catalog_diff': changes, 'route_or_contract_scopes': rows,
            'capture_parser_validation': 'separate-native-or-source-proof-required', 'catalog_change_authorized': False,
            'limitations': 'Local bytes match saved metadata digests; offline metadata has not been independently authenticated. A missing catalog entry is a coverage difference, not runtime rejection. This review does not certify capture correctness or authorize publication.'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', choices=sorted(planner.ENDPOINTS), required=True)
    p.add_argument('--version',required=True); p.add_argument('--from-version',required=True)
    p.add_argument('--metadata-dir',type=Path,required=True);p.add_argument('--previous-snapshot',type=Path,required=True)
    p.add_argument('--artifact',action='append',required=True,metavar='PUBLISHED_FILENAME=LOCAL_PATH')
    p.add_argument('--existing-version-replay',action='store_true',help='compare two already reviewed bundled versions without proposing an addition')
    a=p.parse_args()
    try:
        paths={}
        for option in a.artifact:
            filename, sep, path = option.partition('=')
            planner.require(sep and path and planner.ARTIFACT.fullmatch(filename) and filename not in paths, 'invalid or duplicate artifact mapping')
            paths[filename]=Path(path)
        previous=json.loads(read_text(a.previous_snapshot,1024*1024),object_pairs_hook=reject_duplicate_keys)
        result=review(a.source,a.version,a.metadata_dir,a.from_version,paths,previous,allow_existing=a.existing_version_replay)
        print(json.dumps(result,indent=2,sort_keys=True));return 0
    except (OSError,ValueError,TypeError,AttributeError,RecursionError) as exc:
        print(json.dumps({'schema':SCHEMA,'status':'unverified',**planner.error_summary(exc),'catalog_change_authorized':False}),file=sys.stderr);return 2


if __name__=='__main__': raise SystemExit(main())

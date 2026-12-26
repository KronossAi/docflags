"""Replay the reviewed real-command subset without rewriting historical coverage.

Every raw record keeps a frozen identity and a separately reviewed scope label.
Matching a catalog is not proof that the example runs, and a partial parser
check is not a complete check. No upstream command is executed.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from docflags import command_records, compile_scan, source_lint
from docflags_documents import format_for_path, terminal_output_candidates
from docflags_onboarding import merge_presets
from docflags_presets import load_preset
from docflags_report import comment_or_blank
from tools.evaluate_public_docs import manifest_paths

BASE = ROOT / "fixtures/benchmark"
EXCLUDED = {"non-command-output-or-config", "template-or-completion"}
IDENTITY = ("repo", "path", "revision", "line", "record_at_line", "line_sha256")


def collect(corpus, presets):
    manifest_bytes = (BASE / "heldout-public-docs-manifest.json").read_bytes()
    manifest = json.loads(manifest_bytes)
    paths = manifest_paths(manifest, corpus)
    if {p for p in corpus.rglob('*') if p.is_file() or p.is_symlink()} != set(paths):
        raise ValueError("unexpected corpus files")
    if any(p.is_symlink() for p in corpus.rglob('*')):
        raise ValueError("symlink in frozen corpus")
    specs = merge_presets(presets, load_preset)
    plan = compile_scan(specs, 'structured')
    rows = []
    for meta, file in zip(manifest['sources'], paths):
        doc = file.read_text()
        lines = doc.splitlines()
        at_line = Counter()
        for line, words, key, reason in command_records(doc, specs, shell_mode='structured', scan_plan=plan,
                document_format=format_for_path(file), with_diagnostics=True):
            if not words and comment_or_blank(lines[line - 1]):
                continue
            at_line[line] += 1
            statuses = []
            if key is not None:
                findings, checked = source_lint('', specs, shell_mode='structured', records=[(line, words, key)],
                    scan_plan=plan, on_check_record=lambda _, status, __: statuses.append(status))
                if checked != 1 or len(statuses) != 1:
                    raise ValueError('record outcome mismatch')
            else:
                findings = []
            rows.append({**{k:meta[k] for k in ('repo', 'path', 'revision')}, 'line':line,
                         'record_at_line':at_line[line], 'line_sha256':hashlib.sha256(lines[line-1].encode()).hexdigest(),
                         'matched':key is not None, 'parser_status':statuses[0] if statuses else None,
                         'findings':len(findings)})
    return hashlib.sha256(manifest_bytes).hexdigest(), rows


def summarize(rows, ledger):
    if len(rows) != len(ledger['records']):
        raise ValueError('raw record count changed; retain the old metric and separately review extraction changes')
    counts = Counter()
    categories = Counter()
    for current, reviewed in zip(rows, ledger['records']):
        if any(current[k] != reviewed[k] for k in IDENTITY):
            raise ValueError('raw record identity changed; no silent denominator changes')
        category = reviewed['category']
        categories[category] += 1
        counts['raw_records'] += 1
        counts['raw_matched'] += current['matched']
        if category in EXCLUDED:
            counts['not_concrete_command'] += 1
            counts['noncommand_matched'] += current['matched']
            continue
        counts['command_examples'] += 1
        counts['command_matched'] += current['matched']
        if current['matched']:
            counts['parser_end'] += current['parser_status'] == 'scanned-to-parser-end'
            counts['partial_or_early_exit'] += current['parser_status'] != 'scanned-to-parser-end'
            counts['findings'] += current['findings']
        else:
            counts['unmatched_command_examples'] += 1
    result = dict(counts)
    for n, d, k in [('raw_matched','raw_records','raw_match_percent'), ('command_matched','command_examples','command_match_percent'),
                     ('parser_end','command_examples','parser_end_percent')]:
        result[k] = round(100 * counts[n] / counts[d], 2) if counts[d] else None
    result['categories'] = dict(sorted(categories.items()))
    return result


def candidate_replay(corpus, presets, ledger):
    """Measure top-level candidate identity separately from validation.

    This is not a precision claim: raw output and templates can also produce
    candidates, and command substitutions are deliberately not traversed.
    Compare exact expected executable names, not merely nonempty tokens.
    """
    from collections import defaultdict
    manifest = json.loads((BASE/'heldout-public-docs-manifest.json').read_text())
    specs = merge_presets(presets, load_preset)
    plan = compile_scan(specs, 'structured')
    expected = defaultdict(list)
    labels = {}
    for row in ledger['records']:
        location = (row['repo'], row['path'], row['line'])
        expected[location].extend(row['expected_top_level_roots'])
        labels[location] = row['category']
    from docflags_discovery import catalog_index
    _, _, known_roots = catalog_index()
    observed = defaultdict(list)
    for meta, file in zip(manifest['sources'], manifest_paths(manifest, corpus)):
        doc=file.read_text()
        output_candidates=terminal_output_candidates(doc) if format_for_path(file)=='markdown' else {}
        for line, words, key, _, evidence in command_records(doc, specs,
                 shell_mode='structured', scan_plan=plan, document_format=format_for_path(file),
                 with_diagnostics=True, with_prefix_evidence=True):
            if line in output_candidates and key is None and (not (words or evidence) or (words or evidence)[0] not in known_roots):
                continue
            tokens = words or evidence
            if tokens and tokens[0] == '<ambiguous-prompt>':
                tokens = tokens[1:]
            if tokens:
                observed[(meta['repo'],meta['path'],line)].append(str(tokens[0]))
    result = Counter()
    for location, roots in expected.items():
        candidates = observed[location]
        if roots:
            result['expected_top_level_roots'] += len(roots)
            result['actual_top_level_roots'] += len(candidates)
            result['matching_top_level_roots'] += sum((Counter(roots) & Counter(candidates)).values())
            result['exact_command_lines'] += roots == candidates
            result['command_lines'] += 1
        elif labels[location] == 'non-command-output-or-config':
            result['output_lines'] += 1
            result['output_lines_with_lexical_candidates'] += bool(candidates)
        else:
            result['template_lines'] += 1
            result['template_lines_with_lexical_candidates'] += bool(candidates)
    result['top_level_candidate_recall_percent'] = round(100*result['matching_top_level_roots']/result['expected_top_level_roots'],2)
    return dict(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--corpus', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--additional-preset', action='append', default=[])
    args = parser.parse_args()
    old = json.loads((BASE/'heldout-system-development-replay.json').read_text())
    presets = list(dict.fromkeys(old['real_coverage_expanded']['presets'] + args.additional_preset))
    digest, rows = collect(args.corpus.resolve(strict=True), presets)
    ledger = json.loads((BASE/'heldout-command-scope-ledger.json').read_text())
    if digest != ledger['manifest_sha256']:
        raise ValueError('review is not for this corpus')
    result = {'schema':'docflags-reviewed-command-scope/v1', 'manifest_sha256':digest,
              'definition':'Review of all historical raw records; catalog matches and parser-end checks are not runtime validity. Excluded noncommands remain in the historical metric.',
              'selected_presets':presets, 'summary':summarize(rows, ledger),
              'candidate_identity_replay':candidate_replay(args.corpus.resolve(strict=True), presets, ledger)}
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True)+'\n')
    print(result['summary'])


if __name__ == '__main__':
    main()

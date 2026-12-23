"""Compare explicitly selected CLI help catalogs; no example execution."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

from docflags import command_records, normalize_catalog, PAYLOAD_BOUNDARIES, compile_scan
from docflags_onboarding import markdown_files, merge_presets
from docflags_presets import PRESETS, load_preset
from docflags_report import cell


def option_changes(old, new):
    """Return changes to spellings and their recorded option semantics."""
    for flag in sorted(old.keys() | new.keys()):
        previous, current = old.get(flag), new.get(flag)
        if previous is None:
            kind = 'added'
        elif current is None:
            kind = 'missing-in-target'
        elif previous[0] != current[0]:
            kind = 'canonical-changed'
        elif previous[1] != current[1]:
            kind = 'arity-changed'
        else:
            continue
        yield {'option': flag, 'kind': kind,
               'source': dict(canonical=previous[0], takes_value=previous[1]) if previous else None,
               'target': dict(canonical=current[0], takes_value=current[1]) if current else None}


def compare_catalogs(source, target):
    common = sorted(source.keys() & target.keys())
    rows = [{'command': ' '.join(key), **change} for key in common
            for change in option_changes(source[key], target[key])]
    return {
        'shared_commands': [' '.join(k) for k in common],
        'source_only_coverage': [' '.join(k) for k in sorted(source.keys() - target.keys())],
        'target_only_coverage': [' '.join(k) for k in sorted(target.keys() - source.keys())],
        'change_counts': dict(sorted(Counter(row['kind'] for row in rows).items())),
        'changes': rows,
    }


def used_options(tokens, key, flags, structured=False):
    """Yield source-recognized option spellings before unknown arity/payload.

    This is not a full command validator. It consumes only precisely known
    source flags (including unambiguous attached short values/clusters),
    stops when source syntax is unknown, and never treats container arguments
    or tokens after `--` as host options.
    """
    from docflags_shell import OPAQUE
    i = len(key)
    while i < len(tokens):
        token = tokens[i]; i += 1
        if token == '--':
            return
        name, sep, _ = token.partition('=')
        if OPAQUE in name:
            return
        if name in flags:
            yield name, token
            if flags[name][1] and not sep:
                i += 1
        elif token.startswith('--'):
            return
        elif token.startswith('-') and token != '-':
            if not structured or len(token) < 3:
                return
            for j, char in enumerate(token[1:], 2):
                alias = '-' + char
                if alias not in flags:
                    return
                yield alias, token
                if flags[alias][1]:
                    if j == len(token):
                        i += 1
                    break
        elif key in PAYLOAD_BOUNDARIES or key[0] == "terraform":
            return


def migration_lint(text, source, target, shell_mode='structured', document_format='markdown', prompted_fences=False, quoted_variables=False, scan_plan=None):
    """Find source-documented spellings absent or changed in target help."""
    counts = Counter(source_matched=0, shared_matched=0, source_only_matched=0)
    findings = []
    change_cache = {}
    for lineno, tokens, key in command_records(text, source, shell_mode=shell_mode, document_format=document_format,prompted_fences=prompted_fences,quoted_variables=quoted_variables,scan_plan=scan_plan):
        if key is None:
            continue
        counts['source_matched'] += 1
        if key not in target:
            counts['source_only_matched'] += 1
            continue
        counts['shared_matched'] += 1
        if key not in change_cache:
            change_cache[key] = {row['option']: row for row in option_changes(source[key], target[key])
                                 if row['source'] is not None}
        changes = change_cache[key]
        if not changes:
            continue
        for name,token in used_options(tokens, key, source[key], shell_mode == 'structured'):
            if name in changes:
                location=dict(getattr(token,'location',{}))
                if name!=token.partition('=')[0]:location.pop('end_column',None)
                findings.append({'line':lineno,'command':' '.join(key),**changes[name],**location})
    return {'summary': dict(counts), 'findings': findings}


LIMITATIONS = ('Only shared captured command prefixes are compared. Missing options are absent from '
               'the target help snapshot, not proof of runtime failure; hidden options and incomplete '
               'captures may differ. Changes in arity or canonical alias require review. Commands '
               'outside both catalogs, unknown source-option arity, dynamic syntax, and payloads '
               'are not inferred. No examples are executed or rewritten.')


def selection(parser, side):
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(f'--{side}-preset', choices=sorted(PRESETS), action='append')
    group.add_argument(f'--{side}-catalog', type=Path)


def selected(args, side):
    presets = getattr(args, side + '_preset')
    catalog = getattr(args, side + '_catalog')
    if presets:
        return merge_presets(presets, load_preset), presets
    return normalize_catalog(catalog), [str(catalog)]


def main(argv, *, migration=False):
    name = 'migrate' if migration else 'compare-catalogs'
    p = argparse.ArgumentParser(prog=f'docflags {name}', description=LIMITATIONS)
    selection(p, 'from'); selection(p, 'to')
    p.add_argument('--format', choices=('json', 'markdown'), default='markdown')
    if migration:
        p.add_argument('--root', type=Path, default=Path('.'))
        p.add_argument('--include-format', choices=('rst','asciidoc'), action='append', default=[])
        p.add_argument('--exclude', action='append', default=[])
        p.add_argument('--shell-mode', choices=('structured','conservative'), default='structured')
        p.add_argument('--quoted-variables', action='store_true')
        p.add_argument('--prompted-fences', action='store_true')
        p.add_argument('--require-match', action='store_true')
        p.add_argument('--fail-on-review', action='store_true')
        p.add_argument('paths', nargs='*', type=Path)
    args = p.parse_args(argv)
    try:
        source, old_id = selected(args, 'from')
        target, new_id = selected(args, 'to')
        report = compare_catalogs(source,target)
        report.update(schema_version=1, source_catalogs=old_id, target_catalogs=new_id,
                      limitations=LIMITATIONS)
        if not report['shared_commands']:
            raise ValueError('catalogs have no shared command prefixes; cannot assess version compatibility')
        if migration:
            root = args.root.resolve(strict=True)
            if not root.is_dir():
                raise ValueError('--root must be a directory')
            paths = markdown_files(args.paths or [args.root], recursive=True, exclusions=args.exclude, include_formats=args.include_format)
            findings=[]; counts=Counter(source_matched=0, shared_matched=0, source_only_matched=0)
            scan_plan=compile_scan(source,args.shell_mode)
            for path in paths:
                real=path.resolve(strict=True)
                if not real.is_relative_to(root):
                    raise ValueError(f'{path}: file is outside the migration root')
                from docflags_documents import format_for_path
                from docflags_io import read_text
                result=migration_lint(read_text(path),source,target,args.shell_mode,format_for_path(path),args.prompted_fences,args.quoted_variables,scan_plan=scan_plan)
                counts.update(result['summary'])
                findings.extend({'file':real.relative_to(root).as_posix(), **row} for row in result['findings'])
            kinds=Counter(row['kind'] for row in findings)
            report.update(summary={'files':len(paths), **counts, 'missing_options':kinds['missing-in-target'],
                                   'review_options':sum(kinds.values())-kinds['missing-in-target']},
                          findings=findings, shell_mode=args.shell_mode,prompted_fences=args.prompted_fences,quoted_variables=args.quoted_variables)
            if args.require_match and not counts['shared_matched']:
                raise ValueError('no example matched a shared source/target command')
    except (OSError,ValueError,RuntimeError) as err:
        print(f'docflags {name}: {err}',file=sys.stderr)
        return 2
    if args.format == 'json':
        print(json.dumps(report,indent=2))
    else:
        print('# DocFlags migration audit' if migration else '# DocFlags catalog comparison')
        print(f"\n{len(report['shared_commands'])} common command prefixes; "
              f"{len(report['source_only_coverage'])} source-only and {len(report['target_only_coverage'])} target-only coverage entries.")
        print('\n' + LIMITATIONS)
        if migration:
            s=report['summary']
            print(f"\n{s['files']} files; {s['shared_matched']} shared examples; "
                  f"{s['missing_options']} missing options; {s['review_options']} review options.")
            rows=report['findings']
        else:
            rows=report['changes']
        print('\n## Findings' if migration else '\n## Catalog changes')
        for row in rows:
            location=f"{cell(row['file'])}:{row.get('flag_line',row['line'])} " if migration else ''
            print(f"- {location}{cell(row['command'])} {cell(row['option'])}: {cell(row['kind'])}")
        if not rows:
            print('\nNo changes in the compared scope.')
    if migration:
        return int(bool(report['summary']['missing_options'] or
                        (args.fail_on_review and report['summary']['review_options'])))
    return 0

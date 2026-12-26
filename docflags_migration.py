"""Compare explicitly selected CLI help catalogs; no example execution."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

from docflags import command_records, normalize_catalog, PAYLOAD_BOUNDARIES, compile_scan, route_record, ContractWords, source_lint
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



def value_contract(flags,flag):
    """Return only explicitly attested value semantics, never infer from help."""
    native=getattr(flags,'enum_contract',{})
    if flag in native.get('choices',{}):
        return {'type':'str','comparison':native['comparison'],'choices':sorted(native['choices'][flag]),'choice_evidence':'literal'}
    source=getattr(flags,'argparse_contract',{})
    if flag in source.get('literal_choices',{}):
        return {'type':'str','comparison':'case-sensitive','choices':sorted(source['literal_choices'][flag]),'choice_evidence':'literal'}
    numeric=source.get('numeric_types',{}).get(flag)
    if numeric:
        choices=source.get('integer_choices',{}).get(flag)
        return {'type':numeric,'comparison':'numeric','choices':sorted(choices) if choices is not None else None,
                'choice_evidence':'literal' if choices is not None else 'unverified' if flag in source.get('unverified_numeric_choices',()) else 'not-restricted'}
    return None


def value_contract_rows(source,target):
    changes=[];gaps=[]
    for key in sorted(source.keys() & target.keys()):
        old,new=source[key],target[key]
        if not any(hasattr(flags,kind) for flags in (old,new) for kind in ('argparse_contract','enum_contract')):continue
        for flag,shape in sorted(old.items()):
            if shape!=(flag,True) or new.get(flag)!=(flag,True):continue
            left,right=value_contract(old,flag),value_contract(new,flag)
            if not left and not right:continue
            if left==right and left['choice_evidence']!='unverified':continue
            row={'command':' '.join(key),'option':flag,'source':{'canonical':flag,'takes_value':True},
                 'target':{'canonical':flag,'takes_value':True},'source_contract':left,'target_contract':right}
            if not left or not right:
                gaps.append({**row,'kind':'source-only-value-proof' if left else 'target-only-value-proof'})
            elif left['type']!=right['type']:
                changes.append({**row,'kind':'value-type-changed'})
            elif 'unverified' in {left['choice_evidence'],right['choice_evidence']}:
                gaps.append({**row,'kind':'incomplete-value-proof'})
            else:changes.append({**row,'kind':'value-contract-changed'})
    return changes,gaps

def compare_catalogs(source, target):
    common = sorted(source.keys() & target.keys())
    rows = [{'command': ' '.join(key), **change} for key in common
            for change in option_changes(source[key], target[key])]
    value_changes,gaps=value_contract_rows(source,target)
    rows.extend(value_changes)
    return {
        'contract_evidence_gaps':gaps,
        'contract_evidence_gap_count':len(gaps),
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
    from docflags_shell import OPAQUE, conditional_short_cluster
    i = len(key)
    while i < len(tokens):
        token = tokens[i]; i += 1
        if token == '--':
            return
        name, sep, _ = token.partition('=')
        if OPAQUE in name or name in getattr(flags,"conditional_options",{}) or (structured and conditional_short_cluster(token, flags)):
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


def migration_lint(text, source, target, shell_mode='structured', document_format='markdown', prompted_fences=False, quoted_variables=False, scan_plan=None, budget=None):
    """Find source-documented spellings absent or changed in target help."""
    if scan_plan is None:scan_plan=compile_scan(source,shell_mode)
    from docflags_io import DocumentBudget
    if budget is None:budget=DocumentBudget()
    counts = Counter(source_matched=0, shared_matched=0, source_only_matched=0)
    findings = []
    change_cache = {}
    value_changes,_=value_contract_rows(source,target)
    value_by_scope={(tuple(row['command'].split()),row['option']):row for row in value_changes}
    target_plan=compile_scan(target,shell_mode) if value_by_scope and shell_mode=='structured' else None
    for lineno, tokens, key in command_records(text, source, shell_mode=shell_mode, document_format=document_format,prompted_fences=prompted_fences,quoted_variables=quoted_variables,scan_plan=scan_plan):
        budget.observe_records()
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
        for name,token in (used_options(tokens, key, source[key], shell_mode == 'structured') if changes else ()):
            if name in changes:
                location=dict(getattr(token,'location',{}))
                if name!=token.partition('=')[0]:location.pop('end_column',None)
                budget.observe_findings(1)
                findings.append({'line':lineno,'command':' '.join(key),**changes[name],**location})
        # A declaration diff alone does not prove a specific example is broken.
        # Independently resolve both parsers with the original POSIX argv.
        if target_plan is None or not isinstance(tokens,ContractWords):continue
        if not any(scope==key[:len(scope)] for scope,_ in value_by_scope):continue
        before_states=[];after_states=[]
        before,_=source_lint('',source,shell_mode='structured',strict_options=True,records=[(lineno,tokens,key)],
                             scan_plan=scan_plan,on_check_status=lambda _,state:before_states.append(state))
        if before or before_states!=['scanned-to-parser-end']:continue
        routed,target_key=route_record(tokens.original,target_plan,structured=True)
        if target_key!=key:continue
        after,_=source_lint('',target,shell_mode='structured',strict_options=True,records=[(lineno,ContractWords(routed,tokens.original),target_key)],
                            scan_plan=target_plan,on_check_status=lambda _,state:after_states.append(state))
        if len(after)!=1 or after[0].get('kind') not in ('invalid-option-value','invalid-option-type'):continue
        item=after[0];scope=tuple(item['command'].split());flag=item['flag']
        old_shape=source.get(scope,{}).get(flag);new_shape=target.get(scope,{}).get(flag)
        if old_shape!=new_shape or not new_shape or not new_shape[1]:continue
        change=value_by_scope.get((scope,new_shape[0]))
        if change:
            budget.observe_findings(1)
            findings.append({**change,'option':flag,'kind':'value-contract-rejected-in-target','line':lineno,
                             **{k:item[k] for k in ('flag_line','column','end_column') if k in item}})
    return {'summary': dict(counts), 'findings': findings}


LIMITATIONS = ('Only shared captured command prefixes are compared. Missing options are absent from '
               'the target help snapshot, not proof of runtime failure; hidden options and incomplete '
               'captures may differ. Changes in arity or canonical alias require review. Commands '
               'outside both catalogs, unknown source-option arity, dynamic syntax, and payloads '
               'are not inferred. Value contracts need proof on both sides; one-sided proof is an evidence gap, not a semantic change. No examples are executed or rewritten.')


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
        p.add_argument('--include-format', choices=('rst','asciidoc','dockerfile','github-workflow'), action='append', default=[])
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
            from docflags_io import DocumentBudget
            budget=DocumentBudget()
            for path in paths:
                real=path.resolve(strict=True)
                if not real.is_relative_to(root):
                    raise ValueError(f'{path}: file is outside the migration root')
                from docflags_documents import format_for_path
                result=migration_lint(budget.read(path),source,target,args.shell_mode,format_for_path(path),args.prompted_fences,args.quoted_variables,scan_plan=scan_plan,budget=budget)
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
        if report['contract_evidence_gaps']:
            print('\n## Value-contract evidence gaps (not proven changes)')
            for row in report['contract_evidence_gaps']:print(f"- {cell(row['command'])} {cell(row['option'])}: {cell(row['kind'])}")
    if migration:
        return int(bool(report['summary']['missing_options'] or
                        (args.fail_on_review and report['summary']['review_options'])))
    return 0

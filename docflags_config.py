"""Explicit, data-only project configuration with confined local paths."""
import argparse
from fnmatch import fnmatchcase
import json
from pathlib import Path
import sys

from docflags_presets import PRESETS
from docflags_report import percentage

SCHEMA = 'docflags-project/v1'
MAX_CONFIG = 256 * 1024
BOOL_KEYS = ('require_match','strict_options','prompted_fences','quoted_variables')
KEYS = {'schema','presets','catalog','paths','exclude','include_formats','shell_mode','baseline','min_coverage',*BOOL_KEYS}


def read_json(path, limit=MAX_CONFIG):
    from docflags_io import safe_path_text, reject_duplicate_keys
    safe_path_text(path)
    if not path.is_file():
        raise ValueError(f'{path}: expected a regular JSON file')
    with path.open('rb') as f:
        data=f.read(limit+1)
    if len(data)>limit:
        raise ValueError(f'{path}: JSON file larger than {limit} bytes')
    return json.loads(data.decode('utf-8'),object_pairs_hook=reject_duplicate_keys)


def confined(root, name, *, file=False, relative_to=None):
    if not isinstance(name,str) or not name.strip() or any(ord(c)<32 for c in name):
        raise ValueError('paths must be nonempty strings without control characters')
    p=Path(name)
    if p.is_absolute() or '..' in p.parts:
        raise ValueError(f'{name!r}: use root-relative paths without traversal')
    result=((relative_to or root)/p).resolve(strict=True)
    if not result.is_relative_to(root):
        raise ValueError(f'{name!r}: path resolves outside the project')
    if file and not result.is_file():
        raise ValueError(f'{name!r}: expected a regular file')
    if not file and not (result.is_file() or result.is_dir()):
        raise ValueError(f'{name!r}: expected file or directory')
    return result


def list_field(config,key,default=(),*,allow_empty=True):
    value=config.get(key,list(default))
    if (not isinstance(value,list) or (not value and not allow_empty) or len(value)>512 or
            any(not isinstance(x,str) or not x.strip() or any(ord(c)<32 for c in x) for x in value)):
        raise ValueError(f'{key}: expected a list of nonempty text values')
    if len(value)!=len(set(value)):
        raise ValueError(f'{key}: duplicate list values')
    return value


def validate_catalog_references(root,catalog,allow_internal_parent=False):
    """Check every help path before the catalog loader reads any of them."""
    from docflags_io import MAX_CATALOG_BYTES, workspace_path
    doc=read_json(catalog,MAX_CATALOG_BYTES)
    if not isinstance(doc,dict) or not doc:
        raise ValueError('catalog must be a nonempty object')
    if doc.get('schema')=='docflags-dotnet-source-catalog/v1':
        workspace_path(root,catalog,file=True)
        from docflags_dotnet import load_verified
        load_verified(catalog,doc)
        return
    if doc.get('schema')=='docflags-yargs-source-catalog/v1':
        workspace_path(root,catalog,file=True)
        from docflags_yargs import load_verified
        load_verified(catalog,doc)
        return
    if doc.get('schema')=='docflags-java-source-catalog/v1':
        workspace_path(root,catalog,file=True)
        from docflags_picocli import load_verified
        load_verified(catalog,doc)
        return
    if doc.get('schema')=='docflags-rust-source-catalog/v1':
        workspace_path(root,catalog,file=True)
        from docflags_clap import load_verified
        load_verified(catalog,doc)
        return
    if doc.get('schema')=='docflags-javascript-source-catalog/v1':
        workspace_path(root,catalog,file=True)
        from docflags_commander import load_verified
        load_verified(catalog,doc)
        return
    if doc.get('schema')=='docflags-go-source-catalog/v1':
        workspace_path(root,catalog,file=True)
        from docflags_cobra import load_verified
        load_verified(catalog,doc)
        return
    if doc.get('schema')=='docflags-python-source-catalog/v1':
        workspace_path(root,catalog,file=True)
        from docflags_source_catalog import load_verified
        load_verified(catalog,doc)
        return
    if doc.get('schema')=='docflags-help-catalog/v1':
        commands=doc.get('commands')
        if not isinstance(commands,dict) or not commands:
            raise ValueError('manifest commands must be a nonempty object')
        refs=[]
        for snapshots in commands.values():
            if not isinstance(snapshots,list) or not snapshots:
                raise ValueError('manifest command must contain snapshots')
            for snapshot in snapshots:
                if not isinstance(snapshot,dict) or 'path' not in snapshot:
                    raise ValueError('invalid manifest snapshot')
                refs.append(snapshot['path'])
    else:
        refs=list(doc.values())
    for ref in refs:
        if allow_internal_parent:
            if not isinstance(ref,str) or not ref.strip() or Path(ref).is_absolute():
                raise ValueError('catalog help paths must be relative to the catalog')
            workspace_path(root,catalog.parent/ref,file=True)
        else:
            confined(root,ref,file=True,relative_to=catalog.parent)


def build_args(config_path, workspace_root=None):
    config_path=config_path.resolve(strict=True)
    root=config_path.parent
    report_root=workspace_root.resolve(strict=True) if workspace_root is not None else root
    if not report_root.is_dir() or not config_path.is_relative_to(report_root):
        raise ValueError('configuration is outside the selected workspace')
    cfg=read_json(config_path)
    if not isinstance(cfg,dict) or cfg.get('schema')!=SCHEMA or set(cfg)-KEYS:
        raise ValueError('invalid docflags-project/v1 configuration or unknown keys')
    if ('presets' in cfg)==('catalog' in cfg):
        raise ValueError('choose exactly one of presets or catalog')
    args=['audit','--root',str(report_root)]
    if 'presets' in cfg:
        presets=list_field(cfg,'presets',allow_empty=False)
        if any(name not in PRESETS for name in presets):
            raise ValueError('configuration contains an unknown preset')
        for name in presets:args.extend(['--preset',name])
    else:
        catalog=confined(root,cfg['catalog'],file=True)
        validate_catalog_references(root,catalog)
        args.extend(['--catalog',str(catalog)])
    paths=[str(confined(root,name)) for name in list_field(cfg,'paths',['.'],allow_empty=False)]
    for pattern in list_field(cfg,'exclude'):
        args.append('--exclude='+pattern)
    for kind in list_field(cfg,'include_formats'):
        if kind not in ('rst','asciidoc','dockerfile','github-workflow'):raise ValueError('unsupported include format')
        args.extend(['--include-format',kind])
    mode=cfg.get('shell_mode','conservative')
    if mode not in ('conservative','structured','usage'):raise ValueError('invalid shell mode')
    args.extend(['--shell-mode',mode])
    for name in BOOL_KEYS:
        value=cfg.get(name,name=='require_match')
        if type(value) is not bool:raise ValueError(f'{name}: expected true or false')
        if value:args.append('--'+name.replace('_','-'))
    if cfg.get('quoted_variables',False) and mode!='structured':
        raise ValueError('quoted_variables requires structured shell mode')
    if 'baseline' in cfg:args.extend(['--baseline',str(confined(root,cfg['baseline'],file=True))])
    if 'min_coverage' in cfg:
        if type(cfg['min_coverage']) not in (int,float,str):raise ValueError('min_coverage must be a percentage')
        try:threshold=percentage(str(cfg['min_coverage']))
        except argparse.ArgumentTypeError as e:raise ValueError(str(e)) from e
        args.extend(['--min-coverage',str(threshold)])
    return args,paths


def _escape(text,prop=False):
    text=str(text).replace('%','%25').replace('\r','%0D').replace('\n','%0A')
    return text.replace(':','%3A').replace(',','%2C') if prop else text


def select_files(config_path, scopes, names):
    """Intersect explicit staged filenames with the project configuration."""
    from docflags_io import workspace_path
    from docflags_onboarding import MARKDOWN, IGNORED
    from docflags_documents import selected_document,allowed_hidden_document
    root=config_path.resolve(strict=True).parent
    cfg=read_json(config_path.resolve(strict=True))
    formats=list_field(cfg,'include_formats')
    exclusions=list_field(cfg,'exclude')
    selected=[]
    for name in names:
        raw=Path(name)
        real=workspace_path(root,raw,file=True)
        if raw.is_symlink():continue
        for scope_name in scopes:
            scope=Path(scope_name)
            if scope.is_file() and scope==real:
                selected.append(str(real));break
            if not scope.is_dir() or not real.is_relative_to(scope):continue
            relative=real.relative_to(scope)
            if (not selected_document(real,formats) or
                any(part in IGNORED or (part.startswith('.') and not (part=='.github' and allowed_hidden_document(relative,formats))) for part in relative.parts[:-1])):continue
            if any(fnmatchcase(relative.as_posix(),p) or ('/' not in p and fnmatchcase(relative.name,p)) for p in exclusions):continue
            selected.append(str(real));break
    return list(dict.fromkeys(selected))


def check_main(argv, entrypoint):
    p=argparse.ArgumentParser(prog='docflags check',description='Audit using an explicit data-only local project configuration.')
    p.add_argument('--config',type=Path,default=Path('.docflags.json'))
    p.add_argument('--workspace-root',type=Path,help='optional outer path boundary (used by CI)')
    p.add_argument('--format',choices=('markdown','json','sarif','github'),default='markdown')
    p.add_argument('--changed-since',help='select changed documents relative to a Git base ref')
    p.add_argument('--worktree',action='store_true')
    p.add_argument('files',nargs='*',type=Path,help='optional explicit files intersected with policy (e.g. pre-commit)')
    args=p.parse_args(argv)
    try:
        command,paths=build_args(args.config,args.workspace_root)
        if args.files:
            if args.changed_since is not None or args.worktree:
                raise ValueError('explicit files cannot be combined with changed-since/worktree')
            paths=select_files(args.config,paths,args.files)
            if not paths:command.append('--empty-selection')
        if args.changed_since is not None:command.extend(['--changed-since',args.changed_since])
        if args.worktree:command.append('--worktree')
        return entrypoint([*command,'--format',args.format,'--',*paths])
    except (OSError,ValueError,RuntimeError) as e:
        print(f'docflags check: {e}',file=sys.stderr)
        return 2


def init_main(argv):
    p=argparse.ArgumentParser(prog='docflags init-config',description='Create a starter project config; never overwrite existing files.')
    p.add_argument('--output',type=Path,default=Path('.docflags.json'))
    p.add_argument('--preset',choices=sorted(PRESETS),action='append',required=True)
    p.add_argument('--path',action='append',default=[])
    p.add_argument('--shell-mode',choices=('conservative','structured','usage'),default='structured',help='choose invocation parsing or bracketed usage declarations')
    args=p.parse_args(argv)
    try:
        from docflags_onboarding import merge_presets
        from docflags_presets import load_preset
        merge_presets(args.preset,load_preset)
        root=args.output.parent.resolve(strict=True)
        paths=args.path or ['.']
        for path in paths:confined(root,path)
        config={'schema':SCHEMA,'presets':list(dict.fromkeys(args.preset)),'paths':paths,'shell_mode':args.shell_mode,'require_match':True}
        with (root/args.output.name).open('x',encoding='utf-8') as f:json.dump(config,f,indent=2);f.write('\n')
    except (OSError,ValueError,RuntimeError) as e:
        print(f'docflags init-config: {e}',file=sys.stderr);return 2
    print(f'Created {args.output}. Run docflags check --config {args.output}')
    return 0

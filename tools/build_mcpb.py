"""Stage a local UV MCP bundle from the exact reviewed DocFlags wheel."""
import argparse
import ast
from email.parser import BytesParser
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile

TOOLS={
    'lint_markdown':'Check literal shell documentation using supplied help snapshots.',
    'list_presets':'List explicit versioned catalogs and command coverage.',
    'lint_markdown_with_presets':'Check Markdown against selected versioned presets.',
    'compare_cli_versions':'Compare supported CLI versions and locate migration findings.',
    'lint_document_with_presets':'Check Markdown, reStructuredText or AsciiDoc with presets.',
    'suggest_presets_from_metadata':'Suggest exact versioned catalogs from supplied literal project metadata.',
    'review_deprecated_options':'Review attested deprecated options and static preview replacements.',
    'audit_document_targets':'Audit pasted explicit CLI version targets without file access or fallback.',
}

BUNDLE_PYTHON = ">=3.10"


def bundle_project(version):
    return (
        '[project]\nname = "docflags-mcp-bundle"\n'
        f'version = "{version}"\n'
        'description = "Local read-only DocFlags MCP bundle"\n'
        f'requires-python = "{BUNDLE_PYTHON}"\n'
        'dependencies = ["mcp==1.30.0"]\n'
    )


def declared_tools(source):
    """Recover the reviewed literal registration inventory, without executing wheel code."""
    try: tree=ast.parse(source)
    except (SyntaxError,UnicodeError,RecursionError) as err: raise ValueError('invalid MCP server module') from err
    factories=[node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name=='create_server']
    if len(factories)!=1:raise ValueError('MCP registration factory not uniquely identified')
    loops=[node for node in factories[0].body if isinstance(node,ast.For) and isinstance(node.target,ast.Name) and node.target.id=='tool']
    if len(loops)!=1 or not isinstance(loops[0].iter,ast.Tuple) or not all(isinstance(value,ast.Name) for value in loops[0].iter.elts):raise ValueError('nonliteral MCP tool registration inventory')
    names=[value.id for value in loops[0].iter.elts]
    if not names or len(set(names))!=len(names) or not set(names)<=set(TOOLS):raise ValueError('unexpected MCP tool inventory')
    return names


def stage_bundle(wheel,out):
    wheel=Path(wheel);out=Path(out)
    if not wheel.is_file() or wheel.stat().st_size>16*1024*1024:raise ValueError("wheel is not a regular file or is too large")
    if out.exists() and (not out.is_dir() or any(out.iterdir())):raise ValueError('bundle destination must be absent or empty')
    with zipfile.ZipFile(wheel) as z:
        names=z.namelist()
        if len(names)>1024 or len(set(names))!=len(names):raise ValueError('too many or duplicate wheel members')
        metas=[n for n in names if re.fullmatch(r'docflags-[A-Za-z0-9_.-]+\.dist-info/METADATA',n)]
        if len(metas)!=1 or z.getinfo(metas[0]).file_size>256*1024:raise ValueError('expected one bounded DocFlags wheel metadata record')
        meta=BytesParser().parsebytes(z.read(metas[0]));version=meta['Version']
        if meta['Name']!='docflags' or not version or not re.fullmatch(r'\d+\.\d+\.\d+(?:\.dev\d+)?',version):raise ValueError('unexpected wheel name/version')
        if wheel.name!=f'docflags-{version}-py3-none-any.whl':raise ValueError('unexpected wheel filename')
        modules=sorted(n for n in names if re.fullmatch(r'docflags(?:_[a-z0-9_]+)?\.py',n))
        if not {'docflags.py','docflags_mcp.py','docflags_presets.py'}<=set(modules):raise ValueError('incomplete wheel modules')
        if sum(z.getinfo(n).file_size for n in modules)>8*1024*1024 or any(z.getinfo(n).file_size>2*1024*1024 for n in modules):raise ValueError('wheel source exceeds bundle limit')
        licenses=[n for n in names if n.endswith('.dist-info/licenses/LICENSE')]
        if len(licenses)!=1 or z.getinfo(licenses[0]).file_size>128*1024:raise ValueError('wheel license missing or oversized')
        registered=declared_tools(z.read('docflags_mcp.py'))
        src=out/'src';src.mkdir(parents=True,exist_ok=True)
        for name in modules:(src/name).write_bytes(z.read(name))
        (out/'LICENSE').write_bytes(z.read(licenses[0]))
    manifest_version=version.replace('.dev','-dev.')
    manifest={'manifest_version':'0.4','name':'docflags','display_name':'DocFlags','version':manifest_version,
              'description':'Check static CLI documentation and version-migration compatibility without running examples.',
              'author':{'name':'KronossAi','url':'https://github.com/KronossAi'},
              'repository':{'type':'git','url':'https://github.com/KronossAi/docflags'},
              'homepage':'https://github.com/KronossAi/docflags','license':'MIT',
              'server':{'type':'uv','entry_point':'src/docflags_mcp.py','mcp_config':{'command':'uv','args':['run','--directory','${__dirname}','src/docflags_mcp.py']}},
              'compatibility':{'platforms':['darwin','linux','win32'],'runtimes':{'python':BUNDLE_PYTHON}},
              'tools':[{'name':name,'description':TOOLS[name]} for name in registered],
              'keywords':['developer-tools','documentation','cli','lint','migration']}
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    (out/'pyproject.toml').write_text(bundle_project(version),encoding='utf-8',newline='\n')
    (out/'.mcpbignore').write_text('.venv/\n__pycache__/\n*.pyc\nuv.lock\n',encoding='utf-8')
    evidence={'version':version,'wheel':wheel.name,'wheel_sha256':hashlib.sha256(wheel.read_bytes()).hexdigest(),'modules':{name:hashlib.sha256((src/name).read_bytes()).hexdigest() for name in modules}}
    (out/'bundle-provenance.json').write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    return evidence


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--wheel',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);args=p.parse_args(argv)
    try:
        data=stage_bundle(args.wheel,args.output_dir);print(f"Staged {data['version']}, {len(data['modules'])} modules, wheel SHA-256 {data['wheel_sha256']}")
    except (OSError,ValueError,zipfile.BadZipFile) as err:
        print(f'docflags MCPB: {err}',file=sys.stderr);return 1
    return 0

if __name__=='__main__':raise SystemExit(main())

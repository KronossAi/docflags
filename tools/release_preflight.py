"""Fail closed on mismatched DocFlags release metadata and artifact bytes."""
import argparse
import ast
from email.parser import BytesParser
import hashlib
import json
from pathlib import Path, PurePosixPath
import xml.etree.ElementTree as ET
import re
import sys
import tarfile
import zipfile


def require(condition,message):
    if not condition:raise ValueError(message)


def sha(data):return hashlib.sha256(data).hexdigest()


def version_literal(path):
    tree=ast.parse(path.read_text(encoding='utf-8'))
    for node in tree.body:
        if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='__version__' for t in node.targets):return ast.literal_eval(node.value)
    raise ValueError('missing __version__ in docflags.py')


def project_version(path):
    text=path.read_text(encoding='utf-8');m=re.search(r'^\[project\]\s*$(.*?)(?=^\[|\Z)',text,re.M|re.S)
    require(m is not None,'missing [project] metadata');v=re.search(r'^version\s*=\s*"([^"]+)"',m.group(1),re.M);require(v is not None,'missing project version');return v.group(1)


def check_readme_version(readme, version, *, development):
    titles = re.findall(r"^> \*\*(?:Version|Release) ([^\s:*]+):?\*\*(?:[ \t]|$)", readme, re.M)
    pins = re.findall(r"^python -m pip install --only-binary=:all: docflags==([^\s]+)[ \t]*$",
                      readme, re.M)
    notice = "This development checkout" in readme
    if development:
        require(notice, "development README notice missing")
        require(len(pins) == 1 and re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", pins[0]),
                "development README needs one stable installation pin")
        installed = tuple(map(int, pins[0].split(".")))
        candidate = tuple(map(int, version.partition(".dev")[0].split(".")))
        require(installed <= candidate, "development README installation pin is ahead of the candidate")
        require(len(titles) <= 1 and all(title in (pins[0], version) for title in titles),
                "development README release title mismatch")
    else:
        require(not notice, "remove development-only README notice")
        require(titles == [version], f"README release title must identify {version}")
        require(pins == [version], f"README installation pin must identify {version}")


def expected_sdist_paths(root):
    paths={'MANIFEST.in','pyproject.toml','LICENSE','README.md','README.pypi.md','CHANGELOG.md','CONTRIBUTING.md','SECURITY.md','BENCHMARK.md','action.sh','action.yml','.pre-commit-hooks.yaml','server.json','integrations/vscode/LICENSE','integrations/vscode/.vscodeignore','integrations/vscode/icon.png','docs/playground-config.json','docs/playground-deployment.json'}
    paths.update(p.name for p in root.glob('docflags*.py'))
    paths.update(rel for rel in ('plugin.json','.claude-plugin/plugin.json','.claude-plugin/marketplace.json',
        '.claude-plugin/icon.png','.agents/plugins/marketplace.json','assets/docflags-icon.svg','assets/docflags-hero.svg','assets/docflags-social-preview.png','glama.json','tests/vscode-host/bin/docflags')
        if (root/rel).is_file())
    formats={
        'fixtures':{'.md','.mdx','.rst','.adoc','.asciidoc','.txt','.json'},
        'docs':{'.md','.mdx','.rst','.adoc','.html','.mjs','.css','.txt','.xml','.sh','.yml','.yaml'},
        'integrations':{'.js','.json','.md','.yml','.yaml'},
        'tests':{'.py','.mjs','.cjs','.js','.md','.mdx','.rst','.adoc','.json','.sh','.txt'},
        'tools':{'.py','.sh'},'.github/workflows':{'.yml','.yaml'},'.github/ISSUE_TEMPLATE':{'.yml','.yaml'},'.github/releases':{'.md'},
        'skills':{'.md'},'mega-linter-plugin-docflags':{'.md','.yml','.yaml','.py','.sh'},
        'examples/linter-comparison':{'.md','.json','.py','.mjs'},
    }
    for folder,suffixes in formats.items():
        for path in (root/folder).rglob('*'):
            if not path.is_file() or path.suffix not in suffixes:continue
            rel=path.relative_to(root)
            if any(part in {'__pycache__','.venv','node_modules','.pytest_cache','build','dist'} for part in rel.parts):continue
            if folder=='docs' and len(rel.parts)>1 and rel.parts[1]=='assets':continue
            paths.add(rel.as_posix())
    return sorted(paths)


def preflight(root,version,*,development=False,wheel=None,sdist=None,playground=None,mcpb=None,vsix=None,complete=False):
    root=Path(root);require(re.fullmatch(r'\d+\.\d+\.\d+(?:\.dev\d+)?' if development else r'\d+\.\d+\.\d+',version),'version must be exact; use --development for a dev candidate')
    require(version_literal(root/'docflags.py')==version,'CLI version mismatch')
    require(project_version(root/'pyproject.toml')==version,'project version mismatch')
    readme=(root/'README.md').read_text(encoding='utf-8');changelog=(root/'CHANGELOG.md').read_text(encoding='utf-8');require('mcp-name: io.github.KronossAi/docflags' in readme,'MCP ownership marker missing')
    registry=json.loads((root/'server.json').read_text(encoding='utf-8'));rv=registry['version']
    require(registry['name']=='io.github.KronossAi/docflags','MCP registry namespace mismatch')
    require(len(registry['packages'])==1,'MCP registry package count mismatch');pkg=registry['packages'][0]
    require(pkg['registryType']=='pypi' and pkg['identifier']=='docflags' and pkg['version']==rv and pkg['transport']['type']=='stdio' and pkg['runtimeHint']=='uvx','MCP package metadata mismatch')
    require(any(x.get('name')=='--from' and x.get('value')==f'docflags[mcp]=={rv}' for x in pkg.get('runtimeArguments',[])),'MCP runtime pin mismatch')
    require(any(x.get('value')=='--mcp' for x in pkg.get('packageArguments',[])),'MCP launch argument missing')
    if development:
        require(len(re.findall(r'^## Unreleased[ \t]*$', changelog, re.M)) == 1,
                'development changelog must have one Unreleased section')
        require(re.fullmatch(r'\d+\.\d+\.\d+',rv),'draft registry metadata must use an exact intended release version')
    else:
        require(rv==version,'MCP registry release version mismatch')
        require(len(re.findall(rf'^## {re.escape(version)}[ \t]*$', changelog, re.M)) == 1,
                'release changelog must have one exact version section')
        require(not re.search(r'^## Unreleased[ \t]*$', changelog, re.M),
                'remove Unreleased changelog section for a stable candidate')
    check_readme_version(readme, version, development=development)
    for rel in ('plugin.json','.claude-plugin/plugin.json'):
        manifest=json.loads((root/rel).read_text(encoding='utf-8'))
        require(manifest['name']=='docflags' and manifest['version']==rv,f'{rel} version mismatch')
    marketplace=json.loads((root/'.claude-plugin/marketplace.json').read_text(encoding='utf-8'))
    require(len(marketplace['plugins'])==1 and marketplace['plugins'][0]['name']=='docflags' and
        marketplace['plugins'][0]['version']==rv,'Claude marketplace version mismatch')
    skill=(root/'skills/docflags/SKILL.md').read_text(encoding='utf-8')
    require(re.search(r'^  version: "'+re.escape(rv)+r'"$',skill,re.M) is not None,'agent skill version mismatch')
    if str(root.resolve()) not in sys.path:sys.path.insert(0,str(root.resolve()))
    from tools.render_pypi_readme import render as render_pypi_readme
    require((root/'README.pypi.md').is_file() and (root/'README.pypi.md').read_text(encoding='utf-8')==render_pypi_readme(root),'PyPI presentation is stale')
    results={'version':version,'registry_version':rv,'development':development,'registry_metadata_is_draft':development,'metadata':'verified'}
    require(not complete or all([wheel,sdist,playground,mcpb,vsix]),'complete preflight requires all five artifacts')
    wheel_hash=None;modules={}
    if wheel:
        wheel=Path(wheel);require(wheel.name==f'docflags-{version}-py3-none-any.whl','wheel filename mismatch');wheel_hash=sha(wheel.read_bytes())
        with zipfile.ZipFile(wheel) as z:
            entries=z.namelist();require(len(entries)==len(set(entries)),'duplicate wheel members')
            info=BytesParser().parsebytes(z.read(f'docflags-{version}.dist-info/METADATA'));require(info['Name']=='docflags' and info['Version']==version,'wheel metadata mismatch')
            require('mcp-name: io.github.KronossAi/docflags' in info.get_payload(),'wheel ownership marker missing')
            for path in root.glob('docflags*.py'):
                require(path.name in entries and z.read(path.name)==path.read_bytes(),f'wheel source mismatch: {path.name}');modules[path.name]=sha(path.read_bytes())
            distinfo=f'docflags-{version}.dist-info/'
            permitted=set(modules)|{distinfo+n for n in ('METADATA','WHEEL','entry_points.txt','top_level.txt','RECORD','licenses/LICENSE')}
            require(set(entries)==permitted,'unexpected or missing wheel distribution members')
            require(z.read(distinfo+'licenses/LICENSE')==(root/'LICENSE').read_bytes(),'wheel license mismatch')
        results['wheel_sha256']=wheel_hash
    if sdist:
        if __package__:
            from .sdist_modes import check_modes
        else:
            from sdist_modes import check_modes
        sdist=Path(sdist);require(sdist.name==f'docflags-{version}.tar.gz','sdist filename mismatch')
        with tarfile.open(sdist,'r:gz') as t:
            prefix=f'docflags-{version}/';names=t.getnames();require(len(names)==len(set(names)),'duplicate sdist members');require(all((n==prefix.rstrip('/') or n.startswith(prefix)) and '..' not in PurePosixPath(n).parts and not PurePosixPath(n).is_absolute() for n in names),'unexpected sdist root');require(all(m.isfile() or m.isdir() for m in t.getmembers()),'sdist contains unsupported member types')
            info=BytesParser().parsebytes(t.extractfile(prefix+'PKG-INFO').read());require(info['Name']=='docflags' and info['Version']==version,'sdist metadata mismatch')
            check_modes(t,prefix)
            for rel in expected_sdist_paths(root):
                require(prefix+rel in names,f'sdist missing {rel}')
                require(t.extractfile(prefix+rel).read()==(root/rel).read_bytes(),f'sdist source mismatch: {rel}')
        results['sdist_sha256']=sha(sdist.read_bytes())
    if playground:
        require(wheel_hash is not None,'playground verification requires wheel');p=Path(playground);config=json.loads(p.read_text(encoding='utf-8'))
        require(config.get('schema')==1 and config.get('version')==version and config.get('sha256')==wheel_hash,'playground config engine mismatch')
        marker=p.with_name('playground-deployment.json')
        require(marker.is_file(),'playground deployment marker missing')
        require(json.loads(marker.read_text(encoding='utf-8'))=={'version':version,'sha256':wheel_hash},
                'playground deployment marker mismatch')
        expected=f'./assets/docflags-{version}-py3-none-any.whl';require(config.get('wheel')==expected,'playground must refer to exact same-origin wheel')
        require(sha((p.parent/expected).read_bytes())==wheel_hash,'playground wheel bytes mismatch');results['playground']='verified'
    if mcpb:
        from tools.build_mcpb import BUNDLE_PYTHON, bundle_project
        require(wheel_hash is not None,'MCPB verification requires wheel')
        with zipfile.ZipFile(mcpb) as z:
            names = z.namelist()
            required = {'manifest.json','pyproject.toml','LICENSE','bundle-provenance.json'}|{'src/'+n for n in modules}
            missing = required - set(names)
            require(not missing, f"MCPB missing required files: {', '.join(sorted(missing))}")
            require(len(names) == len(set(names)) and set(names) <= required | {'.mcpbignore'},
                    'MCPB includes unexpected files')
            require(z.read('LICENSE') == (root/'LICENSE').read_bytes(), 'MCPB license mismatch')
            project = z.read('pyproject.toml').decode('utf-8').replace('\r\n', '\n')
            require(project == bundle_project(version), 'MCPB project metadata mismatch')
            manifest=json.loads(z.read('manifest.json'));evidence=json.loads(z.read('bundle-provenance.json'))
            require(manifest['name']=='docflags' and manifest['version']==version.replace('.dev','-dev.') and manifest['server']['type']=='uv','MCPB manifest mismatch')
            require(manifest['compatibility']['runtimes']['python'] == BUNDLE_PYTHON, 'MCPB Python compatibility mismatch')
            require(manifest['server']['entry_point']=='src/docflags_mcp.py' and manifest['server']['mcp_config']=={'command':'uv','args':['run','--directory','${__dirname}','src/docflags_mcp.py']},'MCPB launch configuration mismatch')
            require({t['name'] for t in manifest['tools']}=={'lint_markdown','list_presets','lint_markdown_with_presets','compare_cli_versions','lint_document_with_presets','review_deprecated_options','suggest_presets_from_metadata','audit_document_targets'},'MCPB tool inventory mismatch')
            require(evidence['wheel_sha256']==wheel_hash and evidence['version']==version and evidence['modules']==modules,'MCPB wheel provenance mismatch')
            require(all(sha(z.read('src/'+name))==digest for name,digest in modules.items()),'MCPB source bytes mismatch')
        results['mcpb_sha256']=sha(Path(mcpb).read_bytes())
    if vsix:
        expected=json.loads((root/'integrations/vscode/package.json').read_text(encoding='utf-8'))
        with zipfile.ZipFile(vsix) as z:
            meta=json.loads(z.read('extension/package.json'));require(meta['publisher']=='kronossai' and meta['name']=='docflags' and meta['version']==expected['version'],'VSIX manifest mismatch')
            identity=ET.fromstring(z.read('extension.vsixmanifest')).find('.//{*}Identity');require(identity is not None and identity.attrib.get('Id')=='docflags' and identity.attrib.get('Publisher')=='kronossai' and identity.attrib.get('Version')==expected['version'],'VSIX identity mismatch')
            module_root=root/'integrations/vscode'
            runtime_modules={f'extension/{p.name}':p for p in module_root.glob('*.js') if not p.name.endswith('.test.js')}
            packaged_modules={name for name in z.namelist() if name.startswith('extension/') and name.endswith('.js')}
            require(packaged_modules==set(runtime_modules),'VSIX implementation module inventory mismatch')
            require(all(z.read(name)==p.read_bytes() for name,p in runtime_modules.items()),'VSIX implementation mismatch')
        results['vsix_version']=expected['version'];results['vsix_sha256']=sha(Path(vsix).read_bytes())
    return results


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=Path('.'));p.add_argument('--version',required=True);p.add_argument('--development',action='store_true');p.add_argument('--complete',action='store_true')
    for name in ('wheel','sdist','playground','mcpb','vsix'):p.add_argument('--'+name,type=Path)
    args=p.parse_args(argv)
    try:print(json.dumps(preflight(**vars(args)),indent=2))
    except (OSError,ValueError,KeyError,TypeError,zipfile.BadZipFile,tarfile.TarError) as err:
        print(f'release preflight: {err}',file=sys.stderr);return 1
    return 0

if __name__=='__main__':raise SystemExit(main())

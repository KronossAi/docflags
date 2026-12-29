import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest
import zipfile
from docflags import __version__
from tools.build_mcpb import stage_bundle
from tools.release_preflight import preflight, expected_sdist_paths

ROOT=Path(__file__).resolve().parents[1]
DEVELOPMENT='This development checkout' in (ROOT/'README.md').read_text(encoding='utf-8')
class ReleasePreflightTests(unittest.TestCase):
    def test_current_source_metadata_and_required_artifacts(self):
        dev=DEVELOPMENT;r=preflight(ROOT,__version__,development=dev)
        self.assertEqual(r['metadata'],'verified')
        if dev:
            self.assertTrue(r['registry_metadata_is_draft'])
            with self.assertRaises(ValueError):preflight(ROOT,__version__,development=False)
        with self.assertRaisesRegex(ValueError,'five artifacts'):
            preflight(ROOT,__version__,development=dev,complete=True)
        paths=expected_sdist_paths(ROOT)
        for path in ('tools/release_preflight.py','tools/smoke_agent_skill.sh','skills/docflags/SKILL.md',
                     'plugin.json','.claude-plugin/icon.png','assets/docflags-icon.svg',
                     'mega-linter-plugin-docflags/docflags.megalinter-descriptor.yml',
                     'examples/linter-comparison/run-comparison.py','examples/linter-comparison/check-markdown.mjs',
                     'tests/vscode-host/run-ci.sh',
                     'tests/vscode-host/bin/docflags','tests/vscode-host/workspace/help.txt',
                     'docs/integrations/gitlab/preproduction-job.sh','docs/integrations/gitlab/templates/docflags.yml',
                     '.github/ISSUE_TEMPLATE/pilot.yml','tools/pilot_candidate.py','fixtures/pilot/targets-good.md'):
            self.assertIn(path,paths)
    def test_registry_runtime_pin_mismatch(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work)
            for name in ('docflags.py','pyproject.toml','README.md','CHANGELOG.md','server.json'):shutil.copyfile(ROOT/name,root/name)
            p=root/'server.json';m=json.loads(p.read_text());m['packages'][0]['runtimeArguments'][0]['value']='docflags[mcp]==999.999.999';p.write_text(json.dumps(m))
            with self.assertRaisesRegex(ValueError,'runtime pin mismatch'):
                preflight(root,__version__,development=DEVELOPMENT)
    def test_agent_plugin_version_mismatch(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work)
            for name in ('docflags.py','pyproject.toml','README.md','CHANGELOG.md','server.json','plugin.json'):
                shutil.copyfile(ROOT/name,root/name)
            p=root/'plugin.json';m=json.loads(p.read_text());m['version']='999.999.999';p.write_text(json.dumps(m))
            with self.assertRaisesRegex(ValueError,'plugin.json version mismatch'):
                preflight(root,__version__,development=DEVELOPMENT)
    def test_vsix_runtime_modules_are_verified_as_a_complete_inventory(self):
        with tempfile.TemporaryDirectory() as work:
            vsix=Path(work)/'candidate.vsix'
            module_root=ROOT/'integrations/vscode'
            manifest=json.loads((module_root/'package.json').read_text())
            identity=f'<PackageManifest><Metadata><Identity Id="docflags" Publisher="kronossai" Version="{manifest["version"]}"/></Metadata></PackageManifest>'
            def package(files):
                with zipfile.ZipFile(vsix,'w') as archive:
                    archive.writestr('extension/package.json',json.dumps(manifest))
                    archive.writestr('extension.vsixmanifest',identity)
                    for name,data in files.items():archive.writestr('extension/'+name,data)
            modules={p.name:p.read_bytes() for p in module_root.glob('*.js') if not p.name.endswith('.test.js')}
            self.assertIn('suggestions.js',modules)
            package(modules)
            self.assertEqual(preflight(ROOT,__version__,development=DEVELOPMENT,vsix=vsix)['vsix_version'],manifest['version'])
            package({k:v for k,v in modules.items() if k!='suggestions.js'})
            with self.assertRaisesRegex(ValueError,'module inventory mismatch'):
                preflight(ROOT,__version__,development=DEVELOPMENT,vsix=vsix)
            package({**modules,'suggestions.js':b'changed'})
            with self.assertRaisesRegex(ValueError,'VSIX implementation mismatch'):
                preflight(ROOT,__version__,development=DEVELOPMENT,vsix=vsix)
    def test_missing_wheel_source_rejected_and_generated_site_wheel_excluded(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work);wheel=root/f'docflags-{__version__}-py3-none-any.whl'
            with zipfile.ZipFile(wheel,'w') as archive:
                archive.writestr(f'docflags-{__version__}.dist-info/METADATA',f'Name: docflags\nVersion: {__version__}\n\nmcp-name: io.github.KronossAi/docflags\n')
            with self.assertRaisesRegex(ValueError,'wheel source mismatch'):
                preflight(ROOT,__version__,development=DEVELOPMENT,wheel=wheel)
            (root/'docs/assets').mkdir(parents=True);(root/'docs/assets/example.md').write_text('generated');(root/'docs/guide.md').write_text('source')
            self.assertIn('docs/guide.md',expected_sdist_paths(root));self.assertNotIn('docs/assets/example.md',expected_sdist_paths(root))

    def test_playground_marker_and_served_wheel_must_match_the_reviewed_wheel(self):
        with tempfile.TemporaryDirectory() as work:
            preview=Path(work)
            wheel=preview/f'docflags-{__version__}-py3-none-any.whl'
            dist=f'docflags-{__version__}.dist-info/'
            with zipfile.ZipFile(wheel,'w') as archive:
                for module in ROOT.glob('docflags*.py'):
                    archive.write(module,module.name)
                archive.writestr(dist+'METADATA',f'Name: docflags\nVersion: {__version__}\n\nmcp-name: io.github.KronossAi/docflags\n')
                archive.write(ROOT/'LICENSE',dist+'licenses/LICENSE')
                for name in ('WHEEL','entry_points.txt','top_level.txt','RECORD'):
                    archive.writestr(dist+name,b'')
            identity={'version':__version__,'sha256':hashlib.sha256(wheel.read_bytes()).hexdigest()}
            asset=preview/'assets'/wheel.name;asset.parent.mkdir();shutil.copyfile(wheel,asset)
            config=preview/'playground-config.json';marker=preview/'playground-deployment.json'
            config.write_text(json.dumps({'schema':1,'wheel':'./assets/'+wheel.name,**identity}))
            kwargs={'development':DEVELOPMENT,'wheel':wheel,'playground':config}
            marker.write_text(json.dumps(identity))
            self.assertEqual(preflight(ROOT,__version__,**kwargs)['playground'],'verified')
            for change in ({'version':'0.0.0'},{'sha256':'0'*64}):
                with self.subTest(change=change):
                    marker.write_text(json.dumps({**identity,**change}))
                    with self.assertRaisesRegex(ValueError,'playground deployment marker mismatch'):
                        preflight(ROOT,__version__,**kwargs)
            marker.unlink()
            with self.assertRaisesRegex(ValueError,'playground deployment marker missing'):
                preflight(ROOT,__version__,**kwargs)
            marker.write_text(json.dumps(identity))
            asset.write_bytes(b'wrong wheel')
            with self.assertRaisesRegex(ValueError,'playground wheel bytes mismatch'):
                preflight(ROOT,__version__,**kwargs)

    def test_packed_mcpb_requires_unmodified_project_license_and_source(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            version = __version__
            wheel = root / f'docflags-{version}-py3-none-any.whl'
            dist = f'docflags-{version}.dist-info/'
            with zipfile.ZipFile(wheel, 'w') as archive:
                for module in ROOT.glob('docflags*.py'):
                    archive.write(module, module.name)
                archive.writestr(dist+'METADATA', f'Name: docflags\nVersion: {version}\n\nmcp-name: io.github.KronossAi/docflags\n')
                archive.write(ROOT/'LICENSE', dist+'licenses/LICENSE')
                for name in ('WHEEL', 'entry_points.txt', 'top_level.txt', 'RECORD'):
                    archive.writestr(dist+name, b'')
            stage = root/'stage'
            stage_bundle(wheel, stage)
            files = {path.relative_to(stage).as_posix(): path.read_bytes()
                     for path in stage.rglob('*') if path.is_file() and path.name != '.mcpbignore'}
            bundle = root/'candidate.mcpb'

            def pack(entries):
                with zipfile.ZipFile(bundle, 'w') as archive:
                    for name, data in entries.items():
                        archive.writestr(name, data)

            pack(files)
            self.assertIn('mcpb_sha256', preflight(ROOT, version, development=DEVELOPMENT, wheel=wheel, mcpb=bundle))
            for name in ('pyproject.toml', 'LICENSE', 'src/docflags.py'):
                with self.subTest(missing=name):
                    pack({key: value for key, value in files.items() if key != name})
                    with self.assertRaisesRegex(ValueError, 'missing required files'):
                        preflight(ROOT, version, development=DEVELOPMENT, wheel=wheel, mcpb=bundle)
            project = files['pyproject.toml']
            for key, replacement in ((b'mcp==1.30.0', b'mcp==1.30.1'),
                                     (b'>=3.10', b'>=3.9'),
                                     (f'version = "{version}"'.encode(), b'version = "99.0.0"')):
                with self.subTest(changed=key):
                    self.assertIn(key, project)
                    pack({**files, 'pyproject.toml': project.replace(key, replacement)})
                    with self.assertRaisesRegex(ValueError, 'MCPB project metadata mismatch'):
                        preflight(ROOT, version, development=DEVELOPMENT, wheel=wheel, mcpb=bundle)
            pack({**files, 'LICENSE': b'Modified license'})
            with self.assertRaisesRegex(ValueError, 'MCPB license mismatch'):
                preflight(ROOT, version, development=DEVELOPMENT, wheel=wheel, mcpb=bundle)

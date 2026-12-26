import json
from pathlib import Path
import shutil
import tempfile
import unittest
import zipfile
from docflags import __version__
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
                     'examples/linter-comparison/run-comparison.py','tests/vscode-host/run-ci.sh',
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

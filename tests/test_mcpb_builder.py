import json, tempfile, unittest, zipfile, hashlib
from pathlib import Path
from tools.build_mcpb import stage_bundle,TOOLS,declared_tools

class MCPBBuilderTests(unittest.TestCase):
    def wheel(self,root,name='docflags-1.3.0.dev0-py3-none-any.whl'):
        wheel=root/name;prefix='docflags-1.3.0.dev0.dist-info/'
        with zipfile.ZipFile(wheel,'w') as archive:
            archive.writestr(prefix+'METADATA','Name: docflags\nVersion: 1.3.0.dev0\n')
            archive.writestr(prefix+'licenses/LICENSE','MIT license')
            for module in ('docflags.py','docflags_mcp.py','docflags_presets.py'):archive.writestr(module, ('def create_server():\n    for tool in ('+', '.join(TOOLS)+',):\n        server.add_tool(tool)\n') if module=='docflags_mcp.py' else '# test source\n')
            archive.writestr('../outside','never extract this')
        return wheel
    def test_exact_source_bundle_and_semver_mapping(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work);wheel=self.wheel(root);out=root/'bundle';data=stage_bundle(wheel,out)
            self.assertEqual(data['wheel_sha256'],hashlib.sha256(wheel.read_bytes()).hexdigest());self.assertEqual(len(data['modules']),3)
            manifest=json.loads((out/'manifest.json').read_text());self.assertEqual(manifest['version'],'1.3.0-dev.0');self.assertEqual(manifest['server']['type'],'uv')
            self.assertEqual({x['name'] for x in manifest['tools']},set(TOOLS))
            self.assertFalse((root/'outside').exists());self.assertFalse((out/'outside').exists())
            self.assertIn('mcp==1.30.0',(out/'pyproject.toml').read_text())
            with self.assertRaisesRegex(ValueError,'empty'):stage_bundle(wheel,out)
    def test_wheel_name_must_match_metadata(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work);wheel=self.wheel(root,'unrelated.whl')
            with self.assertRaisesRegex(ValueError,'filename'):stage_bundle(wheel,root/'bundle')

    def test_literal_inventory_is_derived_from_exact_module_not_assumed(self):
        self.assertEqual(declared_tools(b'def create_server():\n    for tool in (lint_markdown, list_presets):\n        server.add_tool(tool)\n'),['lint_markdown','list_presets'])
        for source in (b'def create_server():\n    for tool in dynamic(): pass\n', b'def create_server():\n    for tool in (unknown_tool,): pass\n', b'pass'):
            with self.assertRaises(ValueError):declared_tools(source)

    def test_expanded_source_budget_has_per_member_and_total_limits(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work)
            for count,size,valid in [(3,1536*1024,True),(1,2*1024*1024+1,False),(5,1800*1024,False)]:
                wheel=self.wheel(root)
                with zipfile.ZipFile(wheel,'a',compression=zipfile.ZIP_DEFLATED) as z:
                    for i in range(count):z.writestr(f'docflags_extra_{i}.py',b'#'*size)
                if valid:stage_bundle(wheel,root/f'bundle-{count}')
                else:
                    with self.assertRaisesRegex(ValueError,'bundle limit'):stage_bundle(wheel,root/f'bundle-{count}')

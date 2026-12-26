import json
from pathlib import Path
import tempfile
import unittest

from docflags import source_lint
from docflags_onboarding import merge_presets
from docflags_presets import load_preset
from docflags_report import catalog_scope, inspect_document
from docflags_target_audit import audit_targets
from tools.replay_gh_enum_contracts import cases

META=json.loads((Path(__file__).parent.parent/'fixtures/presets/gh-enum-contracts.json').read_text())


class GhEnumTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.specs=load_preset('gh-2.108.0')

    def test_pinned_oracle_cases(self):
        accepted=rejected=0
        for command,option,valid in cases(META):
            with self.subTest(command=command,option=option):
                found,n=source_lint('```bash\n'+command+' '+option+' --help\n```',self.specs,shell_mode='structured',strict_options=True)
                self.assertEqual(n,1)
                if valid:accepted+=1;self.assertEqual(found,[])
                else:
                    rejected+=1;self.assertEqual(len(found),1);self.assertEqual(found[0]['kind'],'invalid-option-value')
        self.assertEqual((accepted,rejected),(52,16))

    def test_scope_and_explicit_version(self):
        doc='```bash\ngh pr list --state merged\ngh issue list --state merged\ngh pr list --state OPEN\n```'
        self.assertEqual([(x['line'],x['flag']) for x in source_lint(doc,self.specs,shell_mode='structured',strict_options=True)[0]],[(3,'--state')])
        older=load_preset('gh-2.46.0');self.assertFalse(any(hasattr(f,'enum_contract') for f in older.values()))
        self.assertFalse(any(x.get('kind')=='invalid-option-value' for x in source_lint(doc,older,shell_mode='structured',strict_options=True)[0]))
        merged=merge_presets(['gh-2.108.0','uv-0.13.15'],load_preset)
        self.assertEqual(source_lint(doc,self.specs,shell_mode='structured',strict_options=True),source_lint(doc,merged,shell_mode='structured',strict_options=True))
        clean=load_preset('gh-2.108.0');before=catalog_scope(clean,'structured')['digest']
        clean[('gh','pr','list')].enum_contract['choices']['--state'].append('additional')
        self.assertNotEqual(catalog_scope(clean,'structured')['digest'],before)
        self.assertEqual(catalog_scope(self.specs,'structured')['digest'],before)

    def test_abstain_privacy_locations_and_non_strict(self):
        doc='''```bash
gh pr list --state "$TOKEN"
gh pr list --state '<state>'
gh pr list -- --state invalid
gh pr list unknown --state invalid
gh pr list --hostname unknown --state invalid
gh pr list --state --limit 5
gh issue list -sPRIVATE_TEST_VALUE
gh pr -R demo/example list --state=PRIVATE_TEST_VALUE
```
```powershell
gh issue list --state merged
```
'''
        report=inspect_document(doc,self.specs,shell_mode='structured',strict_options=True,quoted_variables=True)
        choices=[x for x in report['findings'] if x.get('kind')=='invalid-option-value']
        self.assertEqual([(x['line'],x['flag']) for x in choices],[(8,'-s'),(9,'--state')])
        self.assertEqual(choices[0]['end_column']-choices[0]['column'],2)
        self.assertNotIn('PRIVATE_TEST_VALUE',json.dumps(report))
        self.assertFalse(any(x.get('kind')=='invalid-option-value' for x in source_lint(doc,self.specs,shell_mode='structured',quoted_variables=True)[0]))
        self.assertEqual(source_lint('```bash\ngh issue list [--state state]\n```',self.specs,shell_mode='usage',strict_options=True)[0],[])

    def test_targeted_audit_retains_posix_qualification(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'README.md').write_text('''<!-- docflags:target gh=2.108.0 -->
```bash
gh issue list --state merged
gh pr list --state merged
```
```powershell
gh issue list --state merged
```
<!-- docflags:target gh=2.46.0 -->
```bash
gh pr list --state invalid
```
''')
            report=audit_targets(root,strict_options=True)
            self.assertEqual([(x['line'],x['kind'],x['target_version']) for x in report['findings']],[(3,'invalid-option-value','2.108.0')])

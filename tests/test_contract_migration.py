import argparse
from contextlib import redirect_stderr,redirect_stdout
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from docflags_source_catalog import analyze
from docflags import normalize_catalog
from docflags_presets import load_preset
from docflags_migration import compare_catalogs,migration_lint

SOURCE='''import argparse as ap
def main(argv=None):
    p=ap.ArgumentParser(allow_abbrev=False)
    p.add_argument("--mode","-m",choices=CHOICES)
    p.add_argument("--limit",type=TYPE)
    p.add_argument("--token")
    return p.parse_args(argv)
'''

def native(args,choices,kind):
    p=argparse.ArgumentParser(allow_abbrev=False);p.add_argument('--mode','-m',choices=choices);p.add_argument('--limit',type=kind);p.add_argument('--token')
    with redirect_stderr(StringIO()),redirect_stdout(StringIO()):
        try:p.parse_args(args)
        except SystemExit as exc:return exc.code
    return 0

class ContractMigration(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.root=Path(temp.name)
    def specs(self,name,source):
        root=self.root/name;root.mkdir();(root/'setup.cfg').write_text('[options.entry_points]\nconsole_scripts =\n  demo = cli:main\n');(root/'cli.py').write_text(source)
        _,c=analyze(root);p=root/'catalog.json';p.write_text(json.dumps(c));return normalize_catalog(p)

    def test_native_versioned_contract_regressions_and_gaps(self):
        old=self.specs('v1',SOURCE.replace('CHOICES','["legacy","common"]').replace('TYPE','float'))
        new=self.specs('v2',SOURCE.replace('CHOICES','["common","new"]').replace('TYPE','int'))
        comparison=compare_catalogs(old,new)
        self.assertEqual(comparison['change_counts'],{'value-contract-changed':1,'value-type-changed':1});self.assertEqual(comparison['contract_evidence_gaps'],[])
        choices1=['legacy','common'];choices2=['common','new']
        cases=[(['-m','legacy'],0,2),(['--mode','common'],0,0),(['--mode','new'],2,0),(['--limit','1.5'],0,2),(['--limit','2'],0,0)]
        for args,a,b in cases:
            with self.subTest(args=args):self.assertEqual((native(args,choices1,float),native(args,choices2,int)),(a,b))
        text='```bash\ndemo -m legacy --token PRIVATE_SENTINEL\ndemo --mode common\ndemo --mode new\ndemo --limit 1.5\ndemo --limit 2\ndemo --mode "$M"\ndemo --mode legacy --help\n```\n```powershell\ndemo --mode legacy\n```\n'
        result=migration_lint(text,old,new,quoted_variables=True)
        self.assertEqual([(x['line'],x['option'],x['kind']) for x in result['findings']],[(2,'-m','value-contract-rejected-in-target'),(5,'--limit','value-contract-rejected-in-target')]);self.assertNotIn('PRIVATE_SENTINEL',json.dumps(result));self.assertNotIn('1.5',json.dumps(result))
        third=self.specs('v3',SOURCE.replace('choices=CHOICES','').replace('TYPE','float'))
        diff=compare_catalogs(old,third);self.assertEqual(diff['changes'],[]);self.assertEqual(diff['contract_evidence_gaps'][0]['kind'],'source-only-value-proof')
        self.assertEqual(migration_lint('```bash\ndemo -m legacy\n```',old,third)['findings'],[])

    def test_real_gh_one_sided_proof_is_not_change(self):
        old=load_preset('gh-2.46.0');new=load_preset('gh-2.108.0');diff=compare_catalogs(old,new)
        self.assertTrue(any(x['command']=='gh pr list' and x['option']=='--state' and x['kind']=='target-only-value-proof' for x in diff['contract_evidence_gaps']))
        self.assertFalse(any(x['kind'].startswith('value-') for x in diff['changes']))

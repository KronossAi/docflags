import hashlib,json,tempfile,unittest,importlib.util
from pathlib import Path
from unittest.mock import patch
from tools.evaluate_heldout import label_cases,evaluate_native
from tools.fetch_heldout import fetch

ROOT=Path(__file__).resolve().parents[1]/'fixtures'/'benchmark'
def read(name):return json.loads((ROOT/name).read_text())

class HeldoutBenchmarkTests(unittest.TestCase):
    def test_selection_disjoint_reconciles_every_preselected_path(self):
        previous=read('public-docs-manifest.json');held=read('heldout-public-docs-manifest.json');selection=read('heldout-selection.json')
        self.assertFalse({x['repo'].lower() for x in previous['sources']}&{x['repo'].lower() for x in held['sources']})
        selected={(repo,p) for repo,paths in selection['sources'].items() for p in paths}
        self.assertEqual(selected,{(x['repo'],x['path']) for x in held['sources']+held['excluded']})
        self.assertEqual(len(selected),46);self.assertEqual(len(held['sources']),31);self.assertEqual(len(held['excluded']),15)
        plan_bytes=(ROOT/'native-heldout-plan.json').read_bytes();labels=read('native-heldout-labels.json')
        self.assertEqual(labels['plan_sha256'],hashlib.sha256(plan_bytes).hexdigest())
        cases=label_cases(json.loads(plan_bytes),labels);self.assertEqual(len(cases),70)
        self.assertEqual(sum(r['label']=='valid' for r in cases),27);self.assertEqual(sum(r['label']=='invalid' for r in cases),26)
        self.assertEqual(sum(r['label']=='ambiguous' for r in cases),17)

    @unittest.skipUnless(importlib.util.find_spec("yaml"), "optional workflow parser not installed")
    def test_candidate_native_scores_do_not_regress(self):
        result=evaluate_native(read('native-heldout-plan.json'),read('native-heldout-labels.json'))
        m=result['metrics'];self.assertEqual(m['true_positive_controls'],26);self.assertEqual(m['valid_clean_checked'],27)
        self.assertEqual(m['false_positive_findings'],0);self.assertEqual(m['missed_invalid_controls'],0)
        self.assertEqual(m['confirmed_coverage_percent'],100.0)
        self.assertTrue(all(not row['flags'] and row['checked']==0 for row in result['cases'] if row['family']=='ambiguous-control'))

    def test_optional_workflow_parser_absence_is_explicit(self):
        with patch("tools.evaluate_heldout.importlib.util.find_spec",return_value=None):
            r=evaluate_native(read("native-heldout-plan.json"),read("native-heldout-labels.json"))
        self.assertTrue(all(x["availability"]=="optional-parser-unavailable" for x in r["cases"] if x["format"]=="github-workflow"))

    def test_bad_labels_and_unsafe_fetch_do_not_execute_network(self):
        plan=read('native-heldout-plan.json');labels=read('native-heldout-labels.json');labels['cases'][0]['argv']=['unsafe']
        with self.assertRaises(ValueError):label_cases(plan,labels)
        with tempfile.TemporaryDirectory() as h,patch('urllib.request.build_opener',side_effect=AssertionError('network not allowed')):
            out=Path(h)/'fresh';row={'repo':'A/B','revision':'0'*40,'path':'../escape.md','size':1,'sha256':'0'*64}
            with self.assertRaises(ValueError):fetch({'sources':[row]},out)
            self.assertFalse(out.exists())

if __name__=='__main__':unittest.main()

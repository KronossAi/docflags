import json
from pathlib import Path
import unittest
from tools.evaluate_fixtures import evaluate
from docflags import source_lint
from docflags_presets import load_preset

ROOT=Path(__file__).resolve().parents[1]
class LabeledCorpus(unittest.TestCase):
    def test_exact_labeled_regressions_and_coverage(self):
        data=json.loads((ROOT/'fixtures/benchmark/cases.json').read_text())
        result=evaluate(data);self.assertGreaterEqual(result['summary']['cases'],75)
        self.assertEqual(result['mismatches'],[])
        self.assertEqual(result['summary']['false_positive'],0)
        self.assertEqual(result['summary']['false_negative'],0)
    def test_container_precise_coordinates_and_deep_nesting(self):
        catalog=load_preset('gh-2.108.0')
        sample='> - item\n>   ```bash\n>   > output\n>   gh pr list --unknown\n>   ```\n'
        findings,count=source_lint(sample,catalog,shell_mode='structured')
        self.assertEqual(count,1);self.assertEqual((findings[0]['flag_line'],findings[0]['column']),(4,16))
        for prefix in ('> '*1000,'- '*1000):
            doc=prefix+'```bash\n'+prefix+'gh pr list --unknown\n'+prefix+'```\n'
            self.assertEqual(source_lint(doc,catalog,shell_mode='structured'),([],0))
    def test_hidden_comment_does_not_disable_following_document(self):
        sample='> <!--\n> ```bash\n> gh pr list --fake\n> ```\n```bash\ngh pr list --unknown\n```\n'
        rows,n=source_lint(sample,load_preset('gh-2.108.0'),shell_mode='structured')
        self.assertEqual(n,1);self.assertEqual(rows[0]['flag_line'],6)

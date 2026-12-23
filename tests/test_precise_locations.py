import json, tempfile, subprocess, sys, unittest
from pathlib import Path
from docflags import source_lint
from docflags_migration import migration_lint
from docflags_presets import load_preset
ROOT=Path(__file__).resolve().parents[1]
class LocationTests(unittest.TestCase):
    def test_multiline_blockquote_and_span(self):
        text='> ```bash\n> kubectl get pods \\\n>   --bad\n> ```'
        item=source_lint(text,load_preset('kubectl-1.35'),shell_mode='structured')[0][0]
        self.assertEqual((item['line'],item['flag_line'],item['column'],item['end_column']),(2,3,5,10))
    def test_multiple_segments_unicode_and_wrapper(self):
        line='echo "🐍"; env FOO=x gh pr list --reviewers; sudo -n gh pr view --bad'
        items=source_lint('```bash\n'+line+'\n```',load_preset('gh-2.108.0'),shell_mode='structured')[0]
        for item,flag in zip(items,('--reviewers','--bad')):
            self.assertEqual(item['flag'],flag)
            self.assertEqual(item['column'],line.index(flag)+1)
            self.assertEqual(item['end_column'],line.index(flag)+len(flag)+1)
    def test_spliced_name_location_without_untrue_range(self):
        text='```bash\ngh pr list --rev\\\niewers\n```'
        item=source_lint(text,load_preset('gh-2.108.0'),shell_mode='structured')[0][0]
        self.assertEqual(item['flag'],'--reviewers')
        self.assertEqual((item['flag_line'],item['column']),(2,12))
        self.assertNotIn('end_column',item)
    def test_multiformat_routing_and_strict_cluster(self):
        text='.. code-block:: bash\n\n   kubectl --namespace dev get pods \\\n     --bad\n'
        item=source_lint(text,load_preset('kubectl-1.35'),shell_mode='structured',document_format='rst')[0][0]
        self.assertEqual((item['line'],item['flag_line'],item['column']),(3,4,6))
        text='[source,terminal]\n----\n$ kubectl get pods -Ao\n----'
        item=source_lint(text,load_preset('kubectl-1.35'),shell_mode='structured',document_format='asciidoc',strict_options=True)[0][0]
        self.assertEqual(item['flag'],'-o');self.assertEqual((item['flag_line'],item['column']),(3,20));self.assertNotIn('end_column',item)
    def test_sarif_actual_flag_line_and_legacy_anchor(self):
        with tempfile.TemporaryDirectory() as temp:
            (Path(temp)/'sample.md').write_text('```bash\nhelm upgrade test ./chart \\\n  --name test\n```')
            args=[sys.executable,str(ROOT/'docflags.py'),'audit','--root',temp,'--preset','helm-3.17.3','--shell-mode','structured']
            p=subprocess.run(args+['--format','json'],cwd=temp,capture_output=True,text=True)
            self.assertEqual(p.returncode,1,p.stderr);item=json.loads(p.stdout)['findings'][0]
            self.assertEqual((item['line'],item['flag_line'],item['column']),(2,3,3))
            p=subprocess.run(args+['--format','sarif'],cwd=temp,capture_output=True,text=True)
            run=json.loads(p.stdout)['runs'][0];self.assertEqual(run['columnKind'],'unicodeCodePoints');self.assertEqual(run['results'][0]['locations'][0]['physicalLocation']['region'],{'startLine':3,'startColumn':3,'endColumn':9})
    def test_migration_reports_precise_location(self):
        text='```bash\nkubectl run test \\\n  --generator=run-pod/v1 --image=x\n```'
        r=migration_lint(text,load_preset('kubectl-1.17.17'),load_preset('kubectl-1.35'))
        item=r['findings'][0];self.assertEqual((item['line'],item['flag_line'],item['column']),(2,3,3))

import json
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from docflags_review import review_document, unified_patch
from docflags import source_lint
from docflags_presets import load_preset

CLI=Path(__file__).resolve().parents[1]/'docflags.py'
def fenced(*lines):return '```bash\n'+'\n'.join(lines)+'\n```\n'

class DeprecationReview(unittest.TestCase):
    def test_exact_candidates_only_and_no_hidden_false_positives(self):
        catalog=load_preset('gh-2.108.0')
        sample=fenced('gh repo list --private','gh repo list --public --visibility internal',
                      'gh repo list --public=false','gh repo list "--public"','gh repo list --public""',
                      'gh repo list --public --unknown','gh repo list --public --help',
                      'gh repo create sample -y --enable-issues=false --enable-wiki',
                      'gh repo list -- --public','gh repo list --public --limit')
        findings,count=source_lint(sample,catalog,shell_mode='structured')
        self.assertEqual(count,10);self.assertEqual([x['flag'] for x in findings],['--unknown'])
        result,candidate=review_document(sample,catalog)
        self.assertEqual(result['preview_edits'],1)
        self.assertEqual(candidate,sample.replace('gh repo list --private','gh repo list --visibility=private',1))
        self.assertEqual(len(result['findings']),11)
    def test_strict_contract_recheck_and_explicit_abstention(self):
        catalog=load_preset('gh-2.108.0')
        sample=fenced('gh repo list --private','gh repo list owner --private','gh repo list --public --visibility internal')
        report,candidate=review_document(sample,catalog)
        self.assertEqual(report['preview_edits'],1)
        self.assertEqual([x['preview_status'] for x in report['findings']],['strict-static-recheck-passed','incomplete-or-invalid-record','competing-options'])
        self.assertEqual(candidate,sample.replace('--private','--visibility=private',1))
        # Simulate a changed target contract: spelling-only parity would
        # permit the new value, but strict value validation must discard it.
        catalog[('gh','repo','list')].enum_contract['choices']['--visibility'].remove('private')
        original=fenced('gh repo list --private')
        rejected,candidate=review_document(original,catalog)
        self.assertEqual(candidate,original);self.assertEqual(rejected['preview_edits'],0)
        self.assertEqual(rejected['findings'][0]['preview_status'],'strict-static-recheck-rejected')
        self.assertNotIn('preview_replacement',rejected['findings'][0])

    def test_precise_multiline_and_multiple_per_physical_line(self):
        sample=fenced('gh repo list \\\n  --public; gh repo list --private')
        result,candidate=review_document(sample,load_preset('gh-2.108.0'))
        self.assertEqual(result['preview_edits'],2)
        self.assertEqual(candidate,sample.replace('--public','--visibility=public').replace('--private','--visibility=private'))
    @unittest.skipUnless(shutil.which('git'),'git unavailable')
    def test_real_git_apply_check_preserves_crlf_and_no_final_newline(self):
        for original in ('```bash\ngh repo list --private\n```','```bash\r\ngh repo list --private\r\n```\r\n'):
            with tempfile.TemporaryDirectory() as work:
                root=Path(work);f=root/'doc file.md';f.write_bytes(original.encode())
                subprocess.run(['git','init','-q',work],check=True)
                _,candidate=review_document(original,load_preset('gh-2.108.0'))
                patch=''.join(unified_patch(original,candidate,f.name))
                check=subprocess.run(['git','-C',work,'apply','--check','-'],input=patch.encode(),capture_output=True)
                self.assertEqual(check.returncode,0,check.stderr)
                self.assertEqual(f.read_bytes(),original.encode())

    def test_review_coverage_is_not_generic_lint_coverage(self):
        sample=fenced('gh pr list --state open','gh repo list --private')
        report,_=review_document(sample,load_preset('gh-2.108.0'))
        self.assertEqual((report['matched_examples'],report['reviewed_examples']),(2,1))
        self.assertEqual(report['review_rule_prefixes'],['gh repo create','gh repo list'])
        report,_=review_document(fenced('terraform plan -no-color'),load_preset('terraform-1.11.4'))
        self.assertEqual((report['matched_examples'],report['reviewed_examples']),(1,0))
        self.assertEqual(report['review_rule_prefixes'],[])
        with tempfile.TemporaryDirectory() as work:
            (Path(work)/'doc.md').write_text(fenced('terraform plan -no-color'))
            r=subprocess.run([sys.executable,str(CLI),'review','--preset','terraform-1.11.4','--root',work,'--require-match','doc.md'],capture_output=True,text=True)
            self.assertEqual(r.returncode,2);self.assertIn('deprecation rule',r.stderr)

    def test_cli_json_diff_no_write_and_scope(self):
        with tempfile.TemporaryDirectory() as work,tempfile.TemporaryDirectory() as outside:
            root=Path(work);f=root/'doc.md';sample=fenced('gh repo list --public');f.write_text(sample)
            argv=[sys.executable,str(CLI),'review','--preset','gh-2.108.0','--root',work]
            r=subprocess.run(argv+['--format','json','doc.md'],capture_output=True,text=True,check=True)
            obj=json.loads(r.stdout);self.assertEqual(obj['preview_edits'],1);self.assertIn('+gh repo list --visibility=public',obj['patch'])
            self.assertEqual(f.read_text(),sample)
            r=subprocess.run(argv+['--format','diff','--fail-on-review','doc.md'],capture_output=True,text=True)
            self.assertEqual(r.returncode,1);self.assertIn('--- a/doc.md',r.stdout);self.assertEqual(f.read_text(),sample)
            x=Path(outside)/'doc.md';x.write_text(sample)
            r=subprocess.run(argv+[str(x)],capture_output=True,text=True)
            self.assertEqual(r.returncode,2);self.assertIn('outside the workspace',r.stderr)

    def test_compose_explicit_aliases_only_and_safe_preview(self):
        sample=fenced('docker compose up --y','docker-compose create --yes',
                      'docker compose up -y','docker compose up --y -dy',
                      'docker compose publish --y=false','docker compose down --volume',
                      'docker-compose down --volume -v','docker compose up --y --bogus',
                      'docker compose pull --no-parallel','docker-compose build --compress --force-rm')
        result,candidate=review_document(sample,load_preset('compose-2.39.4'))
        self.assertEqual(result['preview_edits'],2)
        self.assertEqual(candidate,sample.replace('docker compose up --y\n','docker compose up --yes\n',1).replace('docker compose down --volume\n','docker compose down --volumes\n',1))
        self.assertEqual([x['flag'] for x in result['findings']],['--y','--y','--y','--volume','--volume','--y','--no-parallel','--compress','--force-rm'])
        self.assertTrue(all('docker/compose/blob/v2.39.4' in x['reference'] for x in result['findings']))

    def test_docker_review_is_scoped_to_update(self):
        sample=fenced('docker update --kernel-memory 32m sample',
                      'docker container update --kernel-memory=32m sample',
                      'docker run --kernel-memory 32m sample')
        report,candidate=review_document(sample,load_preset('docker-27.5.1'))
        self.assertEqual(len(report['findings']),2)
        self.assertEqual(report['reviewed_examples'],2)
        self.assertEqual(report['preview_edits'],0)
        self.assertEqual(candidate,sample)

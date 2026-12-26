"""Exercise the actual composite Action shell entry point."""
import os
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which("bash") and shutil.which("python"),
                     "composite Action requires Bash and Python")
class ActionTests(unittest.TestCase):
    def run_action(self, *, files="fixtures/valid.md", preset="", catalog="", require="true", exclude="", shell_mode="conservative", report_format="", report_path="", baseline="", min_coverage="", cwd=ROOT, document_targets="false", require_targets="false", include_formats="", changed_since=""):
        env = dict(os.environ, DOCFLAGS_ACTION=str(ROOT), DOCFLAGS_FILES=files,
                   DOCFLAGS_PRESET=preset, DOCFLAGS_CATALOG=catalog,
                   DOCFLAGS_REQUIRE_MATCH=require, DOCFLAGS_EXCLUDE=exclude, DOCFLAGS_SHELL_MODE=shell_mode,
                   DOCFLAGS_REPORT_FORMAT=report_format, DOCFLAGS_REPORT_PATH=report_path,
                   DOCFLAGS_BASELINE=baseline, DOCFLAGS_MIN_COVERAGE=min_coverage,
                   DOCFLAGS_DOCUMENT_TARGETS=document_targets, DOCFLAGS_REQUIRE_TARGETS=require_targets, DOCFLAGS_INCLUDE_FORMATS=include_formats, DOCFLAGS_CHANGED_SINCE=changed_since)
        env.pop("GITHUB_OUTPUT", None)
        return subprocess.run(["bash", str(ROOT / "action.sh")], cwd=cwd, env=env,
                              capture_output=True, text=True, timeout=15)

    def test_existing_catalog(self):
        result = self.run_action(catalog="fixtures/catalog.json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("0 finding(s)", result.stdout)

    def test_multiple_presets(self):
        result = self.run_action(preset="gh-2.46.0\nkubectl-1.35")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("0 finding(s)", result.stdout)

    def test_no_match_required_by_default_and_optional(self):
        result = self.run_action(preset="kubectl-1.35")
        self.assertEqual(result.returncode, 2, result.stdout)
        result = self.run_action(preset="kubectl-1.35", require="false")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("0 example(s) checked", result.stdout)

    def test_recursive_action_excludes_discovered_files(self):
        # The opt-in pilot contains intentionally invalid, version-specific
        # examples; this test is for the known-clean recursive fixture scope.
        result = self.run_action(preset="gh-2.46.0", files="fixtures", exclude="known-bugs.md\npilot")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("0 finding(s)", result.stdout)

    def test_structured_mode_reports_chain_without_running_it(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            flag = root / "not-created"
            doc = root / "example.md"
            doc.write_text(
                "```bash\n"
                "gh pr list --reviewer @me && docker ps --all\n"
                f"touch '{flag}'\n"
                "```\n",
                encoding="utf-8"
            )
            result = self.run_action(preset="gh-2.108.0\ndocker-27.5.1",
                                     files=str(doc), shell_mode="structured", cwd=root)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn("unknown flag --reviewer", result.stdout)
            self.assertIn("2 example(s) checked", result.stdout)
            self.assertFalse(flag.exists())

    def test_audit_report_preserved_on_finding_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "doc.md").write_text("```bash\ngh pr list --reviewer @me\n```\n")
            result = self.run_action(preset="gh-2.108.0", files="doc.md", report_format="sarif",
                                     report_path="report.sarif", cwd=root)
            self.assertEqual(result.returncode, 1, result.stderr)
            report = root / "report.sarif"
            data = json.loads(report.read_text())
            self.assertEqual(data["version"], "2.1.0")
            self.assertEqual(len(data["runs"][0]["results"]), 1)
            previous = report.read_bytes()
            result = self.run_action(preset="gh-2.108.0", files="doc.md", report_format="sarif",
                                     report_path="report.sarif", cwd=root)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(previous, report.read_bytes())

    def test_report_path_escape_and_options_without_audit_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "doc.md").write_text("```bash\ngh pr list\n```\n")
            for path in ("../outside.json", str(root / "abs.json")):
                result = self.run_action(preset="gh-2.108.0", files="doc.md",
                                         report_format="json", report_path=path, cwd=root)
                self.assertEqual(result.returncode, 2)
            result = self.run_action(preset="gh-2.108.0", files="doc.md",
                                     baseline="prior.json", cwd=root)
            self.assertEqual(result.returncode, 2)

    def test_document_target_mode_reports_and_baselines_exact_versions(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);doc=root/'doc.md'
            old='<!-- docflags:target gh=2.46.0 -->\n```sh\ngh pr list --docflags-absent\n```\n'
            doc.write_text(old)
            result=self.run_action(files='doc.md',document_targets='true',require_targets='true',report_format='json',report_path='baseline.json',cwd=root)
            self.assertEqual(result.returncode,1,result.stderr)
            report=json.loads((root/'baseline.json').read_text());self.assertEqual(report['summary']['new_findings'],1)
            result=self.run_action(files='doc.md',document_targets='true',require_targets='true',report_format='sarif',report_path='clean.sarif',baseline='baseline.json',cwd=root)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(json.loads((root/'clean.sarif').read_text())['runs'][0]['results'],[])
            doc.write_text(old+old.replace('2.46.0','2.108.0'))
            result=self.run_action(files='doc.md',document_targets='true',require_targets='true',report_format='sarif',report_path='new.sarif',baseline='baseline.json',cwd=root)
            self.assertEqual(result.returncode,1,result.stderr)
            results=json.loads((root/'new.sarif').read_text())['runs'][0]['results'];self.assertEqual(len(results),1)
            self.assertEqual(results[0]['properties']['targetPreset'],'gh-2.108.0')
            result=self.run_action(files='doc.md',document_targets='true',cwd=root)
            self.assertEqual(result.returncode,1);self.assertIn('[gh-2.46.0]',result.stdout);self.assertIn('[gh-2.108.0]',result.stdout)
            self.assertEqual(self.run_action(files='doc.md',document_targets='true',preset='gh-2.46.0',cwd=root).returncode,2)
            self.assertEqual(self.run_action(files='doc.md',document_targets='true',include_formats='dockerfile',cwd=root).returncode,2)
            self.assertEqual(self.run_action(files='doc.md',preset='gh-2.46.0',require_targets='true',cwd=root).returncode,2)

    def test_document_target_mode_changed_files_only(self):
        if not shutil.which('git'):self.skipTest('git unavailable')
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            def git(*args):return subprocess.check_output(['git',*args],cwd=root,stderr=subprocess.STDOUT,text=True)
            git('init');git('config','user.email','fixture@example.invalid');git('config','user.name','DocFlags fixture')
            doc='<!-- docflags:target gh=2.108.0 -->\n```sh\ngh pr list --docflags-absent\n```\n'
            (root/'old.md').write_text(doc);git('add','old.md');git('commit','-m','base');base=git('rev-parse','HEAD').strip()
            (root/'new.mkd').write_text(doc);git('add','new.mkd');git('commit','-m','change')
            r=self.run_action(files='',document_targets='true',require_targets='true',changed_since=base,report_format='json',report_path='report.json',cwd=root)
            self.assertEqual(r.returncode,1,r.stderr);data=json.loads((root/'report.json').read_text());self.assertEqual([x['file'] for x in data['findings']],['new.mkd'])
            r=self.run_action(files='',document_targets='true',require_targets='true',changed_since='HEAD',cwd=root)
            self.assertEqual(r.returncode,0,r.stderr);self.assertIn('no examples validated',r.stdout)

    def test_composite_action_dockerfile_literal_run(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'Dockerfile').write_text('FROM base\nRUN ["gh","pr","list","--docflags-absent"]\n')
            result=self.run_action(files='Dockerfile',preset='gh-2.108.0',shell_mode='structured',include_formats='dockerfile',report_format='sarif',report_path='report.sarif',cwd=root)
            self.assertEqual(result.returncode,1,result.stderr)
            rows=json.loads((root/'report.sarif').read_text())['runs'][0]['results'];self.assertEqual(len(rows),1)
            self.assertEqual(rows[0]['locations'][0]['physicalLocation']['region']['startLine'],2)

    def test_composite_action_github_workflow_optional_parser(self):
        try:import yaml
        except ImportError:self.skipTest('optional PyYAML not installed')
        if yaml.__version__!='6.0.3':self.skipTest('requires exact optional parser')
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);path=root/'.github/workflows/test.yml';path.parent.mkdir(parents=True)
            path.write_text('jobs:\n  probe:\n    runs-on: ubuntu-latest\n    steps:\n      - run: gh pr list --docflags-absent\n')
            result=self.run_action(files='.',preset='gh-2.108.0',shell_mode='structured',include_formats='github-workflow',report_format='sarif',report_path='report.sarif',cwd=root)
            self.assertEqual(result.returncode,1,result.stderr)
            rows=json.loads((root/'report.sarif').read_text())['runs'][0]['results'];self.assertEqual(len(rows),1)
            self.assertEqual(rows[0]['locations'][0]['physicalLocation']['region']['startLine'],5)

    def test_ambiguous_selection_and_invalid_boolean(self):
        result = self.run_action(preset="gh-2.46.0", catalog="fixtures/catalog.json")
        self.assertEqual(result.returncode, 2)
        result = self.run_action(preset="gh-2.46.0", require="maybe")
        self.assertEqual(result.returncode, 2)

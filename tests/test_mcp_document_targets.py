import json
from dataclasses import asdict
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from docflags_mcp import audit_document_targets, MAX_MARKDOWN
from docflags_target_audit import audit_targets, audit_target_document


TEXT='''<!-- docflags:target gh=2.108.0 -->
```sh
gh pr list --reviewers
```
<!-- docflags:target gh=2.46.0 -->
```sh
gh pr list --docflags-absent
```
```sh
kubectl get pods
```
'''


class DocumentTargetMCPTests(unittest.TestCase):
    def test_literal_core_is_identical_to_saved_file_and_no_io(self):
        with tempfile.TemporaryDirectory() as h:
            root=Path(h);file=root/'document.md';file.write_text(TEXT)
            saved=audit_targets(root,paths=[file],require_targets=True)
        with patch('docflags_target_audit.read_text',side_effect=AssertionError('no file reads')), \
             patch('docflags_target_audit.workspace_path',side_effect=AssertionError('no paths')), \
             patch('docflags_target_audit.documents',side_effect=AssertionError('no discovery')), \
             patch('docflags_target_audit.read_target_baseline',side_effect=AssertionError('no baselines')), \
             patch('subprocess.Popen',side_effect=AssertionError('no execution')):
            self.assertEqual(audit_target_document(TEXT),saved)
            report=asdict(audit_document_targets(TEXT))
        self.assertEqual(report['schema'],'docflags-target-text-audit/v1')
        self.assertEqual(report['coverage']['recognized_unchecked'],1)
        self.assertEqual(report['matched_examples'],2)
        self.assertEqual([x['preset'] for x in report['findings']],['gh-2.108.0','gh-2.46.0'])
        self.assertEqual([x['target_declaration_line'] for x in report['findings']],[1,5])
        self.assertTrue(report['gate_failures'])
        self.assertNotIn('file',report['findings'][0]);self.assertNotIn('fingerprint',report['findings'][0])

    def test_fence_and_literal_invocation_and_conflicts(self):
        text='''```sh docflags-target=gh@2.108.0
gh pr list --state DO_NOT_EXPOSE_VALUE
```
```sh
npx --yes pnpm@12.30.1 install --docflags-notreal
```
<!-- docflags:target gh=2.108.0 gh=2.46.0 -->
```sh
gh pr list --unknown
```
'''
        report=asdict(audit_document_targets(text,strict_options=True))
        self.assertEqual(report['matched_examples'],2)
        self.assertEqual(report['finding_count'],2)
        self.assertEqual(report['findings'][0]['kind'],'invalid-option-value')
        self.assertEqual(report['findings'][1]['target_source_kind'],'literal-package-invocation')
        self.assertNotIn('DO_NOT_EXPOSE_VALUE',json.dumps(report))
        self.assertTrue(report['gate_failures'])
        self.assertEqual(report['coverage']['recognized_unchecked'],1)

    def test_unsupported_target_and_no_match_never_clear(self):
        text='<!-- docflags:target gh=99.99.99 -->\n```sh\ngh pr list --unknown\n```\n'
        r=audit_document_targets(text,require_targets=False)
        self.assertEqual(r.matched_examples,0);self.assertEqual(r.finding_count,0)
        self.assertTrue(r.gate_failures)
        self.assertIn('target-catalog-unavailable',r.record_reasons)
        unannotated=audit_document_targets('```sh\ngh pr list --unknown\n```')
        self.assertEqual(unannotated.matched_examples,0);self.assertTrue(unannotated.gate_failures)

    def test_bounds_and_findings_cap(self):
        for text,format in [('x'*(MAX_MARKDOWN+1),'markdown'),('x'*2001,'markdown'),('','dockerfile')]:
            with self.assertRaises(ValueError):audit_document_targets(text,format)
        text='<!-- docflags:target gh=2.108.0 -->\n```sh\n'+'gh pr list --docflags-notreal\n'*103+'```\n'
        report=audit_document_targets(text)
        self.assertEqual(report.finding_count,103);self.assertEqual(len(report.findings),100);self.assertTrue(report.truncated)
        self.assertEqual(report.matched_examples,103)


if __name__=='__main__':unittest.main()

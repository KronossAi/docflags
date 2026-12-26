import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from unittest.mock import patch

from docflags_target_audit import audit_targets

ROOT=Path(__file__).parent.parent


class TargetAuditTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)

    def put(self,name,text):
        p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding="utf-8");return p

    def run_cli(self,*args):
        return subprocess.run([sys.executable,str(ROOT/"docflags.py"),"audit-targets","--root",str(self.root),"--format","json",*args],capture_output=True,text=True)

    def test_isolated_versions_in_one_document_with_proven_flag_difference(self):
        self.put("package.json",'{"packageManager":"pnpm@12.30.1"}')
        self.put("README.md",'''<!-- docflags:target pnpm=11.25.0 -->
```bash
pnpm update --long
```
<!-- docflags:target pnpm=12.30.1 -->
```bash
pnpm update --long
```
''')
        r=audit_targets(self.root,require_targets=True,minimum=Decimal(100))
        self.assertEqual(r["summary"]["checked"],2);self.assertEqual(r["summary"]["coverage_percent"],100.0)
        self.assertEqual(r["checks"]["failures"],[])
        self.assertEqual([(x["flag"],x["preset"],x["line"],x["target_declaration_line"]) for x in r["findings"]],[("--long","pnpm-11.25.0",3,1)])
        self.assertEqual([(c["preset"],c["checked"],c["findings"]) for c in r["catalogs"]],[("pnpm-11.25.0",1,1),("pnpm-12.30.1",1,0)])
        self.assertNotEqual(r["catalogs"][0]["digest"],r["catalogs"][1]["digest"])
        p=self.run_cli("--require-targets","--min-coverage","100")
        self.assertEqual(p.returncode,1,p.stderr);self.assertEqual(json.loads(p.stdout)["summary"]["findings"],1)

    def test_unavailable_unknown_and_ambiguous_never_inherit_project_pin(self):
        self.put("package.json",'{"packageManager":"pnpm@12.30.1"}')
        self.put("README.md",'''```bash
pnpm update --long
```
<!-- docflags:target pnpm=12.18.0 -->
```bash
pnpm update --long
```
<!-- docflags:target pnpm=11.25.0 pnpm=12.30.1 -->
```bash
pnpm update --long
```
<!-- docflags:target docker=27.5.1 compose=2.39.4 -->
```bash
docker --context PRIVATE_CONTEXT compose ps
```
<!-- docflags:target pnpm=12.30.1 -->
```bash
pnpm update --long
```
''')
        r=audit_targets(self.root,require_targets=True)
        self.assertEqual(r["summary"]["read"],5);self.assertEqual(r["summary"]["checked"],1)
        self.assertEqual(r["summary"]["findings"],0)
        self.assertEqual(r["record_reasons"],{"ambiguous-command-family":1,"conflicting-document-targets":1,"no-document-target":1,"target-catalog-unavailable":1})
        self.assertTrue(r["checks"]["failures"]);self.assertNotIn("PRIVATE_CONTEXT",json.dumps(r))
        self.assertEqual(self.run_cli("--require-targets").returncode,2)
        self.assertEqual(self.run_cli().returncode,2) # explicitly conflicting/unavailable targets fail closed
        self.assertEqual(self.run_cli("--min-coverage","50").returncode,2)

    def test_targeted_finding_retains_physical_flag_location_on_continuation(self):
        self.put("README.md","<!-- docflags:target gh=2.108.0 -->\n```bash\ngh pr list \\\n  --made-up-option\n```\n")
        r=audit_targets(self.root)
        item=r["findings"][0]
        self.assertEqual(item["target_declaration_line"],1)
        self.assertEqual((item["flag_line"],item["column"]),(4,3))
        self.assertEqual(item["preset"],"gh-2.108.0")

    def test_literal_exact_package_invocations_route_without_document_directive(self):
        self.put("package.json",'{"packageManager":"pnpm@12.30.1"}')
        self.put("README.md",'''```bash
npx --yes pnpm@11.25.0 update --long
npx -- pnpm@12.30.1 update --long
npm exec -- pnpm@12.30.1 update --long
npx npm@12.2.3 install --made-up-option
npx pnpm@12.18.0 update --long
npx pnpm@PRIVATE_TAG update --long
npx --package pnpm@12.30.1 -- pnpm update --long
```
''')
        r=audit_targets(self.root)
        self.assertEqual(r["summary"]["read"],7)
        self.assertEqual(r["summary"]["checked"],4)
        self.assertEqual([(i["preset"],i["flag"],i["target_declaration_line"]) for i in r["findings"]],[("pnpm-11.25.0","--long",2),("npm-12.2.3","--made-up-option",5)])
        self.assertEqual({i["target_source_kind"] for i in r["findings"]},{"literal-package-invocation"})
        self.assertEqual(r["record_reasons"],{"target-catalog-unavailable":1,"uncatalogued-executable":1,"unresolved-invocation-target":1})
        self.assertNotIn("PRIVATE_TAG",json.dumps(r))
        self.assertTrue(r["checks"]["failures"])
        from docflags_version_targets import scan_documents
        report=scan_documents(self.root)
        self.assertEqual(report["target_status_counts"],{"exact-invocation-target":4,"target-catalog-unavailable":1,"unresolved-invocation-target":1})
        self.assertNotIn("PRIVATE_TAG",json.dumps(report))

    def test_package_version_conflicting_with_document_target_never_lints(self):
        self.put("README.md",'''<!-- docflags:target pnpm=11.25.0 -->
```sh
npx pnpm@12.30.1 update --long
npx pnpm@11.25.0 update --long
```
''')
        r=audit_targets(self.root)
        self.assertEqual(r["summary"]["checked"],1)
        self.assertEqual(r["record_reasons"],{"conflicting-invocation-target":1})
        self.assertEqual(r["findings"][0]["line"],4)
        self.assertTrue(r["checks"]["failures"])
        from docflags_version_targets import scan_documents
        r=scan_documents(self.root);conflict=r["documents"][0]["target"]
        self.assertEqual(conflict["versions"],["11.25.0","12.30.1"])
        self.assertEqual(conflict["document_source"]["line"],1)
        self.assertIsNone(conflict["preset"])

    def test_fence_local_version_does_not_leak_to_next_example(self):
        self.put("README.md",'''<!-- docflags:target pnpm=11.25.0 -->
```bash docflags-target=pnpm@12.30.1
pnpm update --long
```
```bash
pnpm update --long
```
''')
        r=audit_targets(self.root,require_targets=True)
        self.assertEqual(r["summary"]["checked"],2)
        self.assertEqual([(x["preset"],x["line"],x["target_declaration_line"]) for x in r["findings"]],[("pnpm-11.25.0",6,1)])
        self.assertEqual(r["checks"]["failures"],[])

    def test_no_explicit_match_and_path_selection_gate(self):
        self.put("good.md","<!-- docflags:target gh=2.108.0 -->\n```bash\ngh pr list\n```\n")
        self.put("other.md","```bash\ngh pr list --made-up\n```\n")
        r=audit_targets(self.root,paths=[Path("good.md")],require_targets=True)
        self.assertEqual(r["summary"]["read"],1);self.assertEqual(r["summary"]["checked"],1);self.assertEqual(r["checks"]["failures"],[])
        self.assertEqual(self.run_cli().returncode,0) # no-target records are visible; no require-all gate
        self.assertEqual(self.run_cli("--require-targets").returncode,2)
        p=self.run_cli("other.md");self.assertEqual(p.returncode,2)
        z=json.loads(p.stdout);self.assertEqual(z["summary"]["checked"],0);self.assertEqual(z["findings"],[])
        p=self.run_cli("../outside.md");self.assertEqual(p.returncode,2)
        self.assertNotIn("traceback",p.stderr.lower())

    def test_version_bound_baseline_and_sarif(self):
        from docflags_target_audit import sarif
        old="<!-- docflags:target gh=2.46.0 -->\n```sh\ngh pr list --docflags-absent PRIVATE_SENTINEL\n```\n"
        doc=self.put('doc.md',old)
        first=audit_targets(self.root)
        self.assertEqual(first['summary']['new_findings'],1)
        self.assertNotIn('PRIVATE_SENTINEL',json.dumps(first))
        baseline=self.put('baseline.json',json.dumps(first))
        doc.write_text('\n'+old+old+old.replace('2.46.0','2.108.0'))
        report=audit_targets(self.root,baseline=baseline)
        self.assertEqual((report['summary']['findings'],report['summary']['existing_findings'],report['summary']['new_findings']),(3,1,2))
        self.assertEqual([x['baseline_state'] for x in report['findings']],['existing','new','new'])
        self.assertNotEqual(report['findings'][0]['fingerprint'],report['findings'][2]['fingerprint'])
        output=sarif(report);results=output['runs'][0]['results']
        self.assertEqual(len(results),2);self.assertEqual(output['version'],'2.1.0')
        self.assertEqual([x['properties']['targetPreset'] for x in results],['gh-2.46.0','gh-2.108.0'])
        self.assertTrue(all('docflagsTargetFingerprint/v1' in x['partialFingerprints'] for x in results))
        self.assertNotIn('PRIVATE_SENTINEL',json.dumps(output))
        doc.write_text(old)
        p=self.run_cli('--baseline','baseline.json','--format','sarif')
        self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(json.loads(p.stdout)['runs'][0]['results'],[])
        p=self.run_cli('--baseline','baseline.json','--format','github')
        self.assertEqual(p.returncode,0,p.stderr);self.assertNotIn('::error',p.stdout)

    def test_target_baseline_rejects_stale_partial_and_unrelated(self):
        self.put('doc.md','<!-- docflags:target gh=2.108.0 -->\n```sh\ngh pr list --docflags-absent\n```\n')
        good=audit_targets(self.root)
        for mutation in ('partial','catalog','mode','schema','row','count'):
            bad=json.loads(json.dumps(good))
            if mutation=='partial':bad['partial']=True
            elif mutation=='catalog':bad['catalogs'][0]['digest']='sha256:'+'1'*64
            elif mutation=='mode':bad['strict_options']=True
            elif mutation=='schema':bad['schema']='ordinary-audit'
            elif mutation=='row':bad['findings'][0]['preset']=[]
            else:bad['summary']['findings']=0
            self.put('baseline.json',json.dumps(bad))
            p=self.run_cli('--baseline','baseline.json')
            self.assertEqual(p.returncode,2,(mutation,p.stderr));self.assertNotIn('Traceback',p.stderr)
        self.assertEqual(self.run_cli('--baseline','../outside.json').returncode,2)

    def test_exact_file_never_traverses_unrelated_workspace(self):
        data='<!-- docflags:target gh=2.108.0 -->\n```sh\ngh pr list\n```\n'
        self.put('good.mkd',data);self.put('not-doc.txt',data)
        with patch('docflags_target_audit.documents',side_effect=AssertionError('unrelated traversal forbidden')):
            self.assertEqual(audit_targets(self.root,paths=[Path('good.mkd')])['summary']['checked'],1)
            self.assertEqual(audit_targets(self.root,paths=[Path('not-doc.txt')])['summary']['checked'],0)

    def test_changed_since_only_selected_documents_and_empty_gate(self):
        import shutil
        if not shutil.which('git'):self.skipTest('git unavailable')
        def git(*args):return subprocess.check_output(['git',*args],cwd=self.root,stderr=subprocess.STDOUT,text=True)
        git('init');git('config','user.email','fixture@example.invalid');git('config','user.name','DocFlags fixture')
        old='<!-- docflags:target gh=2.108.0 -->\n```sh\ngh pr list --docflags-absent\n```\n'
        self.put('old.md',old);git('add','old.md');git('commit','-m','base');base=git('rev-parse','HEAD').strip()
        self.put('new.md',old.replace('2.108.0','2.46.0'));git('add','new.md');git('commit','-m','change')
        r=audit_targets(self.root,changed_since=base);self.assertEqual(r['summary']['checked'],1);self.assertEqual([x['file'] for x in r['findings']],['new.md']);self.assertEqual(r['scan_scope']['selected_documents'],1)
        empty=audit_targets(self.root,changed_since='HEAD',require_targets=True,minimum=Decimal(100));self.assertEqual(empty['summary']['checked'],0);self.assertTrue(empty['checks']['skipped_empty_changed_scope']);self.assertEqual(empty['checks']['failures'],[])
        self.put('worktree.md',old);r=audit_targets(self.root,changed_since='HEAD',worktree=True);self.assertEqual([x['file'] for x in r['findings']],['worktree.md'])
        self.assertEqual(self.run_cli('--changed-since','HEAD').returncode,0)
        self.assertEqual(self.run_cli('--changed-since','--bad-ref').returncode,2)
        self.assertEqual(self.run_cli('--worktree').returncode,2)

    def test_fence_containment_and_traversal_resource_gate(self):
        self.put("README.md",'''```text
<!-- docflags:target gh=2.108.0 -->
```
```bash
gh pr list --made-up
```
<!-- docflags:target gh=2.108.0 -->
```bash
gh pr list
```
''')
        r=audit_targets(self.root)
        self.assertEqual(r["summary"]["checked"],1);self.assertEqual(r["summary"]["findings"],0)
        self.assertEqual(r["record_reasons"],{"no-document-target":1})
        with patch("docflags_target_audit.MAX_RECORDS",1):
            r=audit_targets(self.root);self.assertTrue(r["partial"]);self.assertTrue(r["checks"]["failures"])
        with patch("docflags_target_audit.MAX_DOCUMENTS",0):
            r=audit_targets(self.root);self.assertTrue(r["partial"])


if __name__=="__main__":unittest.main()

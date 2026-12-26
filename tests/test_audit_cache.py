"""Identical-document memoization cannot alter coverage, findings or audit gates."""
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from docflags import command_records, source_lint
from docflags_onboarding import merge_presets
from docflags_presets import load_preset
from docflags_report import _ExactDocumentCache,audit_files,catalog_scope
from docflags_target_audit import audit_targets,audit_target_document

ROOT=Path(__file__).resolve().parents[1]
DOC='''<!-- docflags:target gh=2.108.0 -->
```bash
gh pr list --search PRIVATE_CACHE_VALUE --docflags-absent
gh pr list --state open
other-tool PRIVATE_CACHE_VALUE
$DYNAMIC --docflags-absent
```
```text
private output
```
'''


class CacheTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
        self.specs=merge_presets(['gh-2.108.0','helm-3.17.3'],load_preset)
    def put(self,name,text):
        p=self.root/name;p.write_text(text,encoding='utf-8');return p
    def classic(self,paths,*,specs=None,baseline=None,strict=False,cache=True,stats=None):
        specs=self.specs if specs is None else specs
        return audit_files(paths,self.root,specs,source_lint,command_records,Counter() if baseline is None else baseline,'structured',catalog_scope(specs,'structured'),strict_options=strict,cache=cache,cache_stats=stats)

    def test_classic_duplicate_parity_path_fingerprint_and_catalog_ownership(self):
        paths=[self.put('a.md',DOC),self.put('b.md',DOC),self.put('c.md',DOC.replace('--state open','--state closed'))]
        baseline=Counter({self.classic(paths[:1])['findings'][0]['fingerprint']:1})
        stats={};cached=self.classic(paths,baseline=baseline.copy(),stats=stats)
        self.assertEqual(self.classic(paths,baseline=baseline.copy(),cache=False),cached)
        self.assertEqual((stats['hits'],stats['misses']),(1,2))
        self.assertEqual([x['baseline_state'] for x in cached['findings']],['existing','new','new'])
        self.assertEqual(len({x['fingerprint'] for x in cached['findings']}),3)
        self.assertEqual(cached['coverage_diagnostics']['catalogs'][0]['matched_prefixes'],1)
        self.assertEqual(cached['coverage_diagnostics']['catalogs'][0]['checked'],6)
        self.assertNotIn('PRIVATE_CACHE_VALUE',json.dumps(cached))
        self.assertEqual([r['file'] for r in cached['coverage_diagnostics']['sample_locations']['uncatalogued-executable']],['a.md','b.md','c.md'])

    def test_exact_bytes_format_settings_and_catalog_are_not_reused(self):
        a=self.put('a.md',DOC);b=self.put('b.rst',DOC)
        stats={};report=self.classic([a,b],stats=stats);self.assertEqual(stats['hits'],0)
        self.assertEqual(report,self.classic([a,b],cache=False))
        a.write_text('```sh\ngh pr list --state open\n```\n');old_stat=a.stat();first=self.classic([a]);self.assertEqual(first['findings'],[])
        a.write_text('```sh\ngh pr list --stase open\n```\n');os.utime(a,ns=(old_stat.st_atime_ns,old_stat.st_mtime_ns))
        self.assertEqual(a.stat().st_size,old_stat.st_size);self.assertEqual(len(self.classic([a])['findings']),1)
        a.write_text('```sh\ngh pr list --state PRIVATE_CACHE_VALUE\n```\n');b=self.put('b.md',a.read_text())
        self.assertEqual(self.classic([a,b])['findings'],[]);self.assertEqual(len(self.classic([a,b],strict=True)['findings']),2)
        a.write_text('```sh\npnpm update --long\n```\n');b.write_text(a.read_text())
        old=merge_presets(['pnpm-11.25.0'],load_preset);new=merge_presets(['pnpm-12.30.1'],load_preset)
        self.assertEqual(len(self.classic([a,b],specs=old)['findings']),2);self.assertEqual(self.classic([a,b],specs=new)['findings'],[])

    def test_target_duplicate_parity_baseline_and_exact_version(self):
        a=self.put('a.md',DOC);b=self.put('b.md',DOC);c=self.put('c.md',DOC.replace('2.108.0','2.46.0'))
        # Baselines require a complete report and no gate failure. Dynamic
        # syntax is ignored, but an uncatalogued executable is not a target.
        baseline=audit_targets(self.root,paths=[a]);self.assertFalse(baseline['checks']['failures']);self.put('prior.json',json.dumps(baseline))
        stats={};result=audit_targets(self.root,baseline='prior.json',cache_stats=stats)
        self.assertEqual(result,audit_targets(self.root,baseline='prior.json',cache=False))
        self.assertEqual((stats['hits'],stats['misses']),(1,2))
        self.assertEqual({x['file']:x['baseline_state'] for x in result['findings']},{'a.md':'existing','b.md':'new','c.md':'new'})
        self.assertEqual({x['file']:x['preset'] for x in result['findings']},{'a.md':'gh-2.108.0','b.md':'gh-2.108.0','c.md':'gh-2.46.0'})
        self.assertEqual(len({x['fingerprint'] for x in result['findings']}),3)
        self.assertNotIn('PRIVATE_CACHE_VALUE',json.dumps(result))
        self.assertEqual({r['file'] for r in result['sample_locations']['uncatalogued-executable']},{'a.md','b.md','c.md'})
        # Edit a directive to an unavailable exact version with identical
        # byte count and restored mtime. A new audit must abstain.
        st=b.stat();b.write_text(DOC.replace('2.108.0','9.999.0'));os.utime(b,ns=(st.st_atime_ns,st.st_mtime_ns))
        self.assertEqual(b.stat().st_size,st.st_size)
        updated=audit_targets(self.root,require_targets=True);self.assertEqual(updated,audit_targets(self.root,require_targets=True,cache=False))
        self.assertTrue(updated['checks']['failures']);self.assertEqual(updated['record_reasons']['target-catalog-unavailable'],2)

    def test_target_resource_budgets_and_incomplete_results_never_reused(self):
        doc='<!-- docflags:target gh=2.108.0 -->\n```bash\ngh pr list\ngh pr list --absent\n```\n'
        self.put('a.md',doc);self.put('b.md',doc)
        with patch('docflags_target_audit.MAX_RECORDS',3):
            stats={};result=audit_targets(self.root,cache_stats=stats)
            self.assertEqual(result,audit_targets(self.root,cache=False));self.assertTrue(result['partial']);self.assertEqual(result['summary']['checked'],3);self.assertEqual(stats['hits'],0)
        long='<!-- docflags:target gh=2.108.0 -->\n'*129+doc
        self.put('a.md',long);self.put('b.md',long)
        stats={};result=audit_targets(self.root,cache_stats=stats)
        self.assertEqual(result,audit_targets(self.root,cache=False));self.assertTrue(result['partial']);self.assertEqual(stats['stored'],0)
        from docflags_io import MAX_DOCUMENT_LINES
        r=audit_target_document('\n'*(MAX_DOCUMENT_LINES+1));self.assertTrue(r['partial']);self.assertEqual(r['summary']['checked'],0);self.assertTrue(r['checks']['failures'])

    def test_cache_bounds_and_fresh_value(self):
        stats={};memo=_ExactDocumentCache(('fixed',),stats=stats)
        with patch.object(memo,'MAX_ENTRIES',2),patch.object(memo,'MAX_BYTES',100),patch.object(memo,'MAX_ENTRY',60),patch.object(memo,'MAX_SOURCE',20):
            a,_=memo.lookup('text a','markdown');memo.remember(a,{'rows':[1]});b,_=memo.lookup('text b','markdown');memo.remember(b,{'rows':[2]})
            _,hit=memo.lookup('text a','markdown');hit['rows'].append(999)
            _,hit=memo.lookup('text a','markdown');self.assertEqual(hit,{'rows':[1]})
            c,_=memo.lookup('text c','markdown');memo.remember(c,{'rows':[3]});self.assertEqual(len(memo.entries),2);self.assertEqual(stats['evicted'],1)
            _,not_cached=memo.lookup('text b','markdown');self.assertIsNone(not_cached)
            key,_=memo.lookup('x'*21,'markdown');self.assertIsNone(key)
            key,_=memo.lookup('large result','markdown');memo.remember(key,{'value':'x'*100});self.assertNotIn(key,memo.entries)
            self.assertLessEqual(memo.size,memo.MAX_BYTES)

    def test_cli_no_cache_report_identical(self):
        self.put('a.md',DOC);self.put('b.md',DOC)
        for args in (['audit','--preset','gh-2.108.0','--shell-mode','structured'],['audit-targets']):
            call=[sys.executable,str(ROOT/'docflags.py'),*args,'--root',str(self.root),'--format','json']
            a=subprocess.run(call,capture_output=True,text=True);b=subprocess.run(call+['--no-cache'],capture_output=True,text=True)
            self.assertEqual((a.returncode,a.stdout,a.stderr),(b.returncode,b.stdout,b.stderr));self.assertEqual(a.returncode,1)

if __name__=='__main__':unittest.main()

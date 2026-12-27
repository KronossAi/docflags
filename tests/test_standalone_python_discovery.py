"""General standalone Python CLI source discovery, independent of packaging."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from docflags_discovery import discover
from docflags_source_catalog import standalone_argparse

SCRIPT='''#!/usr/bin/env python3
import argparse
parser = argparse.ArgumentParser(allow_abbrev=False)
subs = parser.add_subparsers(required=True)
run = subs.add_parser('run', aliases=['r'])
run.add_argument('--mode', choices=['fast','slow'], required=True)
run.add_argument('-n','--count',type=int)
parser.parse_args()
'''
GUARDED='''from argparse import ArgumentParser

def make_parser():
    p = ArgumentParser(allow_abbrev=False)
    p.add_argument('--verbose',action='store_true')
    return p

def main():
    p = make_parser()
    p.parse_args()

if __name__ == '__main__':
    main()
'''

class StandalonePythonTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.root=Path(temp.name)
    def put(self,name,text):
        p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(text.encode('utf-8'));return p

    def test_explicit_interpreter_direct_and_same_file_factory(self):
        self.put('ops/tool.py',SCRIPT);self.put('build/make.py',GUARDED)
        self.put('README.md','```sh\npython ops/tool.py run --mode fast\npython3 ./ops/tool.py invented\n./ops/tool.py r --mode slow --count 5\npython ops/tool.py run --unknown\npython ops/tool.py run --mode nonsense\npython ops/tool.py run\npython build/make.py --verbose\npython build/make.py --invented\n```\n')
        r=discover(self.root,interpret=True);d=r['interpretation']
        self.assertEqual(d['summary']['standalone-python-contract'],8)
        self.assertEqual(d['summary']['command-rejected'],1)
        self.assertEqual(d['summary']['argument-check-attempted'],7)
        self.assertEqual([(x['line'], x['kind'], x['flag']) for x in d['findings']],[(5,'unknown-option','--unknown'),(6,'invalid-option-value','--mode'),(7,'missing-required-option','--mode'),(9,'unknown-option','--invented')])
        rejected=next(row for row in r['commands'] if row['status']=='source-subcommand-rejected')
        self.assertEqual(rejected['expected_subcommands'],['r','run'])
        definitions={x['command']:x for x in d['definitions']}
        opts={x['spelling']:x for x in definitions['./ops/tool.py r']['options']}
        self.assertEqual(opts['--mode']['literal_choices'],['fast','slow']);self.assertTrue(opts['--mode']['required'])
        self.assertEqual(opts['--count']['value_type'],'int')
        self.assertNotIn('nonsense',json.dumps(d))

    def test_native_authored_script_controls(self):
        source=self.put('tool.py',SCRIPT)
        cases=[(['run','--mode','fast'],0),(['r','--mode','slow','--count','2'],0),(['invented'],2),(['run'],2),(['run','--mode','wrong'],2),(['run','--mode','fast','--count','bad'],2),(['run','--mode','fast','--invented'],2),(['--help'],0)]
        for args,expected in cases:
            with self.subTest(args=args):
                # Only this authored harmless argparse parser is executed.
                native=subprocess.run([sys.executable,str(source),*args],cwd=self.root,capture_output=True,timeout=5)
                self.assertEqual(native.returncode,expected)
                self.put('README.md','```sh\npython tool.py '+' '.join(args)+'\n```\n')
                result=discover(self.root,interpret=True)['interpretation']['summary']
                self.assertEqual(bool(result.get('findings') or result.get('command-rejected')),expected!=0)

    def test_abstain_dynamic_shadowed_and_unverified_imports(self):
        for source in (SCRIPT.replace('parser.parse_args()','parser.parse_args([])'),
                       SCRIPT.replace("run.add_argument('--mode'", "run.add_argument(dynamic()"),
                       SCRIPT.replace('import argparse','import argparse\nimport other'),
                       SCRIPT.replace('import argparse','import argparse\nargparse = other'),
                       GUARDED.replace('    main()','    something_else()'),
                       GUARDED.replace('if __name__', 'import other\nif __name__')):
            self.put('tool.py',source)
            self.assertIsNone(standalone_argparse(self.root,'./tool.py'),source)
        self.put('tools/runner.py',SCRIPT);self.put('tools/argparse.py','raise Exception("not executed")')
        self.assertIsNone(standalone_argparse(self.root,'./tools/runner.py'))
        self.put('no-shebang.py',SCRIPT.split('\n',1)[1]);self.assertIsNotNone(standalone_argparse(self.root,'./no-shebang.py'))
        self.assertIsNone(standalone_argparse(self.root,'./no-shebang.py',direct=True))
        self.assertIsNone(standalone_argparse(self.root,'../tool.py'))

    def test_combined_source_budget_is_visible(self):
        from unittest.mock import patch
        self.put('one.py',SCRIPT);self.put('two.py',SCRIPT)
        self.put('README.md','```sh\npython one.py run --mode fast\npython two.py run --mode fast\n```\n')
        with patch('docflags_discovery.MAX_STANDALONE_SCRIPTS',1):
            report=discover(self.root,interpret=True)
        self.assertTrue(report['partial'])
        self.assertEqual(report['summary']['standalone_source_limit'],1)
        self.assertEqual(report['interpretation']['summary']['standalone-python-contract'],1)

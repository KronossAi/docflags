"""Independent local-repository shell contracts; never run inspected scripts."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from docflags_discovery import discover
from docflags_local_scripts import local_case_parser,local_script_contract,check_case_parser

BASH=shutil.which('bash')
SH=shutil.which('sh')
BASH_SCRIPT='''#!/bin/bash
set -euo pipefail
verbose=0
while [[ "$#" -gt 0 ]]; do
  case "$1" in
    -v|--verbose) verbose=1; shift ;;
    -o|--output)
      [[ "$#" -ge 2 ]] || exit 2
      out="$2"; shift 2 ;;
    --output=*) out="${1#*=}"; shift ;;
    --help|-h) exit 0 ;;
    --) shift; break ;;
    -*) exit 2 ;;
    *) break ;;
  esac
done
exit 0
'''
POSIX_SCRIPT='''#!/bin/sh
set -eu
while [ $# -ne 0 ]; do
  case $1 in
    --enabled) enabled=yes; shift 1 ;;
    --mode|-m) [ "$#" -ge 2 ] || exit 3; mode="$2"; shift 2 ;;
    --) shift; break ;;
    *) exit 3 ;;
  esac
done
exit 0
'''

class ShellCaseDiscoveryTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.root=Path(temp.name)
    def put(self,name,text):
        p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(text.encode('utf-8'));return p

    def test_generic_source_parser_and_interpreter_calls(self):
        self.put('ops/deploy.sh',BASH_SCRIPT+'# runtime body is not executed\n')
        self.put('tools/pack',POSIX_SCRIPT)
        self.put('tools/compile',POSIX_SCRIPT.removeprefix('#!/bin/sh\n'))
        self.put('README.md','```sh\n./ops/deploy.sh --verbose --output=result\nbash ops/deploy.sh --invented\n./ops/deploy.sh --output\nsh tools/pack --enabled -m fast\nsh tools/compile --unknown\nsh ops/deploy.sh --invented\nbash -c ./ops/deploy.sh\n```\n')
        r=discover(self.root,interpret=True);d=r['interpretation']
        self.assertEqual(r['status_counts']['project-local-script-resolved'],5)
        self.assertEqual(d['summary']['local-script-contract'],5)
        self.assertEqual([(x['line'], x['flag']) for x in d['findings']],[(3,'--invented'),(4,'--output'),(6,'--unknown')])
        defs={x['command']:x for x in d['definitions']}
        p=defs['./ops/deploy.sh'];self.assertEqual(p['provenance']['framework'],'shell-case-argv');self.assertEqual(p['scope_kind'],'initial-case-argv-parser')
        opts={x['spelling']:x for x in p['options']};self.assertEqual(opts['-o']['canonical'],'--output');self.assertEqual(opts['--output']['accepted_forms'],['attached-value','separate-value']);self.assertTrue(opts['--help']['terminates_parser'])
        self.assertNotIn('result',json.dumps(d));self.assertNotIn('fast',json.dumps(d))
        self.assertNotIn('sh ./ops/deploy.sh',[f['command'] for f in d['findings']])

    @unittest.skipUnless(BASH and SH,'native shells unavailable')
    def test_authored_native_controls_independent_of_benchmark(self):
        fixtures=[('custom-a',BASH_SCRIPT,BASH,[([],0),(['-v'],0),(['--output','sample'],0),(['--output=sample'],0),(['--output='],0),(['-o','-z'],0),(['--help','--invented'],0),(['--','--invented'],0),(['positional','--invented'],0),(['--output'],2),(['-vo'],2),(['--verbose=true'],2),(['-'],2),(['--invented'],2)]),
                  ('custom-b',POSIX_SCRIPT,SH,[([],0),(['--enabled'],0),(['-m','fast'],0),(['--mode'],3),(['--mode=fast'],3),(['--unknown'],3),(['--','--unknown'],0)])]
        for name,script,shell,cases in fixtures:
            path=self.put(name,script);contract=local_case_parser(self.root,'./'+name);self.assertIsNotNone(contract)
            for args,expected in cases:
                with self.subTest(script=name,args=args):
                    # Locally authored harmless parser, NOT repository source.
                    result=subprocess.run([shell,str(path),*args],cwd=self.root,capture_output=True,timeout=3)
                    self.assertEqual(result.returncode,expected)
                    state,finding=check_case_parser(['./'+name,*args],contract)
                    self.assertEqual(bool(finding),expected!=0,(args,state))

    def test_abstain_on_dynamic_or_incomplete_grammar(self):
        alternatives=[BASH_SCRIPT.replace('verbose=0','source setup.sh'),BASH_SCRIPT.replace('verbose=0','eval "$CONFIG"'),
                      BASH_SCRIPT.replace('verbose=0','PATH=/tmp'),BASH_SCRIPT.replace('verbose=1','touch marker'),
                      BASH_SCRIPT.replace('-*) exit 2','-*) shift'),BASH_SCRIPT.replace('*) break','*) shift'),
                      BASH_SCRIPT.replace('--output=*)','"--output=*" )'),BASH_SCRIPT.replace('--verbose)','--verbose*)'),
                      BASH_SCRIPT.replace('out="$2"','out="$(do_something)"'),BASH_SCRIPT.replace('shift 2','shift "$COUNT"'),
                      BASH_SCRIPT.replace('case "$1"','case "$VAR"'),BASH_SCRIPT.replace('esac','esac\nsource other'),
                      BASH_SCRIPT.replace('set -euo pipefail','cat <<EOF'),BASH_SCRIPT.replace('--) shift; break','--) shift; continue')]
        for script in alternatives:
            self.put('ops/tool',script)
            self.assertIsNone(local_case_parser(self.root,'./ops/tool'),script)
        self.assertFalse((self.root/'marker').exists())
        self.put('scripts/no-shebang',POSIX_SCRIPT.removeprefix('#!/bin/sh\n'))
        self.assertIsNone(local_script_contract(self.root,'./scripts/no-shebang'))
        self.assertIsNotNone(local_script_contract(self.root,'./scripts/no-shebang','sh'))
        self.put('ops/bash',BASH_SCRIPT)
        self.assertIsNone(local_script_contract(self.root,'./ops/bash','sh'))
        with tempfile.TemporaryDirectory() as external:
            outside=Path(external)/'run';outside.write_bytes(BASH_SCRIPT.encode('utf-8'))
            (self.root/'alias').symlink_to(outside)
            self.assertIsNone(local_case_parser(self.root,'./alias'))

    def test_missing_value_requires_explicit_guard_for_rejection(self):
        self.put('run',POSIX_SCRIPT.replace('[ "$#" -ge 2 ] || exit 3; ',''))
        c=local_case_parser(self.root,'./run');self.assertIsNotNone(c)
        self.assertEqual(check_case_parser(['./run','--mode'],c),('missing-option-value-unverified',None))
        self.assertEqual(check_case_parser(['./run','--mode','safe'],c),('scanned-to-parser-end',None))

    def test_opaque_option_names_are_not_reported(self):
        self.put('run',BASH_SCRIPT)
        c=local_case_parser(self.root,'./run')
        self.assertEqual(check_case_parser(['./run','--ghp_exampleSecretValue1234567890'],c),('unknown-option','<redacted>'))

"""Independent source and catalog controls: detect, define and validate."""
import argparse
from contextlib import redirect_stdout,redirect_stderr
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from docflags_discovery import discover
from docflags import source_lint
from docflags_presets import load_preset
from docflags_shell import command_segments

ROOT=Path(__file__).resolve().parents[1]
SOURCE='''import argparse
def main():
    p=argparse.ArgumentParser(allow_abbrev=False)
    sub=p.add_subparsers(required=True)
    r=sub.add_parser("run",aliases=["r"],allow_abbrev=False)
    r.add_argument("--mode",choices=["fast","slow"],required=True)
    r.add_argument("--count",type=int)
    p.parse_args()
'''


def native(argv):
    p=argparse.ArgumentParser(allow_abbrev=False);sub=p.add_subparsers(required=True)
    r=sub.add_parser('run',aliases=['r'],allow_abbrev=False);r.add_argument('--mode',choices=['fast','slow'],required=True);r.add_argument('--count',type=int)
    with redirect_stdout(StringIO()),redirect_stderr(StringIO()):
        try:p.parse_args(argv)
        except SystemExit as exc:return exc.code
    return 0


class CommandInterpretationTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        self.put('setup.cfg','[options.entry_points]\nconsole_scripts =\n  demo = cli:main\n');self.put('cli.py',SOURCE)
    def put(self,name,text):
        target=self.root/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_text(text)
    def docs(self,*rows):self.put('README.md','```sh\n'+'\n'.join(rows)+'\n```\n')
    def test_definitions_and_native_contracts(self):
        controls=[('run --mode fast --count 3',0),('r --mode slow',0),('run --mode invalid',2),('run --count nope --mode fast',2),('run',2),('invented',2)]
        for argv,code in controls:self.assertEqual(native(argv.split()),code)
        self.docs(*('demo '+argv for argv,_ in controls))
        r=discover(self.root,interpret=True);d=r['interpretation'];self.assertEqual(d['summary']['argument-check-attempted'],5);self.assertEqual(d['summary']['command-rejected'],1)
        self.assertEqual({f['kind'] for f in d['findings']},{'invalid-option-value','invalid-option-type','missing-required-option'})
        defs={x['command']:x for x in d['definitions']};self.assertEqual(set(defs),{'demo','demo r','demo run'})
        opts={f['spelling']:f for f in defs['demo run']['options']};self.assertEqual(opts['--mode']['literal_choices'],['fast','slow']);self.assertTrue(opts['--mode']['required']);self.assertEqual(opts['--count']['value_type'],'int')
        self.assertEqual(defs['demo']['known_subcommands'],['r','run']);self.assertTrue(defs['demo']['required_subcommand'])
        self.assertNotIn('invalid',json.dumps([f['flag'] for f in d['findings']]));self.assertNotIn('nope',json.dumps(d))

    def test_subcommand_list_bounds_do_not_limit_resolution(self):
        for count in (31,32,33,40):
            names=[f"task{i:02}" for i in range(count)]
            script='import argparse\np=argparse.ArgumentParser()\ns=p.add_subparsers(required=True)\n'
            script+=''.join(f's.add_parser("{x}")\n' for x in names)+'p.parse_args()\n'
            self.put('tool.py',script)
            self.put('cli.py','import argparse\ndef main():\n'+''.join('    '+x+'\n' for x in script.splitlines()[1:]))
            for command in ('demo','python tool.py'):
                with self.subTest(count=count,command=command):
                    self.docs(command+' --help',command+' '+names[-1],command+' invented')
                    report=discover(self.root,interpret=True)
                    parent,=[d for d in report['interpretation']['definitions'] if d['known_subcommands']]
                    self.assertEqual(parent['known_subcommands'],names[:32])
                    self.assertEqual(parent['subcommands_complete'],count<=32)
                    self.assertTrue(parent['subcommand_graph_complete'])
                    self.assertEqual(parent['subcommands_truncated'],count>32)
                    rejected,=[r for r in report['commands'] if r['status']=='source-subcommand-rejected']
                    self.assertEqual(rejected['expected_subcommands'],names[:32])
                    self.assertEqual(rejected['expected_subcommands_truncated'],count>32)
                    self.assertTrue(any(r['name'].endswith(' '+names[-1]) for r in report['commands']))
    def test_opaque_unresolved_and_exact_catalog(self):
        self.docs('curl --location https://example.invalid','curl --locatioon https://example.invalid','curl --output=PRIVATE_VALUE','curl --output "$PRIVATE_VARIABLE"','demo run --mode $MODE','custom-tool --unknown','./scripts/missing --foo')
        r=discover(self.root,presets=['curl-8.14.1'],interpret=True);d=r['interpretation'];self.assertEqual(d['summary']['argument-check-attempted'],3);self.assertEqual(d['summary']['arguments-opaque'],2);self.assertEqual(d['summary']['definition-unresolved'],2)
        self.assertEqual([x['kind'] for x in d['findings']],['unknown-option','invalid-option-syntax'])
        defs={x['command']:x for x in d['definitions']};self.assertEqual(defs['curl']['known_option_spellings'],596);self.assertEqual(len(defs['curl']['options']),596)
        self.assertNotIn('PRIVATE_VALUE',json.dumps(d));self.assertNotIn('PRIVATE_VARIABLE',json.dumps(d));self.assertNotIn('https://example.invalid',json.dumps(d))
        self.assertEqual(defs['curl']['provenance']['preset'],'curl-8.14.1')
    def test_ambiguous_source_and_no_version_guess(self):
        self.docs('demo invented','curl --locatioon https://example.invalid')
        r=discover(self.root,interpret=True);self.assertEqual(r['interpretation']['summary']['command-rejected'],1);self.assertEqual(r['interpretation']['summary']['definition-unresolved'],1)
        self.put('cli.py',SOURCE.replace('p.parse_args()','register_dynamic(p)\n    p.parse_args()'))
        r=discover(self.root,interpret=True);self.assertEqual(r['interpretation']['summary']['definition-unresolved'],2);self.assertNotIn('command-rejected',r['interpretation']['summary'])
    def test_source_registration_without_assignment(self):
        self.put('cli.py','import argparse\ndef main():\n    p=argparse.ArgumentParser()\n    s=p.add_subparsers(required=True)\n    s.add_parser("run")\n    p.parse_args()\n');self.docs('demo run','demo invented')
        r=discover(self.root,interpret=True);self.assertEqual(r['status_counts'],{'source-command-resolved':1,'source-subcommand-rejected':1})
    def test_detector_candidates_and_transcripts(self):
        self.docs('kind create cluster --config "$CONFIG"','demo run --mode $MODE','./examples/<your-example>.py','> kind version --client','. env/bin/activate','kind invented')
        r=discover(self.root,presets=['kind-0.33.0'],interpret=True);s=r['status_counts'];self.assertEqual(s['opaque-arguments-known-prefix'],2);self.assertEqual(s['template-executable-unresolved'],1);self.assertEqual(s['ambiguous-prompt-candidate'],1);self.assertEqual(s['shell-builtin-candidate'],1);self.assertEqual(s['catalog-subcommand-rejected'],1)
        self.put('README.md','```bash docflags-transcript\n$ demo run --mode fast\ndemo invented\n```\n');r=discover(self.root,interpret=True);self.assertEqual(r['status_counts'],{'source-command-resolved':1})
    def test_redirection_and_curl(self):
        self.assertEqual(command_segments('curl --location > out.txt'),[['curl','--location']]);self.assertEqual(command_segments('curl --location 2> out.txt'),[])
        p=load_preset('curl-8.14.1');self.assertEqual(len(p[('curl',)]),596)
        results,n=source_lint('```sh\ncurl -Lo sample\ncurl --location=private\ncurl -V --not-checked\n```',p,shell_mode='structured');self.assertEqual(n,3);self.assertEqual([x['kind'] for x in results],['invalid-option-syntax']);self.assertNotIn('private',json.dumps(results))
    def test_cli_exit_and_automatic_definitions(self):
        command=[sys.executable,str(ROOT/'docflags.py'),'detect-commands','--root',str(self.root),'--format','json']
        for example,code in [('demo run --mode fast',0),('demo run --mode invented',1),('demo invented',1),('custom-tool --help',2)]:
            self.docs(example);r=subprocess.run(command,capture_output=True,text=True,timeout=10);self.assertEqual(r.returncode,code,r.stderr);self.assertIn('interpretation',json.loads(r.stdout))

    def test_commander_routed_source_and_aliases(self):
        from test_commander_source_catalog import SOURCE,MANIFEST
        # No Python entrypoint competing for the same root.
        (self.root/'setup.cfg').unlink();(self.root/'cli.py').unlink()
        self.put('package.json',json.dumps(MANIFEST));self.put('cli.cjs',SOURCE)
        self.docs('demo --config foo r --force','demo run --made-up','demo run --output sample')
        r=discover(self.root,interpret=True);d=r['interpretation']
        self.assertEqual(d['summary']['argument-check-attempted'],3)
        self.assertEqual([(x['command'],x['flag']) for x in d['findings']],[('demo run','--made-up')])
        defs={x['command']:x for x in d['definitions']};self.assertEqual(defs['demo r']['provenance']['framework'],'commander');self.assertEqual(defs['demo r']['provenance']['commander_version'],'14.0.3')

    def test_clap_source_alias_and_native_shape(self):
        from test_clap_source_catalog import SOURCE,MANIFEST
        if sys.version_info<(3,11):self.skipTest('TOML reader required')
        (self.root/'setup.cfg').unlink();(self.root/'cli.py').unlink();self.put('Cargo.toml',MANIFEST);self.put('src/main.rs',SOURCE)
        self.docs('demo --config file r --output sample','demo run --made-up')
        r=discover(self.root,interpret=True);d=r['interpretation'];self.assertEqual(d['summary']['argument-check-attempted'],2);self.assertEqual(d['findings'][0]['flag'],'--made-up')
        self.assertEqual({x['provenance']['framework'] for x in d['definitions']},{'clap'})

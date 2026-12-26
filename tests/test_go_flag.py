"""Go standard flag discovery versus inert authored native parser."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

from docflags_discovery import discover
from docflags_go_flag import go_flag_contract, go_source_target

SOURCE="""package main
import (f "flag"; "time")
var name = f.String("name", "", "a name")
func main() {
    var port int
    f.IntVar(&port, "port", 0, "port")
    f.Bool("verbose", false, "verbose")
    f.Bool("v", false, "short switch")
    f.Uint("unsigned", 0, "unsigned")
    f.Int64("big", 0, "large number")
    f.Float64("ratio", 0, "ratio")
    var timeout time.Duration
    f.DurationVar(&timeout,"timeout",5*time.Second,"timeout")
    f.Parse()
}
"""

class GoFlagTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)

    def put(self,name,source):
        p=self.root/name
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(source,encoding='utf-8')
        return p

    def scan(self,*commands,presets=()):
        self.put("README.md",'```sh\n'+'\n'.join(commands)+'\n```\n')
        return discover(self.root,interpret=True,presets=presets)

    def test_file_package_alias_and_value_semantics(self):
        self.put('cmd/tool/main.go',SOURCE)
        self.put('go.mod','module example.invalid/test\n\ngo 1.24\n')
        report=self.scan('go run cmd/tool/main.go --port 0xFF -verbose=false',
            'go run ./cmd/tool --name=PRIVATE_VALUE --ratio 0.5',
            'go run ./cmd/tool --invented',
            'go run ./cmd/tool -port',
            'go run ./cmd/tool --verbose=falsex',
            'go run ./cmd/tool --unsigned -1',
            'go run ./cmd/tool --ratio nope',
            'go run ./cmd/tool positional --invented',
            'go run ./cmd/tool --help --unknown',presets=['go-1.27.5'])
        d=report['interpretation']
        self.assertEqual(d['summary']['local-script-contract'],9)
        self.assertEqual([x['kind'] for x in d['findings']],[
            'unknown-option','missing-option-value','invalid-option-value','invalid-option-value','invalid-option-value'])
        self.assertEqual(d['summary']['parser:positional-payload-boundary'],1)
        self.assertEqual(d['summary']['parser:early-exit-option'],1)
        defs={x['command']:x for x in d['definitions']}
        self.assertEqual(set(defs),{'go run ./cmd/tool/main.go','go run ./cmd/tool'})
        flags={x['spelling']:x for x in defs['go run ./cmd/tool']['options']}
        self.assertEqual(flags['-port']['canonical'],'--port')
        self.assertEqual(flags['-port']['value_type'],'int')
        self.assertEqual(defs['go run ./cmd/tool']['positional_semantics'],'first-positional-ends-flag-parsing')
        self.assertNotIn('PRIVATE_VALUE',json.dumps(report))

    def test_native_inert_compiled_controls(self):
        go=os.environ.get('DOCFLAGS_TEST_GO') or shutil.which('go')
        if not go:self.skipTest('Go toolchain unavailable')
        try:probe=subprocess.run([go,'version'],capture_output=True,timeout=5,text=True)
        except (OSError,subprocess.TimeoutExpired):self.skipTest('Go toolchain unavailable')
        if probe.returncode!=0 or not re.search(r'go version go\d+\.\d+',probe.stdout):
            self.skipTest('Not the Go compiler')
        src=self.put('tool.go',SOURCE)
        binary=self.root/('parser.exe' if os.name=='nt' else 'parser')
        env={**os.environ,'GOTOOLCHAIN':'local','GOPROXY':'off','GOSUMDB':'off','CGO_ENABLED':'0','GOWORK':'off','GOFLAGS':'','GOENV':'off'}
        # Only this authored, harmless file is compiled. No dependencies or network.
        build=subprocess.run([go,'build','-o',str(binary),str(src)],cwd=self.root,capture_output=True,env=env,timeout=150)
        self.assertEqual(build.returncode,0,build.stderr.decode(errors='replace'))
        cases=[
            (['--port','0x_FF'],0),(['--port','08'],2),(['--port','-3'],0),
            (['--unsigned','+3'],2),(['--unsigned','-1'],2),(['--unsigned','0b11'],0),
            (['--big','9223372036854775808'],2),(['--big','-9223372036854775808'],0),
            (['--ratio','1e9999'],2),(['--ratio','NaN'],0),(['--ratio','-NaN'],2),
            (['--ratio','0x1p2'],0),(['-verbose=false'],0),(['-verbose=falsex'],2),
            (['--verbose','false','--invented'],0),(['--name','--invented'],0),
            (['-name='],0),(['--','--unknown'],0),(['---name','x'],2),
            (['--help=wrong'],0),(['-h=false'],0),(['-vverbose'],2),
            (['--name'],2),(['--name','-'],0),
            (['--timeout','1h2m3s'],0),(['--timeout','-0.5s'],0),
            (['--timeout','1.5'],2),(['--timeout','2μs'],0),(['--timeout','+0'],0),
            (['--timeout','1.s'],0),(['--timeout','999999999999h'],2),
            (['--timeout','3xs'],2),
        ]
        for argv,exit_code in cases:
            with self.subTest(argv=argv):
                native=subprocess.run([str(binary),*argv],cwd=self.root,capture_output=True,timeout=5)
                self.assertEqual(native.returncode,exit_code,native.stderr)
                result=self.scan('go run tool.go '+' '.join(argv))['interpretation']
                self.assertEqual(result['summary']['local-script-contract'],1)
                self.assertEqual(bool(result['findings']),exit_code!=0)

    def test_dynamic_and_multiple_sources_abstain(self):
        for src in (
            SOURCE.replace('f.Parse()','configure(); f.Parse()'),
            SOURCE.replace('"port", 0','dynamic(), 0'),
            SOURCE.replace('f.Parse()','f.CommandLine.Parse([]string{})'),
            SOURCE.replace('import (f "flag"; "time")','import (f "flag"; "time"; "example.invalid/custom")'),
            SOURCE+'\nfunc init(){ }\n',
            '//go:build linux\n'+SOURCE,
            SOURCE.replace('var port int','var f int'),
            SOURCE.replace('"verbose", false','"port", false'),
            SOURCE.replace('"port", 0','"port", 1 2'),
        ):
            self.put('tool.go',src)
            self.assertIsNone(go_flag_contract(self.root,'./tool.go'),src)
        self.put('cmd/main.go',SOURCE)
        self.assertIsNotNone(go_source_target(self.root,'./cmd',[]))
        self.put('cmd/extra.go','package main\n')
        self.assertIsNone(go_source_target(self.root,'./cmd',[]))
        self.assertIsNone(go_source_target(self.root,'tool.go',['other.go']))
        self.assertIsNone(go_source_target(self.root,'../external.go',[]))
        result=self.scan('go run ./cmd --invented','go run tool.go other.go --unknown')
        self.assertNotIn('local-script-contract',result['interpretation']['summary'])

    def test_unknown_architecture_and_builtin_help_shadowing(self):
        self.put('tool.go',SOURCE.replace('f.Parse()','f.String("help", "", "data"); f.Parse()'))
        r=self.scan('go run tool.go --port 4000000000','go run tool.go --help','go run tool.go -h')
        self.assertEqual(r['interpretation']['summary']['parser:unverified-option-value'],1)
        self.assertEqual(r['interpretation']['summary']['parser:early-exit-option'],1)
        self.assertEqual(r['interpretation']['findings'][0]['kind'],'missing-option-value')

    def test_go_root_and_build_context(self):
        self.put('main.go',SOURCE)
        self.put('Dockerfile','FROM golang\nRUN go run main.go --invented\n')
        r=self.scan('go run . --verbose')
        self.assertEqual(r['interpretation']['summary']['local-script-contract'],1)
        self.assertEqual(r['interpretation']['findings'],[])
        self.put('main_test.go','package main\n')
        self.assertEqual(go_source_target(self.root,'.',[]),('./main.go','go run .'))

if __name__=='__main__':unittest.main()

"""Static Node built-in parseArgs compared with locally authored native scripts."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from docflags_discovery import discover
from docflags_node_parseargs import node_parseargs

ESM="""#!/usr/bin/env node
import { parseArgs as parse } from 'node:util';
const options = {
  output: { type: 'string', short: 'o' },
  verbose: { type: 'boolean', short: 'v', default: false },
  quiet: { type: 'boolean', short: 'q' },
  tag: { type: 'string', multiple: true, default: [] },
  n: { type: 'string' },
};
const { values, positionals } = parse({ options, strict: true, allowPositionals: true });
"""
CJS="""const { parseArgs } = require('node:util');
const parsed = parseArgs({options: { count: {type: 'string',short: 'c'}, live: {type:'boolean'} }});
"""

class NodeParseArgsTests(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root=Path(temporary.name)

    def put(self,name,source):
        p=self.root/name
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(source,encoding='utf-8')
        return p

    def scan(self,*commands):
        self.put("README.md",'```sh\n'+'\n'.join(commands)+'\n```\n')
        return discover(self.root,interpret=True)

    def test_explicit_node_and_direct_script_contracts(self):
        self.put('scripts/cli.mjs',ESM)
        self.put('cli.cjs',CJS)
        report=self.scan('node scripts/cli.mjs -vq -ooutput',
            './scripts/cli.mjs --output=PRIVATE_VALUE --tag red --tag blue',
            'node ./scripts/cli.mjs foo --invented',
            'node cli.cjs --live=false','node cli.cjs --count --live',
            'node cli.cjs PRIVATE_POSITIONAL','node cli.cjs -- --invented')
        d=report['interpretation']
        self.assertEqual(d['summary']['local-script-contract'],7)
        self.assertEqual([x['kind'] for x in d['findings']],[
            'unknown-option','invalid-option-value','ambiguous-option-value','unexpected-positional','unexpected-positional'])
        defs={x['command']:x for x in d['definitions']}
        self.assertEqual(set(defs),{'node ./scripts/cli.mjs','./scripts/cli.mjs','node ./cli.cjs'})
        self.assertEqual(defs['node ./scripts/cli.mjs']['provenance']['framework'],'node-util-parseargs')
        flags={x['spelling']:x for x in defs['node ./scripts/cli.mjs']['options']}
        self.assertEqual(flags['-o']['canonical'],'--output')
        self.assertEqual(flags['-o']['arity'],'one-value')
        self.assertNotIn('PRIVATE_VALUE',json.dumps(report))
        self.assertNotIn('PRIVATE_POSITIONAL',json.dumps(report))

    @unittest.skipUnless(shutil.which('node'),'Node not installed')
    def test_native_inert_script_controls(self):
        path=self.put('tool.mjs',ESM)
        cases=[
            (['-vq'],True),(['-voout'],True),(['-o=output'],True),
            (['--output='],True),(['--output','-1'],False),
            (['--output','-'],True),(['--output','--'],False),
            (['--no-verbose'],False),(['--n','a'],True),(['-n','a'],True),
            (['-'],True),(['--','--unknown'],True),
            (['abc','--unknown'],False),(['--verbose=false'],False),
            (['-v=false'],False),(['-o-3'],True),
            (['--output','-v'],False),(['-o'],False),(['--help'],False),
        ]
        for argv,accepted in cases:
            with self.subTest(argv=argv):
                # Native execution is limited to this harmless, authored test.
                native=subprocess.run(['node',str(path),*argv],cwd=self.root,capture_output=True,timeout=5)
                self.assertEqual(native.returncode==0,accepted,native.stderr)
                result=self.scan('node tool.mjs '+' '.join(argv))['interpretation']
                self.assertEqual(result['summary']['argument-check-attempted'],1)
                self.assertEqual(not result['findings'],accepted)

    def test_abstain_dynamic_and_unsafe_bindings(self):
        invalid=[
            ESM.replace('strict: true','strict: false'),
            ESM.replace("type: 'string', short: 'o'","type: dynamic(), short: 'o'"),
            ESM.replace("from 'node:util'","from 'other'"),
            ESM.replace('options, strict','options, args: [], strict'),
            ESM.replace('options, strict','options, allowNegative:true, strict'),
            ESM.replace("short: 'q'","short: 'v'"),
            ESM.replace('const options =','const options = dynamic ||'),
            ESM+"import './effects.mjs';",
            ESM.replace('const options =','const other = unknown();\nconst options ='),
            ESM.replace('output: {',"output: {...options,"),
            ESM.replace('output: {',"__proto__: {"),
        ]
        for source in invalid:
            with self.subTest(source=source):
                self.put('tool.mjs',source)
                self.assertIsNone(node_parseargs(self.root,'./tool.mjs'))
        self.put('cli.cjs',CJS+"function require(name){return other;}\n")
        self.assertIsNone(node_parseargs(self.root,'./cli.cjs'))
        self.assertIsNone(node_parseargs(self.root,'../tool.mjs'))

    def test_js_requires_explicit_module_context_and_opaque_args(self):
        self.put('runner.js',CJS)
        self.assertIsNone(node_parseargs(self.root,'./runner.js'))
        self.put('package.json','{"type":"commonjs"}')
        self.assertEqual(node_parseargs(self.root,'./runner.js')['module_manifest']['file'],'package.json')
        result=self.scan('node runner.js --count "$DYNAMIC"')
        self.assertEqual(result['interpretation']['findings'],[])
        self.put('package.json','{"type":"module"}')
        self.assertIsNone(node_parseargs(self.root,'./runner.js'))

    def test_package_bin_identity_and_conflicting_declarations(self):
        self.put('bin/runner.mjs',ESM)
        self.put('package.json','{"name":"@scope/demo","bin":{"custom-tool":"bin/runner.mjs"}}')
        report=self.scan('custom-tool --verbose','custom-tool --invented')
        d=report['interpretation']
        self.assertEqual(d['summary']['local-script-contract'],2)
        self.assertEqual(d['findings'][0]['flag'],'--invented')
        definition=d['definitions'][0]
        self.assertEqual(definition['provenance']['manifest']['file'],'package.json')
        self.assertEqual(definition['positional_semantics'],'allowed')
        self.put('setup.cfg','[options.entry_points]\nconsole_scripts =\n  custom-tool = another:main\n')
        report=self.scan('custom-tool --invented')
        self.assertNotIn('local-script-contract',report['interpretation']['summary'])

    def test_aggregate_native_source_limit(self):
        from unittest.mock import patch
        self.put('one.mjs',ESM);self.put('two.mjs',ESM)
        with patch('docflags_discovery.MAX_STANDALONE_SCRIPTS',1):
            report=self.scan('node one.mjs --verbose','node two.mjs --verbose')
        self.assertTrue(report['partial'])
        self.assertEqual(report['summary']['standalone_source_limit'],1)
        self.assertEqual(report['interpretation']['summary']['local-script-contract'],1)

    def test_exact_native_argv_and_automatic_semicolon_insertion(self):
        source=ESM.replace('options, strict: true','options, args: process.argv.slice(2), strict: true').replace(";\n","\n")+"console.log(values)\n"
        self.put('tool.mjs',source)
        self.assertIsNotNone(node_parseargs(self.root,'./tool.mjs'))
        self.put('tool.mjs',source+"function process() {}\n")
        self.assertIsNone(node_parseargs(self.root,'./tool.mjs'))

    def test_node_script_not_bound_inside_docker_or_ci(self):
        self.put('cli.cjs',CJS)
        self.put('Dockerfile','FROM node:24\nRUN node cli.cjs --invented\n')
        report=self.scan('node cli.cjs --count 3')
        self.assertEqual(report['interpretation']['summary']['local-script-contract'],1)
        self.assertEqual(report['interpretation']['findings'],[])

if __name__=='__main__':unittest.main()

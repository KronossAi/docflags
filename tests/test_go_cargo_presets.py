"""Pinned Go and Cargo CLI option inventories and payload handling."""
import json
from pathlib import Path
import unittest
from docflags import source_lint
from docflags_presets import load_preset


def fenced(*lines):return '```bash\n'+'\n'.join(lines)+'\n```\n'


class LanguagePresetTests(unittest.TestCase):
    def test_inventories(self):
        for name,filename,total in [('go-1.27.5','go-provenance.json',26),('cargo-1.101.0','cargo-provenance.json',39)]:
            spec=load_preset(name);proof=json.loads((Path(__file__).parents[1]/'fixtures/presets'/filename).read_text())
            self.assertEqual({' '.join(k):len(v) for k,v in spec.items()},{k:v['option_spellings'] for k,v in proof['commands'].items()})
            rows,n=source_lint(fenced(*(' '.join(k)+' --not-a-docflags-option-xyz' for k in spec)),spec)
            self.assertEqual((len(rows),n),(total,total))

    def test_go_exact_single_dash_and_payload(self):
        spec=load_preset('go-1.27.5');build=spec[('go','build')]
        self.assertEqual(build['-race'],('-race',False));self.assertEqual(build['--race'],('-race',False))
        self.assertEqual(build['-ldflags'],('-ldflags',True));self.assertNotIn(('go','test'),spec)
        sample=fenced('go -C repo mod tidy -v','go build -race -ldflags="-s -w" ./...',
                      'go build --race ./...', 'go build -rac', 'go build -vv',
                      'go run ./cmd --child','go test -my-test-arg','go vet -my-analyzer')
        rows,n=source_lint(sample,spec,shell_mode='structured');self.assertEqual(n,6)
        self.assertEqual([x['flag'] for x in rows],['-rac','-vv'])

    def test_cargo_aliases_global_options_and_payload(self):
        spec=load_preset('cargo-1.101.0');self.assertEqual(spec[('cargo','b')],spec[('cargo','build')])
        self.assertEqual(spec[('cargo','build')]['-F'],('--features',True));self.assertFalse(spec[('cargo','build')]['--release'][1])
        sample=fenced('cargo --locked build --release','cargo b --no-default-features',
                      'cargo --color always test -- --test-child','cargo run --release myarg --child',
                      'cargo rustc -- -C opt-level=3','cargo build --not-a-docflags-option-xyz',
                      'cargo clippy --unknown')
        rows,n=source_lint(sample,spec,shell_mode='structured');self.assertEqual(n,6)
        self.assertEqual([x['flag'] for x in rows],['--not-a-docflags-option-xyz'])

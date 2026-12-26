"""Pip versioned optparse evidence and literal module-call routing."""
import json
from pathlib import Path
import unittest
from docflags import parse_help, source_lint
from docflags_presets import load_preset
from docflags_migration import migration_lint

ROOT = Path(__file__).resolve().parents[1]

def fenced(*lines):
    return '```bash\n' + '\n'.join(lines) + '\n```\n'

class PipPresets(unittest.TestCase):
    def test_every_alias_matches_verified_help_counts(self):
        evidence=json.loads((ROOT/'fixtures/presets/pip-provenance.json').read_text())
        for version, meta in evidence.items():
            spec=load_preset('pip-'+version)
            self.assertEqual(len(meta['commands']),17)
            self.assertEqual(len(spec),85)
            for key, flags in spec.items():
                self.assertEqual(len(flags),meta['commands'][key[-1]]['option_spellings'])
                self.assertEqual(flags,spec[('pip',key[-1])])
            self.assertEqual(spec[('pip','download')]['--destination-directory'],('--dest',True))
    def test_patch_release_has_independent_exact_provenance(self):
        from docflags_report import catalog_scope
        from docflags_suggest import EXACT_PRESETS
        evidence=json.loads((ROOT/'fixtures/presets/pip-26-3-1-provenance.json').read_text())
        self.assertEqual(evidence['version'],'26.3.1')
        self.assertEqual(evidence['sha256'],'5a08f47025d7d2502ca1434017098ba9ad26ab253cbfde8065aa4accc0d22afb')
        self.assertEqual(EXACT_PRESETS['pip']['26.3.1'],'pip-26.3.1')
        old=load_preset('pip-26.3');new=load_preset('pip-26.3.1')
        self.assertEqual(len(evidence['commands']),17);self.assertEqual(len(new),85)
        self.assertEqual(sum(map(len,new.values())),4270)
        self.assertEqual(catalog_scope(old,'structured'),catalog_scope(new,'structured'))
        for key,flags in new.items():
            self.assertEqual(flags,old[key]);self.assertEqual(len(flags),evidence['commands'][key[-1]]['option_spellings'])
        from docflags_presets import PRESETS
        for refs in PRESETS['pip-26.3.1']['sources'].values():self.assertEqual(refs,(evidence['url'],evidence['metadata_url']))
        self.assertEqual(source_lint(fenced('pip install --only-deps package'),new,shell_mode='structured'),([],1))
        self.assertEqual([x['flag'] for x in source_lint(fenced('pip install --docflags-absent-fixture'),new,shell_mode='structured')[0]],['--docflags-absent-fixture'])

    def test_optparse_angle_metavar(self):
        parsed = parse_help('Usage:\n  pip install [options]\n\nInstall Options:\n  --group <[path:]group>   Install a dependency group\n\nGeneral Options:\n  -q, --quiet  Quiet\n')
        self.assertEqual(parsed['--group'],('--group',True))
        self.assertEqual(parsed['-q'],('--quiet',False))
    def test_structured_routing_and_safety(self):
        catalog=load_preset('pip-26.3')
        text=fenced('pip install --group dev','python -m pip --quiet install --no-deps pkg',
                    'pip3 --disable-pip-version-check install --unknown pkg',
                    'python3 -m pip list --format json', 'python3 -m pip --unknown install pkg',
                    'python -m unrelated --unknown', 'python -m pip --python other install --unknown',
                    'py -m pip download --destination-directory DIR -r requirements.txt')
        findings,count=source_lint(text,catalog,shell_mode='structured')
        self.assertEqual(count,5)
        self.assertEqual([(x['line'],x['flag']) for x in findings],[(4,'--unknown')])
    def test_version_comparison(self):
        old=load_preset('pip-25.3');new=load_preset('pip-26.3')
        text=fenced('pip install --only-deps package','python -m pip install --no-deps package')
        findings,count=source_lint(text,old,shell_mode='structured')
        self.assertEqual(count,2);self.assertEqual([x['flag'] for x in findings],['--only-deps'])
        self.assertEqual(source_lint(text,new,shell_mode='structured'),([],2))
        report=migration_lint(text,new,old)
        self.assertEqual([(x['option'],x['kind']) for x in report['findings']],[('--only-deps','missing-in-target')])

import json
from pathlib import Path
import unittest
from docflags import source_lint
from docflags_onboarding import merge_presets
from docflags_presets import load_preset
from docflags_suggest import suggest_from_metadata


def fenced(*lines):
    return '```bash\n' + '\n'.join(lines) + '\n```\n'


class BuildxTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof = json.loads((Path(__file__).parent.parent/'fixtures/presets/buildx-provenance.json').read_text())
        cls.buildx = load_preset('buildx-0.20.1')
        cls.docker = load_preset('docker-27.5.1')
        cls.both = merge_presets(['docker-27.5.1','buildx-0.20.1','compose-2.39.4'],load_preset)

    def test_inventory_and_hidden_flags(self):
        self.assertEqual(len(self.proof['canonical_leaves']),19)
        self.assertEqual(self.proof['callable_parents'],['history inspect'])
        self.assertEqual(len(self.buildx),26)
        self.assertEqual(sum(map(len,self.buildx.values())),494)
        self.assertFalse(set(self.docker) & set(self.buildx))
        for name, proof in self.proof['commands'].items():
            flags = self.buildx[tuple(('docker buildx '+name).split())]
            self.assertEqual(len(flags),proof['option_spellings'])
            for path in proof['paths']:
                self.assertEqual(flags,self.buildx[tuple(path.split())],path)
            for spelling, (canonical,takes,_) in proof['hidden'].items():
                self.assertEqual(flags[spelling],(canonical,takes))
        self.assertNotIn(('docker','buildx','history'),self.buildx)
        self.assertNotIn(('docker','buildx','debug'),self.buildx)
        self.assertNotIn(('docker','buildx','install'),self.buildx)
        self.assertEqual(self.buildx[('docker','buildx','build')]['--check'],('--check',False))
        self.assertEqual(self.buildx[('docker','buildx','build')]['--provenance'],('--provenance',True))

    def test_every_prefix_detects_a_bad_option(self):
        commands = [' '.join(k) for k in sorted(self.buildx)]
        findings,count = source_lint(fenced(*(cmd+' --docflags-sentinel-unknown' for cmd in commands)),self.both,shell_mode='structured')
        self.assertEqual(count,len(commands))
        self.assertEqual([x['line'] for x in findings],list(range(2,len(commands)+2)))
        self.assertTrue(all(x['flag']=='--docflags-sentinel-unknown' for x in findings))

    def test_explicit_version_and_routing(self):
        doc = fenced('docker --context sample buildx --builder builder history --debug inspect attachment --help',
                     'docker --config dir buildx create --config cfg.toml --name builder',
                     'docker buildx b --memory 1g --platform linux/amd64 .',
                     'docker build --cache-to type=local .',
                     'docker image build --check --docflags-bad .',
                     'docker builder build --provenance=true .',
                     'docker builder prune --keep-storage 1gb',
                     'docker buildx bake --list-targets --docflags-bad',
                     'docker buildx history inspect ref --docflags-bad',
                     'docker buildx build --context sample .',
                     'docker --context sample compose up -d',
                     'docker buildx debug --docflags-bad')
        findings,count=source_lint(doc,self.both,shell_mode='structured')
        self.assertEqual(count,11)
        self.assertEqual([(x['line'],x['flag']) for x in findings],[(6,'--docflags-bad'),(9,'--docflags-bad'),(10,'--docflags-bad'),(11,'--context')])
        sample=fenced('docker build --platform linux/arm64 .')
        self.assertEqual(source_lint(sample,self.docker,shell_mode='structured'),([],0))
        self.assertEqual(source_lint(sample,self.buildx,shell_mode='structured'),([],1))
        self.assertEqual(source_lint(fenced('docker --context sample buildx build --platform linux/amd64 .'),self.buildx,shell_mode='structured'),([],0))

    def test_exact_metadata_suggestion(self):
        report=suggest_from_metadata({'.tool-versions':'docker-buildx 0.20.1\ndocker 27.5.1\n'})
        by_family={row['family']:row for row in report['tools']}
        self.assertEqual(by_family['buildx']['status'],'exact-declaration')
        self.assertEqual(by_family['docker']['status'],'exact-declaration')
        self.assertEqual(by_family['buildx']['suggested_preset'],'buildx-0.20.1')


class Buildx0391CatalogTests(unittest.TestCase):
    def test_exact_native_inventory_new_options_and_old_scope_unchanged(self):
        import json
        from pathlib import Path
        evidence=json.loads((Path(__file__).resolve().parents[1]/'fixtures/presets/buildx-0-39-1-provenance.json').read_text())
        self.assertEqual(evidence['version'],'0.39.1');self.assertEqual(len(evidence['canonical_leaves']),25)
        self.assertEqual(evidence['abstained_scopes'],[]);self.assertEqual(evidence['callable_parents'],['history inspect'])
        old=load_preset('buildx-0.20.1');new=load_preset('buildx-0.39.1')
        self.assertEqual(len(new),28);self.assertEqual(sum(len(x) for x in new.values()),415)
        self.assertNotIn('--resource',old[('docker','buildx','build')]);self.assertEqual(new[('docker','buildx','build')]['--resource'],('--resource',True))
        self.assertNotIn('--jobs',old[('docker','buildx','bake')]);self.assertEqual(new[('docker','buildx','bake')]['--jobs'],('--jobs',True))
        self.assertIn(('docker','buildx','policy','eval'),new);self.assertNotIn(('docker','buildx','replay'),new)
        self.assertNotIn(('docker','build'),new)
        from docflags import source_lint
        text='```sh\ndocker buildx build --resource memory=2g .\ndocker buildx bake --jobs 2\n```'
        self.assertEqual(source_lint(text,new,shell_mode='structured'),([],2))
        prior,count=source_lint(text,old,shell_mode='structured');self.assertEqual(count,2);self.assertEqual([x['flag'] for x in prior],['--resource','--jobs'])
        mutant='```sh\ndocker buildx --builder sample build --check --docflags-0391-absent .\n```'
        findings,count=source_lint(mutant,new,shell_mode='structured');self.assertEqual(count,1);self.assertEqual([x['flag'] for x in findings],['--docflags-0391-absent'])


if __name__=='__main__':
    unittest.main()

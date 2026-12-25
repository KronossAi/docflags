import json
from pathlib import Path
import unittest
from docflags import source_lint
from docflags_presets import load_preset
from docflags_git_config_submodule_presets import GIT_CONFIG_SUBMODULE_PRESET


def fenced(*lines):
    return ' ```bash\n'.lstrip()+'\n'.join(lines)+'\n```\n'


class GitConfigSubmoduleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof = json.loads((Path(__file__).parent.parent/'fixtures/presets/git-config-submodule-provenance.json').read_text())
        cls.git = load_preset('git-2.56.1')

    def test_inventory(self):
        names = GIT_CONFIG_SUBMODULE_PRESET['commands']
        self.assertEqual(len(names), 13)
        self.assertEqual(sum(self.proof['counts'].values()), 162)
        for key, n in self.proof['counts'].items():
            self.assertEqual(len(self.git[tuple(key.split())]), n)
        config = self.git[('git','config')]
        self.assertEqual(config['--get'], ('--get', False))
        self.assertEqual(config['-t'], ('--type', True))
        self.assertNotIn('--no-get', config)
        self.assertNotIn('--regexp', config)
        for row in self.proof['legacy_config']:
            for name, spec in row['spellings'].items():
                self.assertEqual(config[name], tuple(spec))
        for key, row in self.proof['wrapper'].items():
            for name, spec in row['spellings'].items():
                self.assertEqual(self.git[tuple(key.split())][name], tuple(spec))

    def test_unknown_for_each_scope(self):
        names = sorted(GIT_CONFIG_SUBMODULE_PRESET['commands'])
        findings, count = source_lint(fenced(*(name+' --docflags-sentinel-unknown' for name in names)),self.git,shell_mode='structured')
        self.assertEqual(count, len(names))
        self.assertEqual([x['line'] for x in findings], list(range(2,len(names)+2)))

    def test_dispatch_and_payload(self):
        doc = fenced('git config --global --get user.name',
                     'git config get --global --all user.name',
                     'git config --file=example --no-type --get user.name',
                     'git config --global --regexp user.name',
                     'git config get --get user.name',
                     'git config user.name --payload',
                     'git submodule --quiet status --recursive',
                     'git -C repo submodule --cached --quiet summary --summary-limit 3',
                     'git submodule --cached',
                     'git submodule status --recursiv',
                     'git submodule update -j4 --init --no-fetch',
                     'git submodule update -j4 --docflags-invalid',
                     'git submodule foreach --recursive git reset --payload',
                     'git submodule add --branch main --reference other repo path --payload',
                     'git submodule status --no-recursive',
                     'git submodule --quiet summary --quiet',
                     'git submodule --quiet update --docflags-invalid',
                     'git config --global --get user.name --payload',
                     'git submodule absorbgitdirs --super-prefix=path --docflags-invalid')
        findings, count = source_lint(doc,self.git,shell_mode='structured')
        self.assertEqual(count,19)
        self.assertEqual([(x['line'], x['flag']) for x in findings],
                         [(5,'--regexp'), (6,'--get'), (11,'--recursiv'),
                          (13,'--docflags-invalid'),(16,'--no-recursive'),
                          (17,'--quiet'),(18,'--docflags-invalid'),(20,'--docflags-invalid')])

import json
from pathlib import Path
import unittest
from docflags import source_lint
from docflags_onboarding import merge_presets
from docflags_presets import load_preset
from docflags_docker_expanded_presets import (
    DOCKER_EXPANDED_COMMANDS, DOCKER_EXPANDED_ALIASES, COMPOSE_EXPANDED_COMMANDS,
)


def fenced(*lines):
    return '```bash\n'+'\n'.join(lines)+'\n```\n'


class DockerExpandedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof = json.loads((Path(__file__).parent.parent/'fixtures/presets/docker-expanded-provenance.json').read_text())
        cls.docker = load_preset('docker-27.5.1')
        cls.compose = load_preset('compose-2.39.4')
        cls.both = merge_presets(['docker-27.5.1', 'compose-2.39.4'], load_preset)

    def test_inventory_and_reference_flags(self):
        evidence = self.proof['docker']
        excluded = set(evidence['excluded_forwarded_paths'])
        leaf_paths = set(evidence['documented_leaf_paths'])
        self.assertEqual(len(leaf_paths), 168)
        self.assertEqual(excluded, {'docker build', 'docker image build', 'docker builder build', 'docker builder prune'})
        self.assertEqual(set(' '.join(k) for k in self.docker) & leaf_paths, leaf_paths - excluded)
        self.assertFalse(excluded & set(' '.join(k) for k in self.docker))
        self.assertNotIn(('docker','system','dial-stdio'), self.docker)
        for command, item in evidence['reference_evidence'].items():
            flags = self.docker[tuple(command.split())]
            for alias in item['aliases']:
                self.assertEqual(flags, self.docker[tuple(alias.split())], alias)
            if command not in DOCKER_EXPANDED_COMMANDS:
                continue
            for spellings, typ in item['options']:
                long = next(f for f in spellings if f.startswith('--'))
                for spelling in spellings:
                    self.assertEqual(flags[spelling], (long, typ != 'bool'), (command, spelling))
        self.assertEqual(len(self.docker), 193)

    def test_compose_inventory_and_alias(self):
        data = self.proof['compose']
        self.assertEqual(len(data['canonical_leaves']), 37)
        for cmd in data['canonical_leaves']:
            self.assertEqual(self.compose[tuple(('docker compose '+cmd).split())], self.compose[tuple(('docker-compose '+cmd).split())])
        for cmd, item in data['new_commands'].items():
            flags = self.compose[tuple(('docker compose '+cmd).split())]
            self.assertEqual(len(flags), item['registered_option_spellings'])
            if item['alias']:
                self.assertEqual(flags, self.compose[tuple(('docker compose '+item['alias']).split())])
        self.assertNotIn(('docker','compose','bridge'), self.compose)
        self.assertEqual(len(self.compose), 76)

    def test_every_new_prefix_detects_a_bad_option(self):
        names = sorted(set(DOCKER_EXPANDED_COMMANDS) | set(DOCKER_EXPANDED_ALIASES) | set(COMPOSE_EXPANDED_COMMANDS))
        findings, checked = source_lint(fenced(*(name+' --docflags-sentinel-unknown' for name in names)), self.both, shell_mode='structured')
        self.assertEqual(checked, len(names))
        self.assertEqual([x['line'] for x in findings], list(range(2,len(names)+2)))
        self.assertTrue(all(x['flag']=='--docflags-sentinel-unknown' for x in findings))

    def test_known_options_nested_scopes_and_payloads(self):
        doc = fenced('docker --context test stack --orchestrator swarm deploy --compose-file sample.yml demo',
                     'docker stack deploy --orchestrator swarm -c sample.yml demo',
                     'docker --context test compose -f sample.yml bridge --dry-run transformations ls --quiet',
                     'docker-compose -f sample.yml bridge transformations create -f base output',
                     'docker compose bridge convert --output out --transformation example',
                     'docker compose bridge -f sample.yml convert',
                     'docker compose bridge transformations list --file sample.yml',
                     'docker compose commit --pause=false --author author demo',
                     'docker service create --replicas 2 image command --payload',
                     'docker container top example -eo pid',
                     'docker image tag image tag --payload',
                     'docker commit --docflags-bad container',
                     'docker build --platform linux/arm64 .',
                     'docker builder prune --docflags-bad',
                     'docker compose bridge plugin-unknown --docflags-bad')
        findings, checked = source_lint(doc,self.both,shell_mode='structured')
        self.assertEqual(checked, 11)
        self.assertEqual([(x['line'], x['flag']) for x in findings], [(8,'--file'), (13,'--docflags-bad')])


if __name__ == '__main__':
    unittest.main()

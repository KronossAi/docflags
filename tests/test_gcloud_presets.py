"""Versioned GA Google Cloud CLI parser registrations and routing."""
import hashlib
import json
from pathlib import Path
import unittest
from docflags import source_lint
from docflags_presets import load_preset


def fenced(*lines):
    return '```bash\n' + '\n'.join(lines) + '\n```\n'


class GoogleCloudPresets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.specs = load_preset('gcloud-596.0.2')

    def test_inventory(self):
        proof = json.loads((Path(__file__).parents[1] / 'fixtures/presets/gcloud-provenance.json').read_text())
        self.assertEqual({' '.join(k): len(v) for k,v in self.specs.items()}, proof['commands'])
        inventory = {' '.join(k):v for k,v in self.specs.items()}
        digest = hashlib.sha256(json.dumps(inventory,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        self.assertEqual(digest, proof['flag_inventory_sha256'])
        for name in proof['load_errors']:
            self.assertNotIn(tuple(name.split()), self.specs)
        invalid = '--not-a-docflags-option-xyz'
        rows, n = source_lint(fenced(*(' '.join(k) + ' ' + invalid for k in self.specs)), self.specs)
        self.assertEqual((len(rows), n), (1503, 1503))
        self.assertTrue(all(x['flag'] == invalid for x in rows))

    def test_scopes_and_exact_flags(self):
        examples = fenced('gcloud --project demo compute instances list --zones europe-west1-b',
                          'gcloud compute --project demo instances list --limit 3',
                          'gcloud run deploy demo --image image --region europe-west1 --no-allow-unauthenticated',
                          'gcloud storage cp -r ./dir gs://example',
                          'gcloud secrets versions access latest --secret example',
                          'gcloud compute instances list --lim 3',
                          'gcloud run deploy demo --invalid-flag example',
                          'gcloud beta run deploy demo --invalid-flag example',
                          'gcloud run worker-pools deploy demo --invalid-flag example')
        rows, n = source_lint(examples, self.specs, shell_mode='structured')
        self.assertEqual(n, 7)
        self.assertEqual([x['flag'] for x in rows], ['--lim', '--invalid-flag'])
        self.assertEqual(self.specs[('gcloud','compute','instances','list')]['-r'], ('--regexp', True))

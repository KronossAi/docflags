import copy
import json
from pathlib import Path
import unittest
from tools.catalog_snapshot import snapshot,compare
from docflags_presets import PRESETS
from unittest.mock import patch

ROOT=Path(__file__).parent.parent
class MaintenanceSnapshotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.current=snapshot();cls.reference=json.loads((ROOT/'fixtures/presets/catalog-maintenance-snapshot.json').read_text())
    def test_exact_inventory_gate(self):
        self.assertEqual(self.current,self.reference)
        self.assertEqual(len(self.current['presets']),29)
        self.assertEqual(sum(r['command_prefixes'] for r in self.current['presets']),11444)
        self.assertEqual(sum(r['option_spellings'] for r in self.current['presets']),375240)
        self.assertEqual(sum(r['source_references'] for r in self.current['presets']),22256)
        self.assertEqual(len(self.current['evidence_files']),35)
        self.assertFalse(any(compare(self.reference,self.current).values()))
        kubectl=next(r for r in self.current['presets'] if r['preset']=='kubectl-1.35');self.assertEqual(kubectl['version'],'1.35.0')
    def test_drift_classifies_version_addition_separately(self):
        altered=copy.deepcopy(self.reference);removed=altered['presets'].pop()['preset'];new=copy.deepcopy(altered['presets'][0]);new['preset']='demo-9.9.9';new['family']='demo';new['version']='9.9.9';altered['presets'].append(new)
        existing=altered['presets'][0];existing['catalog_digest']='sha256:'+'1'*64;existing['source_digest']='sha256:'+'2'*64
        file=altered['evidence_files'][0];file['sha256']='0'*64
        diff=compare(self.reference,altered);self.assertEqual(diff['new_presets'],['demo-9.9.9']);self.assertEqual(diff['removed_presets'],[removed]);self.assertEqual(diff['changed_existing_presets'],[{'preset':existing['preset'],'fields':['catalog_digest','source_digest']}]);self.assertEqual(diff['changed_evidence_files'],[file['file']])
    def test_bad_reference_and_missing_source_are_rejected(self):
        broken=copy.deepcopy(self.reference);broken['evidence_files'][0]['file']='../../secret.json'
        with self.assertRaises(ValueError):compare(broken,self.current)
        original=PRESETS['ansible-core-2.21.7'];mutated=dict(original);mutated['sources']=dict(original['sources']);mutated['sources'].pop(next(iter(mutated['sources'])))
        with patch.dict(PRESETS,{'ansible-core-2.21.7':mutated}):
            with self.assertRaisesRegex(ValueError,'source coverage'):snapshot()

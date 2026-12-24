"""Azure CLI parser-backed version scope and conservative abbreviations."""
import hashlib
import json
from pathlib import Path
import unittest
from docflags import source_lint
from docflags_presets import load_preset


def fenced(*lines):
    return '```bash\n'+'\n'.join(lines)+'\n```\n'


class AzurePresets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.specs = load_preset('azure-cli-2.94.1')

    def test_inventory(self):
        proof = json.loads((Path(__file__).parents[1]/'fixtures/presets/azure-provenance.json').read_text())
        inventory = {' '.join(k):v for k,v in self.specs.items()}
        self.assertEqual({k:len(v) for k,v in inventory.items()}, proof['commands'])
        self.assertEqual(hashlib.sha256(json.dumps(inventory,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
                         proof['flag_inventory_sha256'])
        self.assertEqual(len(proof['exact_probe_spelling_counts']),31)
        self.assertNotIn(('az','ad','app','permission','grant'),self.specs)
        invalid = '--not-a-docflags-option-xyz'
        rows,n = source_lint(fenced(*(' '.join(k)+' '+invalid for k in self.specs)), self.specs)
        self.assertEqual((len(rows),n),(len(inventory),len(inventory)))
        self.assertTrue(all(x['flag']==invalid for x in rows))

    def test_real_scopes_and_abbreviations(self):
        examples = fenced('az group create --resource-group demo --location francecentral',
                          'az vm create -g demo -n sample --image Ubuntu2204 --size Standard_B1s',
                          'az aks get-credentials -g demo -n sample --overwrite-existing',
                          'az storage blob upload --account-name demo --container-name test --name file --file file --auth-mode login',
                          'az network vnet create -g demo -n sample --address-prefixes 10.0.0.0/16',
                          'az rest --method get --url https://example.invalid/',
                          'az group list --out json',
                          'az group list --outputt json',
                          'az group list --resource-group invalid',
                          'az devops project list --unknown',
                          'az ad app permission grant --client-id id',
                          'az --output json group list')
        rows,n=source_lint(examples,self.specs,shell_mode='structured')
        self.assertEqual(n,9)
        self.assertEqual([x['flag'] for x in rows],['--outputt','--resource-group'])
        self.assertEqual(self.specs[('az','group','create')]['-g'],('--name',True))

"""Verified closed built-in groups; external extension commands stay unresolved."""
import json
from pathlib import Path
import tempfile
import unittest
from docflags_command_detection import AZURE_BUILTIN_CHILDREN,builtin_command_resolution
from docflags_discovery import discover

ROOT=Path(__file__).resolve().parents[1]

class AzureCommandInventoryTests(unittest.TestCase):
    def test_native_group_provenance(self):
        proof=json.loads((ROOT/'fixtures/presets/azure-command-inventory-provenance.json').read_text())
        self.assertEqual(len(proof['groups']),23)
        self.assertEqual(sum(len(x['children']) for x in proof['groups'].values()),358)
        self.assertEqual(len(proof['omitted']),7)
        self.assertEqual(AZURE_BUILTIN_CHILDREN,{key:tuple(row['children']) for key,row in proof['groups'].items()})
        for group,row in proof['groups'].items():
            self.assertNotEqual(row['native_unknown_help_exit'],0)
            self.assertTrue(set(row['visible_help_children'])<=set(row['children']))
            self.assertEqual(builtin_command_resolution([*group.split(),proof['unknown_control'],'--help'],{'azure-cli-2.94.1'}),(group,'catalog-subcommand-absent-built-in'))
            for child in row['children']:
                self.assertIsNone(builtin_command_resolution([*group.split(),child,'--help'],{'azure-cli-2.94.1'}))
        for group in proof['omitted']:
            self.assertIsNone(builtin_command_resolution(['az',group,proof['unknown_control']],{'azure-cli-2.94.1'}))

    def test_unknown_builtin_not_runtime_rejected(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work);(root/'README.md').write_text('```sh\naz account invented\naz account show --output json\naz storage invented\naz imaginary invented\naz account --help\n```\n')
            r=discover(root,presets=['azure-cli-2.94.1'],interpret=True)
            self.assertEqual(r['status_counts']['catalog-subcommand-absent-built-in'],1)
            row=next(x for x in r['commands'] if x['status']=='catalog-subcommand-absent-built-in')
            self.assertEqual(row['name'],'az account');self.assertIn('show',row['expected_subcommands'])
            self.assertIn('extensions',row['scope_note'])
            self.assertEqual(r['interpretation']['summary']['built-in-subcommand-absent'],1)
            self.assertNotIn('command-rejected',r['interpretation']['summary'])
            self.assertIsNone(builtin_command_resolution(['az','account','invented'],set()))
            self.assertIsNone(builtin_command_resolution(['az','account','--unknown','invented'],{'azure-cli-2.94.1'}))

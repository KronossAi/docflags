import json, re, subprocess, sys, unittest
from pathlib import Path
from docflags import __version__
from docflags_presets import PRESETS
ROOT=Path(__file__).resolve().parents[1]
class CliVersionTests(unittest.TestCase):
    def run_cli(self,*args):return subprocess.check_output([sys.executable,str(ROOT/'docflags.py'),*args],text=True)
    def test_version_matches_packaging(self):
        self.assertEqual(self.run_cli('--version').strip(),'docflags '+__version__)
        project=(ROOT/'pyproject.toml').read_text()
        self.assertEqual(re.search(r'^version = "([^"]+)"$',project,re.M)[1],__version__)
    def test_machine_readable_preset_inventory(self):
        data=json.loads(self.run_cli('--list-presets','--format','json'))
        self.assertEqual(data['version'],__version__)
        self.assertEqual({x['name'] for x in data['presets']},set(PRESETS))
        self.assertEqual(sum(x['command_count'] for x in data['presets']),sum(len(x['commands']) for x in PRESETS.values()))
        rg=next(x for x in data['presets'] if x['name']=='ripgrep-15.2.0')
        self.assertEqual(rg['option_spelling_count'],189)
        self.assertTrue(rg['sources']['rg'])
    def test_compact_filtered_inventory(self):
        data=json.loads(self.run_cli('--list-presets','--format','json','--summary-only'))
        self.assertEqual(len(data['presets']),len(PRESETS))
        self.assertTrue(all(not p['commands'] and not p['sources'] and p['command_count']>0 for p in data['presets']))
        data=json.loads(self.run_cli('--list-presets','--preset-name','awscli-2.44.8','--command-prefix','aws s3','--format','json'))
        self.assertEqual(len(data['presets']),1)
        self.assertEqual(data['presets'][0]['command_count'],9)
        self.assertEqual(set(data['presets'][0]['commands']),set(data['presets'][0]['sources']))

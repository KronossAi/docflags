"""Versioned Windows parser controls from the real Windows Actions runner."""
import json
from pathlib import Path
import unittest
from docflags import source_lint
from docflags_onboarding import merge_presets
from docflags_presets import load_preset

ROOT=Path(__file__).resolve().parents[1]

def fenced(*rows,lang='powershell'):
    return '```'+lang+'\n'+'\n'.join(rows)+'\n```\n'

class WindowsPresetsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof=json.loads((ROOT/'fixtures/presets/windows-native-provenance.json').read_text())
        cls.specs=merge_presets(['curl-windows-8.21.0','powershell-windows-7.6.11','choco-windows-2.8.0'],load_preset)

    def test_exact_native_version_and_option_inventory(self):
        self.assertTrue(self.proof['curl.exe']['version'].startswith('curl 8.21.0 (Windows)'))
        self.assertEqual(self.proof['curl.exe']['valid_cluster_exit'],0)
        self.assertNotEqual(self.proof['curl.exe']['unknown_flag_exit'],0)
        curl=self.specs[('curl.exe',)]
        self.assertEqual(len(curl),605)
        for row in self.proof['curl.exe']['declarations']:
            self.assertEqual(curl[row['long']][1],row['requires_value'])
            if row['short']:self.assertEqual(curl[row['short']],curl[row['long']])
        self.assertEqual(self.proof['powershell_core']['version'],'7.6.11')
        self.assertNotEqual(self.proof['windows_powershell']['version'],'7.6.11')
        self.assertIn('NamedParameterNotFound',self.proof['powershell_core']['native_controls']['unknown_parameter']['error'])
        self.assertEqual(len(self.proof['powershell_core']['parameters']),23)
        self.assertIn('-ProgressAction',self.specs[('Move-Item',)])
        self.assertNotIn('-UseTransaction',self.specs[('Move-Item',)])

    def test_five_resolved_windows_shapes(self):
        docs=fenced('curl.exe -Lo kind-amd64.exe https://example.invalid/kind-amd64.exe',
                    r'Move-Item .\kind-amd64.exe c:\bin\kind.exe',
                    'curl.exe -Lo kind-arm64.exe https://example.invalid/kind-arm64.exe',
                    r'Move-Item .\kind-arm64.exe c:\bin\kind.exe',
                    'choco install kind')
        statuses=[]
        self.assertEqual(source_lint(docs,self.specs,shell_mode='structured',strict_options=True,on_check_status=lambda _,x:statuses.append(x)),([],5))
        self.assertEqual(statuses,['scanned-to-parser-end']*4+['positional-payload-boundary'])
        # Distinguish the Windows executable from the PowerShell alias
        # Invoke-WebRequest and from POSIX curl.
        for lang,row in [('powershell','curl -Lo sample https://example.invalid'),('bash','curl.exe -Lo sample https://example.invalid'),
                         ('bash',r'Move-Item .\sample c:\bin\sample'),('bash','choco install kind')]:
            self.assertEqual(source_lint(fenced(row,lang=lang),self.specs,shell_mode='structured'),([],0))

    def test_cmdlet_binding_case_alias_and_abstention(self):
        docs=fenced(r'move-item -pAtH .\sample -Destination c:\tmp\sample',
                    r'Move-Item -LP .\sample -Destination c:\tmp\sample -wi',
                    r'Move-Item -DocFlagsAbsentWindows .\sample c:\tmp\sample',
                    r'Move-Item -P .\sample c:\tmp\sample',
                    r'Move-Item -DocFlagsAbsentWindows HKLM:\A HKLM:\B',
                    r'Move-Item -Path .\sample -LiteralPath .\sample -Destination c:\tmp\sample')
        statuses=[];findings,n=source_lint(docs,self.specs,shell_mode='structured',strict_options=True,on_check_status=lambda _,x:statuses.append(x))
        self.assertEqual(n,6);self.assertEqual([x['flag'] for x in findings],['-DocFlagsAbsentWindows'])
        self.assertEqual(statuses,['scanned-to-parser-end','scanned-to-parser-end','unknown-option','powershell-ambiguous-parameter','powershell-provider-unresolved','powershell-binding-unresolved'])

    def test_chocolatey_help_and_payload_are_not_full_parser(self):
        statuses=[];rows,n=source_lint(fenced('choco install kind','choco install --help','choco install kind --unverified','choco install --invented'),self.specs,shell_mode='structured',strict_options=True,on_check_status=lambda _,x:statuses.append(x))
        self.assertEqual((rows,n),([],2));self.assertEqual(statuses,['positional-payload-boundary','early-exit-option'])
        rows,n=source_lint(fenced('curl.exe --invented --help'),self.specs,shell_mode='structured',strict_options=True)
        self.assertEqual(n,1);self.assertEqual(rows[0]['flag'],'--invented')

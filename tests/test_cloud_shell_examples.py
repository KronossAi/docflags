"""Cloud documentation fence labels and bounded initial scalar bindings."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from docflags import source_lint, command_records
from docflags_presets import load_preset
from docflags_shell import OPAQUE
from docflags_mcp import lint_document_with_presets


def fenced(*lines, lang='azurecli'):
    return '```'+lang+'\n'+'\n'.join(lines)+'\n```\n'


class CloudShellExamples(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.specs=load_preset('azure-cli-2.94.1')

    def test_explicit_microsoft_labels_and_coordinates(self):
        text=''.join(fenced('az group create -n demo --location francecentral --unknown',lang=lang)
                     for lang in ('azurecli','azurecli-interactive','azurepowershell','azurepowershell-interactive'))
        for mode in ('conservative','structured'):
            rows,n=source_lint(text,self.specs,shell_mode=mode)
            self.assertEqual(n,4)
            self.assertEqual([x['line'] for x in rows],[2,5,8,11])
            self.assertTrue(all(x['flag']=='--unknown' for x in rows))
        self.assertEqual(source_lint(fenced('az group create --unknown',lang='azurecli-output'),self.specs,shell_mode='structured'),([],0))

    def test_initial_literals_preserve_exact_locations_without_expansion(self):
        text=fenced('RG="demo-group"','NAME=sample # literal','',
                    'az vm create -g $RG \\', '  -n ${NAME} --imagess Ubuntu2204')
        self.assertEqual(source_lint(text,self.specs),([],0))
        rows,n=source_lint(text,self.specs,shell_mode='structured')
        self.assertEqual(n,1)
        self.assertEqual([(x['line'],x['flag_line'],x['column'],x['flag'],x['suggestion']) for x in rows],[(5,6,14,'--imagess','--image')])
        records=list(command_records(text,self.specs,shell_mode='structured'))
        matched=[tokens for _,tokens,key in records if key]
        self.assertEqual(matched[0][4],OPAQUE)
        self.assertNotIn(OPAQUE,json.dumps(rows))
        self.assertNotIn('demo-group',json.dumps(rows))
        clean=text.replace('--imagess','--image')
        self.assertEqual(source_lint(clean,self.specs,shell_mode='structured'),([],1))

    def test_only_initial_safe_scalar_assignments(self):
        unsafe=[('RG="two words"','az group show -n $RG --unknown'),
                ('RG="--another-option"','az group show -n $RG --unknown'),
                ('RG="*"','az group show -n $RG --unknown'),
                ('RG=','az group show -n $RG --unknown'),
                ('RG=$(echo demo)','az group show -n $RG --unknown'),
                ('RG="demo"#$(echo x)','az group show -n $RG --unknown'),
                ('RG=demo','IFS=x','az group show -n $RG --unknown'),
                ('RG=demo','echo demo','az group show -n $RG --unknown'),
                ('RG=demo','RG="$OTHER"','az group show -n $RG --unknown'),
                ('RG=demo','az group show -n $OTHER --unknown'),
                ('RG=demo','az group show -n $RG; az group show --unknown'),
                ('RG=demo','echo hi && az group show -n $RG --unknown'),
                ('RG=demo','az group show --$RG --unknown'),
                ('RG=demo','az group show -n ${RG:-foo} --unknown'),
                ('RG=demo','az group show -n $RG > out --unknown'),
                ('RG=demo','az group show -n "$OTHER" --unknown')]
        for lines in unsafe:
            with self.subTest(lines=lines):
                self.assertEqual(source_lint(fenced(*lines),self.specs,shell_mode='structured'),([],0))
        self.assertEqual(len(source_lint(fenced('RG=demo','az group show -n "$RG" --unknown'),self.specs,shell_mode='structured')[0]),1)
        text=fenced('RG=demo','az group show -n $RG','az group show -n $RG --unknown')
        self.assertEqual(source_lint(text,self.specs,shell_mode='structured'),([],1))
        text=fenced('RG=demo')+fenced('az group show -n $RG --unknown')
        self.assertEqual(source_lint(text,self.specs,shell_mode='structured'),([],0))
        # Console transcripts, PowerShell and unlabelled output do not infer state.
        for lang in ('console','azurepowershell','text','zsh'):
            self.assertEqual(source_lint(fenced('RG=demo','az group show -n $RG --unknown',lang=lang),self.specs,shell_mode='structured'),([],0))

    def test_same_rules_in_rst_asciidoc_and_mcp(self):
        docs={
            'rst':'.. code-block:: azurecli\n\n   RG=demo\n   az group show -n $RG --unknown\n',
            'asciidoc':'[source,azurecli-interactive]\n----\nRG=demo\naz group show -n $RG --unknown\n----\n',
        }
        for kind,doc in docs.items():
            rows,n=source_lint(doc,self.specs,shell_mode='structured',document_format=kind)
            self.assertEqual((len(rows),n),(1,1))
            self.assertEqual(rows[0]['flag_line'],4)
            report=lint_document_with_presets(doc,kind,['azure-cli-2.94.1'],shell_mode='structured')
            self.assertEqual(report.finding_count,1)

    def test_cli_audit_and_lint_agree(self):
        root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as work:
            path=Path(work)/'sample.md'
            path.write_text(fenced('RG=demo','az group show -n $RG --unknown'))
            cmd=[sys.executable,str(root/'docflags.py'),'audit','--root',work,'--preset','azure-cli-2.94.1','--shell-mode','structured','--format','json']
            audit=subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(audit.returncode,1,audit.stderr)
            report=json.loads(audit.stdout)
            self.assertEqual(report['summary']['checked'],1)
            self.assertEqual(report['findings'][0]['flag'],'--unknown')
            self.assertEqual(report['findings'][0]['flag_line'],3)

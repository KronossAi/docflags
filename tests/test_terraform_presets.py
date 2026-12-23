import json
from pathlib import Path
import unittest
from docflags import parse_help, source_lint
from docflags_presets import load_preset
from docflags_onboarding import merge_presets

ROOT=Path(__file__).resolve().parents[1]
def fenced(*lines):return '```bash\n'+'\n'.join(lines)+'\n```\n'

class TerraformPresets(unittest.TestCase):
    def test_source_backed_presets_provenance(self):
        data=json.loads((ROOT/'fixtures/presets/terraform-provenance.json').read_text())
        specs=load_preset('terraform-1.11.4')
        self.assertEqual(len(specs),24)
        for key,flags in specs.items():
            self.assertEqual(len(flags),data['commands'][' '.join(key)]['registered_and_preprocessed_spellings'])
        self.assertEqual(specs[('terraform','init')]['-plugin-dir'],('-plugin-dir',True))
        self.assertEqual(specs[('terraform','plan')]['--json'],('-json',False))
        self.assertIn('-var-file',specs[('terraform','destroy')])
        self.assertNotIn('--no-color',specs[('terraform','plan')]) # view preprocess matches exact spelling
    def test_help_parser_and_value_arity(self):
        source="Usage: terraform plan [options]\n\nPlan Customization Options:\n  -refresh=false     Skip refresh\n  -var 'foo=bar'      Value\n  -var-file=filename  File\n  -lock-timeout=0s   Timeout\n  -state, state-out, and -backup are legacy options\n"
        flags=parse_help(source)
        self.assertEqual(flags,{'-refresh':('-refresh',False),'-var':('-var',True),'-var-file':('-var-file',True),'-lock-timeout':('-lock-timeout',True)})
    def test_single_dash_option_and_known_aliases(self):
        specs=merge_presets(['terraform-1.11.4','gh-2.108.0'],load_preset)
        text=fenced('terraform plan -var "foo=bar" -out plan.tfplan -no-color',
                    'terraform plan -var-file foo -not-real', 'terraform apply -refresh-only -auto-approve',
                    'terraform fmt -check -recursive', 'terraform init -plugin-dir /some/path -upgrade',
                    'terraform plan --out plan -unknown', 'terraform apply plan.tfplan -something',
                    'terraform state mv -backup-out out foo bar', 'terraform -chdir=dir plan -invalid',
                    'gh pr list -L5 -zz','terraform plan -refresh=0 -lock=false -detailed-exitcode')
        for mode in ('structured','conservative'):
            findings,n=source_lint(text,specs,shell_mode=mode)
            self.assertEqual(n,11 if mode=="structured" else 10)
            expected=[(3,'-not-real'),(7,'-unknown')]
            if mode=="structured":expected.append((10,'-invalid'))
            self.assertEqual([(x['line'],x['flag']) for x in findings],expected)
    def test_prefix_only_chdir_boundaries(self):
        specs=load_preset('terraform-1.11.4')
        sample=fenced('terraform -chdir=dir plan -unknown', 'terraform -chdir dir plan -unknown',
                      'terraform -chdir= plan -unknown', 'terraform plan -chdir=dir',
                      'terraform -chdir=dir -chdir=other plan -unknown')
        findings,count=source_lint(sample,specs,shell_mode='structured')
        self.assertEqual(count,2)
        self.assertEqual([(x['line'],x['flag'],x['column']) for x in findings],[(2,'-unknown',27),(5,'-chdir',16)])

    def test_custom_help_single_dash_detection_does_not_change_other_cli(self):
        flags=parse_help('Usage: terraform plan [options]\n  -var-file=filename   File\n')
        findings,count=source_lint(fenced('terraform plan -var-fiel f'),{('terraform','plan'):flags},shell_mode='structured')
        self.assertEqual(count,1);self.assertEqual(findings[0]['suggestion'],'-var-file')

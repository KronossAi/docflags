"""AWS CLI v1 registrations, global scope, and safe static checks."""
import json
from pathlib import Path
import unittest
from docflags import source_lint
from docflags_presets import load_preset


def fenced(*lines):
    return '```bash\n' + '\n'.join(lines) + '\n```\n'


class AWSPresetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.specs = load_preset('awscli-1.46.3')

    def test_inventory(self):
        proof = json.loads((Path(__file__).parents[1] / 'fixtures/presets/aws-provenance.json').read_text())
        self.assertEqual(len(self.specs), 1807)
        self.assertEqual({' '.join(k): len(v) for k,v in self.specs.items()}, proof['commands'])
        invalid = '--not-a-docflags-option-xyz'
        lines = [' '.join(key) + ' ' + invalid for key in self.specs]
        rows, n = source_lint(fenced(*lines), self.specs)
        self.assertEqual((len(rows), n), (1807,1807))
        self.assertTrue(all(x['flag'] == invalid for x in rows))

    def test_real_parser_scopes(self):
        ec2 = self.specs[('aws','ec2','describe-instances')]
        self.assertFalse(ec2['--dry-run'][1])
        self.assertFalse(ec2['--no-dry-run'][1])
        self.assertTrue(ec2['--region'][1])
        self.assertFalse(ec2['--generate-cli-skeleton'][1])
        cp = self.specs[('aws','s3','cp')]
        self.assertFalse(cp['--dryrun'][1])
        self.assertNotIn('--dry-run', cp)
        self.assertNotIn('--recursive', self.specs[('aws','sts','get-caller-identity')])
        sample = fenced('aws --region eu-west-3 ec2 describe-instances --no-dry-run --filters Name=instance-state-name,Values=running',
                        'aws s3 --profile example cp ./data s3://example/ --recursive --dryrun',
                        'aws sts get-caller-identity --query Account --output text',
                        'aws s3api list-objects-v2 --bucket example --max-items 5',
                        'aws lambda update-function-code --function-name test --zip-file fileb://example.zip')
        self.assertEqual(source_lint(sample,self.specs,shell_mode='structured'), ([],5))

    def test_wrong_version_and_unknown_prefix(self):
        sample = fenced('aws ec2 describe-instances --cli-input-yaml file://example.yml',
                        'aws s3 cp data s3://test --dry-run',
                        'aws sts get-caller-identity --out text',
                        'aws unknown-service foo --bad')
        rows,n=source_lint(sample,self.specs,shell_mode='structured')
        self.assertEqual(n,3)
        self.assertEqual([x['flag'] for x in rows],['--cli-input-yaml','--dry-run'])

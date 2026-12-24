"""AWS CLI v2 exact parser inventory and migration compatibility."""
import json
from pathlib import Path
import unittest
from docflags import source_lint
from docflags_presets import load_preset
from docflags_migration import compare_catalogs
from docflags_onboarding import merge_presets
from docflags_routes import route_index,route_words


def fenced(*lines):return '```bash\n'+'\n'.join(lines)+'\n```\n'


class AWSV2PresetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.specs=load_preset('awscli-2.44.8')

    def test_inventory(self):
        proof=json.loads((Path(__file__).parents[1]/'fixtures/presets/aws-v2-provenance.json').read_text())
        self.assertEqual({' '.join(k):len(v) for k,v in self.specs.items()},proof['commands'])
        invalid='--not-a-docflags-option-xyz'
        rows,n=source_lint(fenced(*(' '.join(key)+' '+invalid for key in self.specs)),self.specs)
        self.assertEqual((len(rows),n),(3756,3756))
        self.assertTrue(all(x['flag']==invalid for x in rows))

    def test_version_scope(self):
        old=load_preset('awscli-1.46.3');old_flags=old[('aws','ec2','describe-instances')];new_flags=self.specs[('aws','ec2','describe-instances')]
        self.assertNotIn('--cli-input-yaml',old_flags);self.assertEqual(new_flags['--cli-input-yaml'],('--cli-input-yaml',True))
        self.assertIn('--v2-debug',old_flags);self.assertNotIn('--v2-debug',new_flags)
        delta=compare_catalogs(old,self.specs)
        self.assertGreater(len(delta['shared_commands']),1700)
        self.assertGreater(len(delta['target_only_coverage']),1900)
        with self.assertRaises(ValueError):merge_presets(['awscli-1.46.3','awscli-2.44.8'],load_preset)
        sample=fenced('aws --region eu-west-3 ec2 describe-instances --cli-input-yaml file://example.yml --no-cli-pager',
                      'aws s3 --profile example cp data s3://example --no-overwrite --dryrun',
                      'aws sqs list-queues --queue-name-prefix example',
                      'aws kms list-keys --limit 10',
                      'aws s3 cp data s3://example --dry-run')
        rows,n=source_lint(sample,self.specs,shell_mode='structured');self.assertEqual(n,5)
        self.assertEqual([x['flag'] for x in rows],['--dry-run'])

    def test_uniform_router_preserves_fallback(self):
        index=route_index(self.specs);self.assertIn(('aws',),index.uniform)
        fixtures=[['aws','--region','eu-west-3','ec2','describe-instances','--no-cli-pager'],
                  ['aws','--region=eu-west-3','ec2','--profile','example','describe-instances'],
                  ['aws','--unknown','ec2','describe-instances'],['aws','--region','--profile','x','ec2','describe-instances'],
                  ['aws','--region','x','fake','fake'],['aws','--','ec2','describe-instances'],
                  ['aws','s3','--profile','demo','cp','--dryrun'],['aws','ec2','describe-instances','--output','json']]
        for words in fixtures:
            self.assertEqual(route_words(words,index,None),route_words(words,dict(index),None),words)

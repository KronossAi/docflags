"""Repository-wide detector scope includes explicit executable configuration."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from docflags_discovery import discover

class ExecutionFileDiscoveryTests(unittest.TestCase):
    def test_dockerfile_and_workflow_commands_with_context_boundary(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work)
            (root/'README.md').write_text('```sh\npython tools/run.py --invented\n```\n')
            (root/'tools').mkdir();(root/'tools'/'run.py').write_text('import argparse\np=argparse.ArgumentParser()\np.add_argument("--real",action="store_true")\np.parse_args()\n')
            (root/'Dockerfile').write_text('FROM example\nRUN ["gh","pr","list","--docker-typo"]\nRUN ["python","tools/run.py","--not-proven"]\n')
            (root/'.github/workflows').mkdir(parents=True)
            (root/'.github/workflows/ci.yml').write_text('name: test\non: push\njobs:\n  test:\n    runs-on: ubuntu-latest\n    steps:\n      - run: gh pr list --ci-typo\n      - run: python tools/run.py --not-proven\n        working-directory: other\n')
            (root/'.github/other.yml').write_text('run: gh pr list --hidden-typo')
            (root/'irrelevant.yml').write_text('run: gh pr list --irrelevant-typo')
            simple=discover(root,presets=['gh-2.108.0']);self.assertEqual(simple['summary']['documents_read'],1)
            result=discover(root,presets=['gh-2.108.0'],interpret=True);d=result['interpretation']
            self.assertEqual(result['summary']['documents_read'],3)
            self.assertEqual(d['summary']['standalone-python-contract'],1)
            expected={('README.md','--invented'),('Dockerfile','--docker-typo')}
            if importlib.util.find_spec('yaml') is not None:expected.add(('.github/workflows/ci.yml','--ci-typo'))
            else:self.assertEqual(result['ignored_reasons']['workflow-parser-unavailable'],1)
            self.assertEqual({(x['file'],x['flag']) for x in d['findings']},expected)
            self.assertEqual(sum(result['status_counts'].values())+sum(result['ignored_reasons'].values()),result['summary']['records'])

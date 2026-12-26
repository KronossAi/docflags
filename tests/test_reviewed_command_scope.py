"""Controls for scope-aware detection and explicit native forwarding routes."""
import json
from pathlib import Path
import tempfile
import unittest

from docflags import source_lint
from docflags_discovery import discover
from docflags_documents import terminal_output_candidates
from docflags_onboarding import merge_presets
from docflags_presets import load_preset
from tools.replay_command_scope import summarize, IDENTITY

ROOT=Path(__file__).resolve().parents[1]

def fenced(*lines):
    return '```bash\n'+'\n'.join(lines)+'\n```\n'


class ReviewedScopeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.specs=merge_presets(['docker-27.5.1','buildx-0.39.1'],load_preset)

    def test_native_forwarding_matches_only_explicit_environment(self):
        p=json.loads((ROOT/'fixtures/presets/buildx-0-39-1-forwarding-provenance.json').read_text())
        self.assertEqual(set(p['aliases']),{'build','image build','builder build'})
        for alias,proof in p['aliases'].items():
            with self.subTest(alias=alias):
                self.assertEqual(proof['valid_control_exit'],0)
                self.assertNotEqual(proof['invalid_control_exit'],0)
                self.assertEqual(proof['hidden_probes_accepted'],16)
                prefix='DOCKER_BUILDKIT=1 docker '+alias
                self.assertEqual(source_lint(fenced(prefix+' --platform=local -o . .'), self.specs,shell_mode='structured'),([],1))
                findings,checked=source_lint(fenced(prefix+' --docflags-invented .'),self.specs,shell_mode='structured',strict_options=True)
                self.assertEqual(checked,1)
                self.assertEqual(findings[0]['flag'],'--docflags-invented')
                self.assertEqual(findings[0]['command'],'docker buildx build')
        for row in ('docker build --docflags-invented .','DOCKER_BUILDKIT=0 docker build --docflags-invented .',
                    'DOCKER_BUILDKIT=1 env docker build --docflags-invented .',
                    'DOCKER_BUILDKIT=1 docker build --docflags-invented . && echo done',
                    'DOCKER_BUILDKIT=1 DOCKER_BUILDKIT=0 docker build --docflags-invented .'):
            self.assertEqual(source_lint(fenced(row),self.specs,shell_mode='structured'),([],0))
        for only in ('docker-27.5.1','buildx-0.39.1'):
            self.assertEqual(source_lint(fenced('DOCKER_BUILDKIT=1 docker build --docflags-invented .'),load_preset(only),shell_mode='structured'),([],0))

    def test_output_shapes_keep_unprompted_commands_after_output(self):
        doc=fenced('$ demo list','Name    Status','----    ------','First   Ready','git status',
                   '$ demo show [tab][tab]','Alpha   Beta','$ git status','git status')
        self.assertEqual(terminal_output_candidates(doc),{3:'table-output-candidate',4:'table-output-candidate',5:'table-output-candidate',8:'completion-output-candidate'})
        with tempfile.TemporaryDirectory() as work:
            root=Path(work);(root/'README.md').write_text(doc)
            result=discover(root,presets=['git-2.56.1'],interpret=True)
            self.assertEqual(result['ignored_reasons']['table-output-candidate'],3)
            self.assertEqual(result['ignored_reasons']['completion-output-candidate'],1)
            self.assertEqual(next(x for x in result['commands'] if x['name']=='git status')['occurrences'],3)
        # Ordinary text or adjacent unprompted command must not be inferred as output.
        for unsafe in (fenced('demo list','Name    Status','----    ------','git  status'),
                       fenced('$ demo show [tab][tab]','git status'),
                       fenced('> demo version','Client Version: v1.2.3','git status'),
                       '```text\n$ demo list\nName    Status\n----    ------\nFirst   Ready\n```'):
            self.assertEqual(terminal_output_candidates(unsafe),{})
        self.assertEqual(terminal_output_candidates('You should see:\n\n'+fenced('kernel.sample.value = 0')),{4:'introduced-config-output-candidate'})
        self.assertEqual(terminal_output_candidates(fenced('> demo version --client','Client Version: v1.2.3','Other Version: v4.5.6')),{3:'version-output-candidate',4:'version-output-candidate'})
        with tempfile.TemporaryDirectory() as work:
            root=Path(work);(root/'README.md').write_text(fenced('$ demo list','Name    Status','----    ------','First   Ready','git  status'))
            report=discover(root,interpret=True)
            self.assertIn('git status',{x['name'] for x in report['commands']})


    def test_fixed_ledger_and_metric_not_manipulated(self):
        root=ROOT/'fixtures/benchmark'
        ledger=json.loads((root/'heldout-command-scope-ledger.json').read_text())
        replay=json.loads((root/'heldout-reviewed-command-scope-replay.json').read_text())
        self.assertEqual(len(ledger['records']),184)
        self.assertEqual(sum(r['baseline_matched'] for r in ledger['records']),129)
        self.assertEqual(sum(len(r['expected_top_level_roots']) for r in ledger['records']),162)
        self.assertEqual(replay['summary']['raw_records'],184)
        self.assertEqual(replay['summary']['raw_matched'],131)
        self.assertEqual(replay['summary']['command_examples'],161)
        self.assertEqual(replay['summary']['unmatched_command_examples'],30)
        self.assertEqual(replay['candidate_identity_replay']['matching_top_level_roots'],162)
        self.assertEqual(replay['candidate_identity_replay']['output_lines_with_lexical_candidates'],0)
        rows=[{**{k:r[k] for k in IDENTITY},'matched':r['baseline_matched'],'parser_status':r['baseline_parser_status'],'findings':0} for r in ledger['records']]
        baseline=summarize(rows,ledger)
        self.assertEqual(baseline['raw_match_percent'],70.11)
        self.assertEqual(baseline['command_match_percent'],80.12)
        rows[0]['line']+=1
        with self.assertRaisesRegex(ValueError,'identity changed'):
            summarize(rows,ledger)

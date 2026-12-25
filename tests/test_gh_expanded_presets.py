"""Verify every expanded leaf independently against its captured declarations."""
import json
from pathlib import Path
import unittest

from docflags import source_lint
from docflags_presets import PRESETS, load_preset
from docflags_gh_presets import GH_EXPANDED_COMMANDS, GH_EXPANDED_ROUTES
from tools.capture_gh_catalog import declarations


class GitHubCLIExpansionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof = json.loads((Path(__file__).parent.parent/'fixtures/presets/gh-expanded-provenance.json').read_text())
        cls.specs = load_preset('gh-2.108.0')

    def test_inventory_and_all_option_declarations(self):
        proof = self.proof
        expected = set(proof['canonical_leaves'])-set(proof['excluded'])
        self.assertEqual(len(expected),205)
        self.assertEqual(set(PRESETS['gh-2.108.0']['commands']),expected)
        self.assertEqual(set(GH_EXPANDED_COMMANDS),set(proof['new_commands']))
        self.assertEqual(len(GH_EXPANDED_COMMANDS),165)
        count=0
        for command, row in proof['new_commands'].items():
            with self.subTest(command=command):
                flags,_inherited,_rows = declarations('FLAGS\n'+'\n'.join('  '+decl+'  description' for decl in row['declarations']))
                self.assertEqual(self.specs[tuple(command.split())], flags)
                self.assertEqual(len(flags),row['option_spellings'])
                count+=len(flags)
        self.assertEqual(count,1330)

    def test_every_leaf_rejects_an_unknown_literal_option(self):
        sentinel='--docflags-test-nonexistent-flag'
        text='```bash\n'+'\n'.join(cmd+' '+sentinel for cmd in GH_EXPANDED_COMMANDS)+'\n```\n'
        for mode in ('conservative','structured'):
            with self.subTest(mode=mode):
                findings,matched=source_lint(text,self.specs,shell_mode=mode)
                self.assertEqual(matched,len(GH_EXPANDED_COMMANDS))
                self.assertEqual([(x['command'],x['flag']) for x in findings],[(cmd,sentinel) for cmd in GH_EXPANDED_COMMANDS])

    def test_representative_flags_parent_scope_and_payload(self):
        examples=[
            'gh api --paginate --method GET repos/owner/project',
            'gh auth status --hostname github.com --active',
            'gh secret -R owner/project list --app actions',
            'gh issue -R owner/project artifact list --limit 5',
            'gh repo autolink -R owner/project list --json id',
            'gh codespace ports --repo owner/project forward --all-interfaces',
            'gh repo clone owner/project -- --depth=1',
            'gh codespace ssh --codespace demo -- echo --remote-payload',
            'gh project item-edit --id demo --field example --value value',
        ]
        text='```bash\n'+'\n'.join(examples)+'\n```\n'
        findings,matched=source_lint(text,self.specs,shell_mode='structured')
        self.assertEqual(findings,[])
        self.assertEqual(matched,len(examples))
        for example in ('gh copilot --external-flag','gh extension exec example --external-flag','gh --repo owner/project api --not-real'):
            findings,matched=source_lint('```bash\n'+example+'\n```\n',self.specs,shell_mode='structured')
            self.assertEqual((findings,matched),([],0))
        self.assertEqual(self.specs[('gh','browse')]['--commit'],('--commit',False))
        self.assertEqual(self.specs[('gh','auth','login')]['-h'],('--hostname',True))
        self.assertNotIn(1,GH_EXPANDED_ROUTES.get('gh secret list',{}))


if __name__=='__main__':unittest.main()

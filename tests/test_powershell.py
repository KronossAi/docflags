import unittest
import json
from pathlib import Path
from docflags import source_lint
from docflags_presets import load_preset
from docflags_powershell import tokens

def fenced(*lines,kind='powershell'):return '```'+kind+'\n'+'\n'.join(lines)+'\n```\n'

class PowerShellLiteralTests(unittest.TestCase):
    def test_verified_parser_ast_fixtures(self):
        data=json.loads((Path(__file__).resolve().parents[1]/'fixtures/benchmark/powershell-parser-provenance.json').read_text())
        for case in data['cases']:
            self.assertEqual(case['parser_errors'],0)
            self.assertEqual(tokens(case['text']),case['parser_elements'] if case['policy']=='literal' else [],case['id'])
    def test_mkdocs_tab_and_admonition(self):
        cat=load_preset('uv-0.13.15')
        sample='=== "Windows"\n\n    ```pwsh-session\n    PS> uv sync --unknown\n    uv sync --output-only\n    ```\n\n!!! note\n\n    ```bash\n    uv sync --unknown\n    ```\n'
        rows,n=source_lint(sample,cat,shell_mode='structured');self.assertEqual(n,2)
        self.assertEqual([(x['flag_line'],x['column']) for x in rows],[(4,17),(11,13)])

    def test_native_paths_quotes_and_precise_continuation(self):
        catalog=load_preset('pip-26.3')
        doc=fenced(r'py -m pip install --target "C:\Program Files\Demo" `','  --unknown package',r'py -m pip download --destination-directory C:\Temp -r requirements.txt')
        findings,count=source_lint(doc,catalog,shell_mode='structured')
        self.assertEqual(count,2);self.assertEqual([(x['line'],x['flag_line'],x['column'],x['flag']) for x in findings],[(2,3,3,'--unknown')])
        self.assertEqual(tokens(r'py -m pip --target C:\Temp --no-deps'),['py','-m','pip','--target',r'C:\Temp','--no-deps'])
        self.assertEqual(tokens("gh pr list --search 'alice''s review'"),['gh','pr','list','--search',"alice's review"])
    def test_opaque_expansions_no_check_and_here_string_body_ignored(self):
        cat=load_preset('gh-2.108.0')
        sample=fenced('$v = @"','gh pr list --fake-body','  "@','gh pr list --still-body','"@',
                      '<#','gh pr list --fake-comment','#>','gh pr list --search "$QUERY" --unknown',
                      'gh pr list --% --unknown','gh pr list --state open','gh pr list --unknown')
        rows,n=source_lint(sample,cat,shell_mode='structured')
        self.assertEqual(n,2);self.assertEqual([(x['flag_line'],x['flag']) for x in rows],[(13,'--unknown')])
    def test_ps_transcript_and_rst_asciidoc(self):
        cat=load_preset('gh-2.108.0')
        sample=fenced(r'PS C:\Demo> gh pr list `','>> --unknown','gh pr list --fake-output',kind='powershell-session')
        rows,n=source_lint(sample,cat,shell_mode='structured');self.assertEqual(n,1);self.assertEqual((rows[0]['flag_line'],rows[0]['column']),(3,4))
        for fmt,document in [('rst','.. code-block:: powershell\n\n   gh pr list --unknown\n'),('asciidoc','[source,pwsh]\n----\ngh pr list --unknown\n----\n')]:
            rows,n=source_lint(document,cat,shell_mode='structured',document_format=fmt);self.assertEqual(n,1);self.assertEqual(rows[0]['flag_line'],3)
    def test_native_dynamic_control_and_multiline_script_blocks_skip(self):
        cat=load_preset('gh-2.108.0')
        sample=fenced('gh pr list --unknown | Write-Output','gh pr list --search $(Get-Content file)','gh pr list @args','if ($true) {','gh pr list --fake-body','}')
        self.assertEqual(source_lint(sample,cat,shell_mode='structured'),([],0))
    def test_conservative_literal_and_powershell_backslash_not_splice(self):
        cat=load_preset('gh-2.108.0')
        sample=fenced('gh pr list --search C:\\Temp\\','gh pr list --unknown')
        for mode in ('structured','conservative'):
            rows,n=source_lint(sample,cat,shell_mode=mode);self.assertEqual(n,2);self.assertEqual(rows[0]['flag'],'--unknown')

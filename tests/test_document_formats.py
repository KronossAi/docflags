import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from docflags import source_lint
from docflags_presets import load_preset
from docflags_migration import migration_lint

ROOT=Path(__file__).resolve().parents[1]

def check(text,kind):
    return source_lint(text,load_preset('gh-2.108.0'),shell_mode='structured',document_format=kind)

class DocumentTests(unittest.TestCase):
    def test_rst_keep_line_numbers_and_skip_comments_literals(self):
        text='''Heading
=======

.. code-block:: bash
   :linenos:

   gh pr list --reviewers
   gh pr list --state open

.. comment

   .. code-block:: bash

      gh pr list --fake

Literal::

    .. code-block:: bash

       gh pr list --also-fake

.. code-block:: console

   output gh pr list --fake
   $ gh pr list --another-bad

.. code-block:: python

   gh pr list --not-a-command
'''
        findings,count=check(text,'rst')
        self.assertEqual(count,3)
        self.assertEqual([(x['line'], x['flag']) for x in findings],[(7,'--reviewers'),(25,'--another-bad')])
    def test_asciidoc_keeps_lines_and_skips_unlabeled_content(self):
        text='''= Heading
[source,bash]
----
gh pr list --reviewers
----
////
[source,bash]
----
gh pr list --fake
----
////
[source,python]
----
gh pr list --fake
----
[source,bash,linenums]
----
gh pr list --state open | cat
----
====
[source,shell]
----
gh pr list --extra-bad
----
====
'''
        findings,count=check(text,'asciidoc')
        self.assertEqual(count,3)
        self.assertEqual([(x['line'],x['flag']) for x in findings],[(4,'--reviewers'),(23,'--extra-bad')])
    def test_cli_mixed_formats_opt_in_recursive_discovery(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); (root/'a.md').write_text('```bash\ngh pr list --reviewers\n```')
            (root/'b.rst').write_text('.. code-block:: bash\n\n   gh pr list --reviewers\n')
            (root/'c.adoc').write_text('[source,bash]\n----\ngh pr list --reviewers\n----')
            cmd=[sys.executable,str(ROOT/'docflags.py'),'audit','--root',temp,'--preset','gh-2.108.0','--format','json']
            run=subprocess.run(cmd,capture_output=True,text=True,cwd=temp)
            self.assertEqual(run.returncode,1,run.stderr)
            self.assertEqual(json.loads(run.stdout)['summary']['files'],1)
            run=subprocess.run(cmd+['--include-format','rst','--include-format','asciidoc'],capture_output=True,text=True,cwd=temp)
            self.assertEqual(run.returncode,1,run.stderr)
            r=json.loads(run.stdout); self.assertEqual(r['summary']['files'],3)
            self.assertEqual([(x['file'],x['line']) for x in r['findings']],[('a.md',2),('b.rst',3),('c.adoc',3)])
            single=subprocess.run([sys.executable,str(ROOT/'docflags.py'),'--preset','gh-2.108.0','--format','json','b.rst'],capture_output=True,text=True,cwd=temp)
            self.assertEqual(single.returncode,1,single.stderr)
            self.assertEqual(json.loads(single.stdout)['findings'][0]['line'],3)
    def test_terminal_only_checks_prompt_and_action_format(self):
        import os
        text='[source,terminal]\n----\ngh pr list --reviewers\n$ gh pr list --reviewers\n----'
        self.assertEqual([(x['line'], x['flag']) for x in check(text,'asciidoc')[0]],[(4,'--reviewers')])
        with tempfile.TemporaryDirectory() as temp:
            (Path(temp)/'sample.adoc').write_text(text)
            env={**os.environ,'DOCFLAGS_ACTION':str(ROOT),'DOCFLAGS_CATALOG':'','DOCFLAGS_PRESET':'gh-2.108.0','DOCFLAGS_FILES':'.','DOCFLAGS_INCLUDE_FORMATS':'asciidoc','DOCFLAGS_REQUIRE_MATCH':'true','DOCFLAGS_SHELL_MODE':'structured'}
            run=subprocess.run(['bash',str(ROOT/'action.sh')],cwd=temp,env=env,capture_output=True,text=True)
            self.assertEqual(run.returncode,1,run.stderr)
            self.assertIn('line=4',run.stdout)
    def test_migration_rst(self):
        result=migration_lint('.. code-block:: bash\n\n   kubectl run --generator=run-pod/v1 --image=x name',load_preset('kubectl-1.17.17'),load_preset('kubectl-1.35'),document_format='rst')
        self.assertEqual(result['findings'][0]['option'],'--generator')
        self.assertEqual(result['findings'][0]['line'],3)

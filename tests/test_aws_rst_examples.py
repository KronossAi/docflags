"""Conservative AWS RST literal examples; never mistake output for commands."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from docflags import command_records, source_lint
from docflags_onboarding import merge_presets
from docflags_presets import load_preset
from docflags_report import inspect_document


ROOT=Path(__file__).resolve().parents[1]
INTRO="The following ``describe-instances`` example describes a sample instance. ::"
BAD="--not-a-docflags-option-xyz"


class AWSRSTExamples(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.specs=merge_presets(["awscli-2.44.8","gh-2.108.0"],load_preset)

    def test_exact_coordinates_across_wrapped_intro_and_continuation(self):
        text=(" heading\n\nThe following ``describe-instances`` example describes a sample\n"
              "instance. ::\n\n    aws ec2 describe-instances \\\n"
              f"        {BAD}\n\nOutput::\n\n    aws ec2 describe-instances {BAD}\n")
        result=inspect_document(text,self.specs,shell_mode="structured",document_format="rst")
        self.assertEqual(result["summary"]["checked"],1)
        self.assertEqual([(x["line"],x["flag_line"],x["column"],x["flag"]) for x in result["findings"]],
                         [(6,7,9,BAD)])
        self.assertEqual(result["coverage_diagnostics"]["check_outcomes"],{"unknown-option":1})

    def test_output_literals_comments_nesting_and_unmatched_intro_never_lint(self):
        bad=f"aws ec2 describe-instances {BAD}"
        text=f"""Output::

    {bad}

Some code::

    {bad}

The following ``describe-instances`` example shows the output. ::

    {bad}

.. comment

   {INTRO}

       {bad}

.. note::

   {INTRO}

       {bad}

Literal containing a tutorial::

    {INTRO}

        {bad}

The following ``list-buckets`` example lists buckets. ::

    {bad}

{INTRO}

    aws ec2 describe-instances --instance-ids sample
    {bad}

{INTRO}
    {bad}

{INTRO}

    aws ec2 describe-instances ^
        {BAD}

{INTRO}

    aws ec2 describe-instances `
        {BAD}

{INTRO}

    aws ec2 describe-instances \\

Output::

    {bad}

.. code-block:: bash

    gh pr list --reviewers
"""
        report=inspect_document(text,self.specs,shell_mode="structured",document_format="rst")
        self.assertEqual(report["summary"]["checked"],1)
        self.assertEqual([x["flag"] for x in report["findings"]],["--reviewers"])
        self.assertEqual(report["coverage_diagnostics"]["scope_events"]["aws-rst-ambiguous-blocks"],6)

    def test_compound_and_dynamic_commands_remain_ignored(self):
        text=(f"{INTRO}\n\n    aws ec2 describe-instances ; gh pr list {BAD}\n\n"
              f"{INTRO}\n\n    aws ec2 describe-instances | gh pr list {BAD}\n\n"
              f"{INTRO}\n\n    aws ec2 describe-instances $UNKNOWN {BAD}\n\n"
              f"{INTRO}\n\n    aws ec2 describe-instances --query 'literal; value'\n")
        report=inspect_document(text,self.specs,shell_mode="structured",document_format="rst")
        self.assertEqual(report["summary"]["read"],4)
        self.assertEqual(report["summary"]["ignored"],3)
        self.assertEqual(report["summary"]["checked"],1)
        self.assertEqual(report["findings"],[])
        self.assertEqual(report["coverage_diagnostics"]["record_reasons"]["unsupported-aws-rst-compound"],2)

    def test_restricted_to_structured_rst_with_explicit_aws_version(self):
        text=f"{INTRO}\n\n    aws ec2 describe-instances {BAD}\n"
        for mode in ("conservative","usage"):
            self.assertEqual(source_lint(text,self.specs,shell_mode=mode,document_format="rst"),([],0))
        for specs in (load_preset("gh-2.108.0"),{("aws","ec2","describe-instances"):{"--instance-ids":("--instance-ids",True)}}):
            self.assertEqual(source_lint(text,specs,shell_mode="structured",document_format="rst"),([],0))
        self.assertEqual(source_lint(text,self.specs,shell_mode="structured"),([],0))
        rows,n=source_lint(text,load_preset("awscli-1.46.3"),shell_mode="structured",document_format="rst")
        self.assertEqual((n,[x["flag"] for x in rows]),(1,[BAD]))

    def test_pinned_replay_evidence(self):
        proof=json.loads((ROOT/"fixtures/benchmark/aws-rst-literal-smoke.json").read_text())
        self.assertEqual(len(proof["before"]["sources"]),7)
        self.assertEqual(len(proof["after"]["sources"]),7)
        self.assertEqual(proof["before"]["totals"]["checked"],0)
        self.assertEqual(proof["after"]["totals"]["checked"],38)
        self.assertEqual(proof["after"]["totals"]["findings"],0)
        self.assertEqual(len(proof["after"]["mutations"]),7)
        self.assertTrue(all(x["detected_exactly"] for x in proof["after"]["mutations"]))
        self.assertEqual([x["sha256"] for x in proof["before"]["sources"]],
                         [x["sha256"] for x in proof["after"]["sources"]])

    def test_cli_mcp_audit_share_record_coordinates(self):
        text=f"{INTRO}\n\n    aws ec2 describe-instances {BAD}\n"
        with tempfile.TemporaryDirectory() as work:
            path=Path(work)/"aws.rst";path.write_text(text)
            cli=[sys.executable,str(ROOT/"docflags.py")]
            run=subprocess.run([*cli,"--preset","awscli-2.44.8","--shell-mode","structured","--format","json","--coverage-diagnostics",str(path)],capture_output=True,text=True)
            self.assertEqual(run.returncode,1,run.stderr)
            row=json.loads(run.stdout);self.assertEqual(row["coverage"]["checked"],1)
            self.assertEqual(row["findings"][0]["flag_line"],3)
            audit=subprocess.run([*cli,"audit","--root",work,"--preset","awscli-2.44.8","--shell-mode","structured","--include-format","rst","--format","json"],capture_output=True,text=True)
            self.assertEqual(audit.returncode,1,audit.stderr)
            self.assertEqual(json.loads(audit.stdout)["summary"]["checked"],1)
        from docflags_mcp import lint_document_with_presets
        rep=lint_document_with_presets(text,"rst",["awscli-2.44.8"],shell_mode="structured")
        self.assertEqual(rep.matched_examples,1)
        self.assertEqual(rep.findings[0].flag_line,3)


if __name__=="__main__":
    unittest.main()

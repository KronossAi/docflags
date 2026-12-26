"""Cross-reference evidence never upgrades incomplete sources into validation."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from docflags_discovery import discover, discover_projects, detection_exit

HELP = "usage: tool [OPTIONS]\n\noptions:\n  --target PATH  Target\n  --quiet  Quiet\n"
OTHER = "usage: tool [OPTIONS]\n\noptions:\n  --target  Target toggle\n  --extra  Extra\n"
FISH = """complete -c tool -l target -r
complete -c tool -l quiet
complete -c tool -l fish-only
"""


class CrossReferenceTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
    def put(self,name,value):
        target=self.root/name;target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(value,encoding="utf-8")
        return target
    def docs(self,*rows,base="README.md"):
        self.put(base,"```sh\n"+"\n".join(rows)+"\n```\n")

    def test_cross_reference_conflicts_and_common_flags(self):
        self.put("a/tool-help.txt",HELP)
        self.put("b/tool-help.txt",OTHER)
        self.put("completions/tool.fish",FISH)
        self.docs("tool --target SECRET","tool --quiet","tool --extra","tool --fish-only","tool --invented")
        r=discover(self.root,interpret=True)
        self.assertEqual(r["status_counts"],{"repository-cross-reference-prefix":5})
        self.assertEqual(r["repository_help_discovery"]["ambiguous_scopes"],1)
        self.assertEqual(r["repository_help_discovery"]["option_spellings"],4)
        self.assertEqual(r["repository_help_discovery"]["conflicting_observations"],1)
        self.assertEqual(r["repository_help_discovery"]["corroborated_spellings"],1)
        self.assertEqual(r["repository_help_discovery"]["single_reference_spellings"],2)
        d=r["interpretation"]
        self.assertEqual(d["findings"],[])
        self.assertEqual(detection_exit(r),2)
        evidence={o["flag"]:o for o in d["repository_cross_reference_observations"]}
        self.assertEqual(evidence["--target"]["status"],"conflicting-observations")
        self.assertEqual(evidence["--target"]["reference_evidence"]["conflicts"],["documented-arity-disagreement"])
        self.assertEqual(evidence["--quiet"]["status"],"corroborated-spelling")
        self.assertEqual(evidence["--extra"]["reference_evidence"]["not_observed_in"],2)
        self.assertEqual(evidence["--invented"]["status"],"spelling-not-observed")
        self.assertNotIn("SECRET",json.dumps(r))
        definition=d["definitions"][0]
        self.assertEqual(definition["provenance"]["reference_count"],3)
        self.assertFalse(definition["provenance"]["version_verified"])
        self.assertTrue(all(o["arity"]=="unknown" for o in definition["options"]))

    def test_duplicate_copies_not_corroboration(self):
        self.put("a/tool-help.txt",HELP);self.put("b/tool-help.txt",HELP)
        self.docs("tool --quiet")
        r=discover(self.root,interpret=True)
        self.assertEqual(r["status_counts"],{"repository-help-prefix":1})
        self.assertEqual(r["repository_help_discovery"]["summary"]["identical_reference_copies"],1)
        self.assertEqual(r["repository_help_discovery"]["cross_reference_scopes"],0)

    def test_completion_value_hint_and_alias_disagreement(self):
        self.put("tool-help.txt","usage: tool [OPTIONS]\n\noptions:\n  -p, --port  Port toggle\n")
        self.put("completions/tool.fish","complete -c tool -s p -l path -r\ncomplete -c tool -l port -r\n")
        self.docs("tool -p","tool --port")
        r=discover(self.root,interpret=True)
        obs={o["flag"]:o for o in r["interpretation"]["repository_cross_reference_observations"]}
        self.assertIn("alias-target-disagreement",obs["-p"]["reference_evidence"]["conflicts"])
        self.assertIn("completion-value-hint-differs-from-help",obs["--port"]["reference_evidence"]["conflicts"])
        self.assertEqual(r["interpretation"]["findings"],[])

    def test_exact_selected_preset_preserved(self):
        self.put("curl-help.txt","usage: curl [OPTIONS]\n\noptions:\n  --location  Follow redirects\n  --made-up  Invented\n")
        self.docs("curl --made-up")
        r=discover(self.root,interpret=True,presets=("curl-8.14.1",))
        self.assertEqual(r["status_counts"],{"selected-catalog-prefix":1})
        self.assertEqual(r["interpretation"]["findings"][0]["flag"],"--made-up")
        c=r["repository_help_discovery"]["authority_comparisons"][0]
        self.assertEqual(c["authority"],"curl-8.14.1")
        self.assertEqual(c["reference_only_sample"],["--made-up"])
        self.assertFalse(c["reference_version_verified"])
        self.assertEqual(detection_exit(r),1)

    def test_verified_local_source_preserved(self):
        self.put("setup.cfg","[options.entry_points]\nconsole_scripts =\n  tool = cli:main\n")
        self.put("cli.py","import argparse\ndef main():\n    p=argparse.ArgumentParser(allow_abbrev=False)\n    p.add_argument('--actual')\n    p.parse_args()\n")
        self.put("tool-help.txt",HELP)
        self.docs("tool --target foo")
        r=discover(self.root,interpret=True)
        self.assertEqual(r["status_counts"],{"source-command-resolved":1})
        self.assertEqual(r["interpretation"]["findings"][0]["flag"],"--target")
        c=r["repository_help_discovery"]["local_source_comparisons"][0]
        self.assertEqual(c["authority"],"static-project-source:python")
        self.assertIn("--target",c["reference_only_sample"])
        self.assertIn("--actual",c["authority_only_sample"])

    def test_bound_and_project_isolation(self):
        self.put("a/tool-help.txt",HELP);self.put("b/tool-help.txt",OTHER)
        self.docs("tool --quiet")
        with patch("docflags_help_discovery.MAX_SCOPE_REFERENCES",1):
            r=discover(self.root,interpret=True)
        self.assertTrue(r["partial"])
        self.assertNotIn("repository-cross-reference-prefix",r["status_counts"])
        for folder,value,flag in (("app",HELP,"--quiet"),("lib",OTHER,"--extra")):
            self.put(f"{folder}/package.json","{}")
            self.put(f"{folder}/tool-help.txt",value)
            self.docs(f"tool {flag}",base=f"{folder}/README.md")
        r=discover_projects(self.root)
        results={p["project_root"]:p["report"] for p in r["projects"]}
        self.assertEqual(results["app"]["status_counts"],{"repository-help-prefix":1})
        self.assertEqual(results["lib"]["status_counts"],{"repository-help-prefix":1})

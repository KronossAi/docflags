"""Literal shell and Fig completion suggestions are not runtime validation."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from docflags_completion_reference import bash_specs, fish_specs, fig_specs
from docflags_discovery import discover, discover_projects, detection_exit

FIG = '''const completionSpec: Fig.Spec = {
  name: "novel",
  description: "Inert authored fixture",
  options: [{name: ["--verbose", "-v"]}],
  subcommands: [{
    name: ["run", "r"],
    options: [{name: ["--port", "-p"], args: {name: "port"}}],
    subcommands: [{name: "status"}]
  }]
};
export default completionSpec;
'''
FISH = """complete -c novel -l config -s c -r -d 'Config file'
complete -c novel --long-option verbose --short-option v -d 'Verbose'
complete -c novel -l hidden -n '__fish_seen_subcommand_from run'
complete -c novel -a 'run status'
"""


class CompletionReferenceTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
    def put(self,name,value):
        target=self.root/name
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(value,encoding="utf-8")
        return target
    def docs(self,*rows,name="README.md"):
        self.put(name,"```sh\n"+"\n".join(rows)+"\n```\n")

    def test_bash_literal_and_native_control(self):
        src="complete -W '--quiet -v start' novel"
        self.assertEqual(bash_specs(src,"novel")[("novel",)],{"--quiet":("--quiet",None),"-v":("-v",None)})
        self.put("completions/novel.bash",src)
        self.docs("novel --quiet PRIVATE -v","novel --made-up PRIVATE")
        r=discover(self.root,interpret=True)
        self.assertEqual(r["status_counts"],{"repository-completion-prefix":2})
        self.assertEqual(r["repository_help_discovery"]["completion_scopes"],1)
        self.assertEqual(r["interpretation"]["findings"],[])
        self.assertEqual(detection_exit(r),2)
        obs=r["interpretation"]["repository_completion_observations"]
        self.assertEqual([(x["flag"],x["status"]) for x in obs],[("--quiet","suggested-spelling"),("--made-up","spelling-not-observed")])
        self.assertNotIn("PRIVATE",json.dumps(r))
        self.assertEqual({x["arity"] for x in r["interpretation"]["definitions"][0]["options"]},{"unknown"})
        bash=shutil.which("bash")
        if bash:
            # Only execute the inert authored registration, never scan input.
            native=subprocess.run([bash,"--noprofile","--norc","-c",src+"; complete -p novel"],text=True,capture_output=True,timeout=10)
            self.assertEqual(native.returncode,0,native.stderr)
            self.assertIn("--quiet -v start",native.stdout)
        self.assertIsNone(bash_specs(src+"\ncomplete -r novel","novel"))
        self.assertIsNone(bash_specs("complete -W '$(arbitrary)' novel","novel"))

    def test_fish_literal_aliases_and_conditions(self):
        flags=fish_specs(FISH,"novel")[("novel",)]
        self.assertEqual(flags,{"--config":("--config",True),"-c":("--config",True),
                                "--verbose":("--verbose",None),"-v":("--verbose",None)})
        file=self.put("completions/novel.fish",FISH)
        self.docs("novel -c PRIVATE", "novel --hidden", "novel run --verbose")
        result=discover(self.root,interpret=True)
        self.assertEqual(result["status_counts"]["repository-completion-prefix"],3)
        opts={f["spelling"]:f for f in result["interpretation"]["definitions"][0]["options"]}
        self.assertEqual(opts["-c"]["arity"],"completion-suggests-value")
        self.assertNotIn("--hidden",opts)
        self.assertFalse(result["interpretation"]["definitions"][0]["subcommands_complete"])
        self.assertEqual(result["interpretation"]["definitions"][0]["provenance"]["source"]["sha256"],hashlib.sha256(file.read_bytes()).hexdigest())
        self.assertIsNone(fish_specs("if false\n"+FISH+"\nend","novel"))
        self.assertIsNone(fish_specs(FISH+"\ncomplete -c novel -e","novel"))

    def test_fig_nested_aliases_empty_and_json(self):
        scopes=fig_specs(FIG,"novel","fig-ts")
        self.assertEqual(set(scopes),{("novel",),("novel","run"),("novel","r"),("novel","run","status"),("novel","r","status")})
        self.put("completions/novel.ts",FIG)
        self.docs("novel run --port 42","novel r --imaginary","novel run status","novel --verbose")
        result=discover(self.root,interpret=True)
        self.assertEqual(result["status_counts"]["repository-completion-prefix"],4)
        self.assertEqual(result["repository_help_discovery"]["completion_scopes"],5)
        names={row["command"]:row for row in result["interpretation"]["definitions"]}
        self.assertEqual(names["novel run"]["known_subcommands"],["status"])
        self.assertEqual(names["novel run status"]["known_option_spellings"],0)
        self.assertEqual(names["novel r"]["options"][0]["arity"],"completion-suggests-value")
        self.assertEqual(result["interpretation"]["findings"],[])
        self.put("different.fig.json",json.dumps({"name":"different","subcommands":[{"name":"fetch","options":[{"name":"--url","args":{"name":"url"}}]}]}))
        self.docs("different fetch --url value")
        self.assertEqual(discover(self.root,interpret=True)["status_counts"],{"repository-completion-prefix":1})

    def test_fig_dynamic_abstains(self):
        for text in (FIG.replace('options: [{name: ["--verbose", "-v"]}]','options:[...dynamic]'),
                     FIG.replace('name: "novel"','name: getName()'),
                     FIG+"\nexecuteSomething();",
                     FIG.replace("export default completionSpec","export default other")):
            try:result=fig_specs(text,"novel","fig-ts")
            except ValueError:result=None
            self.assertIsNone(result)
        with self.assertRaises(ValueError):
            fig_specs('{"name":"novel","name":"other"}',"novel","fig-json")

    def test_help_priority_and_completion_conflict(self):
        self.put("completions/novel.fish",FISH)
        self.put("another/novel.fig.json",'{"name":"novel","options":[{"name":"--other"}]}')
        self.docs("novel --verbose")
        r=discover(self.root,interpret=True)
        self.assertEqual(r["repository_help_discovery"]["ambiguous_scopes"],1)
        self.assertEqual(r["status_counts"],{"repository-cross-reference-prefix":1})
        self.put("novel-help.txt","usage: novel [-h] [--verbose]\n\noptions:\n  --verbose  Verbose\n")
        r=discover(self.root,interpret=True)
        self.assertEqual(r["status_counts"],{"repository-cross-reference-prefix":1})
        self.assertEqual(r["repository_help_discovery"]["ambiguous_scopes"],1)
        self.assertEqual(r["interpretation"]["repository_cross_reference_observations"][0]["status"],"corroborated-spelling")

    def test_scoped_discovery_limits_and_no_auto(self):
        self.put("app/package.json","{}");self.put("lib/package.json","{}")
        self.put("app/tool.fig.json",'{"name":"tool","options":[{"name":"--one"}]}')
        self.put("lib/tool.fig.json",'{"name":"tool","options":[{"name":"--two"}]}')
        self.docs("tool --one",name="app/README.md");self.docs("tool --two",name="lib/README.md")
        r=discover_projects(self.root)
        self.assertEqual(r["status_counts"],{"repository-completion-prefix":2})
        r=discover_projects(self.root,auto_help=False)
        self.assertNotIn("repository-completion-prefix",r["status_counts"])

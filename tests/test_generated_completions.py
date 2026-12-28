"""Generated completion tables remain untrusted literal evidence."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from docflags_generated_completions import cobra_bash_specs, zsh_specs
from docflags_discovery import discover, detection_exit

BASH = r'''# bash completion for tool      -*- shell-script -*-
_tool_run()
{
    last_command="tool_run"
    command_aliases=()
    commands=()
    flags=()
    two_word_flags=()
    local_nonpersistent_flags=()
    flags_with_completion=()
    flags_completion=()
    flags+=("--port=")
    two_word_flags+=("--port")
    two_word_flags+=("-p")
    flags+=("--verbose")
    flags_with_completion+=("--port")
    flags_completion+=("__tool_callback")
    must_have_one_flag=()
    must_have_one_noun=()
    noun_aliases=()
}
_tool_root_command()
{
    last_command="tool"
    command_aliases=()
    commands=()
    commands+=("run")
    if [[ -z "${BASH_VERSION:-}" || "${BASH_VERSINFO[0]:-}" -gt 3 ]]; then
        command_aliases+=("r")
        aliashash["r"]="run"
    fi
    flags=()
    two_word_flags=()
    local_nonpersistent_flags=()
    flags_with_completion=()
    flags_completion=()
    flags+=("--help")
    flags+=("-h")
    must_have_one_flag=()
    must_have_one_noun=()
    noun_aliases=()
}
__start_tool()
{
    echo "fixture only"
}
complete -o default -F __start_tool tool
'''
ZSH = r'''#compdef toy
_toy() {
    local ret=1
    _arguments -s -S : \
'(--output)--config=[Config]:FILE:_files' \
'*--repeat[Repeat]' \
'(-v --verbose)'{-v,--verbose}'[Verbose]' \
'--quiet[Quiet]' \
'-p+[Port]:PORT:_default' \
':file:_files' \
&& ret=0
}
compdef _toy toy
'''


class GeneratedCompletionTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
    def put(self,name,value):
        target=self.root/name;target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(value,encoding="utf-8")
        return target
    def docs(self,*rows):
        self.put("README.md","```sh\n"+"\n".join(rows)+"\n```\n")

    def test_line_endings_preserve_suggestions_and_original_hashes(self):
        for fn,slug,filename,source in ((cobra_bash_specs,"tool","tool.bash",BASH),
                                        (zsh_specs,"toy","_toy",ZSH)):
            with self.subTest(slug=slug):
                expected=fn(source,slug)
                self.assertTrue(expected)
                self.assertIsNone(fn(source.replace("\n","\r",1),slug))
                file=self.put("completions/"+filename,"")
                self.docs(slug+" --invented")
                hashes=set()
                for text in (source,source.replace("\n","\r\n"),source.replace("\n","\r\n",3)):
                    self.assertEqual(fn(text,slug),expected)
                    payload=text.encode("utf-8")
                    file.write_bytes(payload)
                    report=discover(self.root,interpret=True)
                    self.assertEqual(detection_exit(report),2)
                    self.assertEqual(report["interpretation"]["findings"],[])
                    definition,=report["interpretation"]["definitions"]
                    digest=definition["provenance"]["source"]["sha256"]
                    self.assertEqual(digest,hashlib.sha256(payload).hexdigest())
                    hashes.add(digest)
                self.assertEqual(len(hashes),3)

    def test_crlf_does_not_authorize_dynamic_completion(self):
        for fn,slug,text in ((cobra_bash_specs,"tool",BASH.replace('flags+=("--verbose")','flags+=("${runtime}")')),
                             (zsh_specs,"toy",ZSH.replace("_arguments -s -S :", "_arguments ${dynamic}"))):
            self.assertIsNone(fn(text.replace("\n","\r\n"),slug))

    def test_cobra_generated_tree_and_alias(self):
        scopes=cobra_bash_specs(BASH,"tool")
        self.assertEqual(set(scopes),{("tool",),("tool","run"),("tool","r")})
        self.assertEqual(scopes[("tool","r")],{"--port":("--port",True),"-p":("-p",True),"--verbose":("--verbose",None)})
        path=self.put("completions/tool.bash",BASH)
        self.docs("tool run --port 42", "tool r --invented PRIVATE", "tool --help")
        report=discover(self.root,interpret=True)
        self.assertEqual(report["status_counts"],{"repository-completion-prefix":3})
        self.assertEqual(report["repository_help_discovery"]["completion_scopes"],3)
        self.assertEqual(detection_exit(report),2)
        d=report["interpretation"]
        self.assertEqual(d["findings"],[])
        self.assertNotIn("PRIVATE",json.dumps(report))
        defs={x["command"]:x for x in d["definitions"]}
        self.assertEqual(defs["tool"]["known_subcommands"],["r","run"])
        self.assertEqual(defs["tool run"]["provenance"]["formats"],["cobra-bash-v1"])
        self.assertEqual(defs["tool run"]["provenance"]["source"]["sha256"],hashlib.sha256(path.read_bytes()).hexdigest())

    def test_cobra_abstains_dynamic_or_unreachable_graph(self):
        for text in (BASH.replace('flags+=("--verbose")','flags+=("${runtime}")'),
                     BASH.replace('commands+=("run")','commands+=("missing")'),
                     BASH.replace('aliashash["r"]="run"','aliashash["r"]="other"'),
                     BASH.replace('complete -o default -F __start_tool tool','complete -o default -F __start_other other'),
                     BASH.replace('last_command="tool_run"','last_command="renamed"'),
                     '# bash completion V2 for tool     -*- shell-script -*-\ncomplete -o default -F __start_tool tool\n'):
            try:r=cobra_bash_specs(text,"tool")
            except ValueError:r=None
            self.assertIsNone(r)

    def test_zsh_static_table_and_conditional_scope(self):
        scopes=zsh_specs(ZSH,"toy")
        self.assertEqual(scopes[("toy",)],{"--config":("--config",True),"--repeat":("--repeat",None),
                                          "-v":("--verbose",None),"--verbose":("--verbose",None),
                                          "--quiet":("--quiet",None),"-p":("-p",True)})
        self.put("completions/_toy",ZSH)
        self.docs("toy --config PRIVATE", "toy --unknown PRIVATE", "toy --verbose")
        r=discover(self.root,interpret=True)
        self.assertEqual(r["status_counts"],{"repository-completion-prefix":3})
        self.assertEqual(r["interpretation"]["definitions"][0]["provenance"]["formats"],["zsh-completion"])
        self.assertEqual(r["interpretation"]["findings"],[])
        self.assertNotIn("PRIVATE",json.dumps(r))
        self.assertEqual(detection_exit(r),2)
        self.assertIsNone(zsh_specs(ZSH.replace("&& ret=0","&& ret=0\n    _arguments other"),"toy"))

    def test_zsh_dynamic_and_filename_mismatch(self):
        self.assertIsNone(zsh_specs(ZSH,"different"))
        self.assertIsNone(zsh_specs("#compdef toy\n_toy() {\n  requestComp=\"toy __complete\"\n}\ncompdef _toy toy\n","toy"))
        self.assertIsNone(zsh_specs(ZSH.replace("_arguments -s -S :","_arguments ${dynamic}"),"toy"))
        self.put("completions/_wrong",ZSH)
        self.docs("toy --verbose")
        r=discover(self.root,interpret=True)
        self.assertNotIn("repository-completion-prefix",r["status_counts"])

    def test_generated_help_precedence(self):
        self.put("completions/tool.bash",BASH)
        self.put("tool-help.txt","usage: tool [-h]\n\noptions:\n  --help  Help\n")
        self.docs("tool --help","tool run --port 42")
        r=discover(self.root,interpret=True)
        self.assertEqual(r["status_counts"],{"repository-completion-prefix":1,"repository-cross-reference-prefix":1})

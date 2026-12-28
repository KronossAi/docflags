"""Proof-backed quoted values and closed local getopts source contracts."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from docflags import command_records, source_lint
from docflags_discovery import discover
from docflags_onboarding import merge_presets
from docflags_presets import load_preset
from docflags_shell import OPAQUE
from docflags_local_scripts import local_getopts, check_getopts

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = r"""#!/bin/sh
while getopts ':ab:' opt; do
  case "$opt" in
    a) FLAG=1 ;;
    b) VALUE="$OPTARG" ;;
    \?|:) exit 2 ;;
  esac
done
"""


def fenced(*rows):
    return "```bash\n" + "\n".join(rows) + "\n```\n"


class VerifiedScalarTests(unittest.TestCase):
    def setUp(self):
        self.specs = merge_presets(["docker-27.5.1", "buildx-0.39.1"], load_preset)

    def test_exact_value_slots_and_unknown_after(self):
        doc = fenced('docker buildx bake --set "*.ssh=default=$HOME/.ssh/id_ed25519"',
                     'docker buildx build --secret "id=$SECRET" --invented',
                     'docker run --rm -i -v "$PWD:$PWD" -w "$PWD" image /payload --not-host',
                     'docker run --name="${NAME}" image',
                     'docker buildx bake --set "x=${VAR}"')
        findings, checked = source_lint(doc,self.specs,shell_mode="structured",strict_options=True)
        self.assertEqual(checked,5)
        self.assertEqual([x["flag"] for x in findings],["--invented"])
        self.assertNotIn("SECRET",json.dumps(findings))
        records=list(command_records(doc,self.specs,shell_mode="structured"))
        self.assertIn(OPAQUE,records[0][1][-1])

    def test_dynamic_positions_and_untrusted_compounds_stay_opaque(self):
        doc=fenced('docker buildx build --secret id=aws,src=$HOME/file .',
                   'docker run --unknown "$VALUE" image',
                   'docker run "--$OPT" image',
                   'docker run "$IMAGE" --bad',
                   'docker run image --name "$PAYLOAD"',
                   'docker run --name "$@" image',
                   'docker run --name "$(touch marker)" image',
                   'docker run --name "${VAR:-x}" image',
                   'docker run --name "$VAR" image && echo done',
                   'FOO="$VAR" docker run --name "$VALUE" image',
                   'docker --config "$DIR" run image',
                   'docker buildx bake --set "$VAR" --set "$(other)"')
        self.assertEqual(source_lint(doc,self.specs,shell_mode="structured",strict_options=True),([],0))

    def test_native_quoted_values_are_single_argv_slots(self):
        bash=Path("/usr/bin/bash")
        if not bash.is_file():
            self.skipTest("native Bash is unavailable")
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"probe.py").write_text("import sys,json;print(json.dumps(sys.argv[1:]))")
            command='python3 probe.py --set "x=$VALUE" --name "$VALUE"'
            raw=subprocess.check_output([str(bash),"--noprofile","--norc","-c",command],
                cwd=root,env={"PATH":"/usr/bin:/bin","VALUE":"a b;*?","HOME":d},text=True,timeout=5)
            self.assertEqual(json.loads(raw),["--set","x=a b;*?","--name","a b;*?"])

    def test_no_default_broadening_for_other_families(self):
        s=load_preset("kubectl-1.35")
        self.assertEqual(source_lint(fenced('kubectl get pods --namespace "$NS" --typo'),s,shell_mode="structured"),([],0))


class LocalScriptTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)

    def put(self,name,text):
        p=self.root/name
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(text.encode('utf-8'))
        return p

    def test_local_definition_and_rejections(self):
        self.put("scripts/run", SCRIPT+"touch NEVER_EXECUTED\n")
        self.put("README.md",fenced("./scripts/run -ab SECRET", "./scripts/run -b",
                                  "./scripts/run -z", "./scripts/run --invented",
                                  "./scripts/run positional --not-an-option"))
        r=discover(self.root,interpret=True)
        self.assertEqual(r["status_counts"],{"project-local-script-resolved":5})
        d=r["interpretation"]
        self.assertEqual(d["summary"]["argument-check-attempted"],5)
        self.assertEqual([(x["kind"],x["flag"]) for x in d["findings"]],
                         [("missing-option-value","-b"),("unknown-short-option","-z"),("unknown-option","--invented")])
        definition=d["definitions"][0]
        self.assertEqual(definition["provenance"]["source"]["file"],"scripts/run")
        self.assertEqual(len(definition["provenance"]["source"]["sha256"]),64)
        self.assertEqual({x["spelling"]:x["arity"] for x in definition["options"]},
                         {"-a":"no-required-separate-value","-b":"one-value"})
        self.assertNotIn("SECRET",json.dumps(r))
        self.assertFalse((self.root/"NEVER_EXECUTED").exists())

    def test_native_authored_shell_contract(self):
        shell=shutil.which("sh")
        self.assertIsNotNone(shell, "A POSIX shell is required for the native control")
        p=self.put("run",SCRIPT+"exit 0\n")
        contract=local_getopts(self.root,"./run")
        self.assertIsNotNone(contract)
        cases=[([],0),(["-a"],0),(["-abvalue"],0),(["-ab","-z"],0),
               (["-b"],2),(["-z"],2),(["--invented"],2),
               (["positional","-z"],0),(["--","-z"],0)]
        for args,expected in cases:
            with self.subTest(args=args):
                r=subprocess.run([shell,str(p),*args],cwd=self.root,capture_output=True,timeout=5)
                self.assertEqual(r.returncode,expected)
                state,flag=check_getopts(["./run",*args],contract["options"])
                self.assertEqual(bool(flag),bool(expected))

    def test_nonliteral_parser_and_symlink_abstain(self):
        alternatives=[
            SCRIPT.replace("while getopts", "source other\nwhile getopts"),
            SCRIPT.replace("':ab:'", '"$SPEC"'),
            SCRIPT.replace("FLAG=1", "OPTIND=1"),
            SCRIPT.replace("exit 2", "echo ignored"),
            SCRIPT.replace("b) VALUE", "z) VALUE"),
            SCRIPT.replace("FLAG=1", "touch marker"),
            SCRIPT.replace("#!/bin/sh\n", "#!/bin/sh\n# hidden continuation"+chr(92)+"\n"),
            SCRIPT.replace("while getopts", "cat <<EOF\nwhile getopts")
        ]
        for text in alternatives:
            self.put("run",text)
            self.assertIsNone(local_getopts(self.root,"./run"))
        with tempfile.TemporaryDirectory() as external:
            target=Path(external)/"outside"
            target.write_bytes(SCRIPT.encode('utf-8'))
            (self.root/"alias").symlink_to(target)
            self.assertIsNone(local_getopts(self.root,"./alias"))

    def test_cli_exit_codes(self):
        self.put("run",SCRIPT)
        argv=[sys.executable,str(ROOT/"docflags.py"),"detect-commands","--root",str(self.root),"--format","json"]
        for line,expected in [("./run -a",0),("./run -z",1),("./run data -z",2)]:
            self.put("README.md",fenced(line))
            result=subprocess.run(argv,capture_output=True,text=True,timeout=10)
            self.assertEqual(result.returncode,expected,result.stderr)


class LocalCliCatalogTests(unittest.TestCase):
    def test_native_help_only_controls(self):
        python=Path("/usr/bin/python3")
        sysctl=Path("/usr/sbin/sysctl")
        if not python.is_file() or not sysctl.is_file():
            self.skipTest("fixed local binaries unavailable")
        if subprocess.check_output([str(python),"--version"],text=True,timeout=5).strip()!="Python 3.13.5":
            self.skipTest("exact native Python unavailable")
        if subprocess.check_output([str(sysctl),"--version"],text=True,timeout=5).strip()!="sysctl from procps-ng 4.0.4":
            self.skipTest("exact native sysctl unavailable")
        with tempfile.TemporaryDirectory() as d:
            env={"LC_ALL":"C","PATH":"/usr/bin:/bin","HOME":d}
            flags=load_preset("python-3.13.5")[("python3","-m","venv")]
            for flag,(_,takes) in flags.items():
                with self.subTest(flag=flag):
                    args=[flag]+(["demo"] if takes else [])+([] if flag in {"-h","--help"} else ["--help"])
                    r=subprocess.run([str(python),"-I","-m","venv",*args],cwd=d,env=env,capture_output=True,timeout=5)
                    self.assertEqual(r.returncode,0,r.stderr)
            # Do not run sysctl reads, writes or configuration loads.
            for args in (["--help"],["--version"]):
                r=subprocess.run([str(sysctl),*args],cwd=d,env=env,capture_output=True,timeout=5)
                self.assertEqual(r.returncode,0)
            # This exact procps build reports unknown options on stderr yet
            # exits zero with usage text. Assert the native diagnostic, not
            # an assumed nonzero return code. No sysctl operand is provided.
            r=subprocess.run([str(sysctl),"--invented"],cwd=d,env=env,capture_output=True,timeout=5)
            self.assertIn(b"unrecognized option",r.stderr)
            self.assertIn(b"--invented",r.stderr)
            # A scratch-only operand allows argparse to report the actual
            # unknown option, instead of an unrelated missing-dir error.
            r=subprocess.run([str(python),"-I","-m","venv","--invented","scratch-env"],cwd=d,env=env,capture_output=True,timeout=5)
            self.assertNotEqual(r.returncode,0)
            self.assertIn(b"unrecognized arguments: --invented",r.stderr)
            self.assertFalse((Path(d)/"scratch-env").exists())

    def test_values_abbreviations_and_payload(self):
        specs=merge_presets(["python-3.13.5","procps-4.0.4"],load_preset)
        doc=fenced("python3 -m venv --prompt demo env","python3.13 -m venv --without-pipp env",
                   "python3 -m venv --without-p env", "python3 -m venv --help --unknown",
                   "sysctl --invented key","sysctl -p config --not-checked",
                   "sysctl key --payload","sysctl --pattern expression --bad")
        f,n=source_lint(doc,specs,shell_mode="structured",strict_options=True)
        self.assertEqual(n,8)
        self.assertEqual([x["flag"] for x in f],["--without-pipp","--invented","--bad"])
        states=[]
        f,n=source_lint(fenced("python3 -m venv --invented --help"),specs,shell_mode="structured",
                        strict_options=True,on_check_status=lambda _,state:states.append(state))
        self.assertEqual((f,n),([],1))
        self.assertEqual(states,["early-parser-ambiguity"])

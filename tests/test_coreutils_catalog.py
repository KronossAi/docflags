"""Exact GNU coreutils catalog, native argv and bounded redirect controls."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from docflags import source_lint
from docflags_presets import load_preset
from docflags_shell import OPAQUE, command_segments
from docflags_suggest import exact_version
from tools.capture_coreutils_catalog import COMMANDS


def fenced(*commands):
    return "```bash\n" + "\n".join(commands) + "\n```\n"


class CoreutilsCatalogTests(unittest.TestCase):
    def setUp(self):
        self.specs = load_preset("coreutils-9.7")

    def test_exact_inventory_and_typo(self):
        self.assertEqual(len(self.specs), 13)
        self.assertEqual(sum(map(len, self.specs.values())), 243)
        self.assertEqual(exact_version("9.7", "coreutils"), "9.7")
        findings, checked = source_lint(fenced(
            "cat --numbeer input.txt", "cat --number input.txt",
            "cat --show-e input.txt", "touch -t 202612260000 fixture",
            "cat --help --unknown", "cat --number=1",
            "mv --backup=numbered from to", "chmod -x fixture",
            "chmod --docflags-invented fixture"),
            self.specs, shell_mode="structured", strict_options=True)
        self.assertEqual(checked, 9)
        self.assertEqual([x["flag"] for x in findings],
                         ["--numbeer", "--number", "--docflags-invented"])
        self.assertEqual(findings[0]["suggestion"], "--number")
        self.assertEqual(findings[1]["kind"], "invalid-option-syntax")

    def test_home_path_is_one_opaque_word_and_never_guessed(self):
        self.assertEqual(command_segments("mkdir -p ~/folder", home_path_roots={"mkdir"}),
                         [["mkdir", "-p", OPAQUE + "/folder"]])
        for command in ["mkdir ~someone/folder", "mkdir ~/foo*", "mkdir ~/foo && other",
                        "git log ~/repo", "mkdir ~/folder > out"]:
            self.assertEqual(command_segments(command, home_path_roots={"mkdir"}), [])
        states = []
        f, n = source_lint(fenced("mkdir -p ~/folder --invented"), self.specs,
                           shell_mode="structured", strict_options=True,
                           on_check_status=lambda _, state: states.append(state))
        self.assertEqual((f, n), ([], 1))
        self.assertEqual(states, ["opaque-argument"])

    def test_stdin_redirect_argv_and_boundaries(self):
        self.assertEqual(command_segments("cat < input.txt --number"), [["cat", "--number"]])
        self.assertEqual(command_segments("cat --number < input.txt"), [["cat", "--number"]])
        for command in ["cat 2< input.txt", "cat << EOF", "cat <<< word", "cat < $FILE",
                        "cat < input.txt > output.txt", "cat < input.txt | other",
                        "cat < input.txt; other", "cat < input.txt < another"]:
            self.assertEqual(command_segments(command), [])
        results, count = source_lint(fenced("cat < input.txt --numbeer"), self.specs,
                                     shell_mode="structured", strict_options=True)
        self.assertEqual(count, 1)
        self.assertEqual(results[0]["flag"], "--numbeer")
        self.assertEqual(results[0]["column"], 17)

    def test_native_bash_redirect_preserves_remaining_arguments(self):
        bash = Path("/usr/bin/bash")
        if not bash.is_file():
            self.skipTest("native Bash is unavailable")
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "input.txt").write_text("test")
            (root / "probe.py").write_text("import sys,json; print(json.dumps(sys.argv[1:]))")
            command = "python3 probe.py --first < input.txt '--second' 'two words'"
            out = subprocess.check_output([str(bash), "--noprofile", "--norc", "-c", command],
                                          cwd=root, env={"PATH": "/usr/bin:/bin", "HOME": d}, text=True, timeout=5)
            self.assertEqual(command_segments(command)[0][2:], json.loads(out))
            target = root / "space home"
            target.mkdir()
            command = "python3 probe.py ~/folder"
            out = subprocess.check_output([str(bash), "--noprofile", "--norc", "-c", command],
                                          cwd=root, env={"PATH": "/usr/bin:/bin", "HOME": str(target)}, text=True, timeout=5)
            self.assertEqual(json.loads(out), [str(target / "folder")])

    def test_native_help_only_controls(self):
        for command in COMMANDS:
            binary = Path("/usr/bin") / command
            if not binary.is_file():
                self.skipTest("fixed GNU utilities unavailable")
            version = subprocess.check_output([str(binary), "--version"], text=True, timeout=5).splitlines()[0]
            if not version.endswith("(GNU coreutils) 9.7"):
                self.skipTest("native capture version is not 9.7")
        literals = {"--mode": "755", "--reference": "fixture", "--suffix": ".bak",
                    "--target-directory": ".", "--date": "2026-01-01", "--time": "access",
                    "-t": "202612260000", "--no-preserve": "mode", "--sparse": "auto",
                    "--relative-to": ".", "--relative-base": "."}
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "fixture").write_text("fixture")
            env = {"LC_ALL": "C", "PATH": "/usr/bin:/bin", "HOME": d}
            for (command,), flags in self.specs.items():
                for flag, (canonical, takes) in flags.items():
                    with self.subTest(command=command, flag=flag):
                        args = [flag] + ([literals.get(canonical, literals.get(flag, "value"))] if takes else [])
                        if flag != "--version":
                            args.append("--help")
                        result = subprocess.run(["/usr/bin/" + command, *args], cwd=d, env=env,
                                                stdin=subprocess.DEVNULL, capture_output=True, timeout=5)
                        self.assertEqual(result.returncode, 0, result.stderr)
                result = subprocess.run(["/usr/bin/" + command, "--docflags-invented", "--help"],
                                        cwd=d, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=5)
                self.assertNotEqual(result.returncode, 0)

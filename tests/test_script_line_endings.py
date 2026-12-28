"""Exercise source evidence on exact bytes, independent of host text mode."""
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest

from docflags_discovery import detection_exit, discover
from test_node_parseargs import ESM
from test_shell_case_discovery import BASH_SCRIPT, POSIX_SCRIPT
from test_standalone_python_discovery import SCRIPT as PYTHON
from test_verified_scalar_local import SCRIPT as GETOPTS


class ScriptLineEndingsTests(unittest.TestCase):
    def check_routes(self, name, source, good, routes):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            if "custom-tool" in routes:
                (root / "package.json").write_bytes(b'{"name":"demo","bin":{"custom-tool":"cli.mjs"}}')
            lf = source.encode("utf-8")
            crlf = lf.replace(b"\n", b"\r\n")
            variants = {"lf": lf, "crlf": crlf, "mixed": crlf.replace(b"\r\n", b"\n", 1)}
            for ending, raw in variants.items():
                (root / name).write_bytes(raw)
                for command, supported in routes.items():
                    for suffix in ("", " --invented"):
                        with self.subTest(command=command, ending=ending, suffix=suffix):
                            doc = f"```sh\r\n{command} {good}{suffix}\r\n```\r\n"
                            (root / "README.md").write_bytes(doc.encode("utf-8"))
                            report = discover(root, interpret=True)
                            details = report["interpretation"]
                            resolved = ending in supported
                            self.assertEqual(detection_exit(report), int(bool(suffix)) if resolved else 2)
                            self.assertEqual([x["flag"] for x in details["findings"]],
                                             ["--invented"] if resolved and suffix else [])
                            if not resolved:
                                self.assertEqual(details["summary"]["definition-unresolved"], 1)
                            if command == "custom-tool" and not resolved:
                                self.assertEqual(details["definitions"], [])
                            else:
                                definition, = details["definitions"]
                                evidence = definition["provenance"]["source"]
                                self.assertEqual(evidence["file"], name)
                                self.assertEqual(evidence["sha256"], sha256(raw).hexdigest())

    def test_shell_requires_lf_throughout(self):
        for name, source, shell, good in (("run", GETOPTS, "sh", "-a"),
                                          ("pack", POSIX_SCRIPT, "sh", "--enabled"),
                                          ("deploy", BASH_SCRIPT, "bash", "-v")):
            self.check_routes(name, source, good, {"./"+name: {"lf"}, shell+" "+name: {"lf"}})

    def test_direct_and_bin_require_exact_header(self):
        header_lf = {"lf", "mixed"}
        explicit = {"lf", "mixed", "crlf"}
        self.check_routes("tool.py", PYTHON, "run --mode fast",
                          {"./tool.py": header_lf, "python tool.py": explicit})
        self.check_routes("cli.mjs", ESM, "--verbose",
                          {"./cli.mjs": header_lf, "node cli.mjs": explicit, "custom-tool": header_lf})

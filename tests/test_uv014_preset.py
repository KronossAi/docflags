"""UV 0.14.0 has version-specific scopes and conservative runtime boundaries."""
import json
from pathlib import Path
import unittest

from docflags import source_lint
from docflags_migration import used_options
from docflags_presets import load_preset
from docflags_report import inspect_document
from docflags_suggest import EXACT_PRESETS
from docflags_target_audit import audit_target_document
from docflags_shell import conditional_short_cluster
from docflags_help import FlagSpecs


class UV014Tests(unittest.TestCase):
    def test_inventory_and_native_evidence(self):
        old = load_preset("uv-0.13.15")
        specs = load_preset("uv-0.14.0")
        self.assertEqual((len(specs), sum(map(len, specs.values()))), (65, 4350))
        self.assertEqual(EXACT_PRESETS["uv"]["0.14.0"], "uv-0.14.0")
        self.assertEqual((len(old),sum(map(len,old.values()))),(43,3338))
        for key in ("uv auth login", "uv workspace metadata", "uv python upgrade", "uv cache size"):
            self.assertIn(tuple(key.split()),specs)
        self.assertIn("--native-tls",old[("uv","add")])
        self.assertNotIn("--native-tls",specs[("uv","add")])
        self.assertIn("--tls-ca-store",specs[("uv","add")])
        self.assertEqual(specs[("uv","cache","clear")],specs[("uv","cache","clean")])
        self.assertEqual(specs[("uv","tool","uvx")],specs[("uvx",)])
        proof = json.loads((Path(__file__).parents[1]/"fixtures/presets/uv-014-provenance.json").read_text())
        self.assertEqual(proof["count"],65)
        self.assertEqual(proof["option_spellings"],4350)
        self.assertTrue(all(row["result"] != "unresolved" for leaf in proof["leaves"].values() for row in leaf["candidate_checks"].values()))

    def test_routes_runtime_abstention_and_payload(self):
        specs = load_preset("uv-0.14.0")
        key = ("uv","pip","install")
        self.assertIn("--offline",specs.routes[key][1])
        self.assertNotIn("--cert",specs.routes[key][1])
        self.assertIn("--cert",specs.routes[key][2])
        text = """```bash
uv --offline pip --cert test.pem install --no-deps requests
uv pip compile --reuse-hashes --nonsense
uv pip sync -qa --nonsense
uv tool uvx ruff --fix
uv add --native-tls pkg
uv pip compile --upgrade-group test
uv v --no-seed .venv
```
"""
        result=inspect_document(text,specs,shell_mode="structured")
        self.assertEqual(result["summary"]["checked"],7)
        self.assertEqual([x["flag"] for x in result["findings"]],["--native-tls"])
        self.assertIn("tls-ca-store",result["findings"][0]["guidance"])
        self.assertIsNone(result["findings"][0]["suggestion"])
        self.assertEqual(result["coverage_diagnostics"]["check_outcomes"]["conditional-option-unverified"],3)
        self.assertEqual(result["coverage_diagnostics"]["check_outcomes"]["positional-payload-boundary"],1)
        target=audit_target_document("<!-- docflags:target uv=0.14.0 -->\n"+text)
        self.assertEqual(target["summary"]["checked"],7)
        self.assertEqual(target["check_outcomes"]["conditional-option-unverified"],3)
        self.assertEqual({x["preset"] for x in target["findings"]},{"uv-0.14.0"})
        sync=specs[("uv","pip","sync")]
        self.assertEqual(list(used_options(["uv","pip","sync","-qa","--no-deps"],("uv","pip","sync"),sync,True)),[])
        self.assertEqual(list(used_options(["uv","tool","uvx","ruff","--fix"],("uv","tool","uvx"),specs[("uv","tool","uvx")],True)),[])

    def test_cluster_never_interprets_attached_value_as_option(self):
        flags=FlagSpecs({"-a":("--ask",False),"-b":("--bar",True),"-q":("--quiet",False)})
        flags.conditional_options={"-a":"conditional"}
        self.assertTrue(conditional_short_cluster("-qa",flags))
        self.assertTrue(conditional_short_cluster("-aq",flags))
        self.assertFalse(conditional_short_cluster("-ba",flags))
        self.assertFalse(conditional_short_cluster("-xa",flags))
        self.assertFalse(conditional_short_cluster("--qa",flags))


if __name__=="__main__":
    unittest.main()

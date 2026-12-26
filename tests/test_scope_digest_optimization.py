import hashlib
import json
import sys
import unittest

from docflags_report import catalog_scope
from docflags_routes import RoutedCatalog,scope_rows,drop_scope_rows
from docflags_help import FlagSpecs
from docflags_presets import load_preset
from docflags_onboarding import merge_presets
from tools.evaluate_public_docs import EXPANDED


def reference_scope(specs, mode, *, include_contracts=True):
    ordered=[[list(prefix),sorted(flags.items())] for prefix,flags in sorted(specs.items())]
    if mode=="structured":
        routes=scope_rows(specs);drops=drop_scope_rows(specs)
        prefix_only=[["terraform","-chdir="]] if any(x.startswith("terraform-") for x in getattr(specs,"owners",{}).values()) else []
        if routes or prefix_only or drops:
            ordered={"options":ordered,"routes":routes}
            if prefix_only:ordered["prefix_only"]=prefix_only
            if drops:ordered["drop_routes"]=drops
    semantics=[[list(prefix),flags.allows_abbrev,flags.source_parent] for prefix,flags in sorted(specs.items()) if hasattr(flags,"source_parent")]
    if semantics:ordered={"effective_catalog":ordered,"source_parser_semantics":semantics}
    if include_contracts:
        argparse_contracts=[[list(prefix),flags.argparse_contract] for prefix,flags in sorted(specs.items()) if hasattr(flags,"argparse_contract")]
        if argparse_contracts:ordered={"effective_catalog":ordered,"argparse_contracts":argparse_contracts}
        enum_contracts=[[list(prefix),flags.enum_contract] for prefix,flags in sorted(specs.items()) if hasattr(flags,"enum_contract")]
        if enum_contracts:ordered={"effective_catalog":ordered,"versioned_enum_contracts":enum_contracts}
    digest=hashlib.sha256(json.dumps(ordered,ensure_ascii=False,separators=(",",":")).encode("utf-8")).hexdigest()
    return {"digest":"sha256:"+digest,"prefixes":[" ".join(k) for k in sorted(specs)]}


class ScopeDigestTests(unittest.TestCase):
    def test_exact_fingerprint_on_large_bundled_catalog(self):
        specs=merge_presets(EXPANDED,load_preset)
        for mode in ("structured","usage","conservative"):
            self.assertEqual(catalog_scope(specs,mode),reference_scope(specs,mode))
            self.assertNotEqual(catalog_scope(specs,mode),reference_scope(specs,mode,include_contracts=False))
        # Catalogs without contracts retain the exact historical fingerprint.
        previous=load_preset("gh-2.46.0")
        for mode in ("structured","usage","conservative"):
            self.assertEqual(catalog_scope(previous,mode),reference_scope(previous,mode,include_contracts=False))

    def test_mutation_not_cached_across_calls(self):
        flags=FlagSpecs({"--é":["--é",False]});flags.allows_abbrev=False;flags.source_parent=True
        specs=RoutedCatalog({("demo",):flags,("demo","run"):{"--out":("--out",True)}})
        specs.routes={("demo","run"):{1:{"--é":("--é",False)}}}
        specs.drop_routes={("demo","run"):{1:{"--local":["--local",True]}}}
        before=catalog_scope(specs,"structured")
        self.assertEqual(before,reference_scope(specs,"structured"))
        specs.routes[("demo","run")][1]["--é"]=("--é",True)
        after=catalog_scope(specs,"structured")
        self.assertNotEqual(before,after)
        self.assertEqual(after,reference_scope(specs,"structured"))
    def test_numeric_boolean_equality_does_not_change_digest_bytes(self):
        specs=RoutedCatalog({("demo","a"):{},("demo","b"):{}})
        specs.routes={("demo","a"):{1:{"--x":("--x",True)}},("demo","b"):{1:{"--x":("--x",1)}}}
        self.assertEqual(catalog_scope(specs,"structured"),reference_scope(specs,"structured"))


if __name__=="__main__":unittest.main()

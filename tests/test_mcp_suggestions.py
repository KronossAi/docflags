"""Regression and security checks for literal metadata suggestions."""
from dataclasses import asdict
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from docflags_mcp import suggest_presets_from_metadata
from docflags_presets import PRESETS
from docflags_suggest import FILES, MAX_BYTES, scan, suggest_from_metadata


class LiteralSuggestionsTests(unittest.TestCase):
    def test_all_presets_and_cli_parity(self):
        with tempfile.TemporaryDirectory() as work:
            for preset in PRESETS:
                family, version = preset.rsplit("-", 1)
                if preset == "kubectl-1.35":
                    version = "1.35.0"
                text = f"{family} {version}\n"
                (Path(work) / ".tool-versions").write_text(text)
                result = asdict(suggest_presets_from_metadata({".tool-versions": text}))
                self.assertEqual(result, scan(work), preset)
                self.assertEqual(result["suggested_presets"], [preset])

    def test_no_access_and_no_raw_values(self):
        metadata = {
            "package.json": json.dumps({"packageManager": "pnpm@12.30.1",
                                       "scripts": {"prepare": "touch NEVER_RUN"},
                                       "secret": "SENSITIVE_VALUE"}),
            "requirements.txt": "-r /private/secret.txt\nawscli @ https://secret.example/AUTH\n",
            ".docflags.json": '{"schema":"docflags-project/v1","presets":["pnpm-11.25.0"],"path":"PRIVATE_PATH"}',
            "go.mod": "go 1.28\ntoolchain go1.27.5\n",
        }
        with patch("docflags_suggest.read_text", side_effect=AssertionError("read")), \
             patch("docflags_suggest.workspace_path", side_effect=AssertionError("path")), \
             patch("pathlib.Path.open", side_effect=AssertionError("open")), \
             patch("subprocess.Popen", side_effect=AssertionError("execute")), \
             patch("socket.socket", side_effect=AssertionError("socket")):
            report = asdict(suggest_presets_from_metadata(metadata))
        self.assertEqual(report["suggested_presets"], ["pnpm-12.30.1"])
        rows = {row["family"]: row for row in report["tools"]}
        self.assertTrue(rows["pnpm"]["configured_version_mismatch"])
        self.assertEqual(rows["go"]["status"], "conflicting-versions")
        for raw in ("NEVER_RUN", "SENSITIVE_VALUE", "/private", "secret.example", "AUTH", "PRIVATE_PATH"):
            self.assertNotIn(raw, json.dumps(report))

    def test_invalid_input_limits_and_invalid_documents(self):
        for invalid in ({}, {"/etc/passwd": ""}, {"../package.json": ""},
                        {"https://example.com/package.json": ""}, {"package.json": []},
                        {"package.json": "é" * (MAX_BYTES // 2 + 1)},
                        {"package.json": "x" * MAX_BYTES, ".tool-versions": "x"},
                        {"package.json": "\ud800"}):
            with self.subTest(keys=list(invalid)), self.assertRaises(ValueError):
                suggest_from_metadata(invalid)
        report = suggest_from_metadata({
            "package.json": '{"SECRET":1,"SECRET":2}',
            ".tool-versions": "helm 3.17.3\n",
            "requirements.txt": "pip==26.3\n" * 129,
        })
        self.assertEqual(report["suggested_presets"], ["helm-3.17.3"])
        self.assertEqual([x["status"] for x in report["sources"]],
                         ["skipped-invalid-or-unreadable", "read", "skipped-invalid-or-unreadable"])
        self.assertNotIn("SECRET", repr(report))

    def test_order_and_empty_metadata_contents(self):
        values = dict.fromkeys(reversed(FILES), "")
        result = suggest_from_metadata(values)
        self.assertEqual([row["file"] for row in result["sources"]], list(FILES))
        self.assertEqual(result["suggested_presets"], [])

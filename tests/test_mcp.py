import asyncio
import importlib.util
import sys
import unittest

from docflags_mcp import MAX_MARKDOWN, lint_markdown

HELP = {"gh ruleset view": "FLAGS\n  --parents    Include parents"}
TEXT = "~~~bash\ngh ruleset view --no-parents\n~~~"


class LintTests(unittest.TestCase):
    def test_exact_engine_result_and_lines(self):
        report = lint_markdown(TEXT, HELP)
        self.assertEqual(report.matched_examples, 1)
        self.assertEqual(report.finding_count, 1)
        self.assertEqual(report.findings[0].line, 2)
        self.assertEqual(report.findings[0].suggestion, "--parents=false")

    def test_never_executes(self):
        report = lint_markdown("~~~bash\ngh ruleset view $(touch SHOULD_NOT_EXIST)\n~~~", HELP)
        self.assertEqual(report.matched_examples, 0)
        self.assertEqual(report.findings, [])

    def test_reports_coverage_without_exposing_arguments(self):
        text = "~~~bash\ngh ruleset view --parents\ngh ruleset view $SECRET\nunknown-program private-value\n~~~"
        report = lint_markdown(text, HELP, shell_mode="structured")
        self.assertEqual(report.finding_count, 0)
        self.assertEqual(report.coverage.read, 3)
        self.assertEqual(report.coverage.checked, 1)
        self.assertEqual(report.coverage.uncatalogued, 1)
        self.assertEqual(report.coverage.ignored, 1)
        self.assertEqual(report.coverage_diagnostics.record_reasons,
                         {"uncatalogued-executable": 1, "unresolved-expansion": 1})
        self.assertEqual(report.coverage_diagnostics.sample_lines["unresolved-expansion"], [3])
        self.assertNotIn("private-value", repr(report.coverage_diagnostics))
        self.assertNotIn("SECRET", repr(report.coverage_diagnostics))

    def test_invalid_inputs(self):
        for text, snapshots in [("x" * (MAX_MARKDOWN + 1), HELP), ("", {}),
                                (TEXT, {"gh ruleset view": "/etc/passwd"}),
                                (TEXT, {"gh": "https://example.com/help"})]:
            with self.subTest(snapshots=snapshots), self.assertRaises(ValueError):
                lint_markdown(text, snapshots)

    def test_report_cap(self):
        report = lint_markdown((TEXT + "\n") * 103, HELP)
        self.assertTrue(report.truncated)
        self.assertEqual(report.finding_count, 103)
        self.assertEqual(len(report.findings), 100)
        self.assertEqual(report.coverage_diagnostics.check_outcomes, {"unknown-option":103})
        self.assertEqual(len(report.coverage_diagnostics.sample_lines["unknown-option"]),3)

    @unittest.skipUnless(importlib.util.find_spec("mcp"), "optional MCP SDK not installed")
    def test_stdio_protocol(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        async def run():
            params = StdioServerParameters(command=sys.executable, args=["-m", "docflags_mcp"])
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    tools = (await session.list_tools()).tools
                    self.assertIn("lint_markdown", {tool.name for tool in tools})
                    self.assertTrue(next(tool for tool in tools if tool.name == "lint_markdown")
                                    .annotations.readOnlyHint)
                    response = await session.call_tool(
                        "lint_markdown", {"markdown": TEXT, "help_snapshots": HELP}
                    )
                    self.assertFalse(response.isError)
                    self.assertEqual(response.structuredContent["matched_examples"], 1)
                    self.assertEqual(response.structuredContent["coverage"]["checked"], 1)
                    self.assertEqual(response.structuredContent["coverage_diagnostics"]["check_outcomes"], {"unknown-option":1})
                    self.assertEqual(response.structuredContent["coverage_diagnostics"]["catalogs"][0]["preset"], None)
                    self.assertEqual(response.structuredContent["coverage_diagnostics"]["catalogs"][0]["findings"], 1)
                    self.assertEqual(response.structuredContent["findings"][0]["suggestion"],
                                     "--parents=false")

        asyncio.run(asyncio.wait_for(run(), timeout=20))


if __name__ == "__main__":
    unittest.main()

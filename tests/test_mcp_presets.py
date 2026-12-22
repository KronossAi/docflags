import asyncio
import importlib.util
import sys
import unittest
from unittest.mock import patch

from docflags_mcp import MAX_MARKDOWN, lint_markdown_with_presets, list_presets


EXAMPLE = "~~~bash\ngh ruleset view --no-parents\nhelm list --all-namespace\n~~~"
SELECTION = ["gh-2.46.0", "helm-3.17.3"]


class PresetToolsTests(unittest.TestCase):
    def test_multiple_presets_in_deterministic_order(self):
        names = [entry.name for entry in list_presets().presets]
        self.assertEqual(names, sorted(names))
        a = lint_markdown_with_presets(EXAMPLE, SELECTION)
        b = lint_markdown_with_presets(EXAMPLE, list(reversed(SELECTION)))
        self.assertEqual(a, b)
        self.assertEqual(a.matched_examples, 2)
        self.assertEqual([f.suggestion for f in a.findings], ["--parents=false", "--all-namespaces"])
        self.assertEqual(lint_markdown_with_presets(EXAMPLE, ["kubectl-1.35"]).matched_examples, 0)

    def test_structured_mode_is_opt_in(self):
        text = "```bash\ngh pr list --reviewer @me && docker ps --all\n```"
        self.assertEqual(lint_markdown_with_presets(text, ["gh-2.108.0", "docker-27.5.1"]).matched_examples, 0)
        report = lint_markdown_with_presets(text, ["gh-2.108.0", "docker-27.5.1"], shell_mode="structured")
        self.assertEqual(report.matched_examples, 2)
        self.assertEqual([x.flag for x in report.findings], ["--reviewer"])

    def test_validation_caps_and_conflict(self):
        for text, presets in [("", []), ("", ["unknown"]), ("", SELECTION * 10),
                              ("x" * (MAX_MARKDOWN + 1), SELECTION)]:
            with self.assertRaises(ValueError):
                lint_markdown_with_presets(text, presets)
        with patch("docflags_mcp.load_preset", return_value={("same-command",): {}}):
            with self.assertRaisesRegex(ValueError, "overlap"):
                lint_markdown_with_presets("", SELECTION)

    @unittest.skipUnless(importlib.util.find_spec("mcp"), "optional MCP SDK not installed")
    def test_actual_mcp_stdio_all_three_tools(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        async def run():
            params = StdioServerParameters(command=sys.executable, args=["-m", "docflags_mcp"])
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    tools = {tool.name: tool for tool in (await session.list_tools()).tools}
                    self.assertEqual(set(tools), {"lint_markdown", "list_presets",
                                                 "lint_markdown_with_presets"})
                    for tool in tools.values():
                        self.assertTrue(tool.annotations.readOnlyHint)
                        self.assertFalse(tool.annotations.openWorldHint)
                    listing = await session.call_tool("list_presets", {})
                    self.assertFalse(listing.isError)
                    names = {entry["name"]: entry["commands"] for entry in listing.structuredContent["presets"]}
                    self.assertIn("helm list", names["helm-3.17.3"])
                    self.assertIn("helm upgrade", names["helm-3.17.3"])
                    self.assertIn("gh pr diff", names["gh-2.108.0"])
                    checked = await session.call_tool("lint_markdown_with_presets",
                                                      {"markdown": EXAMPLE, "presets": SELECTION})
                    self.assertFalse(checked.isError)
                    self.assertEqual(checked.structuredContent["matched_examples"], 2)
                    self.assertEqual(checked.structuredContent["finding_count"], 2)
                    self.assertFalse(checked.structuredContent["truncated"])
                    structured = await session.call_tool("lint_markdown_with_presets", {
                        "markdown": "```bash\ngh pr list --reviewer @me && docker ps --all\n```",
                        "presets": ["gh-2.108.0", "docker-27.5.1"], "shell_mode": "structured"})
                    self.assertFalse(structured.isError)
                    self.assertEqual(structured.structuredContent["matched_examples"], 2)
                    self.assertEqual(structured.structuredContent["findings"][0]["flag"], "--reviewer")
                    prior = await session.call_tool(
                        "lint_markdown",
                        {"markdown": EXAMPLE, "help_snapshots": {
                            "gh ruleset view": "FLAGS\n  --parents    Include parents"}},
                    )
                    self.assertFalse(prior.isError)
                    self.assertEqual(prior.structuredContent["findings"][0]["suggestion"],
                                     "--parents=false")
                    rejected = await session.call_tool("lint_markdown_with_presets",
                                                       {"markdown": "", "presets": ["unknown"]})
                    self.assertTrue(rejected.isError)

        asyncio.run(asyncio.wait_for(run(), timeout=20))

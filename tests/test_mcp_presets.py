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

    def test_compact_and_filtered_inventory(self):
        summary=list_presets(include_commands=False)
        self.assertTrue(all(not row.commands and row.command_count>0 for row in summary.presets))
        self.assertEqual(len(summary.presets),len(list_presets().presets))
        selected=list_presets(preset_name='awscli-2.44.8',command_prefix='aws s3')
        self.assertEqual(len(selected.presets),1)
        self.assertEqual(selected.presets[0].command_count,9)
        self.assertTrue(all(x.startswith('aws s3 ') for x in selected.presets[0].commands))
        self.assertEqual(list_presets(command_prefix='not-a-real-command').presets,[])
        for query in ({'preset_name':'unknown'},{'command_prefix':'aws; unsafe'}):
            with self.assertRaises(ValueError):list_presets(**query)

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
    def test_actual_mcp_stdio_all_eight_tools(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        async def run():
            params = StdioServerParameters(command=sys.executable, args=["-m", "docflags_mcp"])
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    tools = {tool.name: tool for tool in (await session.list_tools()).tools}
                    self.assertEqual(set(tools), {"lint_markdown", "list_presets",
                                                 "lint_markdown_with_presets", "compare_cli_versions", "lint_document_with_presets", "review_deprecated_options", "suggest_presets_from_metadata", "audit_document_targets"})
                    for tool in tools.values():
                        self.assertTrue(tool.annotations.readOnlyHint)
                        self.assertFalse(tool.annotations.openWorldHint)
                    metadata = {"package.json": '{"packageManager":"pnpm@12.30.1","scripts":{"postinstall":"DO_NOT_EXECUTE"}}',
                                ".tool-versions": "aws-cli 2.44.8\n", "go.mod": "go 1.27\n"}
                    suggestions = await session.call_tool("suggest_presets_from_metadata", {"metadata": metadata})
                    self.assertFalse(suggestions.isError)
                    from docflags_suggest import suggest_from_metadata
                    self.assertEqual(suggestions.structuredContent, suggest_from_metadata(metadata))
                    self.assertEqual(suggestions.structuredContent["suggested_presets"], ["awscli-2.44.8", "pnpm-12.30.1"])
                    self.assertNotIn("DO_NOT_EXECUTE", str(suggestions.structuredContent))
                    self.assertEqual(tools["suggest_presets_from_metadata"].inputSchema["properties"]["metadata"]["additionalProperties"], {"type": "string"})
                    self.assertIsNotNone(tools["suggest_presets_from_metadata"].outputSchema)
                    for bad in ({"../package.json": "secret"}, {"package.json": "é" * 131073}):
                        rejected = await session.call_tool("suggest_presets_from_metadata", {"metadata": bad})
                        self.assertTrue(rejected.isError)
                    document = "<!-- docflags:target gh=2.108.0 -->\n```sh\ngh pr list --reviewers\n```\n<!-- docflags:target gh=2.46.0 -->\n```sh\ngh pr list --docflags-absent\n```\n```sh\nkubectl get pods\n```\n"
                    target = await session.call_tool("audit_document_targets", {"document": document})
                    self.assertFalse(target.isError, target.content)
                    self.assertEqual(target.structuredContent["schema"], "docflags-target-text-audit/v1")
                    self.assertEqual(target.structuredContent["matched_examples"], 2)
                    self.assertEqual(target.structuredContent["coverage"]["recognized_unchecked"], 1)
                    self.assertEqual([x["preset"] for x in target.structuredContent["findings"]], ["gh-2.108.0","gh-2.46.0"])
                    self.assertTrue(target.structuredContent["gate_failures"])
                    self.assertIsNotNone(tools["audit_document_targets"].outputSchema)
                    self.assertNotIn("path",tools["audit_document_targets"].inputSchema["properties"])
                    self.assertTrue((await session.call_tool("audit_document_targets", {"document":"x"*(MAX_MARKDOWN+1)})).isError)
                    listing = await session.call_tool("list_presets", {})
                    self.assertFalse(listing.isError)
                    names = {entry["name"]: entry["commands"] for entry in listing.structuredContent["presets"]}
                    self.assertIn("helm list", names["helm-3.17.3"])
                    self.assertIn("helm upgrade", names["helm-3.17.3"])
                    self.assertIn("gh pr diff", names["gh-2.108.0"])
                    compact = await session.call_tool("list_presets", {"preset_name":"awscli-2.44.8","command_prefix":"aws s3","include_commands":False})
                    self.assertFalse(compact.isError)
                    self.assertEqual(compact.structuredContent["presets"], [{"name":"awscli-2.44.8","commands":[],"command_count":9}])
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
                    rst = await session.call_tool("lint_document_with_presets", {
                        "document": ".. code-block:: bash\n\n   gh pr list --reviewers\n", "document_format": "rst", "presets": ["gh-2.108.0"]})
                    for lint_tool in ("lint_markdown", "lint_markdown_with_presets", "lint_document_with_presets"):
                        self.assertEqual(set(tools[lint_tool].inputSchema["properties"]["shell_mode"]["enum"]),
                                         {"conservative", "structured", "usage"})
                    usage = await session.call_tool("lint_document_with_presets", {
                        "document": ".. code-block:: bash\n\n   gh pr list [--state state] [--made-up-option]\n",
                        "document_format": "rst", "presets": ["gh-2.108.0"], "shell_mode": "usage"})
                    self.assertFalse(usage.isError)
                    self.assertEqual(usage.structuredContent["matched_examples"], 1)
                    self.assertEqual(usage.structuredContent["coverage"]["read"], 1)
                    self.assertEqual(usage.structuredContent["coverage_diagnostics"]["sample_lines"]["scanned-to-parser-end"], [3])
                    self.assertEqual(usage.structuredContent["findings"][0]["flag"], "--made-up-option")
                    self.assertFalse(rst.isError)
                    self.assertEqual(rst.structuredContent["finding_count"], 1)
                    self.assertEqual(rst.structuredContent["coverage_diagnostics"]["sample_lines"]["unknown-option"], [3])
                    self.assertEqual(rst.structuredContent["findings"][0]["line"], 3)
                    migration = await session.call_tool("compare_cli_versions", {
                        "source_preset": "kubectl-1.17.17", "target_preset": "kubectl-1.35",
                        "markdown": "```bash\nkubectl run example --image=busybox --generator=run-pod/v1 --serviceaccount=default\n```"})
                    self.assertFalse(migration.isError)
                    self.assertEqual(migration.structuredContent["result_count"], 2)
                    self.assertEqual(migration.structuredContent["findings"][0]["option"], "--generator")
                    review = await session.call_tool("review_deprecated_options", {
                        "document": "```bash\ngh repo list --private\n```", "document_format": "markdown", "presets": ["gh-2.108.0"]})
                    self.assertFalse(review.isError)
                    self.assertEqual(review.structuredContent["preview_edits"],1)
                    self.assertEqual(review.structuredContent["findings"][0]["preview_replacement"],"--visibility=private")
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

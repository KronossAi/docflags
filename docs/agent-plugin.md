# DocFlags agent plugin

This opt-in package is a single [Agent Plugins 1.0.0](https://agent-plugins.org/specification) plugin containing the existing [DocFlags Agent Skill](agent-skill.md). It requires local terminal access and a separately installed DocFlags 1.4.0 CLI or a reviewed local 1.5.0 candidate wheel; package metadata in this checkout is a draft. The skill does not execute documentation examples, silently install software, or claim to validate all shell syntax. No MCP server, hooks, scripts or credentials are loaded by the plugin. The optional [stdio MCP server](mcp.md) is a separate integration.

## Install locally

Obtain a checkout pinned to an exact reviewed commit containing `plugin.json`, and inspect the manifest and `skills/docflags/SKILL.md`. Install the Python CLI separately if needed, as described in the [Agent Skill setup](agent-skill.md). Choose either plugin or standalone skill installation, not both.

### Codex CLI

With a current Codex CLI that supports portable plugins:

```sh
codex plugin marketplace add /path/to/reviewed/docflags
codex plugin add docflags@kronossai-docflags
codex plugin list
```

Remove with `codex plugin remove docflags@kronossai-docflags`, then `codex plugin marketplace remove kronossai-docflags` if no longer needed. See [OpenAI's plugin package guide](https://developers.openai.com/plugins/build/plugins). The local marketplace is not a listing in the public directory. The manifest declares `requires_local_executor: true` for the separate OpenAI desktop-only submission flow. The skill requires terminal access and must not be presented as a cloud-only integration.

### GitHub Copilot CLI

With a current Copilot CLI that supports Agent Plugins 1.0.0:

```sh
copilot plugin marketplace add /path/to/reviewed/docflags
copilot plugin install docflags@kronossai-docflags
copilot plugin list
```

Remove with `copilot plugin uninstall docflags@kronossai-docflags`, then `copilot plugin marketplace remove kronossai-docflags` if no longer needed. See the [Copilot CLI plugin reference](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-plugin-reference).

### Claude Code

The compatibility manifest at `.claude-plugin/plugin.json` points to the same conventional `skills/` directory. Register and install the reviewed local marketplace:

```sh
claude plugin marketplace add /path/to/reviewed/docflags
claude plugin install docflags@kronossai-docflags
claude plugin list
```

Or load the reviewed checkout for one session using `claude --plugin-dir /path/to/reviewed/docflags` (see [Claude Code plugins](https://code.claude.com/docs/en/plugins)). If your client does not support plugins, use the standalone skill instructions instead. Public marketplace listing is not implied by local compatibility. The local marketplace also supports the `/plugin install docflags --marketplace KronossAi/docflags` command in recent Claude Code releases; inspect and pin the checkout with the local instructions above for reproducibility.

## Test the workflow

Ask the agent to review documented flags for a specific supported CLI version, such as Helm 3.17.3 in `README.md`, with DocFlags and without executing the examples. Inspect the reported command coverage and findings. An installation or schema check does not prove that the agent selects or correctly follows the skill; review its actions before relying on them.

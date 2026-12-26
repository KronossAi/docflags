# DocFlags Agent Skill

The [Agent Skills](https://agentskills.io/specification) directory
[`skills/docflags`](../skills/docflags) supplies a portable workflow for
documentation review. It contains instructions only: no hooks or executable
bundles or automatic installation. The same skill is available in the separately
opt-in [agent plugin](agent-plugin.md). Review the
`SKILL.md` before enabling it in any agent. It does not install the DocFlags
CLI or grant access to additional files or tools.

## Project-local setup

1. Install the published DocFlags 1.4.0 CLI (or a separately reviewed local candidate wheel) into a Python virtual environment
   (Python 3.10+), if not already installed:

   ```sh
   python -m pip install docflags==1.4.0
   docflags --version
   ```

2. Obtain and inspect the repository at a commit that includes the skill.
   Prefer an exact reviewed commit SHA; keep your copy separate from the
   project you will audit.
3. From the project you want to configure, explicitly install the reviewed
   local skill with the Vercel skills CLI (Node.js 22.20+):

   ```sh
   DISABLE_TELEMETRY=1 npx skills@1.12.2 add /path/to/reviewed/docflags --list
   DISABLE_TELEMETRY=1 npx skills@1.12.2 add /path/to/reviewed/docflags --skill docflags -a claude-code -a codex --copy
   ```

   Prefer the released skill for the stable engine; this checkout also describes candidate-only discovery and target features. Do not install an unpublished release by name.

   Replace the placeholder path with your checkout's absolute path. The
   installer is optional: you can instead copy `skills/docflags` into
   `.claude/skills/docflags` (Claude Code) or `.agents/skills/docflags`
   (Codex). Do not use global installation unless deliberately desired.
   The skills CLI's telemetry opt-out does not control any agent's own
   telemetry settings.

4. In a configured coding agent, ask it to audit a specific document with
   a known CLI release (for example, review Helm 3.17.3 flags in README.md
   with DocFlags, without executing any examples).

An installation smoke check uses the real pinned skills CLI and checks
its local installation paths. This verifies installation, not that any
particular agent automatically selects or follows the skill.

## Scope and limitations

The skill does not execute the sample commands. Explicitly versioned catalogs,
coverage gates and report interpretation are essential. Read the
[audit reference](audit.md) before relying on a clean result. If no version
or supported catalog is established, the skill instructs the agent to
report that gap rather than guess.

To remove the skill, remove its reviewed project-local copies. This does
not uninstall the separately installed Python CLI.

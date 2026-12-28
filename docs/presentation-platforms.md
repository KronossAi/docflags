# DocFlags distribution presentation

<!-- release-candidate:start -->
Reviewed source targets DocFlags 1.6.1, the MCP manifest 1.6.1 and VS Code 0.5.0. See the [changelog](../CHANGELOG.md) for scope. Confirm the public version separately for every channel.
<!-- release-candidate:end -->

Prepared copy for a coordinated update; this document does not announce a release or submit any external listing.

## Brand

- Name: **DocFlags**
- Tagline: **Catch CLI documentation drift.**
- Supporting line: **Explicit versions. Local checks. Zero example execution.**
- [Repository hero](../assets/docflags-hero.svg), [social preview, 1280 × 640](../assets/docflags-social-preview.png), [project icon](../assets/docflags-icon.svg).
- Product description: an open-source static CLI documentation checker, not a shell executor or universal runtime validator.

## GitHub repository About (ready for review)

**Description**
> Catch stale CLI flags in README and documentation using exact versioned catalogs. Offline CLI, repository audits, CI, VS Code and local MCP. No example execution.

**Homepage**: https://kronossai.github.io/docflags/

**Suggested topics** (preserving the verified existing eight): ci, cli, cobra, developer-tools, documentation, github-actions, linter, markdown, documentation-linter, code-quality, static-analysis, mcp, model-context-protocol, vscode, kubernetes, helm, docker, git, cli-tools.

**Verified before state, 26 Dec 2026:** current repository description is “Catch stale CLI flags in Markdown before users copy them. Offline linter and GitHub Action.”; homepage is empty; existing topics are ci, cli, cobra, developer-tools, documentation, github-actions, linter, markdown. Keep this baseline for rollback.

**Social preview**: use the 1280 × 640 PNG above. Repository settings and publication require separate approval.

## Platform-specific listing copy

The 1.6.0 listing and announcement copy below is retained for reference. It describes 43 catalogs and 11,633 versioned command-prefix entries. Check the actual version on each channel before adapting the copy for a later release.

| Channel | Presentation and next step |
| --- | --- |
| [GitHub](https://github.com/KronossAi/docflags) | Canonical README and hero, exact inventory, clear install path, About and social preview drafts. |
| [PyPI](https://pypi.org/project/docflags/) | The generated `README.pypi.md` uses absolute links and image URLs. Regenerate when the canonical README changes; publish only with the separately approved package release. |
| [GitHub Action Marketplace](https://github.com/marketplace/actions/docflags) | Revised `action.yml` synopsis and README workflow. Marketplace release is separate from changing main. |
| [VS Code Marketplace](https://marketplace.visualstudio.com/items?itemName=kronossai.docflags) | Revised extension description, branded icon, setup and compatibility notes. Package 0.5.0 is the release candidate. |
| [Official MCP Registry](https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.KronossAi%2Fdocflags) | Revised `server.json` synopsis. Publish only after the referenced exact package exists and is verified. |
| [Glama](https://glama.ai/mcp/servers/KronossAi/docflags) | Refresh from reviewed source/release and use local MCP description below. Do not claim certification or users. |
| [FreeStack](https://thefreestack.com/offer/docflags-mcp-server) | Accepted existing MIT listing; propose updated description only after the release, through its actual maintenance process. |
| [MegaLinter](https://github.com/oxsecurity/megalinter/pull/10027) | Upstream external plugin catalog entry merged; verify its pinned engine before suggesting new capabilities or version updates. |
| Public browser demo | Revised landing copy, brand and SEO metadata; verified engine badge remains authoritative. Deploy separately only when approved. |
| Claude/agent skill and OpenAI-compatible plugin | Metadata prepared in the repository. Instructions-only, separate local CLI required. |
| Agensi (incoming offer) | Evaluate free distribution first. No new account, price, affiliation, listing or communication authorized by this draft. |

### GitHub Action short description

> Catch stale CLI flags in documentation using exact versioned catalogs, without executing examples.

### VS Code short description

> Catch stale CLI flags in documentation with version-aware, local checks powered by DocFlags.

### MCP Registry / Glama short description

> Local MCP server for version-aware CLI documentation checks, audits and migration review.

### Local MCP long description (Glama / FreeStack / directories)

> DocFlags checks documented command-line options against explicitly selected CLI versions or supplied help snapshots. It reports findings, source locations and coverage gaps without executing commands or making server-side network or filesystem requests. Compare supported versions and review deprecations using structured output. MIT licensed; local stdio installation. Use the supported tools in the installed release and review unsupported or ambiguous examples separately.

**Version 1.6.0**: eight local MCP tools, exact version suggestions from supplied metadata and audits of explicitly versioned document examples. The release includes 43 catalogs across 32 CLI families, 11,633 versioned prefixes and 382,143 per-entry option spellings with explicit limitations.

### Agent skill marketplace (Agensi / compatible directories)

**Title**: DocFlags | CLI Documentation Audit

**Short description**
> Find stale CLI flags in technical docs with version-aware static checks, without executing examples.

**Long description**
> Review README files, Markdown/MDX, reStructuredText and AsciiDoc shell examples with a separately installed local DocFlags CLI. Use explicit versioned catalogs to identify unsupported flags, distinguish checked and unchecked examples, compare CLI versions and prepare reviewed corrections or CI configuration. This instructions-only skill does not install the CLI or run the documented commands. The open-source tool is MIT licensed; check your installed release's catalog inventory and limitations.

### DEV / release announcement draft (not posted)

> Documentation drift breaks copy-and-paste commands even when the prose and formatting look fine. DocFlags checks documented CLI options against exact versioned catalogs without executing the examples. The 1.6.0 release introduces automatic command detection and source-backed interpretation across supported parser frameworks, explains unresolved command evidence, and expands coverage to 43 catalogs across 32 CLI families. The core stays local and dependency-free. Available on [PyPI](https://pypi.org/project/docflags/1.6.0/) and [GitHub](https://github.com/KronossAi/docflags/releases/tag/v1.6.0). Try the live demo and share a reproducible example: https://kronossai.github.io/docflags/

When using this draft, verify the released version and link its changelog; do not promise universal coverage, independent users or registry certification.

## Release transition checklist

1. Verify main and required release controls against the exact release commit.
2. Update the development notice and stable installation pin in the canonical README and related docs only when preparing the reviewed release; do not describe an unavailable version as published.
3. Run `python tools/render_pypi_readme.py` and `python tools/render_pypi_readme.py --check`. The package description is generated from the same source with absolute repository URLs.
4. Rebuild the Python wheel/sdist, run strict distribution and artifact preflight, and verify the installed CLI, MCP, browser and VSIX.
5. Seek separate approvals for each real publishing step. Preserve existing stable artifacts and tags; don't overwrite a released version.
6. Verify each public page and exact version after publication. If a listing remains stale, note the platform delay instead of claiming the update is live.

## Historical 1.5.0 preproduction checks

- Read and verified the current public PyPI and Glama pages: both still display older presentation text. VS Code Marketplace and FreeStack were not accessible through the public search tool; their owner-facing updates remain pending approval.
- Compared stable bundled 1.4.0 inventory (14 presets, 501 entries, 19,838 per-entry spellings) with the current 1.5.0 snapshot. All README relative links, generated package links and exact statistics were checked.
- Real Chromium, local pinned Pyodide and verified 1.4.0 wheel: failing Helm sample returned one match and one finding; corrected sample returned one match and zero findings. Desktop and 390-pixel mobile renderings reviewed, no horizontal overflow. No production deployment.
- The new social card is 1280 × 640; extension icon uses the existing 512 × 512 project asset. The proposed homepage and topics do not change account settings until approval.

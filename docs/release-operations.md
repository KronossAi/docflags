# DocFlags release operations

The CLI, MCP Registry, browser engine and VS Code extension have independent public states. Treat the tag, source commit, candidate run and manifest SHA-256 as the release approval record. VS Code has its own version.

## Distribution inventory

| Destination | Source and delivery | Public verification |
| --- | --- | --- |
| GitHub Releases | Reviewed changelog or `.github/releases/vX.Y.Z.md`; approved core promotion creates a release for an existing tag | Resolve the public tag to the approved commit and compare exact release notes |
| PyPI | Reproducible wheel and sdist; Trusted Publishing through `publish-to-pypi.yml` and environment `pypi` | Automated checks cover exact version JSON and the SHA-256 of both downloads. Review the PyPI attestations separately. |
| Official MCP Registry | `server.json`; GitHub OIDC after the PyPI files have been verified | Exact server record, active status, package version and runtime pin |
| GitHub Pages | `docs/` with a same-origin wheel, generated `playground-config.json` and independently reviewed `playground-deployment.json`; current deployment is branch based | Public config version, downloaded wheel SHA-256 and WASM smoke paths |
| GitHub Marketplace | Root `action.yml` and README; repository owner publishes a reviewed release to Marketplace in GitHub's release editor | Listing description, installation snippet and the selected published tag when exposed |
| VS Code Marketplace | `integrations/vscode/`; reviewed VSIX, separate Marketplace publication | Exact gallery version, package identity and extension module bytes |
| Glama | External listing linked to the source repository and `glama.json` | Verify its listing and code snapshot/README independently; use the owner's listing controls if a refresh is needed |
| FreeStack | Existing external directory listing | Inspect public copy; ask the listing owner or use the directory's documented edit process |
| MegaLinter | Merged external plugin catalog entry; plugin and descriptor in `mega-linter-plugin-docflags/` | Check the upstream reference and independently verify the configured engine pin |
| Source and local integrations | GitHub Action by exact commit/tag; pre-commit hooks, GitLab job template, local MCPB, Claude/agent skill and OpenAI-compatible plugin metadata | Inspect the referenced repository paths and run the matching smoke test. These files do not establish an official store listing. |
| Agensi / Open VSX | Agensi was an inbound offer. The public Open VSX API returned no entry for `kronossai.docflags` in the 1.6.0 audit. | Require a confirmed public listing before advertising either |

## Prepare a candidate

1. Development reviews the engine version and writes reviewed changelog entries. When both version declarations have been set to the intended stable version, run `python -m tools.prepare_release_metadata`. It promotes the Unreleased entry, generates notes where absent, synchronizes operational pins and manifest versions, and updates presentation text and the generated PyPI README. Review the diff, especially historical examples, capability prose and the independently maintained VS Code version.
2. From the automation checkout, point the local dry run to a clean, separate checkout of the exact source SHA. The full suite uses POSIX fixtures and is intended for Linux. Use a fresh output directory outside the source checkout. The command needs Python 3.12, Git, Node 24, npm and the pinned dependencies below.

```bash
python -m pip install build==1.6.1 twine==7.0.0 setuptools==84.1.0 wheel==0.46.2 mcp==1.30.0 PyYAML==6.0.3
python -m tools.release_candidate --source ../reviewed-source --output ../candidate-output --commit FULL_SHA
```

Use `--development` for the explicitly marked development metadata. Once the **creation** of the exact public tag has been approved, add `--tag vX.Y.Z` to validate it. The candidate command only reads the public tag. It runs Python and Node tests, builds the Python files twice, checks all packages, installs the wheel and sdist separately, negotiates installed MCP over stdio, and runs the pinned WASM engine. It also checks stdio from the extracted MCPB entry point using the prepared Python environment. Testing UV dependency resolution and the desktop host requires a separate check. GitHub Actions installs the exact VSIX in a real VS Code host and checks trusted and untrusted workspaces.

3. Use **Prepare DocFlags release candidate** for GitHub Actions. It supports manual dispatch and in-repository reusable calls. PRs marked `release-candidate` are prepared on labeling and new commits with read-only permissions. Label setup/use is optional. Branch and PR evidence is for review. Promotion requires a successful dispatch **from main** with the exact source commit and existing tag. Record its run ID and manifest SHA-256. The Pages preview is a separate artifact.

## Approve and promote the core release

Prepare an approval covering the commit, tag, version, candidate run, manifest SHA-256, destinations, checks and recovery. Obtain authorization separately for any new tag creation and for the production launch. Check the existing tag before any action. Preserve published tags; ask the owner to enforce creation, update and deletion rules for stable tags and consider GitHub immutable releases.

Before enabling the new path, the owner configures the GitHub `release-production` environment for `main` with required reviewers, prevents self-review where available, and sets its `DOCFLAGS_RELEASE_ENABLED` variable to `true`. Confirm that the existing PyPI Trusted Publisher identifies `KronossAi/docflags`, `publish-to-pypi.yml` and `pypi`. Check the registry namespace, the association with the project repository and the publisher checksum. The former standalone MCP workflow now performs only read-only validation.

After authorization, manually dispatch **Promote approved DocFlags core release**, from `main`, with the exact four inputs. It compares public metadata for all three destinations before approval, checks that the commit is on main, verifies the original candidate files, and serializes production runs. Before staging a PyPI upload, it also verifies the bytes of any existing PyPI files and rechecks MCP and GitHub. The order is **PyPI → MCP Registry → GitHub Release**. The final report checks all three independently, including the bytes of the public PyPI downloads, even after a failure. Pages, either Marketplace and external directories are separate approvals.

### Recovery

- Inspect the per-destination report and the public endpoints before retrying. Reuse the same successful candidate run, exact artifact bytes and manifest SHA-256.
- An exact match is skipped. When the published PyPI files are a matching strict subset, upload only the missing files. A conflicting digest, withdrawn file, registry record, GitHub Release or changed tag blocks promotion. Investigate conflicts without overwriting public records. If a distinct release is needed, request a new version and approval.
- GitHub release notes are compared with the submitted notes file, including its heading and blank lines. The historical 1.6.0 public body omits the repository notes file's opening heading and blank line. The strict comparison treats that difference as a conflict. Preserve the existing release.
- Confirm each PyPI file's publish attestation through its PyPI provenance page. Record the publisher repository, workflow and environment in the evidence. The automatic report verifies file identity and bytes.
- Re-run failed jobs when the original approval still covers them. After two identical failures, stop and document the failing control. Persist the original artifact before the 30-day expiry. If it is lost, a newly tested candidate requires new review, and all existing public bytes must still match.
- Concurrent production runs share one Actions concurrency group. GitHub can replace a pending run with a newer pending run. Review the actual run that reaches approval. A public destination can change between the last check and the upload. An interruption may leave an intermediate public state.

## Separate promotion paths

- **Pages:** For the 1.6.0 catch-up use the independently verified public PyPI wheel to build a same-origin preview from the exact tag. For a tracked site update, review the engine version and expected wheel hash independently and update `docs/playground-deployment.json` together with the generated config and wheel. The browser engine can have a different version from the CLI. The current branch-based site needs an approved site-source commit, or an approved switch to GitHub Actions. The latter uses a dedicated Pages artifact, `pages: write`, `id-token: write` and the protected `github-pages` environment. Capture the old site and configuration for recovery. Verify public config and wheel bytes, then run the sample in the browser.
- **Action Marketplace:** The public listing already shows the refreshed 1.6.0 description and usage. For later versions, use the Marketplace controls in the GitHub release editor, accept the terms if required, and verify the public listing. This human step is outside the core workflow.
- **VS Code Marketplace:** Before publishing 0.5.0, confirm it is still absent and retrieve the exact host-tested VSIX from its successful run, recording the commit and SHA-256. The authorized `kronossai` publisher can upload it in Marketplace management or configure an approved Microsoft Entra workload identity with publisher access and run `vsce publish --azure-credential --packagePath REVIEWED.vsix`. Verify exact version availability and install the public extension package. If the published extension is faulty, review a new version or the Marketplace's withdrawal controls. Preserve the published version.
- **Directories and repository presentation:** Keep public source copy version-bound. The existing GitHub About fields already show the updated short description and homepage. Review Glama ingestion and any FreeStack copy change independently. MegaLinter updates go through its upstream process. Accounts, new listings, external submissions and settings changes require the corresponding authorization.

Platform references

- [GitHub Marketplace publishing](https://docs.github.com/en/actions/how-tos/create-and-publish-actions/publish-in-github-marketplace) · [GitHub immutable releases and tags](https://docs.github.com/en/actions/how-tos/create-and-publish-actions/using-immutable-releases-and-tags-to-manage-your-actions-releases) · [GitHub Pages custom workflows](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)
- [PyPI Trusted Publisher setup](https://docs.pypi.org/trusted-publishers/adding-a-publisher/) · [PyPI attestations](https://docs.pypi.org/attestations/) · [MCP Registry authentication](https://github.com/modelcontextprotocol/registry/blob/main/docs/modelcontextprotocol-io/authentication.mdx) · [VS Code extension publication](https://code.visualstudio.com/api/working-with-extensions/publishing-extension)

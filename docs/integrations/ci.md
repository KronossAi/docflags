# CI integrations

Use the released DocFlags 1.3.0 wheel and choose the CLI catalog matching the version documented in your own project. These examples inspect documentation, not the commands themselves. Exit status 0 means no findings **in the matched examples**; 1 means findings; 2 means invalid scope/configuration or a coverage gate failure, including no matches.

## Reviewdog

Prerequisites: DocFlags 1.3.0 (`python -m pip install docflags==1.3.0`) and [reviewdog v0.21.3](https://github.com/reviewdog/reviewdog/releases/tag/v0.21.3), installed from trusted sources.

Copy [`reviewdog.sh`](reviewdog.sh) into your repository and, from its root, run:

```sh
sh reviewdog.sh helm-3.17.3 docs rdjson
```

This produces normalized RDJSON diagnostics and preserves the DocFlags result, even if reviewdog itself returns zero. Replace `rdjson` with `local` for basic terminal output. To publish PR checks, use `github-pr-check` with the built-in GitHub Actions token as `REVIEWDOG_GITHUB_API_TOKEN`, `contents: read` and `checks: write` permissions on a trusted `pull_request` workflow. Do not grant write tokens or use `pull_request_target` to run an untrusted PR checkout. Fork PRs may receive a read-only token; use local/annotations or upload reports rather than elevating access for forks. The [official reviewdog SARIF reporter guide](https://github.com/reviewdog/reviewdog#sarif-format) explains additional reporters and filtering options.

## GitLab CI/CD component

Copy [`templates/docflags.yml`](gitlab/templates/docflags.yml) into a public GitLab component project. For a local test from that project, use:

```yaml
include:
  - local: templates/docflags.yml
    inputs:
      preset: helm-3.17.3
      path: docs
```

For external consumers, once a public Catalog component has been published, use its actual namespace and release version (illustrative path below):

```yaml
include:
  - component: $CI_SERVER_FQDN/KronossAi/docflags-ci/docflags@1.3.0
    inputs:
      preset: helm-3.17.3
      path: docs
```

Inputs: `preset` required; `path` defaults to `.`, `stage` defaults to `test`, `job-name` defaults to `docflags`. Use different job names for separate catalogs. The audit JSON and GitLab Code Quality findings are retained as artifacts even when the audit fails. The wheel is pinned to its official SHA-256. A Code Quality result is not a coverage indicator; consult the audit JSON and job result too. No extra tokens are necessary to generate the report.

### Publish to the GitLab Catalog (not yet executed)

1. Sign in to your own GitLab account (free is sufficient for a public project). Create `KronossAi/docflags-ci` or an available namespace. Set project visibility to Public. Keep license and attribution consistent with DocFlags; add an accurate project description and root README documenting component inputs and usage.
2. Add `templates/docflags.yml` and a `.gitlab-ci.yml` that tests the component locally; CI Lint and a real pipeline must pass, including the good/bad/unmatched fixtures and the uploaded Code Quality artifact in a test MR. The `docs` path in snippets must exist in the consumer repository; do not make test fixtures unintentionally fail production pipelines.
3. In project Settings > General > Visibility, project features, permissions, enable the CI/CD Catalog resource setting. Owner role is required. See [Publish a component](https://docs.gitlab.com/ci/components/#publish-a-component).
4. Add a release job using the officially documented GitLab `release` keyword and `glab`-enabled CLI image, restricted to tags, with exact component semver. Create and push a semantic Git tag `1.3.0`; allow the release pipeline to finish. Do not assume manually creating a tag or UI release publishes to the Catalog.
5. Verify the Catalog listing and component path, and run a fresh consumer MR pipeline using the published `@1.3.0` reference. Only then change the illustrative URL to verified production usage and announce availability.

References: [GitLab component documentation](https://docs.gitlab.com/ci/components/), [Code Quality report format](https://docs.gitlab.com/ci/testing/code_quality/), [reviewdog release](https://github.com/reviewdog/reviewdog/releases/tag/v0.21.3).

Local validation: the production DocFlags wheel and reviewdog binaries were independently checksum-verified; real SARIF→RDJSON and YAML job script body executed against valid, invalid and unmatched examples (exit 0/1/2 respectively). GitLab hosted runner, GitLab Catalog and authenticated remote reviewdog check delivery remain unverified.

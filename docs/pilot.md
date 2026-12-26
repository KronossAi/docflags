# Start a DocFlags pilot in one repository

This opt-in pilot is for a maintainer who wants to catch stale command-line
examples before they reach users. No enrollment, tokens, stars, endorsement or
publication is required. Start with one documentation file on a development
branch. No documented command is executed.

## 1. Use the currently published engine

The public release is **1.4.0**. With the reviewed version installed in a Python
virtual environment, the supplied Helm 3.17.3 controls can be reproduced locally:

```sh
python -m pip install --only-binary=:all: docflags==1.4.0
python -m docflags audit --preset helm-3.17.3 --shell-mode structured --require-match --format json README.md
```

Replace the preset with the **actual documented version** and `README.md` with
one authorized documentation path. Review coverage and findings; do not make
this a required check until the maintainer agrees the scope is meaningful.

| Status | Meaning | Next action |
| --- | --- | --- |
| 0 | No new findings and no failed gate in the inspected scope | Review coverage; not a runtime guarantee |
| 1 | At least one new static finding | Check official version-specific help before fixing it |
| 2 | Invalid input/scope, missing matches or another coverage gate | Resolve the reason, not just the error code |

## 2. Try one read-only CI check

The released action is pinned to the reviewed 1.4.0 commit. Copy this into a
new workflow in **your own** repository only after reviewing the target
version and path:

```yaml
name: Pilot CLI documentation check
on: [pull_request, push]
permissions:
  contents: read
jobs:
  docflags:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@08eba0b27e820071cde6df949e0beb9ba4906955 # v4.3.0
        with:
          persist-credentials: false
      - uses: actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065 # v5.6.0
        with:
          python-version: '3.12'
      - uses: KronossAi/docflags@3a9836c8a25ff95b904fbbdac2238264f77293eb # v1.4.0
        with:
          preset: helm-3.17.3
          files: README.md
          shell-mode: structured
          require-match: 'true'
```

The pilot is non-required initially. Do not use `pull_request_target` for an
untrusted checkout or give the action write credentials. Record the pinned
CLI and scope, initial coverage, verified findings/false positives, and the
next run after a real documentation change. Do not count stars, downloads,
registry listings, or DocFlags' own CI as independent adoption.

## 3. Optional offline candidate pilot

The **1.5.0 candidate is unpublished**. Only use a reviewed local wheel and its
independently verified SHA-256, not a package name from the public index. The
following harness installs the exact wheel into a temporary Python environment
with `--no-index --no-deps`, checks known valid, invalid and unresolved examples,
and replays a simulated reviewed baseline without changing fixtures:

```sh
python tools/pilot_candidate.py --track candidate \
  --wheel /path/to/reviewed/docflags-1.5.0-py3-none-any.whl \
  --sha256 REVIEWED_64_CHARACTER_SHA256
```

The released wheel can also be tested with `--track stable` and the official
1.4.0 digest `8c3f34b5f2fd17e871412815903fd5b0a53d12a2ef44c35d0e2e4da20bc11d65`.
The candidate adds independently isolated exact targets, version-bound baselines
and explicit abstention when declarations conflict. The harness is local and is
not a claim that external maintainers have adopted the candidate. A hosted
candidate workflow should pin its exact reviewed commit rather than assume a
`v1.5.0` release exists. The local GitLab adapter is documented in
[CI integrations](integrations/ci.md#candidate-150-version-target-code-quality-preproduction-only).

## 4. Report useful findings, if you choose

Keep reports within your organization unless you have authorization to share
public evidence. A public workflow link and the exact CLI/version are enough;
redact any sensitive command context. If you want help, use the
[opt-in pilot request](https://github.com/KronossAi/docflags/issues/new?template=pilot.yml).
Feedback about an uncovered command or false positive is just as valuable as a
successful test. A verified pilot remains separate from a genuine recurring
independent CI integration.

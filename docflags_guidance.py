"""Narrow versioned guidance supported by the captured CLI's own source.

This is not a shell rewrite engine. The context and intended behaviour may
require more than substituting a flag, especially with obsolete commands.
"""


def lookup(owner, command, flag):
    if owner in {'helm-3.17.2','helm-3.17.3'} and command in {('helm','install'),('helm','upgrade')} and flag == '--name':
        action=command[-1]
        return {
            'guidance': f'Helm 3 expects the release name as a positional argument before the chart: helm {action} RELEASE CHART. Review the existing name and chart; do not blindly delete the option.',
            'reference': f'https://github.com/helm/helm/blob/v{owner.removeprefix("helm-")}/cmd/helm/{action}.go',
        }
    if owner == 'kubectl-1.35' and command == ('kubectl','run'):
        details={
            '--generator': 'kubectl run creates a Pod in this version. Remove the obsolete generator only if a Pod is intended; otherwise choose the appropriate resource command or manifest.',
            '--serviceaccount': 'Set spec.serviceAccountName on the Pod manifest (or use a reviewed --overrides value). Confirm the service account and intended namespace.',
        }
        if flag in details:
            return {'guidance': details[flag], 'reference': 'https://v1-35.docs.kubernetes.io/docs/reference/kubectl/generated/kubectl_run/'}
    if owner in {'gh-2.46.0','gh-2.108.0'} and command == ('gh','pr','list') and flag == '--reviewer':
        return {'guidance': 'Use --search with review-requested:USERNAME for outstanding review requests, or reviewed-by:USERNAME for completed reviews. Choose the qualifier that matches the intended filter.',
                'reference': f'https://github.com/cli/cli/blob/v{owner.removeprefix("gh-")}/pkg/cmd/pr/list/list.go'}
    if owner == 'gh-2.108.0' and command in {('gh','run','view'),('gh','run','watch')} and flag == '--workflow':
        return {'guidance': f'Filter workflow runs using gh run list --workflow WORKFLOW, then select an actual run ID for gh run {command[-1]} RUN_ID. A workflow ID or filename is not a run ID.',
                'reference': f'https://github.com/cli/cli/blob/v2.108.0/pkg/cmd/run/{command[-1]}/{command[-1]}.go'}
    if owner=='docker-27.5.1' and command in {('docker','start'),('docker','container','start')} and flag=='--restart':
        return {'guidance':'For an existing container, review and set the restart policy with docker update --restart POLICY CONTAINER, then start the container separately if needed. docker start does not accept a restart policy option.',
                'reference':'https://github.com/docker/cli/blob/v27.5.1/cli/command/container/update.go'}
    if owner == "uv-0.14.0" and flag in {"--native-tls", "--no-native-tls"}:
        return {
            "guidance": "uv 0.14.0 uses --tls-ca-store system or --tls-ca-store bundled to select the trust store. Review the intended trust roots and platform defaults; do not mechanically change or broaden TLS trust.",
            "reference": "https://github.com/astral-sh/uv/blob/5fa93ac02c84eea0a6dd6eb672562b94d79a75a6/crates/uv-cli/src/lib.rs#L210-L243",
        }
    if owner=='uv-0.13.15':
        if command in {('uv','venv'),('uv','v'),('uv','virtualenv')} and flag=='--python-version':
            return {'guidance':'Use uv venv --python VERSION to select the environment interpreter. Check the intended Python version.',
                    'reference':'https://github.com/astral-sh/uv/blob/0.13.15/crates/uv-cli/src/lib.rs'}
        if command==('uv','pip','install') and flag=='--dev':
            return {'guidance':'Use uv add --dev PACKAGE to add a project development dependency; uv pip install installs packages into an environment and does not add a dependency group to the project.',
                    'reference':'https://github.com/astral-sh/uv/blob/0.13.15/crates/uv-cli/src/lib.rs'}
    if owner == 'ripgrep-15.2.0' and command == ('rg',) and flag == '--print0':
        return {'guidance': 'Use --null for NUL after file paths, or --null-data to treat NUL as the line terminator. These options have different semantics; select based on the pipeline.',
                'reference': 'https://github.com/BurntSushi/ripgrep/blob/15.2.0/crates/core/flags/defs.rs'}
    if owner == "git-2.56.1" and flag == "--no-ignore-matching-lines" and command in {
            ("git","log"), ("git","show"), ("git","diff"), ("git","rev-list"),
            ("git","stash","list"), ("git","stash","show"), ("git","reflog"), ("git","reflog","show")}:
        return {'guidance': 'Git 2.56.1 advertises this negation in help, but its diff option callback aborts when negated. Review the intended filter and avoid the broken switch; the positive option is not a mechanical replacement.',
                'reference': 'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/diff.c'}
    if owner == "git-2.56.1" and command == ("git","rev-list"):
        if flag in {"--stat", "--patch", "--name-only", "--name-status", "--notes", "--show-notes"}:
            return {'guidance': 'Git rev-list rejects patch/diff or note-display output. Review whether git log or git show better fits the intended output; do not change the command blindly.',
                    'reference': 'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/rev-list.c'}
    return {}

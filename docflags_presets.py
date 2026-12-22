"""Small version-scoped flag catalogs. No CLI is discovered or executed.

Each option is a long name, optionally preceded by a short alias and colon.
A trailing = means that a separate argument is consumed when no = is present
in the invocation. Optional arguments (which require =) are not consumed.
Only the explicitly named commands are checked; aliases are not inferred.
"""

PRESETS = {
    "kubectl-1.35": {
        "sources": {
            "kubectl run": ("https://v1-35.docs.kubernetes.io/docs/reference/kubectl/generated/kubectl_run/",),
        },
        "commands": {
            "kubectl run": """
                allow-missing-template-keys annotations= attach cascade command dry-run
                env= expose field-manager= f:filename= force grace-period= h:help image=
                image-pull-policy= k:kustomize= l:labels= leave-stdin-open o:output=
                override-type= overrides= pod-running-timeout= port= privileged q:quiet
                R:recursive restart= rm save-config show-managed-fields i:stdin template=
                timeout= t:tty wait as= as-group= as-uid= as-user-extra= cache-dir=
                certificate-authority= client-certificate= client-key= cluster= context=
                disable-compression insecure-skip-tls-verify kubeconfig= kuberc=
                match-server-version n:namespace= password= profile= profile-output=
                request-timeout= s:server= storage-driver-buffer-duration= storage-driver-db=
                storage-driver-host= storage-driver-password= storage-driver-secure
                storage-driver-table= storage-driver-user= tls-server-name= token=
                user= username= version warnings-as-errors
            """,
        },
    },
    "gh-2.46.0": {
        # Flags from gh 2.46.0 --help (Debian 2.46.0-3), including inherited flags.
        "sources": {
            "gh pr list": ("https://github.com/cli/cli/blob/v2.46.0/pkg/cmd/pr/list/list.go",),
            "gh ruleset view": ("https://github.com/cli/cli/blob/v2.46.0/pkg/cmd/ruleset/view/view.go",),
        },
        "commands": {
            "gh pr list": """
                app= a:assignee= A:author= B:base= d:draft H:head= q:jq= json=
                l:label= L:limit= S:search= s:state= t:template= w:web help R:repo=
            """,
            "gh ruleset view": "o:org= p:parents w:web help R:repo=",
        },
    },
    "helm-3.17.2": {
        # Verified official Linux amd64 release, helm install --help;
        # --dry-run has an optional value and must not consume the next flag.
        "sources": {
            "helm install": (
                "https://github.com/helm/helm/releases/tag/v3.17.2",
                "https://get.helm.sh/helm-v3.17.2-linux-amd64.tar.gz.sha256sum",
            ),
        },
        "commands": {
            "helm install": """
                atomic ca-file= cert-file= create-namespace dependency-update description=
                devel disable-openapi-validation dry-run enable-dns force g:generate-name
                h:help hide-notes hide-secret insecure-skip-tls-verify key-file= keyring=
                l:labels= name-template= no-hooks o:output= pass-credentials password=
                plain-http post-renderer= post-renderer-args= render-subchart-notes replace
                repo= set= set-file= set-json= set-literal= set-string= skip-crds
                skip-schema-validation take-ownership timeout= username= f:values= verify
                version= wait wait-for-jobs burst-limit= debug kube-apiserver= kube-as-group=
                kube-as-user= kube-ca-file= kube-context= kube-insecure-skip-tls-verify
                kube-tls-server-name= kube-token= kubeconfig= n:namespace= qps=
                registry-config= repository-cache= repository-config=
            """,
        },
    },
    "helm-3.17.3": {
        "sources": {
            "helm list": (
                "https://github.com/helm/helm/blob/v3.17.3/cmd/helm/list.go",
                "https://github.com/helm/helm/blob/v3.17.3/pkg/cli/environment.go",
            ),
        },
        "commands": {
            "helm list": """
                q:short no-headers time-format= d:date r:reverse a:all uninstalled
                superseded uninstalling deployed failed pending A:all-namespaces m:max=
                offset= f:filter= l:selector= o:output= h:help n:namespace= kubeconfig=
                kube-context= kube-token= kube-as-user= kube-as-group= kube-apiserver=
                kube-ca-file= kube-tls-server-name= kube-insecure-skip-tls-verify debug
                registry-config= repository-config= repository-cache= burst-limit= qps=
            """,
        },
    },
    "docker-27.5.1": {
        "sources": {
            "docker ps": ("https://github.com/docker/cli/blob/v27.5.1/docs/reference/commandline/ps.md",),
        },
        "commands": {
            "docker ps": "a:all f:filter= format= n:last= l:latest no-trunc q:quiet s:size h:help",
        },
    },
}


def load_preset(name):
    """Return fresh flag dictionaries for the explicitly selected preset."""
    try:
        commands = PRESETS[name]["commands"]
    except KeyError:
        raise ValueError(f"unknown preset: {name}") from None
    result = {}
    for command, options in commands.items():
        flags = {}
        for option in options.split():
            takes_value = option.endswith("=")
            short, separator, long = option.removesuffix("=").partition(":")
            canonical = "--" + (long if separator else short)
            spec = canonical, takes_value
            flags[canonical] = spec
            if separator:
                flags["-" + short] = spec
        result[tuple(command.split())] = flags
    return result

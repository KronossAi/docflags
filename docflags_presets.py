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


# Extended catalogs; existing entries above are intentionally preserved.
# See fixtures/presets/README.md for capture and reconstruction provenance.
_EXTENDED_PRESETS = {
    'gh-2.108.0': {
        "sources": {
            'gh pr list': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh pr view': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh pr create': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh pr edit': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh pr diff': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh pr checks': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh pr merge': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh pr checkout': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh pr review': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh pr close': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh pr reopen': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh pr comment': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh issue list': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh issue view': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh issue create': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh issue edit': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh issue close': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh issue reopen': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh issue comment': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh run list': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh run view': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh run watch': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh run rerun': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh run cancel': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh run download': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh workflow run': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh workflow view': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh workflow list': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh release list': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh release view': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh release create': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh release upload': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh release download': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh repo create': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh repo list': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh repo view': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh repo edit': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh search prs': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh search issues': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
            'gh ruleset view': (
                'https://github.com/cli/cli/releases/tag/v2.108.0',
                'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
            ),
        },
        "commands": {
            'gh pr list': """
                app= a:assignee= A:author= B:base= d:draft H:head= q:jq= json= l:label= L:limit=
                S:search= s:state= t:template= w:web help R:repo=
            """,
            'gh pr view': """
                c:comments q:jq= json= t:template= w:web help R:repo=
            """,
            'gh pr create': """
                a:assignee= attach= B:base= b:body= F:body-file= d:draft dry-run e:editor f:fill
                fill-first fill-verbose H:head= l:label= m:milestone= no-maintainer-edit p:project=
                recover= r:reviewer= T:template= t:title= w:web help R:repo=
            """,
            'gh pr edit': """
                add-assignee= add-label= add-project= add-reviewer= attach= B:base= b:body=
                F:body-file= m:milestone= remove-assignee= remove-label= remove-milestone
                remove-project= remove-reviewer= t:title= help R:repo=
            """,
            'gh pr diff': """
                allow-escape-sequences color= e:exclude= name-only patch w:web help R:repo=
            """,
            'gh pr checks': """
                fail-fast i:interval= q:jq= json= required t:template= watch w:web help R:repo=
            """,
            'gh pr merge': """
                admin A:author-email= auto b:body= F:body-file= d:delete-branch disable-auto
                match-head-commit= m:merge r:rebase s:squash t:subject= help R:repo=
            """,
            'gh pr checkout': """
                b:branch= detach f:force recurse-submodules worktree= help R:repo=
            """,
            'gh pr review': """
                a:approve attach= b:body= F:body-file= c:comment r:request-changes help R:repo=
            """,
            'gh pr close': """
                c:comment= d:delete-branch help R:repo=
            """,
            'gh pr reopen': """
                c:comment= help R:repo=
            """,
            'gh pr comment': """
                attach= b:body= F:body-file= create-if-none delete-last edit-last e:editor w:web yes
                help R:repo=
            """,
            'gh issue list': """
                app= a:assignee= A:author= q:jq= json= l:label= L:limit= mention= m:milestone=
                S:search= s:state= t:template= type= w:web help R:repo=
            """,
            'gh issue view': """
                c:comments q:jq= json= t:template= w:web help R:repo=
            """,
            'gh issue create': """
                a:assignee= attach= blocked-by= blocking= b:body= F:body-file= e:editor l:label=
                m:milestone= parent= p:project= recover= T:template= t:title= type= w:web help R:repo=
            """,
            'gh issue edit': """
                add-assignee= add-blocked-by= add-blocking= add-label= add-project= add-sub-issue=
                attach= b:body= F:body-file= m:milestone= parent= remove-assignee= remove-blocked-by=
                remove-blocking= remove-label= remove-milestone remove-parent remove-project=
                remove-sub-issue= remove-type t:title= type= help R:repo=
            """,
            'gh issue close': """
                c:comment= duplicate-of= r:reason= help R:repo=
            """,
            'gh issue reopen': """
                c:comment= help R:repo=
            """,
            'gh issue comment': """
                attach= b:body= F:body-file= create-if-none delete-last edit-last e:editor w:web yes
                help R:repo=
            """,
            'gh run list': """
                a:all b:branch= c:commit= created= e:event= q:jq= json= L:limit= s:status= t:template=
                u:user= w:workflow= help R:repo=
            """,
            'gh run view': """
                a:attempt= exit-status j:job= q:jq= json= log log-failed t:template= v:verbose w:web
                help R:repo=
            """,
            'gh run watch': """
                compact exit-status i:interval= help R:repo=
            """,
            'gh run rerun': """
                d:debug failed j:job= help R:repo=
            """,
            'gh run cancel': """
                force help R:repo=
            """,
            'gh run download': """
                D:dir= n:name= p:pattern= help R:repo=
            """,
            'gh workflow run': """
                F:field= json f:raw-field= r:ref= help R:repo=
            """,
            'gh workflow view': """
                r:ref= w:web y:yaml help R:repo=
            """,
            'gh workflow list': """
                a:all q:jq= json= L:limit= t:template= help R:repo=
            """,
            'gh release list': """
                exclude-drafts exclude-pre-releases q:jq= json= L:limit= O:order= t:template= help
                R:repo=
            """,
            'gh release view': """
                q:jq= json= t:template= w:web help R:repo=
            """,
            'gh release create': """
                discussion-category= d:draft fail-on-no-commits generate-notes latest n:notes=
                F:notes-file= notes-from-tag notes-start-tag= p:prerelease target= t:title= verify-tag
                help R:repo=
            """,
            'gh release upload': """
                clobber help R:repo=
            """,
            'gh release download': """
                allow-escape-sequences A:archive= clobber D:dir= O:output= p:pattern= skip-existing
                help R:repo=
            """,
            'gh repo create': """
                add-readme c:clone d:description= disable-issues disable-wiki g:gitignore=
                hash-algorithm= h:homepage= include-all-branches internal l:license= private public
                push r:remote= s:source= t:team= p:template= y:confirm enable-issues enable-wiki help
            """,
            'gh repo list': """
                archived fork q:jq= json= l:language= L:limit= no-archived source t:template= topic=
                visibility= public private help
            """,
            'gh repo view': """
                b:branch= q:jq= json= t:template= w:web help
            """,
            'gh repo edit': """
                accept-visibility-change-consequences add-topic= allow-forking allow-update-branch
                default-branch= delete-branch-on-merge d:description= enable-advanced-security
                enable-auto-merge enable-discussions enable-issues enable-merge-commit enable-projects
                enable-rebase-merge enable-secret-scanning enable-secret-scanning-push-protection
                enable-squash-merge enable-wiki h:homepage= remove-topic= squash-merge-commit-message=
                template visibility= help
            """,
            'gh search prs': """
                app= archived assignee= author= B:base= checks= closed= commenter= comments= created=
                draft H:head= interactions= involves= q:jq= json= label= language= L:limit= locked
                match= mentions= merged merged-at= milestone= no-assignee no-label no-milestone
                no-project order= owner= project= reactions= R:repo= review= review-requested=
                reviewed-by= sort= state= team-mentions= t:template= updated= visibility= w:web help
            """,
            'gh search issues': """
                app= archived assignee= author= closed= commenter= comments= created= include-prs
                interactions= involves= q:jq= json= label= language= L:limit= locked match= mentions=
                milestone= no-assignee no-label no-milestone no-project order= owner= project=
                reactions= R:repo= search-type= sort= state= team-mentions= t:template= updated=
                visibility= w:web help
            """,
            'gh ruleset view': """
                o:org= p:parents w:web help R:repo=
            """,
        },
    },
    'helm-3.17.3': {
        "sources": {
            'helm install': (
                'https://github.com/helm/helm/releases/tag/v3.17.3',
                'https://get.helm.sh/helm-v3.17.3-linux-amd64.tar.gz.sha256sum',
            ),
            'helm upgrade': (
                'https://github.com/helm/helm/releases/tag/v3.17.3',
                'https://get.helm.sh/helm-v3.17.3-linux-amd64.tar.gz.sha256sum',
            ),
            'helm template': (
                'https://github.com/helm/helm/releases/tag/v3.17.3',
                'https://get.helm.sh/helm-v3.17.3-linux-amd64.tar.gz.sha256sum',
            ),
            'helm lint': (
                'https://github.com/helm/helm/releases/tag/v3.17.3',
                'https://get.helm.sh/helm-v3.17.3-linux-amd64.tar.gz.sha256sum',
            ),
            'helm status': (
                'https://github.com/helm/helm/releases/tag/v3.17.3',
                'https://get.helm.sh/helm-v3.17.3-linux-amd64.tar.gz.sha256sum',
            ),
            'helm history': (
                'https://github.com/helm/helm/releases/tag/v3.17.3',
                'https://get.helm.sh/helm-v3.17.3-linux-amd64.tar.gz.sha256sum',
            ),
            'helm rollback': (
                'https://github.com/helm/helm/releases/tag/v3.17.3',
                'https://get.helm.sh/helm-v3.17.3-linux-amd64.tar.gz.sha256sum',
            ),
            'helm uninstall': (
                'https://github.com/helm/helm/releases/tag/v3.17.3',
                'https://get.helm.sh/helm-v3.17.3-linux-amd64.tar.gz.sha256sum',
            ),
            'helm show values': (
                'https://github.com/helm/helm/releases/tag/v3.17.3',
                'https://get.helm.sh/helm-v3.17.3-linux-amd64.tar.gz.sha256sum',
            ),
            'helm repo add': (
                'https://github.com/helm/helm/releases/tag/v3.17.3',
                'https://get.helm.sh/helm-v3.17.3-linux-amd64.tar.gz.sha256sum',
            ),
            'helm repo list': (
                'https://github.com/helm/helm/releases/tag/v3.17.3',
                'https://get.helm.sh/helm-v3.17.3-linux-amd64.tar.gz.sha256sum',
            ),
            'helm repo update': (
                'https://github.com/helm/helm/releases/tag/v3.17.3',
                'https://get.helm.sh/helm-v3.17.3-linux-amd64.tar.gz.sha256sum',
            ),
            'helm search repo': (
                'https://github.com/helm/helm/releases/tag/v3.17.3',
                'https://get.helm.sh/helm-v3.17.3-linux-amd64.tar.gz.sha256sum',
            ),
            'helm dependency update': (
                'https://github.com/helm/helm/releases/tag/v3.17.3',
                'https://get.helm.sh/helm-v3.17.3-linux-amd64.tar.gz.sha256sum',
            ),
            'helm dependency build': (
                'https://github.com/helm/helm/releases/tag/v3.17.3',
                'https://get.helm.sh/helm-v3.17.3-linux-amd64.tar.gz.sha256sum',
            ),
            'helm pull': (
                'https://github.com/helm/helm/releases/tag/v3.17.3',
                'https://get.helm.sh/helm-v3.17.3-linux-amd64.tar.gz.sha256sum',
            ),
            'helm package': (
                'https://github.com/helm/helm/releases/tag/v3.17.3',
                'https://get.helm.sh/helm-v3.17.3-linux-amd64.tar.gz.sha256sum',
            ),
            'helm test': (
                'https://github.com/helm/helm/releases/tag/v3.17.3',
                'https://get.helm.sh/helm-v3.17.3-linux-amd64.tar.gz.sha256sum',
            ),
            'helm get values': (
                'https://github.com/helm/helm/releases/tag/v3.17.3',
                'https://get.helm.sh/helm-v3.17.3-linux-amd64.tar.gz.sha256sum',
            ),
            'helm get manifest': (
                'https://github.com/helm/helm/releases/tag/v3.17.3',
                'https://get.helm.sh/helm-v3.17.3-linux-amd64.tar.gz.sha256sum',
            ),
        },
        "commands": {
            'helm install': """
                atomic ca-file= cert-file= create-namespace dependency-update description= devel
                disable-openapi-validation dry-run enable-dns force g:generate-name h:help hide-notes
                hide-secret insecure-skip-tls-verify key-file= keyring= l:labels= name-template=
                no-hooks o:output= pass-credentials password= plain-http post-renderer=
                post-renderer-args= render-subchart-notes replace repo= set= set-file= set-json=
                set-literal= set-string= skip-crds skip-schema-validation take-ownership timeout=
                username= f:values= verify version= wait wait-for-jobs burst-limit= debug
                kube-apiserver= kube-as-group= kube-as-user= kube-ca-file= kube-context=
                kube-insecure-skip-tls-verify kube-tls-server-name= kube-token= kubeconfig=
                n:namespace= qps= registry-config= repository-cache= repository-config=
            """,
            'helm upgrade': """
                atomic ca-file= cert-file= cleanup-on-fail create-namespace dependency-update
                description= devel disable-openapi-validation dry-run enable-dns force h:help
                hide-notes hide-secret history-max= insecure-skip-tls-verify i:install key-file=
                keyring= l:labels= no-hooks o:output= pass-credentials password= plain-http
                post-renderer= post-renderer-args= render-subchart-notes repo= reset-then-reuse-values
                reset-values reuse-values set= set-file= set-json= set-literal= set-string= skip-crds
                skip-schema-validation take-ownership timeout= username= f:values= verify version=
                wait wait-for-jobs burst-limit= debug kube-apiserver= kube-as-group= kube-as-user=
                kube-ca-file= kube-context= kube-insecure-skip-tls-verify kube-tls-server-name=
                kube-token= kubeconfig= n:namespace= qps= registry-config= repository-cache=
                repository-config=
            """,
            'helm template': """
                a:api-versions= atomic ca-file= cert-file= create-namespace dependency-update
                description= devel disable-openapi-validation dry-run enable-dns force g:generate-name
                h:help hide-notes include-crds insecure-skip-tls-verify is-upgrade key-file= keyring=
                kube-version= l:labels= name-template= no-hooks output-dir= pass-credentials password=
                plain-http post-renderer= post-renderer-args= release-name render-subchart-notes
                replace repo= set= set-file= set-json= set-literal= set-string= s:show-only= skip-crds
                skip-schema-validation skip-tests take-ownership timeout= username= validate f:values=
                verify version= wait wait-for-jobs burst-limit= debug kube-apiserver= kube-as-group=
                kube-as-user= kube-ca-file= kube-context= kube-insecure-skip-tls-verify
                kube-tls-server-name= kube-token= kubeconfig= n:namespace= qps= registry-config=
                repository-cache= repository-config=
            """,
            'helm lint': """
                h:help kube-version= quiet set= set-file= set-json= set-literal= set-string=
                skip-schema-validation strict f:values= with-subcharts burst-limit= debug
                kube-apiserver= kube-as-group= kube-as-user= kube-ca-file= kube-context=
                kube-insecure-skip-tls-verify kube-tls-server-name= kube-token= kubeconfig=
                n:namespace= qps= registry-config= repository-cache= repository-config=
            """,
            'helm status': """
                h:help o:output= revision= show-desc show-resources burst-limit= debug kube-apiserver=
                kube-as-group= kube-as-user= kube-ca-file= kube-context= kube-insecure-skip-tls-verify
                kube-tls-server-name= kube-token= kubeconfig= n:namespace= qps= registry-config=
                repository-cache= repository-config=
            """,
            'helm history': """
                h:help max= o:output= burst-limit= debug kube-apiserver= kube-as-group= kube-as-user=
                kube-ca-file= kube-context= kube-insecure-skip-tls-verify kube-tls-server-name=
                kube-token= kubeconfig= n:namespace= qps= registry-config= repository-cache=
                repository-config=
            """,
            'helm rollback': """
                cleanup-on-fail dry-run force h:help history-max= no-hooks recreate-pods timeout= wait
                wait-for-jobs burst-limit= debug kube-apiserver= kube-as-group= kube-as-user=
                kube-ca-file= kube-context= kube-insecure-skip-tls-verify kube-tls-server-name=
                kube-token= kubeconfig= n:namespace= qps= registry-config= repository-cache=
                repository-config=
            """,
            'helm uninstall': """
                cascade= description= dry-run h:help ignore-not-found keep-history no-hooks timeout=
                wait burst-limit= debug kube-apiserver= kube-as-group= kube-as-user= kube-ca-file=
                kube-context= kube-insecure-skip-tls-verify kube-tls-server-name= kube-token=
                kubeconfig= n:namespace= qps= registry-config= repository-cache= repository-config=
            """,
            'helm show values': """
                ca-file= cert-file= devel h:help insecure-skip-tls-verify jsonpath= key-file= keyring=
                pass-credentials password= plain-http repo= username= verify version= burst-limit=
                debug kube-apiserver= kube-as-group= kube-as-user= kube-ca-file= kube-context=
                kube-insecure-skip-tls-verify kube-tls-server-name= kube-token= kubeconfig=
                n:namespace= qps= registry-config= repository-cache= repository-config=
            """,
            'helm repo add': """
                allow-deprecated-repos ca-file= cert-file= force-update h:help
                insecure-skip-tls-verify key-file= no-update pass-credentials password= password-stdin
                username= burst-limit= debug kube-apiserver= kube-as-group= kube-as-user=
                kube-ca-file= kube-context= kube-insecure-skip-tls-verify kube-tls-server-name=
                kube-token= kubeconfig= n:namespace= qps= registry-config= repository-cache=
                repository-config=
            """,
            'helm repo list': """
                h:help o:output= burst-limit= debug kube-apiserver= kube-as-group= kube-as-user=
                kube-ca-file= kube-context= kube-insecure-skip-tls-verify kube-tls-server-name=
                kube-token= kubeconfig= n:namespace= qps= registry-config= repository-cache=
                repository-config=
            """,
            'helm repo update': """
                fail-on-repo-update-fail h:help burst-limit= debug kube-apiserver= kube-as-group=
                kube-as-user= kube-ca-file= kube-context= kube-insecure-skip-tls-verify
                kube-tls-server-name= kube-token= kubeconfig= n:namespace= qps= registry-config=
                repository-cache= repository-config=
            """,
            'helm search repo': """
                devel fail-on-no-result h:help max-col-width= o:output= r:regexp version= l:versions
                burst-limit= debug kube-apiserver= kube-as-group= kube-as-user= kube-ca-file=
                kube-context= kube-insecure-skip-tls-verify kube-tls-server-name= kube-token=
                kubeconfig= n:namespace= qps= registry-config= repository-cache= repository-config=
            """,
            'helm dependency update': """
                ca-file= cert-file= h:help insecure-skip-tls-verify key-file= keyring= password=
                plain-http skip-refresh username= verify burst-limit= debug kube-apiserver=
                kube-as-group= kube-as-user= kube-ca-file= kube-context= kube-insecure-skip-tls-verify
                kube-tls-server-name= kube-token= kubeconfig= n:namespace= qps= registry-config=
                repository-cache= repository-config=
            """,
            'helm dependency build': """
                ca-file= cert-file= h:help insecure-skip-tls-verify key-file= keyring= password=
                plain-http skip-refresh username= verify burst-limit= debug kube-apiserver=
                kube-as-group= kube-as-user= kube-ca-file= kube-context= kube-insecure-skip-tls-verify
                kube-tls-server-name= kube-token= kubeconfig= n:namespace= qps= registry-config=
                repository-cache= repository-config=
            """,
            'helm pull': """
                ca-file= cert-file= d:destination= devel h:help insecure-skip-tls-verify key-file=
                keyring= pass-credentials password= plain-http prov repo= untar untardir= username=
                verify version= burst-limit= debug kube-apiserver= kube-as-group= kube-as-user=
                kube-ca-file= kube-context= kube-insecure-skip-tls-verify kube-tls-server-name=
                kube-token= kubeconfig= n:namespace= qps= registry-config= repository-cache=
                repository-config=
            """,
            'helm package': """
                app-version= ca-file= cert-file= u:dependency-update d:destination= h:help
                insecure-skip-tls-verify key= key-file= keyring= passphrase-file= password= plain-http
                sign username= version= burst-limit= debug kube-apiserver= kube-as-group=
                kube-as-user= kube-ca-file= kube-context= kube-insecure-skip-tls-verify
                kube-tls-server-name= kube-token= kubeconfig= n:namespace= qps= registry-config=
                repository-cache= repository-config=
            """,
            'helm test': """
                filter= h:help hide-notes logs timeout= burst-limit= debug kube-apiserver=
                kube-as-group= kube-as-user= kube-ca-file= kube-context= kube-insecure-skip-tls-verify
                kube-tls-server-name= kube-token= kubeconfig= n:namespace= qps= registry-config=
                repository-cache= repository-config=
            """,
            'helm get values': """
                a:all h:help o:output= revision= burst-limit= debug kube-apiserver= kube-as-group=
                kube-as-user= kube-ca-file= kube-context= kube-insecure-skip-tls-verify
                kube-tls-server-name= kube-token= kubeconfig= n:namespace= qps= registry-config=
                repository-cache= repository-config=
            """,
            'helm get manifest': """
                h:help revision= burst-limit= debug kube-apiserver= kube-as-group= kube-as-user=
                kube-ca-file= kube-context= kube-insecure-skip-tls-verify kube-tls-server-name=
                kube-token= kubeconfig= n:namespace= qps= registry-config= repository-cache=
                repository-config=
            """,
        },
    },
    'kubectl-1.35': {
        "sources": {
            'kubectl get': (
                'https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl.sha256',
                'https://v1-35.docs.kubernetes.io/docs/reference/kubectl/generated/kubectl_get/',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/util/helpers.go',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/delete/delete_flags.go',
            ),
            'kubectl describe': (
                'https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl.sha256',
                'https://v1-35.docs.kubernetes.io/docs/reference/kubectl/generated/kubectl_describe/',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/util/helpers.go',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/delete/delete_flags.go',
            ),
            'kubectl logs': (
                'https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl.sha256',
                'https://v1-35.docs.kubernetes.io/docs/reference/kubectl/generated/kubectl_logs/',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/util/helpers.go',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/delete/delete_flags.go',
            ),
            'kubectl exec': (
                'https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl.sha256',
                'https://v1-35.docs.kubernetes.io/docs/reference/kubectl/generated/kubectl_exec/',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/util/helpers.go',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/delete/delete_flags.go',
            ),
            'kubectl port-forward': (
                'https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl.sha256',
                'https://v1-35.docs.kubernetes.io/docs/reference/kubectl/generated/kubectl_port-forward/',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/util/helpers.go',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/delete/delete_flags.go',
            ),
            'kubectl apply': (
                'https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl.sha256',
                'https://v1-35.docs.kubernetes.io/docs/reference/kubectl/generated/kubectl_apply/',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/util/helpers.go',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/delete/delete_flags.go',
            ),
            'kubectl replace': (
                'https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl.sha256',
                'https://v1-35.docs.kubernetes.io/docs/reference/kubectl/generated/kubectl_replace/',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/util/helpers.go',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/delete/delete_flags.go',
            ),
            'kubectl delete': (
                'https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl.sha256',
                'https://v1-35.docs.kubernetes.io/docs/reference/kubectl/generated/kubectl_delete/',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/util/helpers.go',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/delete/delete_flags.go',
            ),
            'kubectl patch': (
                'https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl.sha256',
                'https://v1-35.docs.kubernetes.io/docs/reference/kubectl/generated/kubectl_patch/',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/util/helpers.go',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/delete/delete_flags.go',
            ),
            'kubectl scale': (
                'https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl.sha256',
                'https://v1-35.docs.kubernetes.io/docs/reference/kubectl/generated/kubectl_scale/',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/util/helpers.go',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/delete/delete_flags.go',
            ),
            'kubectl annotate': (
                'https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl.sha256',
                'https://v1-35.docs.kubernetes.io/docs/reference/kubectl/generated/kubectl_annotate/',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/util/helpers.go',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/delete/delete_flags.go',
            ),
            'kubectl label': (
                'https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl.sha256',
                'https://v1-35.docs.kubernetes.io/docs/reference/kubectl/generated/kubectl_label/',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/util/helpers.go',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/delete/delete_flags.go',
            ),
            'kubectl wait': (
                'https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl.sha256',
                'https://v1-35.docs.kubernetes.io/docs/reference/kubectl/generated/kubectl_wait/',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/util/helpers.go',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/delete/delete_flags.go',
            ),
            'kubectl rollout status': (
                'https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl.sha256',
                'https://v1-35.docs.kubernetes.io/docs/reference/kubectl/generated/kubectl_rollout_status/',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/util/helpers.go',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/delete/delete_flags.go',
            ),
            'kubectl rollout restart': (
                'https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl.sha256',
                'https://v1-35.docs.kubernetes.io/docs/reference/kubectl/generated/kubectl_rollout_restart/',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/util/helpers.go',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/delete/delete_flags.go',
            ),
            'kubectl rollout history': (
                'https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl.sha256',
                'https://v1-35.docs.kubernetes.io/docs/reference/kubectl/generated/kubectl_rollout_history/',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/util/helpers.go',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/delete/delete_flags.go',
            ),
            'kubectl rollout undo': (
                'https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl.sha256',
                'https://v1-35.docs.kubernetes.io/docs/reference/kubectl/generated/kubectl_rollout_undo/',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/util/helpers.go',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/delete/delete_flags.go',
            ),
            'kubectl create deployment': (
                'https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl.sha256',
                'https://v1-35.docs.kubernetes.io/docs/reference/kubectl/generated/kubectl_create_deployment/',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/util/helpers.go',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/delete/delete_flags.go',
            ),
            'kubectl create namespace': (
                'https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl.sha256',
                'https://v1-35.docs.kubernetes.io/docs/reference/kubectl/generated/kubectl_create_namespace/',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/util/helpers.go',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/delete/delete_flags.go',
            ),
            'kubectl create secret generic': (
                'https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl.sha256',
                'https://v1-35.docs.kubernetes.io/docs/reference/kubectl/generated/kubectl_create_secret_generic/',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/util/helpers.go',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/delete/delete_flags.go',
            ),
            'kubectl create configmap': (
                'https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl.sha256',
                'https://v1-35.docs.kubernetes.io/docs/reference/kubectl/generated/kubectl_create_configmap/',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/util/helpers.go',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/delete/delete_flags.go',
            ),
            'kubectl config use-context': (
                'https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl.sha256',
                'https://v1-35.docs.kubernetes.io/docs/reference/kubectl/generated/kubectl_config_use-context/',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/util/helpers.go',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/delete/delete_flags.go',
            ),
            'kubectl config get-contexts': (
                'https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl.sha256',
                'https://v1-35.docs.kubernetes.io/docs/reference/kubectl/generated/kubectl_config_get-contexts/',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/util/helpers.go',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/delete/delete_flags.go',
            ),
            'kubectl config current-context': (
                'https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl.sha256',
                'https://v1-35.docs.kubernetes.io/docs/reference/kubectl/generated/kubectl_config_current-context/',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/util/helpers.go',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/delete/delete_flags.go',
            ),
            'kubectl top pod': (
                'https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl.sha256',
                'https://v1-35.docs.kubernetes.io/docs/reference/kubectl/generated/kubectl_top_pod/',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/util/helpers.go',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/delete/delete_flags.go',
            ),
            'kubectl top node': (
                'https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl.sha256',
                'https://v1-35.docs.kubernetes.io/docs/reference/kubectl/generated/kubectl_top_node/',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/util/helpers.go',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/delete/delete_flags.go',
            ),
            'kubectl cordon': (
                'https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl.sha256',
                'https://v1-35.docs.kubernetes.io/docs/reference/kubectl/generated/kubectl_cordon/',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/util/helpers.go',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/delete/delete_flags.go',
            ),
            'kubectl uncordon': (
                'https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl.sha256',
                'https://v1-35.docs.kubernetes.io/docs/reference/kubectl/generated/kubectl_uncordon/',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/util/helpers.go',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/delete/delete_flags.go',
            ),
            'kubectl drain': (
                'https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl.sha256',
                'https://v1-35.docs.kubernetes.io/docs/reference/kubectl/generated/kubectl_drain/',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/util/helpers.go',
                'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/delete/delete_flags.go',
            ),
        },
        "commands": {
            'kubectl get': """
                A:all-namespaces allow-missing-template-keys chunk-size= field-selector= f:filename=
                ignore-not-found k:kustomize= L:label-columns= no-headers o:output=
                output-watch-events raw= R:recursive l:selector= server-print show-kind show-labels
                show-managed-fields sort-by= subresource= template= w:watch watch-only as= as-group=
                as-uid= as-user-extra= cache-dir= certificate-authority= client-certificate=
                client-key= cluster= context= disable-compression insecure-skip-tls-verify kubeconfig=
                kuberc= log-flush-frequency= match-server-version n:namespace= password= profile=
                profile-output= request-timeout= s:server= tls-server-name= token= user= username=
                v:v= vmodule= warnings-as-errors h:help
            """,
            'kubectl describe': """
                A:all-namespaces chunk-size= f:filename= k:kustomize= R:recursive l:selector=
                show-events as= as-group= as-uid= as-user-extra= cache-dir= certificate-authority=
                client-certificate= client-key= cluster= context= disable-compression
                insecure-skip-tls-verify kubeconfig= kuberc= log-flush-frequency= match-server-version
                n:namespace= password= profile= profile-output= request-timeout= s:server=
                tls-server-name= token= user= username= v:v= vmodule= warnings-as-errors h:help
            """,
            'kubectl logs': """
                all-containers all-pods c:container= f:follow ignore-errors
                insecure-skip-tls-verify-backend limit-bytes= max-log-requests= pod-running-timeout=
                prefix p:previous l:selector= since= since-time= tail= timestamps as= as-group=
                as-uid= as-user-extra= cache-dir= certificate-authority= client-certificate=
                client-key= cluster= context= disable-compression insecure-skip-tls-verify kubeconfig=
                kuberc= log-flush-frequency= match-server-version n:namespace= password= profile=
                profile-output= request-timeout= s:server= tls-server-name= token= user= username=
                v:v= vmodule= warnings-as-errors h:help
            """,
            'kubectl exec': """
                c:container= f:filename= pod-running-timeout= q:quiet i:stdin t:tty as= as-group=
                as-uid= as-user-extra= cache-dir= certificate-authority= client-certificate=
                client-key= cluster= context= disable-compression insecure-skip-tls-verify kubeconfig=
                kuberc= log-flush-frequency= match-server-version n:namespace= password= profile=
                profile-output= request-timeout= s:server= tls-server-name= token= user= username=
                v:v= vmodule= warnings-as-errors h:help
            """,
            'kubectl port-forward': """
                address= pod-running-timeout= as= as-group= as-uid= as-user-extra= cache-dir=
                certificate-authority= client-certificate= client-key= cluster= context=
                disable-compression insecure-skip-tls-verify kubeconfig= kuberc= log-flush-frequency=
                match-server-version n:namespace= password= profile= profile-output= request-timeout=
                s:server= tls-server-name= token= user= username= v:v= vmodule= warnings-as-errors
                h:help
            """,
            'kubectl apply': """
                all allow-missing-template-keys cascade dry-run field-manager= f:filename= force
                force-conflicts grace-period= k:kustomize= openapi-patch o:output= overwrite prune
                prune-allowlist= R:recursive l:selector= server-side show-managed-fields subresource=
                template= timeout= validate wait as= as-group= as-uid= as-user-extra= cache-dir=
                certificate-authority= client-certificate= client-key= cluster= context=
                disable-compression insecure-skip-tls-verify kubeconfig= kuberc= log-flush-frequency=
                match-server-version n:namespace= password= profile= profile-output= request-timeout=
                s:server= tls-server-name= token= user= username= v:v= vmodule= warnings-as-errors
                h:help
            """,
            'kubectl replace': """
                allow-missing-template-keys cascade dry-run field-manager= f:filename= force
                grace-period= k:kustomize= o:output= raw= R:recursive save-config show-managed-fields
                subresource= template= timeout= validate wait as= as-group= as-uid= as-user-extra=
                cache-dir= certificate-authority= client-certificate= client-key= cluster= context=
                disable-compression insecure-skip-tls-verify kubeconfig= kuberc= log-flush-frequency=
                match-server-version n:namespace= password= profile= profile-output= request-timeout=
                s:server= tls-server-name= token= user= username= v:v= vmodule= warnings-as-errors
                h:help
            """,
            'kubectl delete': """
                all A:all-namespaces cascade dry-run field-selector= f:filename= force grace-period=
                ignore-not-found i:interactive k:kustomize= now o:output= raw= R:recursive l:selector=
                timeout= wait as= as-group= as-uid= as-user-extra= cache-dir= certificate-authority=
                client-certificate= client-key= cluster= context= disable-compression
                insecure-skip-tls-verify kubeconfig= kuberc= log-flush-frequency= match-server-version
                n:namespace= password= profile= profile-output= request-timeout= s:server=
                tls-server-name= token= user= username= v:v= vmodule= warnings-as-errors h:help
            """,
            'kubectl patch': """
                allow-missing-template-keys dry-run field-manager= f:filename= k:kustomize= local
                o:output= p:patch= patch-file= R:recursive show-managed-fields subresource= template=
                type= as= as-group= as-uid= as-user-extra= cache-dir= certificate-authority=
                client-certificate= client-key= cluster= context= disable-compression
                insecure-skip-tls-verify kubeconfig= kuberc= log-flush-frequency= match-server-version
                n:namespace= password= profile= profile-output= request-timeout= s:server=
                tls-server-name= token= user= username= v:v= vmodule= warnings-as-errors h:help
            """,
            'kubectl scale': """
                all allow-missing-template-keys current-replicas= dry-run f:filename= k:kustomize=
                o:output= R:recursive replicas= resource-version= l:selector= show-managed-fields
                template= timeout= as= as-group= as-uid= as-user-extra= cache-dir=
                certificate-authority= client-certificate= client-key= cluster= context=
                disable-compression insecure-skip-tls-verify kubeconfig= kuberc= log-flush-frequency=
                match-server-version n:namespace= password= profile= profile-output= request-timeout=
                s:server= tls-server-name= token= user= username= v:v= vmodule= warnings-as-errors
                h:help
            """,
            'kubectl annotate': """
                all A:all-namespaces allow-missing-template-keys dry-run field-manager=
                field-selector= f:filename= k:kustomize= list local o:output= overwrite R:recursive
                resource-version= l:selector= show-managed-fields template= as= as-group= as-uid=
                as-user-extra= cache-dir= certificate-authority= client-certificate= client-key=
                cluster= context= disable-compression insecure-skip-tls-verify kubeconfig= kuberc=
                log-flush-frequency= match-server-version n:namespace= password= profile=
                profile-output= request-timeout= s:server= tls-server-name= token= user= username=
                v:v= vmodule= warnings-as-errors h:help
            """,
            'kubectl label': """
                all A:all-namespaces allow-missing-template-keys dry-run field-manager=
                field-selector= f:filename= k:kustomize= list local o:output= overwrite R:recursive
                resource-version= l:selector= show-managed-fields template= as= as-group= as-uid=
                as-user-extra= cache-dir= certificate-authority= client-certificate= client-key=
                cluster= context= disable-compression insecure-skip-tls-verify kubeconfig= kuberc=
                log-flush-frequency= match-server-version n:namespace= password= profile=
                profile-output= request-timeout= s:server= tls-server-name= token= user= username=
                v:v= vmodule= warnings-as-errors h:help
            """,
            'kubectl wait': """
                all A:all-namespaces allow-missing-template-keys field-selector= f:filename= for=
                local o:output= R:recursive l:selector= show-managed-fields template= timeout= as=
                as-group= as-uid= as-user-extra= cache-dir= certificate-authority= client-certificate=
                client-key= cluster= context= disable-compression insecure-skip-tls-verify kubeconfig=
                kuberc= log-flush-frequency= match-server-version n:namespace= password= profile=
                profile-output= request-timeout= s:server= tls-server-name= token= user= username=
                v:v= vmodule= warnings-as-errors h:help
            """,
            'kubectl rollout status': """
                f:filename= k:kustomize= R:recursive revision= l:selector= timeout= w:watch as=
                as-group= as-uid= as-user-extra= cache-dir= certificate-authority= client-certificate=
                client-key= cluster= context= disable-compression insecure-skip-tls-verify kubeconfig=
                kuberc= log-flush-frequency= match-server-version n:namespace= password= profile=
                profile-output= request-timeout= s:server= tls-server-name= token= user= username=
                v:v= vmodule= warnings-as-errors h:help
            """,
            'kubectl rollout restart': """
                allow-missing-template-keys field-manager= f:filename= k:kustomize= o:output=
                R:recursive l:selector= show-managed-fields template= as= as-group= as-uid=
                as-user-extra= cache-dir= certificate-authority= client-certificate= client-key=
                cluster= context= disable-compression insecure-skip-tls-verify kubeconfig= kuberc=
                log-flush-frequency= match-server-version n:namespace= password= profile=
                profile-output= request-timeout= s:server= tls-server-name= token= user= username=
                v:v= vmodule= warnings-as-errors h:help
            """,
            'kubectl rollout history': """
                allow-missing-template-keys f:filename= k:kustomize= o:output= R:recursive revision=
                l:selector= show-managed-fields template= as= as-group= as-uid= as-user-extra=
                cache-dir= certificate-authority= client-certificate= client-key= cluster= context=
                disable-compression insecure-skip-tls-verify kubeconfig= kuberc= log-flush-frequency=
                match-server-version n:namespace= password= profile= profile-output= request-timeout=
                s:server= tls-server-name= token= user= username= v:v= vmodule= warnings-as-errors
                h:help
            """,
            'kubectl rollout undo': """
                allow-missing-template-keys dry-run f:filename= k:kustomize= o:output= R:recursive
                l:selector= show-managed-fields template= to-revision= as= as-group= as-uid=
                as-user-extra= cache-dir= certificate-authority= client-certificate= client-key=
                cluster= context= disable-compression insecure-skip-tls-verify kubeconfig= kuberc=
                log-flush-frequency= match-server-version n:namespace= password= profile=
                profile-output= request-timeout= s:server= tls-server-name= token= user= username=
                v:v= vmodule= warnings-as-errors h:help
            """,
            'kubectl create deployment': """
                allow-missing-template-keys dry-run field-manager= image= o:output= port= r:replicas=
                save-config show-managed-fields template= validate as= as-group= as-uid=
                as-user-extra= cache-dir= certificate-authority= client-certificate= client-key=
                cluster= context= disable-compression insecure-skip-tls-verify kubeconfig= kuberc=
                log-flush-frequency= match-server-version n:namespace= password= profile=
                profile-output= request-timeout= s:server= tls-server-name= token= user= username=
                v:v= vmodule= warnings-as-errors h:help
            """,
            'kubectl create namespace': """
                allow-missing-template-keys dry-run field-manager= o:output= save-config
                show-managed-fields template= validate as= as-group= as-uid= as-user-extra= cache-dir=
                certificate-authority= client-certificate= client-key= cluster= context=
                disable-compression insecure-skip-tls-verify kubeconfig= kuberc= log-flush-frequency=
                match-server-version n:namespace= password= profile= profile-output= request-timeout=
                s:server= tls-server-name= token= user= username= v:v= vmodule= warnings-as-errors
                h:help
            """,
            'kubectl create secret generic': """
                allow-missing-template-keys append-hash dry-run field-manager= from-env-file=
                from-file= from-literal= o:output= save-config show-managed-fields template= type=
                validate as= as-group= as-uid= as-user-extra= cache-dir= certificate-authority=
                client-certificate= client-key= cluster= context= disable-compression
                insecure-skip-tls-verify kubeconfig= kuberc= log-flush-frequency= match-server-version
                n:namespace= password= profile= profile-output= request-timeout= s:server=
                tls-server-name= token= user= username= v:v= vmodule= warnings-as-errors h:help
            """,
            'kubectl create configmap': """
                allow-missing-template-keys append-hash dry-run field-manager= from-env-file=
                from-file= from-literal= o:output= save-config show-managed-fields template= validate
                as= as-group= as-uid= as-user-extra= cache-dir= certificate-authority=
                client-certificate= client-key= cluster= context= disable-compression
                insecure-skip-tls-verify kubeconfig= kuberc= log-flush-frequency= match-server-version
                n:namespace= password= profile= profile-output= request-timeout= s:server=
                tls-server-name= token= user= username= v:v= vmodule= warnings-as-errors h:help
            """,
            'kubectl config use-context': """
                as= as-group= as-uid= as-user-extra= cache-dir= certificate-authority=
                client-certificate= client-key= cluster= context= disable-compression
                insecure-skip-tls-verify kubeconfig= kuberc= log-flush-frequency= match-server-version
                n:namespace= password= profile= profile-output= request-timeout= s:server=
                tls-server-name= token= user= username= v:v= vmodule= warnings-as-errors h:help
            """,
            'kubectl config get-contexts': """
                no-headers o:output= as= as-group= as-uid= as-user-extra= cache-dir=
                certificate-authority= client-certificate= client-key= cluster= context=
                disable-compression insecure-skip-tls-verify kubeconfig= kuberc= log-flush-frequency=
                match-server-version n:namespace= password= profile= profile-output= request-timeout=
                s:server= tls-server-name= token= user= username= v:v= vmodule= warnings-as-errors
                h:help
            """,
            'kubectl config current-context': """
                as= as-group= as-uid= as-user-extra= cache-dir= certificate-authority=
                client-certificate= client-key= cluster= context= disable-compression
                insecure-skip-tls-verify kubeconfig= kuberc= log-flush-frequency= match-server-version
                n:namespace= password= profile= profile-output= request-timeout= s:server=
                tls-server-name= token= user= username= v:v= vmodule= warnings-as-errors h:help
            """,
            'kubectl top pod': """
                A:all-namespaces containers field-selector= no-headers l:selector= show-swap sort-by=
                sum use-protocol-buffers as= as-group= as-uid= as-user-extra= cache-dir=
                certificate-authority= client-certificate= client-key= cluster= context=
                disable-compression insecure-skip-tls-verify kubeconfig= kuberc= log-flush-frequency=
                match-server-version n:namespace= password= profile= profile-output= request-timeout=
                s:server= tls-server-name= token= user= username= v:v= vmodule= warnings-as-errors
                h:help
            """,
            'kubectl top node': """
                no-headers l:selector= show-capacity show-swap sort-by= use-protocol-buffers as=
                as-group= as-uid= as-user-extra= cache-dir= certificate-authority= client-certificate=
                client-key= cluster= context= disable-compression insecure-skip-tls-verify kubeconfig=
                kuberc= log-flush-frequency= match-server-version n:namespace= password= profile=
                profile-output= request-timeout= s:server= tls-server-name= token= user= username=
                v:v= vmodule= warnings-as-errors h:help
            """,
            'kubectl cordon': """
                dry-run l:selector= as= as-group= as-uid= as-user-extra= cache-dir=
                certificate-authority= client-certificate= client-key= cluster= context=
                disable-compression insecure-skip-tls-verify kubeconfig= kuberc= log-flush-frequency=
                match-server-version n:namespace= password= profile= profile-output= request-timeout=
                s:server= tls-server-name= token= user= username= v:v= vmodule= warnings-as-errors
                h:help
            """,
            'kubectl uncordon': """
                dry-run l:selector= as= as-group= as-uid= as-user-extra= cache-dir=
                certificate-authority= client-certificate= client-key= cluster= context=
                disable-compression insecure-skip-tls-verify kubeconfig= kuberc= log-flush-frequency=
                match-server-version n:namespace= password= profile= profile-output= request-timeout=
                s:server= tls-server-name= token= user= username= v:v= vmodule= warnings-as-errors
                h:help
            """,
            'kubectl drain': """
                chunk-size= delete-emptydir-data disable-eviction dry-run force grace-period=
                ignore-daemonsets pod-selector= l:selector= skip-wait-for-delete-timeout= timeout= as=
                as-group= as-uid= as-user-extra= cache-dir= certificate-authority= client-certificate=
                client-key= cluster= context= disable-compression insecure-skip-tls-verify kubeconfig=
                kuberc= log-flush-frequency= match-server-version n:namespace= password= profile=
                profile-output= request-timeout= s:server= tls-server-name= token= user= username=
                v:v= vmodule= warnings-as-errors h:help
            """,
        },
    },
    'docker-27.5.1': {
        "sources": {
            'docker pull': (
                'https://github.com/docker/cli/blob/v27.5.1/docs/reference/commandline/pull.md',
            ),
            'docker push': (
                'https://github.com/docker/cli/blob/v27.5.1/docs/reference/commandline/push.md',
            ),
            'docker images': (
                'https://github.com/docker/cli/blob/v27.5.1/docs/reference/commandline/images.md',
            ),
            'docker login': (
                'https://github.com/docker/cli/blob/v27.5.1/docs/reference/commandline/login.md',
            ),
            'docker logs': (
                'https://github.com/docker/cli/blob/v27.5.1/docs/reference/commandline/logs.md',
            ),
            'docker inspect': (
                'https://github.com/docker/cli/blob/v27.5.1/docs/reference/commandline/inspect.md',
            ),
            'docker rm': (
                'https://github.com/docker/cli/blob/v27.5.1/docs/reference/commandline/rm.md',
            ),
            'docker rmi': (
                'https://github.com/docker/cli/blob/v27.5.1/docs/reference/commandline/rmi.md',
            ),
            'docker stop': (
                'https://github.com/docker/cli/blob/v27.5.1/docs/reference/commandline/stop.md',
            ),
            'docker start': (
                'https://github.com/docker/cli/blob/v27.5.1/docs/reference/commandline/start.md',
            ),
            'docker restart': (
                'https://github.com/docker/cli/blob/v27.5.1/docs/reference/commandline/restart.md',
            ),
            'docker run': (
                'https://github.com/docker/cli/blob/v27.5.1/docs/reference/commandline/run.md',
            ),
            'docker exec': (
                'https://github.com/docker/cli/blob/v27.5.1/docs/reference/commandline/exec.md',
            ),
            'docker network create': (
                'https://github.com/docker/cli/blob/v27.5.1/docs/reference/commandline/network_create.md',
            ),
            'docker network ls': (
                'https://github.com/docker/cli/blob/v27.5.1/docs/reference/commandline/network_ls.md',
            ),
            'docker volume create': (
                'https://github.com/docker/cli/blob/v27.5.1/docs/reference/commandline/volume_create.md',
            ),
            'docker volume ls': (
                'https://github.com/docker/cli/blob/v27.5.1/docs/reference/commandline/volume_ls.md',
            ),
        },
        "commands": {
            'docker pull': """
                a:all-tags disable-content-trust platform= q:quiet help
            """,
            'docker push': """
                a:all-tags disable-content-trust platform= q:quiet help
            """,
            'docker images': """
                a:all digests f:filter= format= no-trunc q:quiet tree help
            """,
            'docker login': """
                p:password= password-stdin u:username= help
            """,
            'docker logs': """
                details f:follow since= n:tail= t:timestamps until= help
            """,
            'docker inspect': """
                f:format= s:size type= help
            """,
            'docker rm': """
                f:force l:link v:volumes help
            """,
            'docker rmi': """
                f:force no-prune help
            """,
            'docker stop': """
                s:signal= t:time= help
            """,
            'docker start': """
                a:attach checkpoint= checkpoint-dir= detach-keys= i:interactive help
            """,
            'docker restart': """
                s:signal= t:time= help
            """,
            'docker run': """
                add-host= annotation= a:attach= blkio-weight= blkio-weight-device= cap-add= cap-drop=
                cgroup-parent= cgroupns= cidfile= cpu-count= cpu-percent= cpu-period= cpu-quota=
                cpu-rt-period= cpu-rt-runtime= c:cpu-shares= cpus= cpuset-cpus= cpuset-mems= d:detach
                detach-keys= device= device-cgroup-rule= device-read-bps= device-read-iops=
                device-write-bps= device-write-iops= disable-content-trust dns= dns-option=
                dns-search= domainname= entrypoint= e:env= env-file= expose= gpus= group-add=
                health-cmd= health-interval= health-retries= health-start-interval=
                health-start-period= health-timeout= help h:hostname= init i:interactive
                io-maxbandwidth= io-maxiops= ip= ip6= ipc= isolation= kernel-memory= l:label=
                label-file= link= link-local-ip= log-driver= log-opt= mac-address= m:memory=
                memory-reservation= memory-swap= memory-swappiness= mount= name= network=
                network-alias= no-healthcheck oom-kill-disable oom-score-adj= pid= pids-limit=
                platform= privileged p:publish= P:publish-all pull= q:quiet read-only restart= rm
                runtime= security-opt= shm-size= sig-proxy stop-signal= stop-timeout= storage-opt=
                sysctl= tmpfs= t:tty ulimit= u:user= userns= uts= v:volume= volume-driver=
                volumes-from= w:workdir= help
            """,
            'docker exec': """
                d:detach detach-keys= e:env= env-file= i:interactive privileged t:tty u:user=
                w:workdir= help
            """,
            'docker network create': """
                attachable aux-address= config-from= config-only d:driver= gateway= ingress internal
                ip-range= ipam-driver= ipam-opt= ipv6 label= o:opt= scope= subnet= gateway= ip-range=
                internal= ipv6= subnet= help
            """,
            'docker network ls': """
                f:filter= format= no-trunc q:quiet help
            """,
            'docker volume create': """
                availability= d:driver= group= label= limit-bytes= o:opt= required-bytes= scope=
                secret= sharing= topology-preferred= topology-required= type= help
            """,
            'docker volume ls': """
                cluster f:filter= format= q:quiet help
            """,
        },
    },
}

for _preset, _extension in _EXTENDED_PRESETS.items():
    _target = PRESETS.setdefault(_preset, {"sources": {}, "commands": {}})
    for _field in ("sources", "commands"):
        _target[_field].update(_extension[_field])


from docflags_gh_presets import GH_EXPANDED_COMMANDS, GH_EXPANDED_ROUTES, GH_LITERAL_ENUMS

_gh = PRESETS['gh-2.108.0']
for command, options in GH_EXPANDED_COMMANDS.items():
    _gh['commands'][command] = options
    _gh['sources'][command] = (
        'https://github.com/cli/cli/releases/tag/v2.108.0',
        'https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_checksums.txt',
    )

from docflags_kubehelm_presets import KUBEHELM_COMMANDS, KUBEHELM_ROUTES, KUBEHELM_HIDDEN_EXISTING

for _name, _hidden in KUBEHELM_HIDDEN_EXISTING.items():
    for _command, _options in _hidden.items():
        PRESETS[_name]['commands'][_command] += " " + _options
        PRESETS[_name]['sources'][_command] += (
            ('https://github.com/kubernetes/cli-runtime/blob/v0.35.0/pkg/genericclioptions/record_flags.go',)
            if _name=='kubectl-1.35' else ('https://github.com/helm/helm/blob/v3.17.3/cmd/helm/upgrade.go',))

for _name, _commands in KUBEHELM_COMMANDS.items():
    _target=PRESETS[_name]
    for _command, _options in _commands.items():
        _target['commands'][_command]=_options
        _target['sources'][_command]=(
            ('https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl',
             'https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl.sha256',
             'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/util/helpers.go',
             'https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/delete/delete_flags.go',
             'https://github.com/kubernetes/cli-runtime/blob/v0.35.0/pkg/genericclioptions/record_flags.go')
            if _name=='kubectl-1.35' else
            ('https://github.com/helm/helm/releases/tag/v3.17.3',
             'https://get.helm.sh/helm-v3.17.3-linux-amd64.tar.gz.sha256sum',
             'https://github.com/helm/helm/blob/v3.17.3/cmd/helm/version.go'))

from docflags_legacy_presets import LEGACY_PRESETS, LEGACY_GLOBALS

PRESETS.update(LEGACY_PRESETS)

from docflags_uv_presets import UV_PRESETS, UV_GLOBALS
from docflags_uv_source_presets import UV_SOURCE_EXTRA,UV_SOURCE_GLOBALS,UV_COMMAND_ALIASES

_uv=UV_PRESETS['uv-0.13.15']
for alias,target in UV_COMMAND_ALIASES.items():
    _uv['commands'][alias]=_uv['commands'][target]
    _uv['sources'][alias]=_uv['sources'][target]
for command in _uv['sources']:
    _uv['sources'][command]+= ('https://github.com/astral-sh/uv/blob/0.13.15/crates/uv-cli/src/lib.rs',)
PRESETS.update(UV_PRESETS)
from docflags_uv014_presets import UV014_PRESETS, UV014_ROUTES
PRESETS.update(UV014_PRESETS)

from docflags_rg_presets import RG_PRESETS

PRESETS.update(RG_PRESETS)
from docflags_rg16_presets import RG16_PRESETS
PRESETS.update(RG16_PRESETS)
from docflags_kind_presets import KIND_PRESETS, KIND_ROUTES
PRESETS.update(KIND_PRESETS)
from docflags_task_presets import TASK_PRESETS
PRESETS.update(TASK_PRESETS)
from docflags_curl_presets import CURL_PRESETS
PRESETS.update(CURL_PRESETS)
from docflags_windows_presets import WINDOWS_PRESETS
PRESETS.update(WINDOWS_PRESETS)
from docflags_coreutils_presets import COREUTILS_PRESETS
PRESETS.update(COREUTILS_PRESETS)
from docflags_local_cli_presets import LOCAL_CLI_PRESETS
PRESETS.update(LOCAL_CLI_PRESETS)
from docflags_system_cli_presets import SYSTEM_CLI_PRESETS
PRESETS.update(SYSTEM_CLI_PRESETS)
from docflags_kustomize_presets import KUSTOMIZE_PRESETS, KUSTOMIZE_ROUTES
PRESETS.update(KUSTOMIZE_PRESETS)

from docflags_pip_presets import PIP_PRESETS, PIP_GLOBALS

PRESETS.update(PIP_PRESETS)

from docflags_terraform_presets import TERRAFORM_PRESETS

PRESETS.update(TERRAFORM_PRESETS)

from docflags_docker_source_presets import DOCKER_ROOT_OPTIONS,DOCKER_SOURCE_EXTRA,DOCKER_SOURCE_ALIASES,DOCKER_SOURCE_NEW,DOCKER_NEW_SOURCES
_docker=PRESETS['docker-27.5.1']
for command,encoded in DOCKER_SOURCE_NEW.items():
    _docker['commands'][command]=encoded
    _docker['sources'][command]=(DOCKER_NEW_SOURCES[command],)
for alias,target in DOCKER_SOURCE_ALIASES.items():
    _docker['commands'][alias]=_docker['commands'][target]
    _docker['sources'][alias]=_docker['sources'][target]
for command in _docker['sources']:
    _docker['sources'][command]+= ('https://github.com/docker/cli/blob/v27.5.1/cli/command/commands/commands.go',)

from docflags_compose_presets import COMPOSE_PRESETS, COMPOSE_PREFIX_ONLY

PRESETS.update(COMPOSE_PRESETS)

from docflags_docker_expanded_presets import (
    DOCKER_EXPANDED_COMMANDS, DOCKER_EXPANDED_ALIASES, DOCKER_EXPANDED_SOURCES,
    COMPOSE_EXPANDED_COMMANDS,
)
for command, encoded in DOCKER_EXPANDED_COMMANDS.items():
    _docker['commands'][command] = encoded
    _docker['sources'][command] = DOCKER_EXPANDED_SOURCES[command]
for alias, target in DOCKER_EXPANDED_ALIASES.items():
    _docker['commands'][alias] = _docker['commands'][target]
    _docker['sources'][alias] = DOCKER_EXPANDED_SOURCES[alias]
_compose = PRESETS['compose-2.39.4']
for command, encoded in COMPOSE_EXPANDED_COMMANDS.items():
    _compose['commands'][command] = encoded
    _compose['aliases'][command] = {}
    _compose['sources'][command] = (
        'https://github.com/docker/compose/releases/download/v2.39.4/docker-compose-linux-x86_64',
        'https://github.com/docker/compose/blob/v2.39.4/cmd/compose/compose.go',
    )

from docflags_buildx_presets import BUILDX_PRESETS, BUILDX_ROUTES
from docflags_buildx_0391_presets import BUILDX_0391_PRESETS, BUILDX_0391_ROUTES

PRESETS.update(BUILDX_PRESETS)
PRESETS.update(BUILDX_0391_PRESETS)

from docflags_git_presets import GIT_PRESETS, GIT_ROOT_OPTIONS

PRESETS.update(GIT_PRESETS)

from docflags_git_expanded_presets import GIT_EXPANDED, GIT_EXPANDED_ROUTES, GIT_EXPANDED_DROPS
for section, values in GIT_EXPANDED.items():
    PRESETS['git-2.56.1'][section].update(values)

from docflags_git_revision_presets import GIT_REVISION_PRESET
for section, values in GIT_REVISION_PRESET.items():
    PRESETS['git-2.56.1'][section].update(values)

from docflags_git_forward_presets import GIT_FORWARD_PRESET
for section, values in GIT_FORWARD_PRESET.items():
    PRESETS['git-2.56.1'][section].update(values)

from docflags_git_config_submodule_presets import GIT_CONFIG_SUBMODULE_PRESET
for section, values in GIT_CONFIG_SUBMODULE_PRESET.items():
    PRESETS['git-2.56.1'][section].update(values)

from docflags_git_advanced_presets import GIT_ADVANCED_PRESET
for section, values in GIT_ADVANCED_PRESET.items():
    PRESETS['git-2.56.1'][section].update(values)

from docflags_git_inventory_presets import GIT_INVENTORY_PRESET
for section, values in GIT_INVENTORY_PRESET.items():
    PRESETS['git-2.56.1'][section].update(values)

from docflags_aws_presets import AWS_PRESETS, AWS_GLOBALS

PRESETS.update(AWS_PRESETS)

from docflags_aws_v2_presets import AWS_V2_PRESETS, AWS_V2_GLOBALS

PRESETS.update(AWS_V2_PRESETS)

from docflags_ansible_presets import ANSIBLE_PRESETS, ANSIBLE_DROP_ROUTES

PRESETS.update(ANSIBLE_PRESETS)

from docflags_pnpm_presets import PNPM_PRESETS

PRESETS.update(PNPM_PRESETS)

from docflags_pnpm12_presets import PNPM12_PRESETS, PNPM12_ROUTES

PRESETS.update(PNPM12_PRESETS)

from docflags_go_presets import GO_PRESETS
from docflags_cargo_presets import CARGO_PRESETS, CARGO_ROOT_OPTIONS

PRESETS.update(GO_PRESETS)
PRESETS.update(CARGO_PRESETS)

from docflags_yarn_presets import YARN_PRESETS

PRESETS.update(YARN_PRESETS)

from docflags_npm_presets import NPM_PRESETS, NPM_ROOT_OPTIONS

PRESETS.update(NPM_PRESETS)

from docflags_gcloud_presets import GCLOUD_PRESETS, GCLOUD_PARENT_FLAGS

PRESETS.update(GCLOUD_PRESETS)

from docflags_azure_presets import AZURE_PRESETS

PRESETS.update(AZURE_PRESETS)
# Official 2.94.1 group help probes; these are not callable leaf parsers.
AZURE_GROUP_HELP = frozenset(('az account', 'az acr', 'az ad', 'az aks', 'az appconfig', 'az appservice', 'az container', 'az cosmosdb', 'az deployment', 'az disk', 'az eventgrid', 'az eventhubs', 'az functionapp', 'az group', 'az identity', 'az keyvault', 'az lock', 'az monitor', 'az network', 'az policy', 'az redis', 'az resource', 'az role', 'az servicebus', 'az sql', 'az storage', 'az tag', 'az vm', 'az vmss', 'az webapp'))
for _group in AZURE_GROUP_HELP:
    _azure=PRESETS['azure-cli-2.94.1']
    _azure['commands'][_group]='h:help'
    _azure['sources'][_group]=('https://pypi.org/project/azure-cli/2.94.1/#files',
                              'https://pypi.org/project/azure-cli-core/2.94.1/#files')

# Inherited options are independently evidenced by the same version's parent
# help. Do not infer this property from options shared by unrelated leaves.
# --help / --version intentionally excluded because they can short circuit.
_KUBECTL_GLOBAL = """
    as= as-group= as-uid= as-user-extra= cache-dir= certificate-authority=
    client-certificate= client-key= cluster= context= disable-compression
    insecure-skip-tls-verify kubeconfig= kuberc= match-server-version
    n:namespace= password= profile= profile-output= request-timeout= s:server=
    tls-server-name= token= user= username= warnings-as-errors
"""
_HELM_GLOBAL = """
    burst-limit= debug kube-apiserver= kube-as-group= kube-as-user= kube-ca-file=
    kube-context= kube-insecure-skip-tls-verify kube-tls-server-name= kube-token=
    kubeconfig= n:namespace= qps= registry-config= repository-cache= repository-config=
"""


def _names(encoded):
    result = set()
    for word in encoded.split():
        short, sep, long = word.removesuffix("=").partition(":")
        result.add("--" + (long if sep else short))
        if sep:
            result.add("-" + short)
    return result


def _routing(name, result):
    routes = {}
    for key, flags in result.items():
        positions = {}
        if name in KUBEHELM_ROUTES and " ".join(key) in KUBEHELM_ROUTES[name]:
            candidates = KUBEHELM_ROUTES[name][" ".join(key)].split()
            positions = {i: candidates for i in range(1, len(key))}
        elif name == "kubectl-1.35" or name in LEGACY_GLOBALS:
            candidates = _names(LEGACY_GLOBALS.get(name, _KUBECTL_GLOBAL))
            # kubectl options are persistent, including on nested commands.
            positions = {i: candidates for i in range(1, len(key))}
        elif name == "helm-3.17.3":
            candidates = _names(_HELM_GLOBAL)
            positions = {i: candidates for i in range(1, len(key))}
        elif name in AWS_PRESETS or name in AWS_V2_PRESETS:
            candidates = _names(AWS_V2_GLOBALS if name in AWS_V2_PRESETS else AWS_GLOBALS) - {"--version", "--help"}
            positions = {i: candidates for i in range(1, len(key))}
        elif name in GCLOUD_PRESETS:
            positions = {i: {f for f, spec in GCLOUD_PARENT_FLAGS.get(" ".join(key[:i]), {}).items()
                             if flags.get(f) == spec}
                         for i in range(1, len(key))}
        elif name in NPM_PRESETS:
            candidates = set(NPM_ROOT_OPTIONS) - {"--help", "-h", "--version", "-v"}
            positions = {i: candidates for i in range(1, len(key))}
        elif name in CARGO_PRESETS:
            positions = {1: {f for f, spec in CARGO_ROOT_OPTIONS.items() if flags.get(f) == spec}}
        elif name in PNPM12_PRESETS:
            positions = PNPM12_ROUTES[" ".join(key)]
        elif name in PNPM_PRESETS:
            candidates = {"--color", "--dir", "--filter", "--filter-prod", "--loglevel",
                          "--reporter", "--stream", "--aggregate-output", "--ignore-workspace",
                          "--workspace-root", "--yes", "--fail-if-no-match", "--recursive",
                          "-C", "-F", "-w", "-y", "-r"}
            positions = {1: candidates}
        elif name == "git-2.56.1":
            positions = GIT_EXPANDED_ROUTES.get(" ".join(key), {})
        elif name in BUILDX_PRESETS or name in BUILDX_0391_PRESETS:
            versions = BUILDX_0391_ROUTES if name=="buildx-0.39.1" else BUILDX_ROUTES
            positions = versions.get(" ".join(key), {})
        elif name in KIND_PRESETS:
            positions = KIND_ROUTES.get(" ".join(key), {})
        elif name in KUSTOMIZE_PRESETS:
            positions = KUSTOMIZE_ROUTES.get(" ".join(key), {})
        elif name == "compose-2.39.4":
            positions = {i: {"--dry-run"} for i in range(2 if key[0] == "docker" else 1, len(key))}
        elif name == "docker-27.5.1" and key[:2] == ("docker", "stack"):
            positions = {2: {"--orchestrator"}}
        elif name in PIP_GLOBALS:
            positions = {len(key)-1: _names(PIP_GLOBALS[name])}
        elif name in UV014_PRESETS:
            positions = UV014_ROUTES.get(" ".join(key), {})
        elif name == "uv-0.13.15" and key[0] == "uv":
            candidates = _names(UV_GLOBALS)|set(UV_SOURCE_GLOBALS)
            positions = {i: candidates for i in range(1, len(key))}
        elif name == "gh-2.108.0" and " ".join(key) in GH_EXPANDED_COMMANDS:
            positions = GH_EXPANDED_ROUTES.get(" ".join(key), {})
        elif name == "gh-2.108.0" and len(key) > 2 and key[1] in {
                "pr", "issue", "release", "run", "workflow", "ruleset"}:
            # gh only exposes --repo on these parent groups, not at root.
            positions = {2: {"-R", "--repo"}}
        elif name == "gh-2.46.0" and key[:2] == ("gh", "pr"):
            positions = {2: {"-R", "--repo"}}
        if positions:
            routes[key] = {i: {f: flags[f] for f in options if f in flags}
                           for i, options in positions.items()}
    return routes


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
            canonical = short if not separator and short.startswith("-") else "--" + (long if separator else short)
            spec = canonical, takes_value
            flags[canonical] = spec
            if separator:
                flags["-" + short] = spec
        for alias, canonical in PRESETS[name].get("aliases", {}).get(command, {}).items():
            flags[alias] = flags[canonical]
        if name=="docker-27.5.1":
            flags.update(DOCKER_SOURCE_EXTRA.get(DOCKER_SOURCE_ALIASES.get(command,DOCKER_EXPANDED_ALIASES.get(command,command)),{}))
        if name=="uv-0.13.15":
            for spelling,spec in UV_SOURCE_EXTRA.get(command,{}).items():
                flags.setdefault(spelling,spec)
        if name=="gh-2.108.0" and command in GH_LITERAL_ENUMS:
            from docflags_help import FlagSpecs
            choices=GH_LITERAL_ENUMS[command]
            flags=FlagSpecs(flags)
            if any(flags.get(option)!=(option,True) for option in choices):
                raise ValueError("enum contract no longer matches pinned option arity")
            flags.enum_contract={"comparison":"ascii-case-insensitive",
                "choices":{alias:list(choices[canonical]) for alias,(canonical,takes) in flags.items() if takes and canonical in choices}}
        conditional=PRESETS[name].get("conditional_options",{}).get(command)
        if conditional:
            from docflags_help import FlagSpecs
            if any(option not in flags or not isinstance(reason,str) or not reason for option,reason in conditional.items()):
                raise ValueError("conditional option no longer matches pinned spellings")
            if not isinstance(flags,FlagSpecs):flags=FlagSpecs(flags)
            flags.conditional_options=dict(conditional)
        result[tuple(command.split())] = flags
    from docflags_routes import RoutedCatalog
    drops={key:{(2 if key[0] == "docker" else 1):COMPOSE_PREFIX_ONLY.copy()} for key in result} if name=="compose-2.39.4" else ({key:{1:DOCKER_ROOT_OPTIONS.copy()} for key in result} if name=="docker-27.5.1" else {})
    if name in GIT_PRESETS:
        drops = {key: {1: GIT_ROOT_OPTIONS.copy()} for key in result}
        for key in result:
            if key[:2] == ("git", "remote") and len(key) > 2:
                # Git's remote -v/--verbose is prefix-local before a subcommand.
                drops[key][2] = GIT_EXPANDED_DROPS['git remote get-url'][2].copy()
            if key[:2] == ("git", "submodule") and len(key) == 3:
                # The wrapper consumes quiet before selecting the subcommand.
                # Cached is legal before status/summary only; it is not legal
                # on arbitrary sibling subcommands.
                drops[key][2] = {"-q": ("--quiet", False), "--quiet": ("--quiet", False)}
                if key[2] in {"status", "summary"}:
                    drops[key][2]["--cached"] = ("--cached", False)
            for pos, flags in GIT_EXPANDED_DROPS.get(" ".join(key), {}).items():
                drops[key][pos] = flags.copy()
    if name in ANSIBLE_PRESETS:
        drops = {key: {pos: flags.copy() for pos, flags in positions.items()}
                 for key, positions in ANSIBLE_DROP_ROUTES.items()}
    if name in GO_PRESETS:
        drops = {key: {position: {"-C": ("-C", True), "--C": ("-C", True)}
                       for position in range(1, len(key))} for key in result}
    if name in CARGO_PRESETS:
        drops = {key: {1: {f: spec for f, spec in CARGO_ROOT_OPTIONS.items() if result[key].get(f) != spec}}
                 for key in result}
    if name in YARN_PRESETS:
        drops = {key: {1: {"--cwd": ("--cwd", True)}} for key in result}
    return RoutedCatalog(result, routes=_routing(name, result), owners={key:name for key in result},drop_routes=drops)


def preset_inventory(preset_name=None, command_prefix=None):
    """Yield matching literal prefixes without loading the complete flag data."""
    import re
    if preset_name is not None and preset_name not in PRESETS:
        raise ValueError("unknown preset_name")
    if command_prefix is not None and (not isinstance(command_prefix, str)
            or len(command_prefix) > 160
            or not re.fullmatch(r"[A-Za-z0-9_.-]+(?: [A-Za-z0-9_.-]+)*", command_prefix)):
        raise ValueError("command_prefix must be a literal space-separated command prefix")
    for name, metadata in sorted(PRESETS.items()):
        if preset_name is not None and name != preset_name:
            continue
        matches = sorted(command for command in metadata['commands']
                         if command_prefix is None or command == command_prefix
                         or command.startswith(command_prefix + ' '))
        if command_prefix is None or matches:
            yield name, metadata, matches

"""Versioned older kubectl help catalogs from verified upstream binaries."""

LEGACY_PRESETS = {
    'kubectl-1.17.17': {
        "sources": {
            'kubectl run': ('https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl.sha256'),
            'kubectl get': ('https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl.sha256'),
            'kubectl describe': ('https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl.sha256'),
            'kubectl logs': ('https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl.sha256'),
            'kubectl exec': ('https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl.sha256'),
            'kubectl port-forward': ('https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl.sha256'),
            'kubectl apply': ('https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl.sha256'),
            'kubectl replace': ('https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl.sha256'),
            'kubectl delete': ('https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl.sha256'),
            'kubectl patch': ('https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl.sha256'),
            'kubectl scale': ('https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl.sha256'),
            'kubectl annotate': ('https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl.sha256'),
            'kubectl label': ('https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl.sha256'),
            'kubectl wait': ('https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl.sha256'),
            'kubectl rollout status': ('https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl.sha256'),
            'kubectl rollout restart': ('https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl.sha256'),
            'kubectl rollout history': ('https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl.sha256'),
            'kubectl rollout undo': ('https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl.sha256'),
            'kubectl create deployment': ('https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl.sha256'),
            'kubectl create namespace': ('https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl.sha256'),
            'kubectl create secret generic': ('https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl.sha256'),
            'kubectl create configmap': ('https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl.sha256'),
            'kubectl config use-context': ('https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl.sha256'),
            'kubectl config get-contexts': ('https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl.sha256'),
            'kubectl config current-context': ('https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl.sha256'),
            'kubectl top pod': ('https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl.sha256'),
            'kubectl top node': ('https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl.sha256'),
            'kubectl cordon': ('https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl.sha256'),
            'kubectl uncordon': ('https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl.sha256'),
            'kubectl drain': ('https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.17.17/bin/linux/amd64/kubectl.sha256'),
        },
        "commands": {
            'kubectl run': """
                add-dir-header allow-missing-template-keys alsologtostderr as= as-group= attach cache-dir=
                cascade certificate-authority= client-certificate= client-key= cluster= command context= dry-run
                env= expose f:filename= force generator= grace-period= h:help hostport= image=
                image-pull-policy= insecure-skip-tls-verify kubeconfig= k:kustomize= l:labels= leave-stdin-open
                limits= log-backtrace-at= log-dir= log-file= log-file-max-size= log-flush-frequency= logtostderr
                match-server-version n:namespace= o:output= overrides= password= pod-running-timeout= port=
                profile= profile-output= quiet record R:recursive r:replicas= request-timeout= requests=
                restart= rm save-config schedule= s:server= service-generator= service-overrides=
                serviceaccount= skip-headers skip-log-headers stderrthreshold= i:stdin template= timeout= token=
                t:tty user= username= v:v= vmodule= wait
            """,
            'kubectl get': """
                add-dir-header A:all-namespaces allow-missing-template-keys alsologtostderr as= as-group=
                cache-dir= certificate-authority= chunk-size= client-certificate= client-key= cluster= context=
                field-selector= f:filename= h:help ignore-not-found insecure-skip-tls-verify kubeconfig=
                k:kustomize= L:label-columns= log-backtrace-at= log-dir= log-file= log-file-max-size=
                log-flush-frequency= logtostderr match-server-version n:namespace= no-headers o:output=
                output-watch-events password= profile= profile-output= raw= R:recursive request-timeout=
                l:selector= s:server= server-print show-kind show-labels skip-headers skip-log-headers sort-by=
                stderrthreshold= template= token= user= username= v:v= vmodule= w:watch watch-only
            """,
            'kubectl describe': """
                add-dir-header A:all-namespaces alsologtostderr as= as-group= cache-dir= certificate-authority=
                client-certificate= client-key= cluster= context= f:filename= h:help insecure-skip-tls-verify
                kubeconfig= k:kustomize= log-backtrace-at= log-dir= log-file= log-file-max-size=
                log-flush-frequency= logtostderr match-server-version n:namespace= password= profile=
                profile-output= R:recursive request-timeout= l:selector= s:server= show-events skip-headers
                skip-log-headers stderrthreshold= token= user= username= v:v= vmodule=
            """,
            'kubectl logs': """
                add-dir-header all-containers alsologtostderr as= as-group= cache-dir= certificate-authority=
                client-certificate= client-key= cluster= c:container= context= f:follow h:help ignore-errors
                insecure-skip-tls-verify insecure-skip-tls-verify-backend kubeconfig= limit-bytes=
                log-backtrace-at= log-dir= log-file= log-file-max-size= log-flush-frequency= logtostderr
                match-server-version max-log-requests= n:namespace= password= pod-running-timeout= prefix
                p:previous profile= profile-output= request-timeout= l:selector= s:server= since= since-time=
                skip-headers skip-log-headers stderrthreshold= tail= timestamps token= user= username= v:v=
                vmodule=
            """,
            'kubectl exec': """
                add-dir-header alsologtostderr as= as-group= cache-dir= certificate-authority=
                client-certificate= client-key= cluster= c:container= context= h:help insecure-skip-tls-verify
                kubeconfig= log-backtrace-at= log-dir= log-file= log-file-max-size= log-flush-frequency=
                logtostderr match-server-version n:namespace= password= pod-running-timeout= profile=
                profile-output= request-timeout= s:server= skip-headers skip-log-headers stderrthreshold=
                i:stdin token= t:tty user= username= v:v= vmodule=
            """,
            'kubectl port-forward': """
                add-dir-header address= alsologtostderr as= as-group= cache-dir= certificate-authority=
                client-certificate= client-key= cluster= context= h:help insecure-skip-tls-verify kubeconfig=
                log-backtrace-at= log-dir= log-file= log-file-max-size= log-flush-frequency= logtostderr
                match-server-version n:namespace= password= pod-running-timeout= profile= profile-output=
                request-timeout= s:server= skip-headers skip-log-headers stderrthreshold= token= user= username=
                v:v= vmodule=
            """,
            'kubectl apply': """
                add-dir-header all allow-missing-template-keys alsologtostderr as= as-group= cache-dir= cascade
                certificate-authority= client-certificate= client-key= cluster= context= dry-run field-manager=
                f:filename= force force-conflicts grace-period= h:help insecure-skip-tls-verify kubeconfig=
                k:kustomize= log-backtrace-at= log-dir= log-file= log-file-max-size= log-flush-frequency=
                logtostderr match-server-version n:namespace= openapi-patch o:output= overwrite password=
                profile= profile-output= prune prune-whitelist= record R:recursive request-timeout= l:selector=
                s:server= server-dry-run server-side skip-headers skip-log-headers stderrthreshold= template=
                timeout= token= user= username= v:v= validate vmodule= wait
            """,
            'kubectl replace': """
                add-dir-header allow-missing-template-keys alsologtostderr as= as-group= cache-dir= cascade
                certificate-authority= client-certificate= client-key= cluster= context= f:filename= force
                grace-period= h:help insecure-skip-tls-verify kubeconfig= k:kustomize= log-backtrace-at=
                log-dir= log-file= log-file-max-size= log-flush-frequency= logtostderr match-server-version
                n:namespace= o:output= password= profile= profile-output= raw= R:recursive request-timeout=
                save-config s:server= skip-headers skip-log-headers stderrthreshold= template= timeout= token=
                user= username= v:v= validate vmodule= wait
            """,
            'kubectl delete': """
                add-dir-header all A:all-namespaces alsologtostderr as= as-group= cache-dir= cascade
                certificate-authority= client-certificate= client-key= cluster= context= field-selector=
                f:filename= force grace-period= h:help ignore-not-found insecure-skip-tls-verify kubeconfig=
                k:kustomize= log-backtrace-at= log-dir= log-file= log-file-max-size= log-flush-frequency=
                logtostderr match-server-version n:namespace= now o:output= password= profile= profile-output=
                raw= R:recursive request-timeout= l:selector= s:server= skip-headers skip-log-headers
                stderrthreshold= timeout= token= user= username= v:v= vmodule= wait
            """,
            'kubectl patch': """
                add-dir-header allow-missing-template-keys alsologtostderr as= as-group= cache-dir=
                certificate-authority= client-certificate= client-key= cluster= context= dry-run f:filename=
                h:help insecure-skip-tls-verify kubeconfig= k:kustomize= local log-backtrace-at= log-dir=
                log-file= log-file-max-size= log-flush-frequency= logtostderr match-server-version n:namespace=
                o:output= password= p:patch= profile= profile-output= record R:recursive request-timeout=
                s:server= skip-headers skip-log-headers stderrthreshold= template= token= type= user= username=
                v:v= vmodule=
            """,
            'kubectl scale': """
                add-dir-header all allow-missing-template-keys alsologtostderr as= as-group= cache-dir=
                certificate-authority= client-certificate= client-key= cluster= context= current-replicas=
                f:filename= h:help insecure-skip-tls-verify kubeconfig= k:kustomize= log-backtrace-at= log-dir=
                log-file= log-file-max-size= log-flush-frequency= logtostderr match-server-version n:namespace=
                o:output= password= profile= profile-output= record R:recursive replicas= request-timeout=
                resource-version= l:selector= s:server= skip-headers skip-log-headers stderrthreshold= template=
                timeout= token= user= username= v:v= vmodule=
            """,
            'kubectl annotate': """
                add-dir-header all allow-missing-template-keys alsologtostderr as= as-group= cache-dir=
                certificate-authority= client-certificate= client-key= cluster= context= dry-run field-selector=
                f:filename= h:help insecure-skip-tls-verify kubeconfig= k:kustomize= local log-backtrace-at=
                log-dir= log-file= log-file-max-size= log-flush-frequency= logtostderr match-server-version
                n:namespace= o:output= overwrite password= profile= profile-output= record R:recursive
                request-timeout= resource-version= l:selector= s:server= skip-headers skip-log-headers
                stderrthreshold= template= token= user= username= v:v= vmodule=
            """,
            'kubectl label': """
                add-dir-header all allow-missing-template-keys alsologtostderr as= as-group= cache-dir=
                certificate-authority= client-certificate= client-key= cluster= context= dry-run field-selector=
                f:filename= h:help insecure-skip-tls-verify kubeconfig= k:kustomize= list local
                log-backtrace-at= log-dir= log-file= log-file-max-size= log-flush-frequency= logtostderr
                match-server-version n:namespace= o:output= overwrite password= profile= profile-output= record
                R:recursive request-timeout= resource-version= l:selector= s:server= skip-headers
                skip-log-headers stderrthreshold= template= token= user= username= v:v= vmodule=
            """,
            'kubectl wait': """
                add-dir-header all A:all-namespaces allow-missing-template-keys alsologtostderr as= as-group=
                cache-dir= certificate-authority= client-certificate= client-key= cluster= context=
                field-selector= f:filename= for= h:help insecure-skip-tls-verify kubeconfig= local
                log-backtrace-at= log-dir= log-file= log-file-max-size= log-flush-frequency= logtostderr
                match-server-version n:namespace= o:output= password= profile= profile-output= R:recursive
                request-timeout= l:selector= s:server= skip-headers skip-log-headers stderrthreshold= template=
                timeout= token= user= username= v:v= vmodule=
            """,
            'kubectl rollout status': """
                add-dir-header alsologtostderr as= as-group= cache-dir= certificate-authority=
                client-certificate= client-key= cluster= context= f:filename= h:help insecure-skip-tls-verify
                kubeconfig= k:kustomize= log-backtrace-at= log-dir= log-file= log-file-max-size=
                log-flush-frequency= logtostderr match-server-version n:namespace= password= profile=
                profile-output= R:recursive request-timeout= revision= s:server= skip-headers skip-log-headers
                stderrthreshold= timeout= token= user= username= v:v= vmodule= w:watch
            """,
            'kubectl rollout restart': """
                add-dir-header allow-missing-template-keys alsologtostderr as= as-group= cache-dir=
                certificate-authority= client-certificate= client-key= cluster= context= f:filename= h:help
                insecure-skip-tls-verify kubeconfig= k:kustomize= log-backtrace-at= log-dir= log-file=
                log-file-max-size= log-flush-frequency= logtostderr match-server-version n:namespace= o:output=
                password= profile= profile-output= R:recursive request-timeout= s:server= skip-headers
                skip-log-headers stderrthreshold= template= token= user= username= v:v= vmodule=
            """,
            'kubectl rollout history': """
                add-dir-header allow-missing-template-keys alsologtostderr as= as-group= cache-dir=
                certificate-authority= client-certificate= client-key= cluster= context= f:filename= h:help
                insecure-skip-tls-verify kubeconfig= k:kustomize= log-backtrace-at= log-dir= log-file=
                log-file-max-size= log-flush-frequency= logtostderr match-server-version n:namespace= o:output=
                password= profile= profile-output= R:recursive request-timeout= revision= s:server= skip-headers
                skip-log-headers stderrthreshold= template= token= user= username= v:v= vmodule=
            """,
            'kubectl rollout undo': """
                add-dir-header allow-missing-template-keys alsologtostderr as= as-group= cache-dir=
                certificate-authority= client-certificate= client-key= cluster= context= dry-run f:filename=
                h:help insecure-skip-tls-verify kubeconfig= k:kustomize= log-backtrace-at= log-dir= log-file=
                log-file-max-size= log-flush-frequency= logtostderr match-server-version n:namespace= o:output=
                password= profile= profile-output= R:recursive request-timeout= s:server= skip-headers
                skip-log-headers stderrthreshold= template= to-revision= token= user= username= v:v= vmodule=
            """,
            'kubectl create deployment': """
                add-dir-header allow-missing-template-keys alsologtostderr as= as-group= cache-dir=
                certificate-authority= client-certificate= client-key= cluster= context= dry-run generator=
                h:help image= insecure-skip-tls-verify kubeconfig= log-backtrace-at= log-dir= log-file=
                log-file-max-size= log-flush-frequency= logtostderr match-server-version n:namespace= o:output=
                password= profile= profile-output= request-timeout= save-config s:server= skip-headers
                skip-log-headers stderrthreshold= template= token= user= username= v:v= validate vmodule=
            """,
            'kubectl create namespace': """
                add-dir-header allow-missing-template-keys alsologtostderr as= as-group= cache-dir=
                certificate-authority= client-certificate= client-key= cluster= context= dry-run generator=
                h:help insecure-skip-tls-verify kubeconfig= log-backtrace-at= log-dir= log-file=
                log-file-max-size= log-flush-frequency= logtostderr match-server-version n:namespace= o:output=
                password= profile= profile-output= request-timeout= save-config s:server= skip-headers
                skip-log-headers stderrthreshold= template= token= user= username= v:v= validate vmodule=
            """,
            'kubectl create secret generic': """
                add-dir-header allow-missing-template-keys alsologtostderr append-hash as= as-group= cache-dir=
                certificate-authority= client-certificate= client-key= cluster= context= dry-run from-env-file=
                from-file= from-literal= generator= h:help insecure-skip-tls-verify kubeconfig=
                log-backtrace-at= log-dir= log-file= log-file-max-size= log-flush-frequency= logtostderr
                match-server-version n:namespace= o:output= password= profile= profile-output= request-timeout=
                save-config s:server= skip-headers skip-log-headers stderrthreshold= template= token= type=
                user= username= v:v= validate vmodule=
            """,
            'kubectl create configmap': """
                add-dir-header allow-missing-template-keys alsologtostderr append-hash as= as-group= cache-dir=
                certificate-authority= client-certificate= client-key= cluster= context= dry-run from-env-file=
                from-file= from-literal= generator= h:help insecure-skip-tls-verify kubeconfig=
                log-backtrace-at= log-dir= log-file= log-file-max-size= log-flush-frequency= logtostderr
                match-server-version n:namespace= o:output= password= profile= profile-output= request-timeout=
                save-config s:server= skip-headers skip-log-headers stderrthreshold= template= token= user=
                username= v:v= validate vmodule=
            """,
            'kubectl config use-context': """
                add-dir-header alsologtostderr as= as-group= cache-dir= certificate-authority=
                client-certificate= client-key= cluster= context= h:help insecure-skip-tls-verify kubeconfig=
                log-backtrace-at= log-dir= log-file= log-file-max-size= log-flush-frequency= logtostderr
                match-server-version n:namespace= password= profile= profile-output= request-timeout= s:server=
                skip-headers skip-log-headers stderrthreshold= token= user= username= v:v= vmodule=
            """,
            'kubectl config get-contexts': """
                add-dir-header alsologtostderr as= as-group= cache-dir= certificate-authority=
                client-certificate= client-key= cluster= context= h:help insecure-skip-tls-verify kubeconfig=
                log-backtrace-at= log-dir= log-file= log-file-max-size= log-flush-frequency= logtostderr
                match-server-version n:namespace= no-headers o:output= password= profile= profile-output=
                request-timeout= s:server= skip-headers skip-log-headers stderrthreshold= token= user= username=
                v:v= vmodule=
            """,
            'kubectl config current-context': """
                add-dir-header alsologtostderr as= as-group= cache-dir= certificate-authority=
                client-certificate= client-key= cluster= context= h:help insecure-skip-tls-verify kubeconfig=
                log-backtrace-at= log-dir= log-file= log-file-max-size= log-flush-frequency= logtostderr
                match-server-version n:namespace= password= profile= profile-output= request-timeout= s:server=
                skip-headers skip-log-headers stderrthreshold= token= user= username= v:v= vmodule=
            """,
            'kubectl top pod': """
                add-dir-header A:all-namespaces alsologtostderr as= as-group= cache-dir= certificate-authority=
                client-certificate= client-key= cluster= containers context= heapster-namespace= heapster-port=
                heapster-scheme= heapster-service= h:help insecure-skip-tls-verify kubeconfig= log-backtrace-at=
                log-dir= log-file= log-file-max-size= log-flush-frequency= logtostderr match-server-version
                n:namespace= no-headers password= profile= profile-output= request-timeout= l:selector=
                s:server= skip-headers skip-log-headers sort-by= stderrthreshold= token= user= username= v:v=
                vmodule=
            """,
            'kubectl top node': """
                add-dir-header alsologtostderr as= as-group= cache-dir= certificate-authority=
                client-certificate= client-key= cluster= context= heapster-namespace= heapster-port=
                heapster-scheme= heapster-service= h:help insecure-skip-tls-verify kubeconfig= log-backtrace-at=
                log-dir= log-file= log-file-max-size= log-flush-frequency= logtostderr match-server-version
                n:namespace= no-headers password= profile= profile-output= request-timeout= l:selector=
                s:server= skip-headers skip-log-headers sort-by= stderrthreshold= token= user= username= v:v=
                vmodule=
            """,
            'kubectl cordon': """
                add-dir-header alsologtostderr as= as-group= cache-dir= certificate-authority=
                client-certificate= client-key= cluster= context= dry-run h:help insecure-skip-tls-verify
                kubeconfig= log-backtrace-at= log-dir= log-file= log-file-max-size= log-flush-frequency=
                logtostderr match-server-version n:namespace= password= profile= profile-output=
                request-timeout= l:selector= s:server= skip-headers skip-log-headers stderrthreshold= token=
                user= username= v:v= vmodule=
            """,
            'kubectl uncordon': """
                add-dir-header alsologtostderr as= as-group= cache-dir= certificate-authority=
                client-certificate= client-key= cluster= context= dry-run h:help insecure-skip-tls-verify
                kubeconfig= log-backtrace-at= log-dir= log-file= log-file-max-size= log-flush-frequency=
                logtostderr match-server-version n:namespace= password= profile= profile-output=
                request-timeout= l:selector= s:server= skip-headers skip-log-headers stderrthreshold= token=
                user= username= v:v= vmodule=
            """,
            'kubectl drain': """
                add-dir-header alsologtostderr as= as-group= cache-dir= certificate-authority=
                client-certificate= client-key= cluster= context= delete-local-data dry-run force grace-period=
                h:help ignore-daemonsets insecure-skip-tls-verify kubeconfig= log-backtrace-at= log-dir=
                log-file= log-file-max-size= log-flush-frequency= logtostderr match-server-version n:namespace=
                password= pod-selector= profile= profile-output= request-timeout= l:selector= s:server=
                skip-headers skip-log-headers stderrthreshold= timeout= token= user= username= v:v= vmodule=
            """,
        },
    },
    'kubectl-1.29.0': {
        "sources": {
            'kubectl run': ('https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl.sha256'),
            'kubectl get': ('https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl.sha256'),
            'kubectl describe': ('https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl.sha256'),
            'kubectl logs': ('https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl.sha256'),
            'kubectl exec': ('https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl.sha256'),
            'kubectl port-forward': ('https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl.sha256'),
            'kubectl apply': ('https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl.sha256'),
            'kubectl replace': ('https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl.sha256'),
            'kubectl delete': ('https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl.sha256'),
            'kubectl patch': ('https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl.sha256'),
            'kubectl scale': ('https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl.sha256'),
            'kubectl annotate': ('https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl.sha256'),
            'kubectl label': ('https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl.sha256'),
            'kubectl wait': ('https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl.sha256'),
            'kubectl rollout status': ('https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl.sha256'),
            'kubectl rollout restart': ('https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl.sha256'),
            'kubectl rollout history': ('https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl.sha256'),
            'kubectl rollout undo': ('https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl.sha256'),
            'kubectl create deployment': ('https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl.sha256'),
            'kubectl create namespace': ('https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl.sha256'),
            'kubectl create secret generic': ('https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl.sha256'),
            'kubectl create configmap': ('https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl.sha256'),
            'kubectl config use-context': ('https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl.sha256'),
            'kubectl config get-contexts': ('https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl.sha256'),
            'kubectl config current-context': ('https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl.sha256'),
            'kubectl top pod': ('https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl.sha256'),
            'kubectl top node': ('https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl.sha256'),
            'kubectl cordon': ('https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl.sha256'),
            'kubectl uncordon': ('https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl.sha256'),
            'kubectl drain': ('https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl', 'https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl.sha256'),
        },
        "commands": {
            'kubectl run': """
                allow-missing-template-keys annotations= as= as-group= as-uid= attach cache-dir=
                certificate-authority= client-certificate= client-key= cluster= command context=
                disable-compression dry-run= env= expose field-manager= h:help image= image-pull-policy=
                insecure-skip-tls-verify kubeconfig= l:labels= leave-stdin-open log-flush-frequency=
                match-server-version n:namespace= o:output= override-type= overrides= password=
                pod-running-timeout= port= privileged profile= profile-output= q:quiet request-timeout= restart=
                rm save-config s:server= show-managed-fields i:stdin template= tls-server-name= token= t:tty
                user= username= v:v= vmodule= warnings-as-errors
            """,
            'kubectl get': """
                A:all-namespaces allow-missing-template-keys as= as-group= as-uid= cache-dir=
                certificate-authority= chunk-size= client-certificate= client-key= cluster= context=
                disable-compression field-selector= f:filename= h:help ignore-not-found insecure-skip-tls-verify
                kubeconfig= k:kustomize= L:label-columns= log-flush-frequency= match-server-version n:namespace=
                no-headers o:output= output-watch-events password= profile= profile-output= raw= R:recursive
                request-timeout= l:selector= s:server= server-print show-kind show-labels show-managed-fields
                sort-by= subresource= template= tls-server-name= token= user= username= v:v= vmodule=
                warnings-as-errors w:watch watch-only
            """,
            'kubectl describe': """
                A:all-namespaces as= as-group= as-uid= cache-dir= certificate-authority= chunk-size=
                client-certificate= client-key= cluster= context= disable-compression f:filename= h:help
                insecure-skip-tls-verify kubeconfig= k:kustomize= log-flush-frequency= match-server-version
                n:namespace= password= profile= profile-output= R:recursive request-timeout= l:selector=
                s:server= show-events tls-server-name= token= user= username= v:v= vmodule= warnings-as-errors
            """,
            'kubectl logs': """
                all-containers as= as-group= as-uid= cache-dir= certificate-authority= client-certificate=
                client-key= cluster= c:container= context= disable-compression f:follow h:help ignore-errors
                insecure-skip-tls-verify insecure-skip-tls-verify-backend kubeconfig= limit-bytes=
                log-flush-frequency= match-server-version max-log-requests= n:namespace= password=
                pod-running-timeout= prefix p:previous profile= profile-output= request-timeout= l:selector=
                s:server= since= since-time= tail= timestamps tls-server-name= token= user= username= v:v=
                vmodule= warnings-as-errors
            """,
            'kubectl exec': """
                as= as-group= as-uid= cache-dir= certificate-authority= client-certificate= client-key= cluster=
                c:container= context= disable-compression f:filename= h:help insecure-skip-tls-verify
                kubeconfig= log-flush-frequency= match-server-version n:namespace= password=
                pod-running-timeout= profile= profile-output= q:quiet request-timeout= s:server= i:stdin
                tls-server-name= token= t:tty user= username= v:v= vmodule= warnings-as-errors
            """,
            'kubectl port-forward': """
                address= as= as-group= as-uid= cache-dir= certificate-authority= client-certificate= client-key=
                cluster= context= disable-compression h:help insecure-skip-tls-verify kubeconfig=
                log-flush-frequency= match-server-version n:namespace= password= pod-running-timeout= profile=
                profile-output= request-timeout= s:server= tls-server-name= token= user= username= v:v= vmodule=
                warnings-as-errors
            """,
            'kubectl apply': """
                all allow-missing-template-keys as= as-group= as-uid= cache-dir= cascade= certificate-authority=
                client-certificate= client-key= cluster= context= disable-compression dry-run= field-manager=
                f:filename= force force-conflicts grace-period= h:help insecure-skip-tls-verify kubeconfig=
                k:kustomize= log-flush-frequency= match-server-version n:namespace= openapi-patch o:output=
                overwrite password= profile= profile-output= prune prune-allowlist= R:recursive request-timeout=
                l:selector= s:server= server-side show-managed-fields template= timeout= tls-server-name= token=
                user= username= v:v= validate= vmodule= wait warnings-as-errors
            """,
            'kubectl replace': """
                allow-missing-template-keys as= as-group= as-uid= cache-dir= cascade= certificate-authority=
                client-certificate= client-key= cluster= context= disable-compression dry-run= field-manager=
                f:filename= force grace-period= h:help insecure-skip-tls-verify kubeconfig= k:kustomize=
                log-flush-frequency= match-server-version n:namespace= o:output= password= profile=
                profile-output= raw= R:recursive request-timeout= save-config s:server= show-managed-fields
                subresource= template= timeout= tls-server-name= token= user= username= v:v= validate= vmodule=
                wait warnings-as-errors
            """,
            'kubectl delete': """
                all A:all-namespaces as= as-group= as-uid= cache-dir= cascade= certificate-authority=
                client-certificate= client-key= cluster= context= disable-compression dry-run= field-selector=
                f:filename= force grace-period= h:help ignore-not-found insecure-skip-tls-verify i:interactive
                kubeconfig= k:kustomize= log-flush-frequency= match-server-version n:namespace= now o:output=
                password= profile= profile-output= raw= R:recursive request-timeout= l:selector= s:server=
                timeout= tls-server-name= token= user= username= v:v= vmodule= wait warnings-as-errors
            """,
            'kubectl patch': """
                allow-missing-template-keys as= as-group= as-uid= cache-dir= certificate-authority=
                client-certificate= client-key= cluster= context= disable-compression dry-run= field-manager=
                f:filename= h:help insecure-skip-tls-verify kubeconfig= k:kustomize= local log-flush-frequency=
                match-server-version n:namespace= o:output= password= p:patch= patch-file= profile=
                profile-output= R:recursive request-timeout= s:server= show-managed-fields subresource=
                template= tls-server-name= token= type= user= username= v:v= vmodule= warnings-as-errors
            """,
            'kubectl scale': """
                all allow-missing-template-keys as= as-group= as-uid= cache-dir= certificate-authority=
                client-certificate= client-key= cluster= context= current-replicas= disable-compression dry-run=
                f:filename= h:help insecure-skip-tls-verify kubeconfig= k:kustomize= log-flush-frequency=
                match-server-version n:namespace= o:output= password= profile= profile-output= R:recursive
                replicas= request-timeout= resource-version= l:selector= s:server= show-managed-fields template=
                timeout= tls-server-name= token= user= username= v:v= vmodule= warnings-as-errors
            """,
            'kubectl annotate': """
                all A:all-namespaces allow-missing-template-keys as= as-group= as-uid= cache-dir=
                certificate-authority= client-certificate= client-key= cluster= context= disable-compression
                dry-run= field-manager= field-selector= f:filename= h:help insecure-skip-tls-verify kubeconfig=
                k:kustomize= list local log-flush-frequency= match-server-version n:namespace= o:output=
                overwrite password= profile= profile-output= R:recursive request-timeout= resource-version=
                l:selector= s:server= show-managed-fields template= tls-server-name= token= user= username= v:v=
                vmodule= warnings-as-errors
            """,
            'kubectl label': """
                all A:all-namespaces allow-missing-template-keys as= as-group= as-uid= cache-dir=
                certificate-authority= client-certificate= client-key= cluster= context= disable-compression
                dry-run= field-manager= field-selector= f:filename= h:help insecure-skip-tls-verify kubeconfig=
                k:kustomize= list local log-flush-frequency= match-server-version n:namespace= o:output=
                overwrite password= profile= profile-output= R:recursive request-timeout= resource-version=
                l:selector= s:server= show-managed-fields template= tls-server-name= token= user= username= v:v=
                vmodule= warnings-as-errors
            """,
            'kubectl wait': """
                all A:all-namespaces allow-missing-template-keys as= as-group= as-uid= cache-dir=
                certificate-authority= client-certificate= client-key= cluster= context= disable-compression
                field-selector= f:filename= for= h:help insecure-skip-tls-verify kubeconfig= local
                log-flush-frequency= match-server-version n:namespace= o:output= password= profile=
                profile-output= R:recursive request-timeout= l:selector= s:server= show-managed-fields template=
                timeout= tls-server-name= token= user= username= v:v= vmodule= warnings-as-errors
            """,
            'kubectl rollout status': """
                as= as-group= as-uid= cache-dir= certificate-authority= client-certificate= client-key= cluster=
                context= disable-compression f:filename= h:help insecure-skip-tls-verify kubeconfig=
                k:kustomize= log-flush-frequency= match-server-version n:namespace= password= profile=
                profile-output= R:recursive request-timeout= revision= l:selector= s:server= timeout=
                tls-server-name= token= user= username= v:v= vmodule= warnings-as-errors w:watch
            """,
            'kubectl rollout restart': """
                allow-missing-template-keys as= as-group= as-uid= cache-dir= certificate-authority=
                client-certificate= client-key= cluster= context= disable-compression field-manager= f:filename=
                h:help insecure-skip-tls-verify kubeconfig= k:kustomize= log-flush-frequency=
                match-server-version n:namespace= o:output= password= profile= profile-output= R:recursive
                request-timeout= l:selector= s:server= show-managed-fields template= tls-server-name= token=
                user= username= v:v= vmodule= warnings-as-errors
            """,
            'kubectl rollout history': """
                allow-missing-template-keys as= as-group= as-uid= cache-dir= certificate-authority=
                client-certificate= client-key= cluster= context= disable-compression f:filename= h:help
                insecure-skip-tls-verify kubeconfig= k:kustomize= log-flush-frequency= match-server-version
                n:namespace= o:output= password= profile= profile-output= R:recursive request-timeout= revision=
                l:selector= s:server= show-managed-fields template= tls-server-name= token= user= username= v:v=
                vmodule= warnings-as-errors
            """,
            'kubectl rollout undo': """
                allow-missing-template-keys as= as-group= as-uid= cache-dir= certificate-authority=
                client-certificate= client-key= cluster= context= disable-compression dry-run= f:filename=
                h:help insecure-skip-tls-verify kubeconfig= k:kustomize= log-flush-frequency=
                match-server-version n:namespace= o:output= password= profile= profile-output= R:recursive
                request-timeout= l:selector= s:server= show-managed-fields template= tls-server-name=
                to-revision= token= user= username= v:v= vmodule= warnings-as-errors
            """,
            'kubectl create deployment': """
                allow-missing-template-keys as= as-group= as-uid= cache-dir= certificate-authority=
                client-certificate= client-key= cluster= context= disable-compression dry-run= field-manager=
                h:help image= insecure-skip-tls-verify kubeconfig= log-flush-frequency= match-server-version
                n:namespace= o:output= password= port= profile= profile-output= r:replicas= request-timeout=
                save-config s:server= show-managed-fields template= tls-server-name= token= user= username= v:v=
                validate= vmodule= warnings-as-errors
            """,
            'kubectl create namespace': """
                allow-missing-template-keys as= as-group= as-uid= cache-dir= certificate-authority=
                client-certificate= client-key= cluster= context= disable-compression dry-run= field-manager=
                h:help insecure-skip-tls-verify kubeconfig= log-flush-frequency= match-server-version
                n:namespace= o:output= password= profile= profile-output= request-timeout= save-config s:server=
                show-managed-fields template= tls-server-name= token= user= username= v:v= validate= vmodule=
                warnings-as-errors
            """,
            'kubectl create secret generic': """
                allow-missing-template-keys append-hash as= as-group= as-uid= cache-dir= certificate-authority=
                client-certificate= client-key= cluster= context= disable-compression dry-run= field-manager=
                from-env-file= from-file= from-literal= h:help insecure-skip-tls-verify kubeconfig=
                log-flush-frequency= match-server-version n:namespace= o:output= password= profile=
                profile-output= request-timeout= save-config s:server= show-managed-fields template=
                tls-server-name= token= type= user= username= v:v= validate= vmodule= warnings-as-errors
            """,
            'kubectl create configmap': """
                allow-missing-template-keys append-hash as= as-group= as-uid= cache-dir= certificate-authority=
                client-certificate= client-key= cluster= context= disable-compression dry-run= field-manager=
                from-env-file= from-file= from-literal= h:help insecure-skip-tls-verify kubeconfig=
                log-flush-frequency= match-server-version n:namespace= o:output= password= profile=
                profile-output= request-timeout= save-config s:server= show-managed-fields template=
                tls-server-name= token= user= username= v:v= validate= vmodule= warnings-as-errors
            """,
            'kubectl config use-context': """
                as= as-group= as-uid= cache-dir= certificate-authority= client-certificate= client-key= cluster=
                context= disable-compression h:help insecure-skip-tls-verify kubeconfig= log-flush-frequency=
                match-server-version n:namespace= password= profile= profile-output= request-timeout= s:server=
                tls-server-name= token= user= username= v:v= vmodule= warnings-as-errors
            """,
            'kubectl config get-contexts': """
                as= as-group= as-uid= cache-dir= certificate-authority= client-certificate= client-key= cluster=
                context= disable-compression h:help insecure-skip-tls-verify kubeconfig= log-flush-frequency=
                match-server-version n:namespace= no-headers o:output= password= profile= profile-output=
                request-timeout= s:server= tls-server-name= token= user= username= v:v= vmodule=
                warnings-as-errors
            """,
            'kubectl config current-context': """
                as= as-group= as-uid= cache-dir= certificate-authority= client-certificate= client-key= cluster=
                context= disable-compression h:help insecure-skip-tls-verify kubeconfig= log-flush-frequency=
                match-server-version n:namespace= password= profile= profile-output= request-timeout= s:server=
                tls-server-name= token= user= username= v:v= vmodule= warnings-as-errors
            """,
            'kubectl top pod': """
                A:all-namespaces as= as-group= as-uid= cache-dir= certificate-authority= client-certificate=
                client-key= cluster= containers context= disable-compression field-selector= h:help
                insecure-skip-tls-verify kubeconfig= log-flush-frequency= match-server-version n:namespace=
                no-headers password= profile= profile-output= request-timeout= l:selector= s:server= sort-by=
                sum tls-server-name= token= use-protocol-buffers user= username= v:v= vmodule=
                warnings-as-errors
            """,
            'kubectl top node': """
                as= as-group= as-uid= cache-dir= certificate-authority= client-certificate= client-key= cluster=
                context= disable-compression h:help insecure-skip-tls-verify kubeconfig= log-flush-frequency=
                match-server-version n:namespace= no-headers password= profile= profile-output= request-timeout=
                l:selector= s:server= show-capacity sort-by= tls-server-name= token= use-protocol-buffers user=
                username= v:v= vmodule= warnings-as-errors
            """,
            'kubectl cordon': """
                as= as-group= as-uid= cache-dir= certificate-authority= client-certificate= client-key= cluster=
                context= disable-compression dry-run= h:help insecure-skip-tls-verify kubeconfig=
                log-flush-frequency= match-server-version n:namespace= password= profile= profile-output=
                request-timeout= l:selector= s:server= tls-server-name= token= user= username= v:v= vmodule=
                warnings-as-errors
            """,
            'kubectl uncordon': """
                as= as-group= as-uid= cache-dir= certificate-authority= client-certificate= client-key= cluster=
                context= disable-compression dry-run= h:help insecure-skip-tls-verify kubeconfig=
                log-flush-frequency= match-server-version n:namespace= password= profile= profile-output=
                request-timeout= l:selector= s:server= tls-server-name= token= user= username= v:v= vmodule=
                warnings-as-errors
            """,
            'kubectl drain': """
                as= as-group= as-uid= cache-dir= certificate-authority= chunk-size= client-certificate=
                client-key= cluster= context= delete-emptydir-data disable-compression disable-eviction dry-run=
                force grace-period= h:help ignore-daemonsets insecure-skip-tls-verify kubeconfig=
                log-flush-frequency= match-server-version n:namespace= password= pod-selector= profile=
                profile-output= request-timeout= l:selector= s:server= skip-wait-for-delete-timeout= timeout=
                tls-server-name= token= user= username= v:v= vmodule= warnings-as-errors
            """,
        },
    },
}

LEGACY_GLOBALS = {'kubectl-1.17.17': 'add-dir-header alsologtostderr as= as-group= cache-dir= certificate-authority= '
                    'client-certificate= client-key= cluster= context= insecure-skip-tls-verify kubeconfig= '
                    'log-backtrace-at= log-dir= log-file= log-file-max-size= log-flush-frequency= '
                    'logtostderr match-server-version n:namespace= password= profile= profile-output= '
                    'request-timeout= s:server= skip-headers skip-log-headers stderrthreshold= token= user= '
                    'username= v:v= vmodule=',
 'kubectl-1.29.0': 'as= as-group= as-uid= cache-dir= certificate-authority= client-certificate= client-key= '
                   'cluster= context= disable-compression insecure-skip-tls-verify kubeconfig= '
                   'log-flush-frequency= match-server-version n:namespace= password= profile= '
                   'profile-output= request-timeout= s:server= tls-server-name= token= user= username= v:v= '
                   'vmodule= warnings-as-errors'}

"""uv CLI snapshot catalog from SHA-verified upstream release."""

UV_PRESETS = {
    "uv-0.13.15": {
        "sources": {
            'uv run': ('https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz', 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz.sha256'),
            'uv sync': ('https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz', 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz.sha256'),
            'uv add': ('https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz', 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz.sha256'),
            'uv remove': ('https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz', 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz.sha256'),
            'uv lock': ('https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz', 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz.sha256'),
            'uv export': ('https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz', 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz.sha256'),
            'uv tree': ('https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz', 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz.sha256'),
            'uv init': ('https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz', 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz.sha256'),
            'uv venv': ('https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz', 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz.sha256'),
            'uv build': ('https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz', 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz.sha256'),
            'uv format': ('https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz', 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz.sha256'),
            'uv check': ('https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz', 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz.sha256'),
            'uv audit': ('https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz', 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz.sha256'),
            'uv pip install': ('https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz', 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz.sha256'),
            'uv pip sync': ('https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz', 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz.sha256'),
            'uv pip compile': ('https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz', 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz.sha256'),
            'uv pip uninstall': ('https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz', 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz.sha256'),
            'uv pip list': ('https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz', 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz.sha256'),
            'uv pip freeze': ('https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz', 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz.sha256'),
            'uv pip show': ('https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz', 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz.sha256'),
            'uv pip check': ('https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz', 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz.sha256'),
            'uv pip tree': ('https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz', 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz.sha256'),
            'uv tool run': ('https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz', 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz.sha256'),
            'uv tool install': ('https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz', 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz.sha256'),
            'uv tool list': ('https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz', 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz.sha256'),
            'uv tool upgrade': ('https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz', 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz.sha256'),
            'uv tool uninstall': ('https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz', 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz.sha256'),
            'uv python install': ('https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz', 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz.sha256'),
            'uv python list': ('https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz', 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz.sha256'),
            'uv python find': ('https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz', 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz.sha256'),
            'uv python pin': ('https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz', 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz.sha256'),
            'uv cache dir': ('https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz', 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz.sha256'),
            'uv cache clean': ('https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz', 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz.sha256'),
            'uv cache prune': ('https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz', 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz.sha256'),
            'uvx': ('https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz', 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-unknown-linux-gnu.tar.gz.sha256'),
        },
        "commands": {
            'uv run': """
                active all-extras all-groups all-packages allow-insecure-host= cache-dir= color=
                compile-bytecode config-file= C:config-setting= config-settings-package= default-index=
                directory= env-file= exact exclude-newer= exclude-newer-package= extra= extra-index-url=
                f:find-links= fork-strategy= frozen group= gui-script h:help index= index-strategy= i:index-url=
                isolated keyring-provider= link-mode= locked managed-python m:module no-binary
                no-binary-package= no-build no-build-isolation no-build-isolation-package= no-build-package=
                n:no-cache no-config no-default-groups no-dev no-editable no-editable-package= no-env-file
                no-extra= no-group= no-index no-managed-python no-progress no-project no-python-downloads
                no-require-build-hashes no-sources no-sources-package= no-sync offline only-dev only-group=
                package= prerelease= prerelease-package= project= p:python= python-platform= q:quiet refresh
                refresh-package= reinstall reinstall-package= require-build-hashes resolution= s:script
                system-certs U:upgrade upgrade-group= P:upgrade-package= v:verbose w:with= with-editable=
                with-requirements=
            """,
            'uv sync': """
                active all-extras all-groups all-packages allow-insecure-host= cache-dir= check color=
                compile-bytecode config-file= C:config-setting= config-settings-package= default-index=
                directory= dry-run exclude-newer= exclude-newer-package= extra= extra-index-url= f:find-links=
                fork-strategy= frozen group= h:help index= index-strategy= i:index-url= inexact
                keyring-provider= link-mode= locked managed-python no-binary no-binary-package= no-build
                no-build-isolation no-build-isolation-package= no-build-package= n:no-cache no-config
                no-default-groups no-dev no-editable no-editable-package= no-extra= no-group= no-index
                no-install-local no-install-package= no-install-project no-install-workspace no-managed-python
                no-progress no-python-downloads no-require-build-hashes no-sources no-sources-package= offline
                only-dev only-group= output-format= package= prerelease= prerelease-package= project= p:python=
                python-platform= q:quiet refresh refresh-package= reinstall reinstall-package=
                require-build-hashes resolution= script= system-certs U:upgrade upgrade-group=
                P:upgrade-package= v:verbose
            """,
            'uv add': """
                active allow-insecure-host= bounds= branch= cache-dir= color= compile-bytecode config-file=
                C:config-setting= config-settings-package= c:constraints= default-index= dev directory= editable
                exclude-newer= exclude-newer-package= extra= extra-index-url= f:find-links= fork-strategy=
                frozen group= h:help index= index-strategy= i:index-url= keyring-provider= lfs link-mode= locked
                managed-python m:marker= no-binary no-binary-package= no-build no-build-isolation
                no-build-isolation-package= no-build-package= n:no-cache no-config no-index no-install-local
                no-install-package= no-install-project no-install-workspace no-managed-python no-progress
                no-python-downloads no-require-build-hashes no-sources no-sources-package= no-sync no-workspace
                offline optional= package= prerelease= prerelease-package= project= p:python= q:quiet raw
                refresh refresh-package= reinstall reinstall-package= require-build-hashes r:requirements=
                resolution= rev= script= system-certs tag= U:upgrade upgrade-group= P:upgrade-package= v:verbose
                workspace
            """,
            'uv remove': """
                active allow-insecure-host= cache-dir= color= compile-bytecode config-file= C:config-setting=
                config-settings-package= default-index= dev directory= exclude-newer= exclude-newer-package=
                extra-index-url= f:find-links= fork-strategy= frozen group= h:help index= index-strategy=
                i:index-url= keyring-provider= link-mode= locked managed-python no-binary no-binary-package=
                no-build no-build-isolation no-build-isolation-package= no-build-package= n:no-cache no-config
                no-index no-managed-python no-progress no-python-downloads no-require-build-hashes no-sources
                no-sources-package= no-sync offline optional= package= prerelease= prerelease-package= project=
                p:python= q:quiet refresh refresh-package= reinstall reinstall-package= require-build-hashes
                resolution= script= system-certs U:upgrade upgrade-group= P:upgrade-package= v:verbose
            """,
            'uv lock': """
                allow-insecure-host= cache-dir= check check-exists color= config-file= C:config-setting=
                config-settings-package= default-index= directory= dry-run exclude-newer= exclude-newer-package=
                extra-index-url= f:find-links= fork-strategy= h:help index= index-strategy= i:index-url=
                keyring-provider= link-mode= managed-python no-binary no-binary-package= no-build
                no-build-isolation no-build-isolation-package= no-build-package= n:no-cache no-config no-index
                no-managed-python no-progress no-python-downloads no-require-build-hashes no-sources
                no-sources-package= offline prerelease= prerelease-package= project= p:python= q:quiet refresh
                refresh-package= require-build-hashes resolution= script= system-certs U:upgrade upgrade-group=
                P:upgrade-package= v:verbose
            """,
            'uv export': """
                all-extras all-groups all-packages allow-insecure-host= cache-dir= color= config-file=
                C:config-setting= config-settings-package= default-index= directory= emit-find-links
                emit-index-url exclude-newer= exclude-newer-package= extra= extra-index-url= f:find-links=
                fork-strategy= format= frozen group= h:help index= index-strategy= i:index-url=
                keyring-provider= link-mode= locked managed-python no-annotate no-binary no-binary-package=
                no-build no-build-isolation no-build-isolation-package= no-build-package= n:no-cache no-config
                no-default-groups no-dev no-editable no-editable-package= no-emit-local no-emit-package=
                no-emit-project no-emit-workspace no-extra= no-group= no-hashes no-header no-index
                no-managed-python no-progress no-python-downloads no-require-build-hashes no-sources
                no-sources-package= offline only-dev only-group= o:output-file= package= prerelease=
                prerelease-package= project= prune= p:python= q:quiet refresh refresh-package=
                require-build-hashes resolution= script= system-certs U:upgrade upgrade-group=
                P:upgrade-package= v:verbose
            """,
            'uv tree': """
                all-groups allow-insecure-host= cache-dir= color= config-file= C:config-setting=
                config-settings-package= default-index= d:depth= directory= exclude-newer=
                exclude-newer-package= extra-index-url= f:find-links= fork-strategy= format= frozen group=
                h:help index= index-strategy= i:index-url= invert keyring-provider= link-mode= locked
                managed-python no-binary no-binary-package= no-build no-build-isolation
                no-build-isolation-package= no-build-package= n:no-cache no-config no-dedupe no-default-groups
                no-dev no-group= no-index no-managed-python no-progress no-python-downloads
                no-require-build-hashes no-sources no-sources-package= offline only-dev only-group= outdated
                package= prerelease= prerelease-package= project= prune= p:python= python-platform=
                python-version= q:quiet require-build-hashes resolution= script= show-sizes system-certs
                universal U:upgrade upgrade-group= P:upgrade-package= v:verbose
            """,
            'uv init': """
                allow-insecure-host= app author-from= bare build-backend= cache-dir= color= config-file=
                description= directory= h:help lib managed-python name= n:no-cache no-config no-description
                no-managed-python no-package no-pin-python no-progress no-python-downloads no-readme
                no-workspace offline package project= p:python= q:quiet script system-certs vcs= v:verbose
            """,
            'uv venv': """
                allow-existing allow-insecure-host= cache-dir= c:clear color= config-file= default-index=
                directory= exclude-newer= exclude-newer-package= extra-index-url= f:find-links= force h:help
                index= index-strategy= i:index-url= keyring-provider= link-mode= managed-python n:no-cache
                no-config no-index no-managed-python no-progress no-project no-python-downloads offline project=
                prompt= p:python= q:quiet refresh refresh-package= relocatable seed system-certs
                system-site-packages v:verbose
            """,
            'uv build': """
                all-packages allow-insecure-host= b:build-constraints= cache-dir= clear color= config-file=
                C:config-setting= config-settings-package= default-index= directory= exclude-newer=
                exclude-newer-package= extra-index-url= f:find-links= force-pep517 fork-strategy= h:help index=
                index-strategy= i:index-url= keyring-provider= link-mode= managed-python no-binary
                no-binary-package= no-build no-build-isolation no-build-isolation-package= no-build-logs
                no-build-package= n:no-cache no-config no-create-gitignore no-index no-managed-python
                no-progress no-python-downloads no-require-build-hashes no-sources no-sources-package=
                no-verify-hashes offline o:out-dir= package= prerelease= prerelease-package= project= p:python=
                q:quiet refresh refresh-package= require-build-hashes require-hashes resolution= sdist
                system-certs U:upgrade upgrade-group= P:upgrade-package= v:verbose wheel
            """,
            'uv format': """
                allow-insecure-host= cache-dir= check color= config-file= diff directory= exclude-newer= h:help
                managed-python n:no-cache no-config no-managed-python no-progress no-project no-python-downloads
                offline project= q:quiet system-certs v:verbose version=
            """,
            'uv check': """
                all-extras all-groups all-packages allow-insecure-host= cache-dir= color= compile-bytecode
                config-file= C:config-setting= config-settings-package= default-index= directory= exclude-newer=
                exclude-newer-package= extra= extra-index-url= f:find-links= fix fork-strategy= frozen group=
                h:help index= index-strategy= i:index-url= isolated keyring-provider= link-mode= locked
                managed-python no-binary no-binary-package= no-build no-build-isolation
                no-build-isolation-package= no-build-package= n:no-cache no-config no-default-groups no-dev
                no-extra= no-group= no-index no-install-project no-managed-python no-progress no-project
                no-python-downloads no-require-build-hashes no-sources no-sources-package= no-sync offline
                only-dev only-group= package= prerelease= prerelease-package= project= p:python= q:quiet refresh
                refresh-package= reinstall reinstall-package= require-build-hashes resolution= script=
                system-certs ty-version= U:upgrade upgrade-group= P:upgrade-package= v:verbose
            """,
            'uv audit': """
                allow-insecure-host= cache-dir= color= config-file= C:config-setting= config-settings-package=
                default-index= directory= exclude-newer= exclude-newer-package= extra-index-url= f:find-links=
                fork-strategy= frozen h:help ignore= ignore-until-fixed= index= index-strategy= i:index-url=
                keyring-provider= link-mode= locked managed-python no-binary no-binary-package= no-build
                no-build-isolation no-build-isolation-package= no-build-package= n:no-cache no-config
                no-default-groups no-dev no-extra= no-group= no-index no-managed-python no-progress
                no-python-downloads no-require-build-hashes no-sources no-sources-package= only-dev only-group=
                output-format= prerelease= prerelease-package= project= python-platform= python-version= q:quiet
                require-build-hashes resolution= script= service-format= service-url= system-certs U:upgrade
                upgrade-group= P:upgrade-package= v:verbose
            """,
            'uv pip install': """
                all-extras allow-insecure-host= break-system-packages b:build-constraints= cache-dir= cert=
                check color= compile-bytecode config-file= C:config-setting= config-settings-package=
                c:constraints= default-index= directory= dry-run e:editable= exact exclude-newer=
                exclude-newer-package= excludes= extra= extra-index-url= f:find-links= fork-strategy= group=
                h:help index= index-strategy= i:index-url= keyring-provider= link-mode= managed-python
                no-binary= no-break-system-packages no-build no-build-isolation no-build-isolation-package=
                n:no-cache no-config no-deps no-editable no-editable-package= no-index no-managed-python
                no-progress no-python-downloads no-sources no-sources-package= no-verify-hashes offline
                only-binary= output-format= overrides= prefix= prerelease= prerelease-package= project=
                p:python= python-platform= python-version= q:quiet refresh refresh-package= reinstall
                reinstall-package= require-build-hashes require-hashes r:requirements= resolution= strict system
                system-certs t:target= torch-backend= U:upgrade upgrade-group= P:upgrade-package= user v:verbose
            """,
            'uv pip sync': """
                all-extras allow-empty-requirements allow-insecure-host= break-system-packages
                b:build-constraints= cache-dir= cert= check color= compile-bytecode config-file=
                C:config-setting= config-settings-package= c:constraints= default-index= directory= dry-run
                exclude-newer= exclude-newer-package= extra= extra-index-url= f:find-links= group= h:help index=
                index-strategy= i:index-url= keyring-provider= link-mode= managed-python
                no-allow-empty-requirements no-binary= no-break-system-packages no-build no-build-isolation
                n:no-cache no-index no-managed-python no-progress no-python-downloads no-sources
                no-sources-package= no-verify-hashes offline only-binary= output-format= prefix= project=
                p:python= python-platform= python-version= q:quiet refresh refresh-package= reinstall
                reinstall-package= require-build-hashes require-hashes strict system system-certs t:target=
                torch-backend= v:verbose
            """,
            'uv pip compile': """
                all-extras allow-insecure-host= annotation-style= b:build-constraints= cache-dir= cert= color=
                config-file= C:config-setting= config-settings-package= c:constraints= custom-compile-command=
                default-index= directory= emit-build-options emit-find-links emit-index-annotation
                emit-index-url exclude-newer= exclude-newer-package= excludes= extra= extra-index-url=
                f:find-links= fork-strategy= format= generate-hashes group= h:help index= index-strategy=
                i:index-url= keyring-provider= link-mode= managed-python no-annotate no-binary= no-build
                no-build-isolation no-build-isolation-package= n:no-cache no-deps no-emit-package= no-header
                no-index no-managed-python no-progress no-python-downloads no-sources no-sources-package=
                no-strip-extras no-strip-markers offline only-binary= o:output-file= overrides= prerelease=
                prerelease-package= project= p:python= python-platform= python-version= q:quiet refresh
                refresh-package= require-build-hashes resolution= system system-certs torch-backend= universal
                U:upgrade upgrade-group= P:upgrade-package= v:verbose
            """,
            'uv pip uninstall': """
                allow-insecure-host= break-system-packages cache-dir= cert= color= config-file= directory=
                dry-run h:help keyring-provider= managed-python no-break-system-packages n:no-cache no-config
                no-managed-python no-progress no-python-downloads offline prefix= project= p:python= q:quiet
                r:requirements= system system-certs t:target= v:verbose
            """,
            'uv pip list': """
                allow-insecure-host= cache-dir= cert= color= config-file= default-index= directory= e:editable
                exclude= exclude-editable exclude-newer= exclude-newer-package= extra-index-url= f:find-links=
                format= h:help index= index-strategy= i:index-url= keyring-provider= managed-python n:no-cache
                no-config no-index no-managed-python no-progress no-python-downloads offline outdated prefix=
                project= p:python= q:quiet strict system system-certs t:target= v:verbose
            """,
            'uv pip freeze': """
                allow-insecure-host= cache-dir= cert= color= config-file= directory= exclude= exclude-editable
                h:help managed-python n:no-cache no-config no-managed-python no-progress no-python-downloads
                offline path= prefix= project= p:python= q:quiet strict system system-certs t:target= v:verbose
            """,
            'uv pip show': """
                allow-insecure-host= cache-dir= cert= color= config-file= directory= f:files h:help
                managed-python n:no-cache no-config no-managed-python no-progress no-python-downloads offline
                prefix= project= p:python= q:quiet strict system system-certs t:target= v:verbose
            """,
            'uv pip check': """
                allow-insecure-host= cache-dir= cert= color= config-file= directory= h:help managed-python
                n:no-cache no-config no-managed-python no-progress no-python-downloads offline project=
                p:python= python-platform= python-version= q:quiet system system-certs v:verbose
            """,
            'uv pip tree': """
                allow-insecure-host= cache-dir= cert= color= config-file= default-index= d:depth= directory=
                exclude-newer= exclude-newer-package= extra-index-url= f:find-links= h:help index=
                index-strategy= i:index-url= invert keyring-provider= managed-python n:no-cache no-config
                no-dedupe no-index no-managed-python no-progress no-python-downloads offline outdated package=
                project= prune= p:python= q:quiet show-sizes show-version-specifiers strict system system-certs
                v:verbose
            """,
            'uv tool run': """
                allow-insecure-host= b:build-constraints= cache-dir= color= compile-bytecode config-file=
                C:config-setting= config-settings-package= c:constraints= default-index= directory= env-file=
                exclude-newer= exclude-newer-package= extra-index-url= f:find-links= fork-strategy= from= h:help
                index= index-strategy= i:index-url= isolated keyring-provider= lfs link-mode= managed-python
                no-binary no-binary-package= no-build no-build-isolation no-build-isolation-package=
                no-build-package= n:no-cache no-config no-env-file no-index no-managed-python no-progress
                no-python-downloads no-require-build-hashes no-sources no-sources-package= offline overrides=
                prerelease= prerelease-package= project= p:python= python-platform= q:quiet refresh
                refresh-package= reinstall reinstall-package= require-build-hashes resolution= system-certs
                torch-backend= U:upgrade upgrade-group= P:upgrade-package= v:verbose w:with= with-editable=
                with-requirements=
            """,
            'uv tool install': """
                allow-insecure-host= b:build-constraints= cache-dir= color= compile-bytecode config-file=
                C:config-setting= config-settings-package= c:constraints= default-index= directory= e:editable
                exclude-newer= exclude-newer-package= excludes= extra-index-url= f:find-links= force
                fork-strategy= h:help index= index-strategy= i:index-url= keyring-provider= lfs link-mode=
                managed-python no-binary no-binary-package= no-build no-build-isolation
                no-build-isolation-package= no-build-package= n:no-cache no-config no-index no-managed-python
                no-progress no-python-downloads no-require-build-hashes no-sources no-sources-package= offline
                overrides= prerelease= prerelease-package= project= p:python= python-platform= q:quiet refresh
                refresh-package= reinstall reinstall-package= require-build-hashes resolution= system-certs
                torch-backend= U:upgrade upgrade-group= P:upgrade-package= v:verbose w:with= with-editable=
                with-executables-from= with-requirements=
            """,
            'uv tool list': """
                allow-insecure-host= cache-dir= color= config-file= directory= exclude-newer=
                exclude-newer-package= h:help managed-python n:no-cache no-config no-managed-python no-progress
                offline outdated project= q:quiet show-extras show-paths show-python show-version-specifiers
                show-with system-certs v:verbose
            """,
            'uv tool upgrade': """
                all allow-insecure-host= cache-dir= color= compile-bytecode config-file= C:config-setting=
                config-setting-package= default-index= directory= exclude-newer= exclude-newer-package=
                extra-index-url= f:find-links= fork-strategy= h:help index= index-strategy= i:index-url=
                keyring-provider= link-mode= managed-python no-binary no-binary-package= no-build
                no-build-isolation no-build-isolation-package= no-build-package= n:no-cache no-config no-index
                no-managed-python no-progress no-python-downloads no-require-build-hashes no-sources
                no-sources-package= offline prerelease= prerelease-package= project= p:python= python-platform=
                q:quiet reinstall reinstall-package= require-build-hashes resolution= system-certs v:verbose
            """,
            'uv tool uninstall': """
                all allow-insecure-host= cache-dir= color= config-file= directory= h:help managed-python
                n:no-cache no-config no-managed-python no-progress no-python-downloads offline project= q:quiet
                system-certs v:verbose
            """,
            'uv python install': """
                allow-insecure-host= cache-dir= color= compile-bytecode config-file= default directory= f:force
                graalpy-mirror= h:help i:install-dir= managed-python mirror= no-bin n:no-cache no-config
                no-managed-python no-progress no-python-downloads no-registry offline project= pyodide-mirror=
                pypy-mirror= python-downloads-json-url= q:quiet r:reinstall system-certs U:upgrade v:verbose
            """,
            'uv python list': """
                all-arches all-platforms all-versions allow-insecure-host= cache-dir= color= config-file=
                directory= h:help managed-python n:no-cache no-config no-managed-python no-progress
                no-python-downloads offline only-downloads only-installed output-format= project=
                python-downloads-json-url= q:quiet show-urls system-certs v:verbose
            """,
            'uv python find': """
                allow-insecure-host= cache-dir= color= config-file= directory= h:help managed-python n:no-cache
                no-config no-managed-python no-progress no-project no-python-downloads offline project=
                python-downloads-json-url= q:quiet resolve-links script= show-version system system-certs
                v:verbose
            """,
            'uv python pin': """
                allow-insecure-host= cache-dir= color= config-file= directory= global h:help managed-python
                n:no-cache no-config no-managed-python no-progress no-project no-python-downloads offline
                project= python-downloads-json-url= q:quiet resolved rm system-certs v:verbose
            """,
            'uv cache dir': """
                allow-insecure-host= cache-dir= color= config-file= directory= h:help managed-python n:no-cache
                no-config no-managed-python no-progress no-python-downloads offline project= q:quiet
                system-certs v:verbose
            """,
            'uv cache clean': """
                allow-insecure-host= cache-dir= color= config-file= directory= force h:help managed-python
                n:no-cache no-config no-managed-python no-progress no-python-downloads offline project= q:quiet
                system-certs v:verbose
            """,
            'uv cache prune': """
                allow-insecure-host= cache-dir= ci color= config-file= directory= force h:help managed-python
                n:no-cache no-config no-managed-python no-progress no-python-downloads offline project= q:quiet
                system-certs v:verbose
            """,
            'uvx': """
                allow-insecure-host= b:build-constraints= cache-dir= color= compile-bytecode config-file=
                C:config-setting= config-settings-package= c:constraints= default-index= directory= env-file=
                exclude-newer= exclude-newer-package= extra-index-url= f:find-links= fork-strategy= from= h:help
                index= index-strategy= i:index-url= isolated keyring-provider= lfs link-mode= managed-python
                no-binary no-binary-package= no-build no-build-isolation no-build-isolation-package=
                no-build-package= n:no-cache no-config no-env-file no-index no-managed-python no-progress
                no-python-downloads no-require-build-hashes no-sources no-sources-package= offline overrides=
                prerelease= prerelease-package= project= p:python= python-platform= q:quiet refresh
                refresh-package= reinstall reinstall-package= require-build-hashes resolution= system-certs
                torch-backend= U:upgrade upgrade-group= P:upgrade-package= v:verbose V:version w:with=
                with-editable= with-requirements=
            """,
        },
    },
}

UV_GLOBALS = 'allow-insecure-host= cache-dir= color= config-file= directory= managed-python n:no-cache no-config no-managed-python no-progress no-python-downloads offline project= q:quiet system-certs v:verbose'

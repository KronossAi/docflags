"""Versioned pip optparse help captured from SHA-verified PyPI wheels."""

_PIP_OPTIONS = {
    '25.3': {
        'install': """
            abi= break-system-packages build-constraint= cache-dir= cert= check-build-dependencies
            client-cert= compile C:config-settings= c:constraint= debug disable-pip-version-check dry-run
            e:editable= exists-action= extra-index-url= f:find-links= force-reinstall group= h:help
            I:ignore-installed ignore-requires-python implementation= i:index-url= isolated
            keyring-provider= log= no-binary= no-build-isolation no-cache-dir no-clean no-color no-compile
            no-deps no-index no-input no-python-version-warning no-user no-warn-conflicts
            no-warn-script-location only-binary= platform= pre prefer-binary prefix= progress-bar= proxy=
            python= python-version= q:quiet report= require-hashes require-virtualenv r:requirement=
            resume-retries= retries= root= root-user-action= src= t:target= timeout= trusted-host= U:upgrade
            upgrade-strategy= use-deprecated= use-feature= use-pep517 user v:verbose V:version
            """,
        'download': """
            abi= build-constraint= cache-dir= cert= check-build-dependencies client-cert= c:constraint=
            debug d:dest= disable-pip-version-check exists-action= extra-index-url= f:find-links= group=
            h:help ignore-requires-python implementation= i:index-url= isolated keyring-provider= log=
            no-binary= no-build-isolation no-cache-dir no-clean no-color no-deps no-index no-input
            no-python-version-warning only-binary= platform= pre prefer-binary progress-bar= proxy= python=
            python-version= q:quiet require-hashes require-virtualenv r:requirement= resume-retries=
            retries= src= timeout= trusted-host= use-deprecated= use-feature= use-pep517 v:verbose V:version
            """,
        'uninstall': """
            break-system-packages cache-dir= cert= client-cert= debug disable-pip-version-check
            exists-action= h:help isolated keyring-provider= log= no-cache-dir no-color no-input
            no-python-version-warning proxy= python= q:quiet require-virtualenv r:requirement=
            resume-retries= retries= root-user-action= timeout= trusted-host= use-deprecated= use-feature=
            v:verbose V:version y:yes
            """,
        'freeze': """
            all cache-dir= cert= client-cert= debug disable-pip-version-check exclude= exclude-editable
            exists-action= h:help isolated keyring-provider= l:local log= no-cache-dir no-color no-input
            no-python-version-warning path= proxy= python= q:quiet require-virtualenv r:requirement=
            resume-retries= retries= timeout= trusted-host= use-deprecated= use-feature= user v:verbose
            V:version
            """,
        'inspect': """
            cache-dir= cert= client-cert= debug disable-pip-version-check exists-action= h:help isolated
            keyring-provider= local log= no-cache-dir no-color no-input no-python-version-warning path=
            proxy= python= q:quiet require-virtualenv resume-retries= retries= timeout= trusted-host=
            use-deprecated= use-feature= user v:verbose V:version
            """,
        'list': """
            cache-dir= cert= client-cert= debug disable-pip-version-check e:editable exclude=
            exclude-editable exists-action= extra-index-url= f:find-links= format= h:help include-editable
            i:index-url= isolated keyring-provider= l:local log= no-cache-dir no-color no-index no-input
            no-python-version-warning not-required o:outdated path= pre proxy= python= q:quiet
            require-virtualenv resume-retries= retries= timeout= trusted-host= u:uptodate use-deprecated=
            use-feature= user v:verbose V:version
            """,
        'show': """
            cache-dir= cert= client-cert= debug disable-pip-version-check exists-action= f:files h:help
            isolated keyring-provider= log= no-cache-dir no-color no-input no-python-version-warning proxy=
            python= q:quiet require-virtualenv resume-retries= retries= timeout= trusted-host=
            use-deprecated= use-feature= v:verbose V:version
            """,
        'check': """
            cache-dir= cert= client-cert= debug disable-pip-version-check exists-action= h:help isolated
            keyring-provider= log= no-cache-dir no-color no-input no-python-version-warning proxy= python=
            q:quiet require-virtualenv resume-retries= retries= timeout= trusted-host= use-deprecated=
            use-feature= v:verbose V:version
            """,
        'config': """
            cache-dir= cert= client-cert= debug disable-pip-version-check editor= exists-action= global
            h:help isolated keyring-provider= log= no-cache-dir no-color no-input no-python-version-warning
            proxy= python= q:quiet require-virtualenv resume-retries= retries= site timeout= trusted-host=
            use-deprecated= use-feature= user v:verbose V:version
            """,
        'cache': """
            cache-dir= cert= client-cert= debug disable-pip-version-check exists-action= format= h:help
            isolated keyring-provider= log= no-cache-dir no-color no-input no-python-version-warning proxy=
            python= q:quiet require-virtualenv resume-retries= retries= timeout= trusted-host=
            use-deprecated= use-feature= v:verbose V:version
            """,
        'index': """
            abi= cache-dir= cert= client-cert= debug disable-pip-version-check exists-action=
            extra-index-url= f:find-links= h:help ignore-requires-python implementation= i:index-url=
            isolated json keyring-provider= log= no-binary= no-cache-dir no-color no-index no-input
            no-python-version-warning only-binary= platform= pre proxy= python= python-version= q:quiet
            require-virtualenv resume-retries= retries= timeout= trusted-host= use-deprecated= use-feature=
            v:verbose V:version
            """,
        'wheel': """
            build-constraint= cache-dir= cert= check-build-dependencies client-cert= C:config-settings=
            c:constraint= debug disable-pip-version-check e:editable= exists-action= extra-index-url=
            f:find-links= group= h:help ignore-requires-python i:index-url= isolated keyring-provider= log=
            no-binary= no-build-isolation no-cache-dir no-clean no-color no-deps no-index no-input
            no-python-version-warning no-verify only-binary= pre prefer-binary progress-bar= proxy= python=
            q:quiet require-hashes require-virtualenv r:requirement= resume-retries= retries= src= timeout=
            trusted-host= use-deprecated= use-feature= use-pep517 v:verbose V:version w:wheel-dir=
            """,
        'hash': """
            a:algorithm= cache-dir= cert= client-cert= debug disable-pip-version-check exists-action= h:help
            isolated keyring-provider= log= no-cache-dir no-color no-input no-python-version-warning proxy=
            python= q:quiet require-virtualenv resume-retries= retries= timeout= trusted-host=
            use-deprecated= use-feature= v:verbose V:version
            """,
        'debug': """
            abi= cache-dir= cert= client-cert= debug disable-pip-version-check exists-action= h:help
            implementation= isolated keyring-provider= log= no-cache-dir no-color no-input
            no-python-version-warning platform= proxy= python= python-version= q:quiet require-virtualenv
            resume-retries= retries= timeout= trusted-host= use-deprecated= use-feature= v:verbose V:version
            """,
        'lock': """
            build-constraint= cache-dir= cert= check-build-dependencies client-cert= C:config-settings=
            c:constraint= debug disable-pip-version-check e:editable= exists-action= extra-index-url=
            f:find-links= group= h:help ignore-requires-python i:index-url= isolated keyring-provider= log=
            no-binary= no-build-isolation no-cache-dir no-clean no-color no-deps no-index no-input
            no-python-version-warning only-binary= o:output= pre prefer-binary progress-bar= proxy= python=
            q:quiet require-hashes require-virtualenv r:requirement= resume-retries= retries= src= timeout=
            trusted-host= use-deprecated= use-feature= use-pep517 v:verbose V:version
            """,
        'completion': """
            b:bash cache-dir= cert= client-cert= debug disable-pip-version-check exists-action= f:fish
            h:help isolated keyring-provider= log= no-cache-dir no-color no-input no-python-version-warning
            p:powershell proxy= python= q:quiet require-virtualenv resume-retries= retries= timeout=
            trusted-host= use-deprecated= use-feature= v:verbose V:version z:zsh
            """,
        'search': """
            cache-dir= cert= client-cert= debug disable-pip-version-check exists-action= h:help i:index=
            isolated keyring-provider= log= no-cache-dir no-color no-input no-python-version-warning proxy=
            python= q:quiet require-virtualenv resume-retries= retries= timeout= trusted-host=
            use-deprecated= use-feature= v:verbose V:version
            """,
    },
    '26.3': {
        'install': """
            abi= all-releases= break-system-packages build-constraint= cache-dir= cert=
            check-build-dependencies client-cert= compile C:config-settings= c:constraint= debug
            disable-pip-version-check dry-run e:editable= exists-action= extra-index-url= f:find-links=
            force-reinstall group= h:help I:ignore-installed ignore-requires-python implementation=
            i:index-url= isolated keyring-provider= log= no-binary= no-build-isolation no-cache-dir no-clean
            no-color no-compile no-deps no-index no-input no-proxy-env no-python-version-warning
            no-require-hashes no-user no-warn-conflicts no-warn-script-location only-binary= only-deps
            only-final= platform= pre prefer-binary prefix= progress-bar= proxy= python= python-version=
            q:quiet refresh-package= report= require-hashes require-virtualenv r:requirement=
            requirements-from-script= resume-retries= retries= root= root-user-action= src= t:target=
            timeout= trusted-host= U:upgrade upgrade-strategy= uploaded-prior-to= use-deprecated=
            use-feature= use-pep517 user v:verbose
            """,
        'download': """
            abi= all-releases= build-constraint= cache-dir= cert= check-build-dependencies client-cert=
            c:constraint= debug d:dest= disable-pip-version-check exists-action= extra-index-url=
            f:find-links= group= h:help ignore-requires-python implementation= i:index-url= isolated
            keyring-provider= log= no-binary= no-build-isolation no-cache-dir no-clean no-color no-deps
            no-index no-input no-proxy-env no-python-version-warning no-require-hashes only-binary=
            only-deps only-final= platform= pre prefer-binary progress-bar= proxy= python= python-version=
            q:quiet refresh-package= require-hashes require-virtualenv r:requirement=
            requirements-from-script= resume-retries= retries= src= timeout= trusted-host=
            uploaded-prior-to= use-deprecated= use-feature= use-pep517 v:verbose
            """,
        'uninstall': """
            break-system-packages cache-dir= cert= client-cert= debug disable-pip-version-check
            exists-action= h:help isolated keyring-provider= log= no-cache-dir no-color no-input
            no-proxy-env no-python-version-warning proxy= python= q:quiet require-virtualenv r:requirement=
            resume-retries= retries= root-user-action= timeout= trusted-host= use-deprecated= use-feature=
            v:verbose y:yes
            """,
        'freeze': """
            all cache-dir= cert= client-cert= debug disable-pip-version-check exclude= exclude-editable
            exists-action= h:help isolated keyring-provider= l:local log= no-cache-dir no-color no-input
            no-proxy-env no-python-version-warning path= proxy= python= q:quiet require-virtualenv
            r:requirement= resume-retries= retries= timeout= trusted-host= use-deprecated= use-feature= user
            v:verbose
            """,
        'inspect': """
            cache-dir= cert= client-cert= debug disable-pip-version-check exists-action= h:help isolated
            keyring-provider= local log= no-cache-dir no-color no-input no-proxy-env
            no-python-version-warning path= proxy= python= q:quiet require-virtualenv resume-retries=
            retries= timeout= trusted-host= use-deprecated= use-feature= user v:verbose
            """,
        'list': """
            all-releases= cache-dir= cert= client-cert= debug disable-pip-version-check e:editable exclude=
            exclude-editable exists-action= extra-index-url= f:find-links= format= h:help include-editable
            i:index-url= isolated keyring-provider= l:local log= no-binary= no-cache-dir no-color no-index
            no-input no-proxy-env no-python-version-warning not-required only-binary= only-final= o:outdated
            path= pre prefer-binary proxy= python= q:quiet refresh-package= require-virtualenv
            resume-retries= retries= timeout= trusted-host= uploaded-prior-to= u:uptodate use-deprecated=
            use-feature= user v:verbose
            """,
        'show': """
            cache-dir= cert= client-cert= debug disable-pip-version-check exists-action= f:files h:help
            isolated keyring-provider= log= no-cache-dir no-color no-input no-proxy-env
            no-python-version-warning proxy= python= q:quiet require-virtualenv resume-retries= retries=
            timeout= trusted-host= use-deprecated= use-feature= v:verbose
            """,
        'check': """
            cache-dir= cert= client-cert= debug disable-pip-version-check exists-action= h:help isolated
            keyring-provider= log= no-cache-dir no-color no-input no-proxy-env no-python-version-warning
            proxy= python= q:quiet require-virtualenv resume-retries= retries= timeout= trusted-host=
            use-deprecated= use-feature= v:verbose
            """,
        'config': """
            cache-dir= cert= client-cert= debug disable-pip-version-check editor= exists-action= global
            h:help isolated keyring-provider= log= no-cache-dir no-color no-input no-proxy-env
            no-python-version-warning proxy= python= q:quiet require-virtualenv resume-retries= retries=
            site timeout= trusted-host= use-deprecated= use-feature= user v:verbose
            """,
        'cache': """
            cache-dir= cert= client-cert= debug disable-pip-version-check exists-action= format= h:help
            isolated keyring-provider= log= no-cache-dir no-color no-input no-proxy-env
            no-python-version-warning proxy= python= q:quiet require-virtualenv resume-retries= retries=
            timeout= trusted-host= use-deprecated= use-feature= v:verbose
            """,
        'index': """
            abi= all-releases= cache-dir= cert= client-cert= debug disable-pip-version-check exists-action=
            extra-index-url= f:find-links= h:help ignore-requires-python implementation= i:index-url=
            isolated json keyring-provider= log= no-binary= no-cache-dir no-color no-index no-input
            no-proxy-env no-python-version-warning only-binary= only-final= platform= pre prefer-binary
            proxy= python= python-version= q:quiet refresh-package= require-virtualenv resume-retries=
            retries= timeout= trusted-host= uploaded-prior-to= use-deprecated= use-feature= v:verbose
            """,
        'wheel': """
            all-releases= build-constraint= cache-dir= cert= check-build-dependencies client-cert=
            C:config-settings= c:constraint= debug disable-pip-version-check e:editable= exists-action=
            extra-index-url= f:find-links= group= h:help ignore-requires-python i:index-url= isolated
            keyring-provider= log= no-binary= no-build-isolation no-cache-dir no-clean no-color no-deps
            no-index no-input no-proxy-env no-python-version-warning no-require-hashes no-verify
            only-binary= only-deps only-final= pre prefer-binary progress-bar= proxy= python= q:quiet
            refresh-package= require-hashes require-virtualenv r:requirement= requirements-from-script=
            resume-retries= retries= src= timeout= trusted-host= uploaded-prior-to= use-deprecated=
            use-feature= use-pep517 v:verbose w:wheel-dir=
            """,
        'hash': """
            a:algorithm= cache-dir= cert= client-cert= debug disable-pip-version-check exists-action= h:help
            isolated keyring-provider= log= no-cache-dir no-color no-input no-proxy-env
            no-python-version-warning proxy= python= q:quiet require-virtualenv resume-retries= retries=
            timeout= trusted-host= use-deprecated= use-feature= v:verbose
            """,
        'debug': """
            abi= cache-dir= cert= client-cert= debug disable-pip-version-check exists-action= h:help
            implementation= isolated keyring-provider= log= no-cache-dir no-color no-input no-proxy-env
            no-python-version-warning platform= proxy= python= python-version= q:quiet require-virtualenv
            resume-retries= retries= timeout= trusted-host= use-deprecated= use-feature= v:verbose
            """,
        'lock': """
            all-releases= build-constraint= cache-dir= cert= check-build-dependencies client-cert=
            C:config-settings= c:constraint= debug disable-pip-version-check e:editable= exists-action=
            extra-index-url= f:find-links= group= h:help ignore-requires-python i:index-url= isolated
            keyring-provider= log= no-binary= no-build-isolation no-cache-dir no-clean no-color no-deps
            no-index no-input no-proxy-env no-python-version-warning no-require-hashes only-binary=
            only-deps only-final= o:output= pre prefer-binary progress-bar= proxy= python= q:quiet
            refresh-package= require-hashes require-virtualenv r:requirement= requirements-from-script=
            resume-retries= retries= src= timeout= trusted-host= uploaded-prior-to= use-deprecated=
            use-feature= use-pep517 v:verbose
            """,
        'completion': """
            b:bash cache-dir= cert= client-cert= debug disable-pip-version-check exists-action= f:fish
            h:help isolated keyring-provider= log= no-cache-dir no-color no-input no-proxy-env
            no-python-version-warning p:powershell proxy= python= q:quiet require-virtualenv resume-retries=
            retries= timeout= trusted-host= use-deprecated= use-feature= v:verbose z:zsh
            """,
        'search': """
            cache-dir= cert= client-cert= debug disable-pip-version-check exists-action= h:help i:index=
            isolated keyring-provider= log= no-cache-dir no-color no-input no-proxy-env
            no-python-version-warning proxy= python= q:quiet require-virtualenv resume-retries= retries=
            timeout= trusted-host= use-deprecated= use-feature= v:verbose
            """,
    },
}

_PIP_SOURCES = {'25.3': ('https://files.pythonhosted.org/packages/44/3c/d717024885424591d5376220b5e836c2d5293ce2011523c9de23ff7bf068/pip-25.3-py3-none-any.whl',
          'https://pypi.org/pypi/pip/25.3/json'),
 '26.3': ('https://files.pythonhosted.org/packages/07/25/ee8c38ae72d66b844ce8eb9711ba905dba21ca1a8a0c960057c41cd23337/pip-26.3-py3-none-any.whl',
          'https://pypi.org/pypi/pip/26.3/json')}
_PIP_ALIASES = {'25.3': {'cache': {'--default-timeout': '--timeout',
                    '--local-log': '--log',
                    '--log-file': '--log',
                    '--require-venv': '--require-virtualenv'},
          'check': {'--default-timeout': '--timeout',
                    '--local-log': '--log',
                    '--log-file': '--log',
                    '--require-venv': '--require-virtualenv'},
          'completion': {'--default-timeout': '--timeout',
                         '--local-log': '--log',
                         '--log-file': '--log',
                         '--require-venv': '--require-virtualenv'},
          'config': {'--default-timeout': '--timeout',
                     '--local-log': '--log',
                     '--log-file': '--log',
                     '--require-venv': '--require-virtualenv'},
          'debug': {'--default-timeout': '--timeout',
                    '--local-log': '--log',
                    '--log-file': '--log',
                    '--require-venv': '--require-virtualenv'},
          'download': {'--default-timeout': '--timeout',
                       '--destination-dir': '--dest',
                       '--destination-directory': '--dest',
                       '--local-log': '--log',
                       '--log-file': '--log',
                       '--no-dependencies': '--no-deps',
                       '--pypi-url': '--index-url',
                       '--require-venv': '--require-virtualenv',
                       '--source': '--src',
                       '--source-dir': '--src',
                       '--source-directory': '--src'},
          'freeze': {'--default-timeout': '--timeout',
                     '--local-log': '--log',
                     '--log-file': '--log',
                     '--require-venv': '--require-virtualenv'},
          'hash': {'--default-timeout': '--timeout',
                   '--local-log': '--log',
                   '--log-file': '--log',
                   '--require-venv': '--require-virtualenv'},
          'index': {'--default-timeout': '--timeout',
                    '--local-log': '--log',
                    '--log-file': '--log',
                    '--pypi-url': '--index-url',
                    '--require-venv': '--require-virtualenv'},
          'inspect': {'--default-timeout': '--timeout',
                      '--local-log': '--log',
                      '--log-file': '--log',
                      '--require-venv': '--require-virtualenv'},
          'install': {'--default-timeout': '--timeout',
                      '--local-log': '--log',
                      '--log-file': '--log',
                      '--no-dependencies': '--no-deps',
                      '--pypi-url': '--index-url',
                      '--require-venv': '--require-virtualenv',
                      '--source': '--src',
                      '--source-dir': '--src',
                      '--source-directory': '--src'},
          'list': {'--default-timeout': '--timeout',
                   '--local-log': '--log',
                   '--log-file': '--log',
                   '--pypi-url': '--index-url',
                   '--require-venv': '--require-virtualenv'},
          'lock': {'--default-timeout': '--timeout',
                   '--local-log': '--log',
                   '--log-file': '--log',
                   '--no-dependencies': '--no-deps',
                   '--pypi-url': '--index-url',
                   '--require-venv': '--require-virtualenv',
                   '--source': '--src',
                   '--source-dir': '--src',
                   '--source-directory': '--src'},
          'search': {'--default-timeout': '--timeout',
                     '--local-log': '--log',
                     '--log-file': '--log',
                     '--require-venv': '--require-virtualenv'},
          'show': {'--default-timeout': '--timeout',
                   '--local-log': '--log',
                   '--log-file': '--log',
                   '--require-venv': '--require-virtualenv'},
          'uninstall': {'--default-timeout': '--timeout',
                        '--local-log': '--log',
                        '--log-file': '--log',
                        '--require-venv': '--require-virtualenv'},
          'wheel': {'--default-timeout': '--timeout',
                    '--local-log': '--log',
                    '--log-file': '--log',
                    '--no-dependencies': '--no-deps',
                    '--pypi-url': '--index-url',
                    '--require-venv': '--require-virtualenv',
                    '--source': '--src',
                    '--source-dir': '--src',
                    '--source-directory': '--src'}},
 '26.3': {'cache': {'--default-timeout': '--timeout',
                    '--local-log': '--log',
                    '--log-file': '--log',
                    '--require-venv': '--require-virtualenv'},
          'check': {'--default-timeout': '--timeout',
                    '--local-log': '--log',
                    '--log-file': '--log',
                    '--require-venv': '--require-virtualenv'},
          'completion': {'--default-timeout': '--timeout',
                         '--local-log': '--log',
                         '--log-file': '--log',
                         '--require-venv': '--require-virtualenv'},
          'config': {'--default-timeout': '--timeout',
                     '--local-log': '--log',
                     '--log-file': '--log',
                     '--require-venv': '--require-virtualenv'},
          'debug': {'--default-timeout': '--timeout',
                    '--local-log': '--log',
                    '--log-file': '--log',
                    '--require-venv': '--require-virtualenv'},
          'download': {'--default-timeout': '--timeout',
                       '--destination-dir': '--dest',
                       '--destination-directory': '--dest',
                       '--local-log': '--log',
                       '--log-file': '--log',
                       '--no-dependencies': '--no-deps',
                       '--only-dependencies': '--only-deps',
                       '--pypi-url': '--index-url',
                       '--require-venv': '--require-virtualenv',
                       '--source': '--src',
                       '--source-dir': '--src',
                       '--source-directory': '--src'},
          'freeze': {'--default-timeout': '--timeout',
                     '--local-log': '--log',
                     '--log-file': '--log',
                     '--require-venv': '--require-virtualenv'},
          'hash': {'--default-timeout': '--timeout',
                   '--local-log': '--log',
                   '--log-file': '--log',
                   '--require-venv': '--require-virtualenv'},
          'index': {'--default-timeout': '--timeout',
                    '--local-log': '--log',
                    '--log-file': '--log',
                    '--pypi-url': '--index-url',
                    '--require-venv': '--require-virtualenv'},
          'inspect': {'--default-timeout': '--timeout',
                      '--local-log': '--log',
                      '--log-file': '--log',
                      '--require-venv': '--require-virtualenv'},
          'install': {'--default-timeout': '--timeout',
                      '--local-log': '--log',
                      '--log-file': '--log',
                      '--no-dependencies': '--no-deps',
                      '--only-dependencies': '--only-deps',
                      '--pypi-url': '--index-url',
                      '--require-venv': '--require-virtualenv',
                      '--source': '--src',
                      '--source-dir': '--src',
                      '--source-directory': '--src'},
          'list': {'--default-timeout': '--timeout',
                   '--local-log': '--log',
                   '--log-file': '--log',
                   '--pypi-url': '--index-url',
                   '--require-venv': '--require-virtualenv'},
          'lock': {'--default-timeout': '--timeout',
                   '--local-log': '--log',
                   '--log-file': '--log',
                   '--no-dependencies': '--no-deps',
                   '--only-dependencies': '--only-deps',
                   '--pypi-url': '--index-url',
                   '--require-venv': '--require-virtualenv',
                   '--source': '--src',
                   '--source-dir': '--src',
                   '--source-directory': '--src'},
          'search': {'--default-timeout': '--timeout',
                     '--local-log': '--log',
                     '--log-file': '--log',
                     '--require-venv': '--require-virtualenv'},
          'show': {'--default-timeout': '--timeout',
                   '--local-log': '--log',
                   '--log-file': '--log',
                   '--require-venv': '--require-virtualenv'},
          'uninstall': {'--default-timeout': '--timeout',
                        '--local-log': '--log',
                        '--log-file': '--log',
                        '--require-venv': '--require-virtualenv'},
          'wheel': {'--default-timeout': '--timeout',
                    '--local-log': '--log',
                    '--log-file': '--log',
                    '--no-dependencies': '--no-deps',
                    '--only-dependencies': '--only-deps',
                    '--pypi-url': '--index-url',
                    '--require-venv': '--require-virtualenv',
                    '--source': '--src',
                    '--source-dir': '--src',
                    '--source-directory': '--src'}}}
PIP_GLOBALS = {'pip-25.3': 'cache-dir= cert= client-cert= debug disable-pip-version-check exists-action= '
             'isolated keyring-provider= log= no-cache-dir no-color no-input '
             'no-python-version-warning proxy= q:quiet require-virtualenv resume-retries= retries= '
             'timeout= trusted-host= use-deprecated= use-feature= v:verbose',
 'pip-26.3': 'cache-dir= cert= client-cert= debug disable-pip-version-check exists-action= '
             'isolated keyring-provider= log= no-cache-dir no-color no-input no-proxy-env '
             'no-python-version-warning proxy= q:quiet require-virtualenv resume-retries= retries= '
             'timeout= trusted-host= use-deprecated= use-feature= v:verbose'}
# Independently re-captured pip 26.3.1 from its SHA-verified wheel: all 17
# native command registrations, aliases and global option shapes matched 26.3.
# Retain a separate exact version and source identity, not a version range.
_PIP_OPTIONS['26.3.1'] = dict(_PIP_OPTIONS['26.3'])
_PIP_ALIASES['26.3.1'] = {name: dict(aliases) for name, aliases in _PIP_ALIASES['26.3'].items()}
_PIP_SOURCES['26.3.1'] = (
    'https://files.pythonhosted.org/packages/81/58/267b69da183283de67d6f1567dca30b7725f556a5a96451a096e426097e4/pip-26.3.1-py3-none-any.whl',
    'https://pypi.org/pypi/pip/26.3.1/json',
)
PIP_GLOBALS['pip-26.3.1'] = PIP_GLOBALS['pip-26.3']
_PREFIXES = ['pip', 'pip3', 'python -m pip', 'python3 -m pip', 'py -m pip']

PIP_PRESETS = {
    "pip-"+version: {
        "commands": {f"{prefix} {command}": options for command,options in rows.items() for prefix in _PREFIXES},
        "sources": {f"{prefix} {command}": _PIP_SOURCES[version] for command in rows for prefix in _PREFIXES},
        "aliases": {f"{prefix} {command}": _PIP_ALIASES[version][command] for command in rows for prefix in _PREFIXES},
    } for version,rows in _PIP_OPTIONS.items()
}

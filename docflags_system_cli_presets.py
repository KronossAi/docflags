"""Exact observed Bash and dpkg help schemas."""

SYSTEM_CLI_PRESETS = {'bash-5.2.37': {'commands': {'.': 'help',
                              'cd': 'help -@ -L -P -e',
                              'command': 'help -V -p -v',
                              'export': 'help -f -n -p',
                              'hash': 'help -d -l -p= -r -t',
                              'pwd': 'help -L -P',
                              'read': 'help -N= -a= -d= -e -i= -n= -p= -r -s -t= -u=',
                              'source': 'help',
                              'type': 'help -P -a -f -p -t',
                              'unset': 'help -f -n -v'},
                 'conditional_options': {'cd': {'-@': 'Extended attributes depend on the platform '
                                                      'and filesystem.'}},
                 'sources': {'.': ('https://manpages.debian.org/trixie/bash/bash.1.en.html',),
                             'cd': ('https://manpages.debian.org/trixie/bash/bash.1.en.html',),
                             'command': ('https://manpages.debian.org/trixie/bash/bash.1.en.html',),
                             'export': ('https://manpages.debian.org/trixie/bash/bash.1.en.html',),
                             'hash': ('https://manpages.debian.org/trixie/bash/bash.1.en.html',),
                             'pwd': ('https://manpages.debian.org/trixie/bash/bash.1.en.html',),
                             'read': ('https://manpages.debian.org/trixie/bash/bash.1.en.html',),
                             'source': ('https://manpages.debian.org/trixie/bash/bash.1.en.html',),
                             'type': ('https://manpages.debian.org/trixie/bash/bash.1.en.html',),
                             'unset': ('https://manpages.debian.org/trixie/bash/bash.1.en.html',)}},
 'dpkg-1.22.22': {'aliases': {'dpkg': {'--dry-run': '--simulate',
                                       '--no-act': '--simulate',
                                       '-?': '--help',
                                       '-A': '--record-avail',
                                       '-B': '--auto-deconfigure',
                                       '-C': '--audit',
                                       '-D': '--debug',
                                       '-E': '--skip-same-version',
                                       '-G': '--refuse-downgrade',
                                       '-L': '--listfiles',
                                       '-O': '--selected-only',
                                       '-P': '--purge',
                                       '-R': '--recursive',
                                       '-S': '--search',
                                       '-V': '--verify',
                                       '-a': '--pending',
                                       '-i': '--install',
                                       '-l': '--list',
                                       '-p': '--print-avail',
                                       '-r': '--remove',
                                       '-s': '--status'},
                              'dpkg-deb': {'-?': '--help',
                                           '-D': '--debug',
                                           '-I': '--info',
                                           '-R': '--raw-extract',
                                           '-S': '--compression-strategy',
                                           '-W': '--show',
                                           '-X': '--vextract',
                                           '-Z': '--compression',
                                           '-b': '--build',
                                           '-c': '--contents',
                                           '-e': '--control',
                                           '-f': '--field',
                                           '-v': '--verbose',
                                           '-x': '--extract',
                                           '-z': '--compression-level'},
                              'dpkg-query': {'-?': '--help',
                                             '-L': '--listfiles',
                                             '-S': '--search',
                                             '-W': '--show',
                                             '-c': '--control-path',
                                             '-f': '--showformat',
                                             '-l': '--list',
                                             '-p': '--print-avail',
                                             '-s': '--status'}},
                  'commands': {'dpkg': 'abort-after= add-architecture admindir= assert-help '
                                       'assert-long-filenames assert-multi-arch '
                                       'assert-multi-conrep assert-protected-field '
                                       'assert-support-predepends assert-versioned-provides '
                                       'assert-working-epoch audit auto-deconfigure build '
                                       'clear-avail clear-selections compare-versions configure '
                                       'contents control ctrl-tarfile debug= dry-run extract field '
                                       'force-all force-architecture force-bad-path '
                                       'force-bad-verify force-bad-version force-breaks '
                                       'force-confask force-confdef force-configure-any '
                                       'force-conflicts force-confmiss force-confnew force-confold '
                                       'force-depends force-depends-version force-downgrade '
                                       'force-help force-hold force-not-root force-overwrite '
                                       'force-overwrite-dir force-overwrite-diverted '
                                       'force-remove-essential force-remove-protected '
                                       'force-remove-reinstreq force-script-chrootless '
                                       'force-security-mac force-statoverride-add '
                                       'force-statoverride-remove force-unsafe-io '
                                       'forget-old-unavail fsys-tarfile get-selections help '
                                       'ignore-depends= info install instdir= list listfiles log= '
                                       'merge-avail no-act no-debsig no-force-all '
                                       'no-force-architecture no-force-bad-path '
                                       'no-force-bad-verify no-force-bad-version no-force-breaks '
                                       'no-force-confask no-force-confdef no-force-configure-any '
                                       'no-force-conflicts no-force-confmiss no-force-confnew '
                                       'no-force-confold no-force-depends no-force-depends-version '
                                       'no-force-downgrade no-force-hold no-force-not-root '
                                       'no-force-overwrite no-force-overwrite-dir '
                                       'no-force-overwrite-diverted no-force-remove-essential '
                                       'no-force-remove-protected no-force-remove-reinstreq '
                                       'no-force-script-chrootless no-force-security-mac '
                                       'no-force-statoverride-add no-force-statoverride-remove '
                                       'no-force-unsafe-io no-pager no-triggers path-exclude= '
                                       'path-include= pending post-invoke= pre-invoke= '
                                       'predep-package print-architecture print-avail '
                                       'print-foreign-architectures purge record-avail recursive '
                                       'refuse-all refuse-architecture refuse-bad-path '
                                       'refuse-bad-verify refuse-bad-version refuse-breaks '
                                       'refuse-confask refuse-confdef refuse-configure-any '
                                       'refuse-conflicts refuse-confmiss refuse-confnew '
                                       'refuse-confold refuse-depends refuse-depends-version '
                                       'refuse-downgrade refuse-hold refuse-not-root '
                                       'refuse-overwrite refuse-overwrite-dir '
                                       'refuse-overwrite-diverted refuse-remove-essential '
                                       'refuse-remove-protected refuse-remove-reinstreq '
                                       'refuse-script-chrootless refuse-security-mac '
                                       'refuse-statoverride-add refuse-statoverride-remove '
                                       'refuse-unsafe-io remove remove-architecture robot root= '
                                       'search selected-only set-selections simulate '
                                       'skip-same-version status status-fd= status-logger= '
                                       'triggers triggers-only unpack update-avail '
                                       'validate-archname validate-pkgname validate-trigname '
                                       'validate-version verify verify-format= version vextract '
                                       'yet-to-unpack -? -A -B -C -D= -E -G -I -L -O -P -R -S -V '
                                       '-X -a -b -c -e -f -i -l -p -r -s -x',
                               'dpkg-deb': 'build compression= compression-level= '
                                           'compression-strategy= contents control ctrl-tarfile '
                                           'deb-format= debug extract field fsys-tarfile help info '
                                           'no-check no-uniform-compression nocheck raw-extract '
                                           'root-owner-group show showformat= threads-max= '
                                           'uniform-compression verbose version vextract -? -D -I '
                                           '-R -S= -W -X -Z= -b -c -e -f -v -x -z=',
                               'dpkg-query': 'admindir= control-list control-path control-show '
                                             'help list listfiles load-avail no-pager print-avail '
                                             'root= search show showformat= status version -? -L '
                                             '-S -W -c -f= -l -p -s'},
                  'conditional_options': {'dpkg': {'--build': 'Action delegates to dpkg-deb or '
                                                              'dpkg-query; downstream parser not '
                                                              'inferred.',
                                                   '--contents': 'Action delegates to dpkg-deb or '
                                                                 'dpkg-query; downstream parser '
                                                                 'not inferred.',
                                                   '--control': 'Action delegates to dpkg-deb or '
                                                                'dpkg-query; downstream parser not '
                                                                'inferred.',
                                                   '--ctrl-tarfile': 'Action delegates to dpkg-deb '
                                                                     'or dpkg-query; downstream '
                                                                     'parser not inferred.',
                                                   '--extract': 'Action delegates to dpkg-deb or '
                                                                'dpkg-query; downstream parser not '
                                                                'inferred.',
                                                   '--field': 'Action delegates to dpkg-deb or '
                                                              'dpkg-query; downstream parser not '
                                                              'inferred.',
                                                   '--fsys-tarfile': 'Action delegates to dpkg-deb '
                                                                     'or dpkg-query; downstream '
                                                                     'parser not inferred.',
                                                   '--info': 'Action delegates to dpkg-deb or '
                                                             'dpkg-query; downstream parser not '
                                                             'inferred.',
                                                   '--list': 'Action delegates to dpkg-deb or '
                                                             'dpkg-query; downstream parser not '
                                                             'inferred.',
                                                   '--listfiles': 'Action delegates to dpkg-deb or '
                                                                  'dpkg-query; downstream parser '
                                                                  'not inferred.',
                                                   '--print-avail': 'Action delegates to dpkg-deb '
                                                                    'or dpkg-query; downstream '
                                                                    'parser not inferred.',
                                                   '--search': 'Action delegates to dpkg-deb or '
                                                               'dpkg-query; downstream parser not '
                                                               'inferred.',
                                                   '--status': 'Action delegates to dpkg-deb or '
                                                               'dpkg-query; downstream parser not '
                                                               'inferred.',
                                                   '--vextract': 'Action delegates to dpkg-deb or '
                                                                 'dpkg-query; downstream parser '
                                                                 'not inferred.',
                                                   '-I': 'Action delegates to dpkg-deb or '
                                                         'dpkg-query; downstream parser not '
                                                         'inferred.',
                                                   '-L': 'Action delegates to dpkg-deb or '
                                                         'dpkg-query; downstream parser not '
                                                         'inferred.',
                                                   '-S': 'Action delegates to dpkg-deb or '
                                                         'dpkg-query; downstream parser not '
                                                         'inferred.',
                                                   '-X': 'Action delegates to dpkg-deb or '
                                                         'dpkg-query; downstream parser not '
                                                         'inferred.',
                                                   '-b': 'Action delegates to dpkg-deb or '
                                                         'dpkg-query; downstream parser not '
                                                         'inferred.',
                                                   '-c': 'Action delegates to dpkg-deb or '
                                                         'dpkg-query; downstream parser not '
                                                         'inferred.',
                                                   '-e': 'Action delegates to dpkg-deb or '
                                                         'dpkg-query; downstream parser not '
                                                         'inferred.',
                                                   '-f': 'Action delegates to dpkg-deb or '
                                                         'dpkg-query; downstream parser not '
                                                         'inferred.',
                                                   '-l': 'Action delegates to dpkg-deb or '
                                                         'dpkg-query; downstream parser not '
                                                         'inferred.',
                                                   '-p': 'Action delegates to dpkg-deb or '
                                                         'dpkg-query; downstream parser not '
                                                         'inferred.',
                                                   '-s': 'Action delegates to dpkg-deb or '
                                                         'dpkg-query; downstream parser not '
                                                         'inferred.',
                                                   '-x': 'Action delegates to dpkg-deb or '
                                                         'dpkg-query; downstream parser not '
                                                         'inferred.'}},
                  'sources': {'dpkg': ('https://manpages.debian.org/trixie/dpkg/dpkg.1.en.html',),
                              'dpkg-deb': ('https://manpages.debian.org/trixie/dpkg/dpkg-deb.1.en.html',),
                              'dpkg-query': ('https://manpages.debian.org/trixie/dpkg/dpkg-query.1.en.html',)}}}

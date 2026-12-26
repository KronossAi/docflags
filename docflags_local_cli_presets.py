"""Exact observed local CLI help; see capture_local_cli_catalogs.py."""

LOCAL_CLI_PRESETS = {'procps-4.0.4': {'aliases': {'sysctl': {'-A': '--all',
                                         '-N': '--names',
                                         '-V': '--version',
                                         '-X': '--all',
                                         '-a': '--all',
                                         '-b': '--binary',
                                         '-d': '--help',
                                         '-e': '--ignore',
                                         '-f': '--load',
                                         '-h': '--help',
                                         '-n': '--values',
                                         '-p': '--load',
                                         '-q': '--quiet',
                                         '-r': '--pattern',
                                         '-w': '--write'}},
                  'commands': {'sysctl': 'all binary deprecated dry-run help ignore load names '
                                         'pattern= quiet system values version write -A -N -V -X '
                                         '-a -b -d -e -f -h -n -o -p -q -r= -w -x'},
                  'conditional_options': {'sysctl': {'--load': 'Configuration loader has separate '
                                                               'optional file operands; do not '
                                                               'infer their interpretation.',
                                                     '--system': 'Configuration loader has '
                                                                 'separate optional file operands; '
                                                                 'do not infer their '
                                                                 'interpretation.',
                                                     '-f': 'Configuration loader has separate '
                                                           'optional file operands; do not infer '
                                                           'their interpretation.',
                                                     '-p': 'Configuration loader has separate '
                                                           'optional file operands; do not infer '
                                                           'their interpretation.'}},
                  'sources': {'sysctl': ('https://gitlab.com/procps-ng/procps/-/blob/v4.0.4/src/sysctl.c',)}},
 'python-3.13.5': {'aliases': {'python3 -m venv': {'-h': '--help'},
                               'python3.13 -m venv': {'-h': '--help'}},
                   'commands': {'python3 -m venv': 'clear copies help prompt= symlinks '
                                                   'system-site-packages upgrade upgrade-deps '
                                                   'without-pip without-scm-ignore-files -h',
                                'python3.13 -m venv': 'clear copies help prompt= symlinks '
                                                      'system-site-packages upgrade upgrade-deps '
                                                      'without-pip without-scm-ignore-files -h'},
                   'sources': {'python3 -m venv': ('https://github.com/python/cpython/blob/v3.13.5/Lib/venv/__init__.py',),
                               'python3.13 -m venv': ('https://github.com/python/cpython/blob/v3.13.5/Lib/venv/__init__.py',)}}}

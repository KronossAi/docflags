"""Git 2.56.1 advanced callback and bisect scopes."""

GIT_ADVANCED_PRESET = {'aliases': {'git bisect': {'-h': '--help'},
             'git bisect run': {},
             'git bisect start': {},
             'git bisect terms': {},
             'git update-index': {'-g': '--again', '-h': '--help'}},
 'commands': {'git bisect': 'help help-all',
              'git bisect run': 'reset-when-found',
              'git bisect start': 'first-parent no-checkout reset-when-found term-bad= term-good= term-new= '
                                  'term-old=',
              'git bisect terms': 'term-bad term-good term-new term-old',
              'git update-index': 'add again assume-unchanged cacheinfo= chmod= clear-resolve-undo '
                                  'force-remove force-untracked-cache force-write-index fsmonitor '
                                  'fsmonitor-valid help help-all ignore-missing ignore-skip-worktree-entries '
                                  'ignore-submodules index-info index-version= info-only no-add '
                                  'no-assume-unchanged no-force-remove no-force-untracked-cache '
                                  'no-force-write-index no-fsmonitor no-fsmonitor-valid no-ignore-missing '
                                  'no-ignore-skip-worktree-entries no-ignore-submodules no-index-version '
                                  'no-info-only no-remove no-replace no-show-index-version no-skip-worktree '
                                  'no-split-index no-test-untracked-cache no-unmerged no-untracked-cache '
                                  'no-verbose really-refresh refresh remove replace show-index-version '
                                  'skip-worktree split-index stdin test-untracked-cache unmerged unresolve '
                                  'untracked-cache verbose -q -z'},
 'sources': {'git bisect': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/bisect.c',
                            'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-bisect.adoc'),
             'git bisect run': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/bisect.c',
                                'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-bisect.adoc'),
             'git bisect start': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/bisect.c',
                                  'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-bisect.adoc'),
             'git bisect terms': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/bisect.c',
                                  'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-bisect.adoc'),
             'git update-index': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/update-index.c',
                                  'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-update-index.adoc')}}

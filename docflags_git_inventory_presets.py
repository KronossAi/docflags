"""Git 2.56.1 verified additional advertised command scopes."""

GIT_INVENTORY_PRESET = {'aliases': {'git column': {'-h': '--help'},
             'git credential-cache': {'-h': '--help'},
             'git credential-store': {'-h': '--help'},
             'git for-each-repo': {'-h': '--help'},
             'git history drop': {'-h': '--help', '-n': '--dry-run'},
             'git history fixup': {'-h': '--help', '-n': '--dry-run'},
             'git history reword': {'-h': '--help', '-n': '--dry-run'},
             'git history split': {'-h': '--help', '-n': '--dry-run'},
             'git hook list': {'-h': '--help'},
             'git hook run': {'-h': '--help', '-j': '--jobs'},
             'git pack-objects': {'-h': '--help', '-q': '--quiet'},
             'git range-diff': {'-B': '--break-rewrites',
                                '-C': '--find-copies',
                                '-D': '--irreversible-delete',
                                '-I': '--ignore-matching-lines',
                                '-M': '--find-renames',
                                '-U': '--unified',
                                '-W': '--function-context',
                                '-X': '--dirstat',
                                '-a': '--text',
                                '-b': '--ignore-space-change',
                                '-h': '--help',
                                '-p': '--patch',
                                '-s': '--no-patch',
                                '-w': '--ignore-all-space'},
             'git read-tree': {'-h': '--help', '-n': '--dry-run', '-q': '--quiet', '-v': '--verbose'},
             'git repo info': {'-h': '--help'},
             'git repo structure': {'-h': '--help'},
             'git rerere': {'-h': '--help'},
             'git send-pack': {'-f': '--force',
                               '-h': '--help',
                               '-n': '--dry-run',
                               '-q': '--quiet',
                               '-v': '--verbose'},
             'git show-branch': {'-a': '--all', '-g': '--reflog', '-h': '--help', '-r': '--remotes'},
             'git stripspace': {'-c': '--comment-lines', '-h': '--help', '-s': '--strip-comments'},
             'git update-server-info': {'-f': '--force', '-h': '--help'},
             'git url-parse': {'-c': '--component', '-h': '--help'},
             'git version': {'-h': '--help'}},
 'commands': {'git column': 'command= help help-all indent= mode nl= no-command no-indent no-mode no-nl '
                            'no-padding no-width padding= raw-mode= width=',
              'git credential-cache': 'help help-all no-socket no-timeout socket= timeout=',
              'git credential-store': 'file= help help-all no-file',
              'git for-each-repo': 'config= help help-all keep-going no-config no-keep-going',
              'git history drop': 'dry-run empty= help help-all no-dry-run update-refs=',
              'git history fixup': 'dry-run empty= help help-all no-dry-run no-reedit-message reedit-message '
                                   'update-refs=',
              'git history reword': 'dry-run help help-all no-dry-run update-refs=',
              'git history split': 'dry-run help help-all no-dry-run update-refs=',
              'git hook list': 'allow-unknown-hook-name help help-all no-allow-unknown-hook-name '
                               'no-show-scope show-scope -z',
              'git hook run': 'allow-unknown-hook-name help help-all ignore-missing jobs= '
                              'no-allow-unknown-hook-name no-ignore-missing no-jobs no-to-stdin to-stdin=',
              'git pack-objects': 'all all-progress all-progress-implied compression= cruft cruft-expiration '
                                  'delta-base-offset delta-islands depth= exclude-promisor-objects '
                                  'exclude-promisor-objects-best-effort filter= help help-all '
                                  'honor-pack-keep include-tag incremental index-version= indexed-objects '
                                  'keep-pack= keep-true-parents keep-unreachable local max-pack-size= '
                                  'missing= name-hash-version= no-all-progress no-all-progress-implied '
                                  'no-compression no-cruft no-cruft-expiration no-delta-base-offset '
                                  'no-delta-islands no-depth no-exclude-promisor-objects '
                                  'no-exclude-promisor-objects-best-effort no-filter no-honor-pack-keep '
                                  'no-include-tag no-incremental no-keep-pack no-keep-true-parents '
                                  'no-keep-unreachable no-local no-name-hash-version no-non-empty '
                                  'no-pack-loose-unreachable no-path-walk no-progress no-quiet '
                                  'no-reuse-delta no-reuse-object no-revs no-shallow no-sparse '
                                  'no-stdin-packs no-stdout no-thin no-threads no-unpack-unreachable '
                                  'no-uri-protocol no-use-bitmap-index no-window no-write-bitmap-index '
                                  'no-write-bitmap-index-quiet non-empty pack-loose-unreachable path-walk '
                                  'progress quiet reflog reuse-delta reuse-object revs shallow sparse '
                                  'stdin-packs stdout thin threads= unpack-unreachable unpacked '
                                  'uri-protocol= use-bitmap-index window= window-memory= write-bitmap-index '
                                  'write-bitmap-index-quiet',
              'git range-diff': 'abbrev anchored= binary break-rewrites check color color-moved '
                                'color-moved-ws= color-words compact-summary creation-factor= cumulative '
                                'default-prefix diff-algorithm= diff-filter= diff-merges= dirstat '
                                'dirstat-by-file dst-prefix= dual-color exit-code ext-diff find-copies '
                                'find-copies-harder find-object= find-renames follow full-index '
                                'function-context help help-all histogram ignore-all-space '
                                'ignore-blank-lines ignore-cr-at-eol ignore-matching-lines= '
                                'ignore-space-at-eol ignore-space-change ignore-submodules indent-heuristic '
                                'inter-hunk-context= irreversible-delete ita-invisible-in-index '
                                'ita-visible-in-index left-only line-prefix= max-depth= max-memory= minimal '
                                'name-only name-status no-abbrev no-color no-color-moved no-color-moved-ws '
                                'no-compact-summary no-creation-factor no-diff-merges no-dual-color '
                                'no-exit-code no-ext-diff no-find-copies-harder no-follow no-full-index '
                                'no-function-context no-indent-heuristic no-left-only no-max-memory no-notes '
                                'no-patch no-prefix no-quiet no-relative no-remerge-diff no-rename-empty '
                                'no-renames no-right-only no-text no-textconv notes numstat output= '
                                'output-indicator-context= output-indicator-new= output-indicator-old= patch '
                                'patch-with-raw patch-with-stat patience pickaxe-all pickaxe-regex quiet raw '
                                'relative remerge-diff rename-empty right-only rotate-to= shortstat skip-to= '
                                'src-prefix= stat stat-count= stat-graph-width= stat-name-width= stat-width= '
                                'submodule summary text textconv unified word-diff word-diff-regex= '
                                'ws-error-highlight= -G= -O= -R -S= -l= -u -z',
              'git read-tree': 'aggressive debug-unpack dry-run empty exclude-per-directory= help help-all '
                               'index-output= no-aggressive no-debug-unpack no-dry-run no-empty no-quiet '
                               'no-recurse-submodules no-reset no-sparse-checkout no-super-prefix no-trivial '
                               'no-verbose prefix= quiet recurse-submodules reset sparse-checkout '
                               'super-prefix= trivial verbose -i -m -u',
              'git repo info': 'all format= help help-all keys no-all no-keys -z',
              'git repo structure': 'format= help help-all no-progress progress -z',
              'git rerere': 'help help-all no-rerere-autoupdate rerere-autoupdate',
              'git send-pack': 'all atomic dry-run exec= force force-if-includes force-with-lease help '
                               'help-all helper-status mirror no-all no-atomic no-dry-run no-exec no-force '
                               'no-force-if-includes no-force-with-lease no-helper-status no-mirror '
                               'no-progress no-push-option no-quiet no-receive-pack no-remote no-signed '
                               'no-stateless-rpc no-stdin no-thin no-verbose progress push-option= quiet '
                               'receive-pack= remote= signed stateless-rpc stdin thin verbose',
              'git show-branch': 'all color current date-order help help-all independent list merge-base '
                                 'more name no-all no-color no-current no-independent no-list no-merge-base '
                                 'no-more no-name no-remotes no-sha1-name no-sparse no-topics reflog remotes '
                                 'sha1-name sparse topics topo-order',
              'git stripspace': 'comment-lines help help-all strip-comments',
              'git update-server-info': 'force help help-all no-force',
              'git url-parse': 'component= help help-all no-component',
              'git version': 'build-options help help-all no-build-options'},
 'sources': {'git column': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/column.c',
                            'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
             'git credential-cache': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/credential-cache.c',
                                      'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
             'git credential-store': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/credential-store.c',
                                      'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
             'git for-each-repo': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/for-each-repo.c',
                                   'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
             'git history drop': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/history.c',
                                  'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
             'git history fixup': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/history.c',
                                   'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
             'git history reword': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/history.c',
                                    'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
             'git history split': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/history.c',
                                   'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
             'git hook list': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/hook.c',
                               'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
             'git hook run': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/hook.c',
                              'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
             'git pack-objects': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/pack-objects.c',
                                  'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
             'git range-diff': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/range-diff.c',
                                'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c',
                                'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/diff.c'),
             'git read-tree': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/read-tree.c',
                               'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
             'git repo info': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/repo.c',
                               'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
             'git repo structure': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/repo.c',
                                    'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
             'git rerere': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/rerere.c',
                            'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
             'git send-pack': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/send-pack.c',
                               'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
             'git show-branch': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/show-branch.c',
                                 'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
             'git stripspace': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/stripspace.c',
                                'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
             'git update-server-info': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/update-server-info.c',
                                        'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
             'git url-parse': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/url-parse.c',
                               'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
             'git version': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/help.c',
                             'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c')}}

GIT_INVENTORY_OPTIONAL_SHORTS = {'git range-diff': ['-B', '-C', '-M', '-U', '-X'], 'git show-branch': ['-g']}

"""Git 2.56.1 revision and stash forwarding scopes."""

GIT_FORWARD_PRESET = {'aliases': {'git reflog': {'-B': '--break-rewrites',
                            '-C': '--find-copies',
                            '-D': '--irreversible-delete',
                            '-E': '--extended-regexp',
                            '-F': '--fixed-strings',
                            '-I': '--ignore-matching-lines',
                            '-M': '--find-renames',
                            '-P': '--perl-regexp',
                            '-U': '--unified',
                            '-W': '--function-context',
                            '-X': '--dirstat',
                            '-a': '--text',
                            '-b': '--ignore-space-change',
                            '-g': '--walk-reflogs',
                            '-h': '--help',
                            '-i': '--regexp-ignore-case',
                            '-n': '--max-count',
                            '-p': '--patch',
                            '-q': '--quiet',
                            '-s': '--no-patch',
                            '-w': '--ignore-all-space'},
             'git reflog show': {'-B': '--break-rewrites',
                                 '-C': '--find-copies',
                                 '-D': '--irreversible-delete',
                                 '-E': '--extended-regexp',
                                 '-F': '--fixed-strings',
                                 '-I': '--ignore-matching-lines',
                                 '-M': '--find-renames',
                                 '-P': '--perl-regexp',
                                 '-U': '--unified',
                                 '-W': '--function-context',
                                 '-X': '--dirstat',
                                 '-a': '--text',
                                 '-b': '--ignore-space-change',
                                 '-g': '--walk-reflogs',
                                 '-h': '--help',
                                 '-i': '--regexp-ignore-case',
                                 '-n': '--max-count',
                                 '-p': '--patch',
                                 '-q': '--quiet',
                                 '-s': '--no-patch',
                                 '-w': '--ignore-all-space'},
             'git rev-list': {'-B': '--break-rewrites',
                              '-C': '--find-copies',
                              '-D': '--irreversible-delete',
                              '-E': '--extended-regexp',
                              '-F': '--fixed-strings',
                              '-I': '--ignore-matching-lines',
                              '-M': '--find-renames',
                              '-P': '--perl-regexp',
                              '-W': '--function-context',
                              '-a': '--text',
                              '-b': '--ignore-space-change',
                              '-g': '--walk-reflogs',
                              '-h': '--help',
                              '-i': '--regexp-ignore-case',
                              '-n': '--max-count',
                              '-s': '--no-patch',
                              '-w': '--ignore-all-space'},
             'git stash list': {'-B': '--break-rewrites',
                                '-C': '--find-copies',
                                '-D': '--irreversible-delete',
                                '-E': '--extended-regexp',
                                '-F': '--fixed-strings',
                                '-I': '--ignore-matching-lines',
                                '-M': '--find-renames',
                                '-P': '--perl-regexp',
                                '-U': '--unified',
                                '-W': '--function-context',
                                '-X': '--dirstat',
                                '-a': '--text',
                                '-b': '--ignore-space-change',
                                '-g': '--walk-reflogs',
                                '-h': '--help',
                                '-i': '--regexp-ignore-case',
                                '-n': '--max-count',
                                '-p': '--patch',
                                '-q': '--quiet',
                                '-s': '--no-patch',
                                '-w': '--ignore-all-space'},
             'git stash show': {'-B': '--break-rewrites',
                                '-C': '--find-copies',
                                '-D': '--irreversible-delete',
                                '-E': '--extended-regexp',
                                '-F': '--fixed-strings',
                                '-I': '--ignore-matching-lines',
                                '-M': '--find-renames',
                                '-P': '--perl-regexp',
                                '-U': '--unified',
                                '-W': '--function-context',
                                '-X': '--dirstat',
                                '-a': '--text',
                                '-b': '--ignore-space-change',
                                '-g': '--walk-reflogs',
                                '-h': '--help',
                                '-i': '--regexp-ignore-case',
                                '-n': '--max-count',
                                '-p': '--patch',
                                '-s': '--no-patch',
                                '-u': '--include-untracked',
                                '-w': '--ignore-all-space'}},
 'commands': {'git reflog': 'abbrev abbrev-commit after= all all-match alternate-refs always ancestry-path '
                            'anchored= author= author-date-order basic-regexp before= binary bisect boundary '
                            'branches break-rewrites cc check cherry cherry-mark cherry-pick children '
                            'clear-decorations color color-moved color-moved-ws= color-words '
                            'combined-all-paths committer= compact-summary count cumulative date= date-order '
                            'dd decorate decorate-refs= decorate-refs-exclude= default= default-prefix dense '
                            'diff-algorithm= diff-filter= diff-merges= dirstat dirstat-by-file do-walk '
                            'dst-prefix= encode-email-headers encoding= end-of-options exclude= '
                            'exclude-first-parent-only exclude-hidden= exit-code expand-tabs ext-diff '
                            'extended-regexp filter find-copies find-copies-harder find-object= find-renames '
                            'first-parent fixed-strings follow format full-diff full-history full-index '
                            'function-context glob= graph graph-indent graph-lane-limit grep= grep-reflog= '
                            'help help-all histogram i-still-use-this ignore-all-space ignore-blank-lines '
                            'ignore-cr-at-eol ignore-matching-lines= ignore-missing ignore-space-at-eol '
                            'ignore-space-change ignore-submodules in-commit-order indent-heuristic '
                            'indexed-objects inter-hunk-context= invert-grep irreversible-delete '
                            'ita-invisible-in-index ita-visible-in-index left-only left-right line-prefix= '
                            'log-size mailmap max-age= max-count= max-count-oldest max-depth= max-parents '
                            'maximal-only merge merges min-age= min-parents minimal name-only name-status '
                            'no-abbrev no-abbrev-commit no-color no-color-moved no-color-moved-ws '
                            'no-commit-id no-compact-summary no-decorate no-decorate-refs '
                            'no-decorate-refs-exclude no-diff-merges no-encode-email-headers no-exit-code '
                            'no-expand-tabs no-ext-diff no-filter no-find-copies-harder no-follow '
                            'no-full-index no-function-context no-graph no-graph-indent no-i-still-use-this '
                            'no-indent-heuristic no-kept-objects no-mailmap no-max-parents no-merges '
                            'no-min-parents no-notes no-patch no-prefix no-quiet no-relative no-rename-empty '
                            'no-renames no-show-signature no-source no-standard-notes no-text no-textconv '
                            'no-use-mailmap no-walk not notes numstat objects objects-edge '
                            'objects-edge-aggressive oneline output= output-indicator-context= '
                            'output-indicator-new= output-indicator-old= parents patch patch-with-raw '
                            'patch-with-stat patience perl-regexp pickaxe-all pickaxe-regex pretty quiet raw '
                            'reflog regexp-ignore-case relative relative-date remerge-diff remotes '
                            'remove-empty rename-empty reverse right-only root rotate-to= shortstat '
                            'show-linear-break show-notes show-notes-by-default show-pulls show-signature '
                            'simplify-by-decoration simplify-merges since= since-as-filter= single-worktree '
                            'skip= skip-to= source sparse src-prefix= standard-notes stat stat-count= '
                            'stat-graph-width= stat-name-width= stat-width= stdin submodule summary tags '
                            'text textconv topo-order unified unpacked until= use-mailmap verify-objects '
                            'walk-reflogs word-diff word-diff-regex= ws-error-highlight= -G= -L= -O= -R -S= '
                            '-c -l= -m -r -t -u -v -z',
              'git reflog show': 'abbrev abbrev-commit after= all all-match alternate-refs always '
                                 'ancestry-path anchored= author= author-date-order basic-regexp before= '
                                 'binary bisect boundary branches break-rewrites cc check cherry cherry-mark '
                                 'cherry-pick children clear-decorations color color-moved color-moved-ws= '
                                 'color-words combined-all-paths committer= compact-summary count cumulative '
                                 'date= date-order dd decorate decorate-refs= decorate-refs-exclude= '
                                 'default= default-prefix dense diff-algorithm= diff-filter= diff-merges= '
                                 'dirstat dirstat-by-file do-walk dst-prefix= encode-email-headers encoding= '
                                 'end-of-options exclude= exclude-first-parent-only exclude-hidden= '
                                 'exit-code expand-tabs ext-diff extended-regexp filter find-copies '
                                 'find-copies-harder find-object= find-renames first-parent fixed-strings '
                                 'follow format full-diff full-history full-index function-context glob= '
                                 'graph graph-indent graph-lane-limit grep= grep-reflog= help help-all '
                                 'histogram i-still-use-this ignore-all-space ignore-blank-lines '
                                 'ignore-cr-at-eol ignore-matching-lines= ignore-missing ignore-space-at-eol '
                                 'ignore-space-change ignore-submodules in-commit-order indent-heuristic '
                                 'indexed-objects inter-hunk-context= invert-grep irreversible-delete '
                                 'ita-invisible-in-index ita-visible-in-index left-only left-right '
                                 'line-prefix= log-size mailmap max-age= max-count= max-count-oldest '
                                 'max-depth= max-parents maximal-only merge merges min-age= min-parents '
                                 'minimal name-only name-status no-abbrev no-abbrev-commit no-color '
                                 'no-color-moved no-color-moved-ws no-commit-id no-compact-summary '
                                 'no-decorate no-decorate-refs no-decorate-refs-exclude no-diff-merges '
                                 'no-encode-email-headers no-exit-code no-expand-tabs no-ext-diff no-filter '
                                 'no-find-copies-harder no-follow no-full-index no-function-context no-graph '
                                 'no-graph-indent no-i-still-use-this no-indent-heuristic no-kept-objects '
                                 'no-mailmap no-max-parents no-merges no-min-parents no-notes no-patch '
                                 'no-prefix no-quiet no-relative no-rename-empty no-renames '
                                 'no-show-signature no-source no-standard-notes no-text no-textconv '
                                 'no-use-mailmap no-walk not notes numstat objects objects-edge '
                                 'objects-edge-aggressive oneline output= output-indicator-context= '
                                 'output-indicator-new= output-indicator-old= parents patch patch-with-raw '
                                 'patch-with-stat patience perl-regexp pickaxe-all pickaxe-regex pretty '
                                 'quiet raw reflog regexp-ignore-case relative relative-date remerge-diff '
                                 'remotes remove-empty rename-empty reverse right-only root rotate-to= '
                                 'shortstat show-linear-break show-notes show-notes-by-default show-pulls '
                                 'show-signature simplify-by-decoration simplify-merges since= '
                                 'since-as-filter= single-worktree skip= skip-to= source sparse src-prefix= '
                                 'standard-notes stat stat-count= stat-graph-width= stat-name-width= '
                                 'stat-width= stdin submodule summary tags text textconv topo-order unified '
                                 'unpacked until= use-mailmap verify-objects walk-reflogs word-diff '
                                 'word-diff-regex= ws-error-highlight= -G= -L= -O= -R -S= -c -l= -m -r -t -u '
                                 '-v -z',
              'git rev-list': 'abbrev abbrev-commit after= all all-match alternate-refs always ancestry-path '
                              'anchored= author= author-date-order basic-regexp before= bisect bisect-all '
                              'bisect-vars boundary branches break-rewrites cherry cherry-mark cherry-pick '
                              'children color color-moved color-moved-ws= color-words commit-header '
                              'committer= count date= date-order default= default-prefix dense '
                              'diff-algorithm= diff-merges= disk-usage do-walk dst-prefix= '
                              'encode-email-headers encoding= end-of-options exclude= '
                              'exclude-first-parent-only exclude-hidden= exclude-promisor-objects exit-code '
                              'expand-tabs ext-diff extended-regexp filter filter-print-omitted '
                              'filter-provided-objects find-copies find-copies-harder find-renames '
                              'first-parent fixed-strings format full-history full-index function-context '
                              'glob= graph graph-indent graph-lane-limit grep= grep-reflog= header help '
                              'help-all histogram ignore-all-space ignore-blank-lines ignore-cr-at-eol '
                              'ignore-matching-lines= ignore-missing ignore-space-at-eol ignore-space-change '
                              'ignore-submodules in-commit-order indent-heuristic indexed-objects '
                              'inter-hunk-context= invert-grep irreversible-delete ita-invisible-in-index '
                              'ita-visible-in-index left-only left-right line-prefix= log-size max-age= '
                              'max-count= max-count-oldest max-depth= max-parents maximal-only merge merges '
                              'min-age= min-parents minimal missing missing-only no-abbrev no-abbrev-commit '
                              'no-color no-color-moved no-color-moved-ws no-commit-header no-commit-id '
                              'no-compact-summary no-diff-merges no-encode-email-headers no-exit-code '
                              'no-expand-tabs no-ext-diff no-filter no-find-copies-harder no-follow '
                              'no-full-index no-function-context no-graph no-graph-indent '
                              'no-indent-heuristic no-kept-objects no-max-parents no-merges no-min-parents '
                              'no-notes no-object-names no-patch no-prefix no-quiet no-relative '
                              'no-rename-empty no-renames no-show-signature no-standard-notes no-text '
                              'no-textconv no-walk not object-names objects objects-edge '
                              'objects-edge-aggressive oneline output= output-indicator-context= '
                              'output-indicator-new= output-indicator-old= parents patience perl-regexp '
                              'pickaxe-all pickaxe-regex pretty progress quiet reflog regexp-ignore-case '
                              'relative relative-date remotes remove-empty rename-empty reverse right-only '
                              'root rotate-to= show-linear-break show-pulls show-signature '
                              'simplify-by-decoration simplify-merges since= since-as-filter= '
                              'single-worktree skip= skip-to= sparse src-prefix= standard-notes stdin '
                              'submodule tags test-bitmap text textconv timestamp topo-order unpacked until= '
                              'use-bitmap-index verify-objects walk-reflogs word-diff word-diff-regex= '
                              'ws-error-highlight= -O= -R -l= -m -v -z',
              'git stash list': 'abbrev abbrev-commit after= all all-match alternate-refs always '
                                'ancestry-path anchored= author= author-date-order basic-regexp before= '
                                'binary bisect boundary branches break-rewrites cc check cherry cherry-mark '
                                'cherry-pick children clear-decorations color color-moved color-moved-ws= '
                                'color-words combined-all-paths committer= compact-summary count cumulative '
                                'date= date-order dd decorate decorate-refs= decorate-refs-exclude= default= '
                                'default-prefix dense diff-algorithm= diff-filter= diff-merges= dirstat '
                                'dirstat-by-file do-walk dst-prefix= encode-email-headers encoding= '
                                'end-of-options exclude= exclude-first-parent-only exclude-hidden= exit-code '
                                'expand-tabs ext-diff extended-regexp filter find-copies find-copies-harder '
                                'find-object= find-renames first-parent fixed-strings follow format '
                                'full-diff full-history full-index function-context glob= graph graph-indent '
                                'graph-lane-limit grep= grep-reflog= help help-all histogram '
                                'i-still-use-this ignore-all-space ignore-blank-lines ignore-cr-at-eol '
                                'ignore-matching-lines= ignore-missing ignore-space-at-eol '
                                'ignore-space-change ignore-submodules in-commit-order indent-heuristic '
                                'indexed-objects inter-hunk-context= invert-grep irreversible-delete '
                                'ita-invisible-in-index ita-visible-in-index left-only left-right '
                                'line-prefix= log-size mailmap max-age= max-count= max-count-oldest '
                                'max-depth= max-parents maximal-only merge merges min-age= min-parents '
                                'minimal name-only name-status no-abbrev no-abbrev-commit no-color '
                                'no-color-moved no-color-moved-ws no-commit-id no-compact-summary '
                                'no-decorate no-decorate-refs no-decorate-refs-exclude no-diff-merges '
                                'no-encode-email-headers no-exit-code no-expand-tabs no-ext-diff no-filter '
                                'no-find-copies-harder no-follow no-full-index no-function-context no-graph '
                                'no-graph-indent no-i-still-use-this no-indent-heuristic no-kept-objects '
                                'no-mailmap no-max-parents no-merges no-min-parents no-notes no-patch '
                                'no-prefix no-quiet no-relative no-rename-empty no-renames no-show-signature '
                                'no-source no-standard-notes no-text no-textconv no-use-mailmap no-walk not '
                                'notes numstat objects objects-edge objects-edge-aggressive oneline output= '
                                'output-indicator-context= output-indicator-new= output-indicator-old= '
                                'parents patch patch-with-raw patch-with-stat patience perl-regexp '
                                'pickaxe-all pickaxe-regex pretty quiet raw reflog regexp-ignore-case '
                                'relative relative-date remerge-diff remotes remove-empty rename-empty '
                                'reverse right-only root rotate-to= shortstat show-linear-break show-notes '
                                'show-notes-by-default show-pulls show-signature simplify-by-decoration '
                                'simplify-merges since= since-as-filter= single-worktree skip= skip-to= '
                                'source sparse src-prefix= standard-notes stat stat-count= stat-graph-width= '
                                'stat-name-width= stat-width= stdin submodule summary tags text textconv '
                                'topo-order unified unpacked until= use-mailmap verify-objects walk-reflogs '
                                'word-diff word-diff-regex= ws-error-highlight= -G= -L= -O= -R -S= -c -l= -m '
                                '-r -t -u -v -z',
              'git stash show': 'abbrev abbrev-commit after all all-match alternate-refs always '
                                'ancestry-path anchored author author-date-order basic-regexp before binary '
                                'bisect boundary branches break-rewrites cc check cherry cherry-mark '
                                'cherry-pick children color color-moved color-moved-ws color-words '
                                'combined-all-paths committer compact-summary count cumulative date '
                                'date-order dd default-prefix dense diff-algorithm diff-filter diff-merges '
                                'dirstat dirstat-by-file do-walk dst-prefix encode-email-headers encoding '
                                'end-of-options exclude exclude-first-parent-only exclude-hidden exit-code '
                                'expand-tabs ext-diff extended-regexp filter find-copies find-copies-harder '
                                'find-object find-renames first-parent fixed-strings follow format full-diff '
                                'full-history full-index function-context glob graph graph-indent '
                                'graph-lane-limit grep grep-reflog help help-all histogram ignore-all-space '
                                'ignore-blank-lines ignore-cr-at-eol ignore-matching-lines ignore-missing '
                                'ignore-space-at-eol ignore-space-change ignore-submodules in-commit-order '
                                'include-untracked indent-heuristic indexed-objects inter-hunk-context '
                                'invert-grep irreversible-delete ita-invisible-in-index ita-visible-in-index '
                                'left-only left-right line-prefix log-size max-age max-count '
                                'max-count-oldest max-depth max-parents maximal-only merge merges min-age '
                                'min-parents minimal name-only name-status no-abbrev no-abbrev-commit '
                                'no-color no-color-moved no-color-moved-ws no-commit-id no-compact-summary '
                                'no-diff-merges no-encode-email-headers no-exit-code no-expand-tabs '
                                'no-ext-diff no-filter no-find-copies-harder no-follow no-full-index '
                                'no-function-context no-graph no-graph-indent no-include-untracked '
                                'no-indent-heuristic no-kept-objects no-max-parents no-merges no-min-parents '
                                'no-notes no-patch no-prefix no-quiet no-relative no-rename-empty no-renames '
                                'no-show-signature no-standard-notes no-text no-textconv no-walk not notes '
                                'numstat objects objects-edge objects-edge-aggressive oneline only-untracked '
                                'output output-indicator-context output-indicator-new output-indicator-old '
                                'parents patch patch-with-raw patch-with-stat patience perl-regexp '
                                'pickaxe-all pickaxe-regex pretty quiet raw reflog regexp-ignore-case '
                                'relative relative-date remerge-diff remotes remove-empty rename-empty '
                                'reverse right-only root rotate-to shortstat show-linear-break show-notes '
                                'show-notes-by-default show-pulls show-signature simplify-by-decoration '
                                'simplify-merges since since-as-filter single-worktree skip skip-to sparse '
                                'src-prefix standard-notes stat stat-count stat-graph-width stat-name-width '
                                'stat-width stdin submodule summary tags text textconv topo-order unified '
                                'unpacked until verify-objects walk-reflogs word-diff word-diff-regex '
                                'ws-error-highlight -G -O -R -S -c -l -m -r -t -v -z'},
 'sources': {'git reflog': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-reflog.adoc',
                            'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/reflog.c',
                            'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/revision.c',
                            'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/diff.c',
                            'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/log.c'),
             'git reflog show': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-reflog.adoc',
                                 'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/reflog.c',
                                 'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/revision.c',
                                 'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/diff.c',
                                 'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/log.c'),
             'git rev-list': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-rev-list.adoc',
                              'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/rev-list.c',
                              'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/revision.c',
                              'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/diff.c'),
             'git stash list': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-stash.adoc',
                                'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/stash.c',
                                'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/revision.c',
                                'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/diff.c',
                                'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/log.c'),
             'git stash show': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-stash.adoc',
                                'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/stash.c',
                                'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/revision.c',
                                'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/diff.c')}}

GIT_STASH_SHOW_ATTACHED_SHORTS = ['-B', '-C', '-G', '-I', '-M', '-O', '-S', '-U', '-X', '-l', '-n']

GIT_STASH_SHOW_REQUIRED_ATTACHED = ['--after',
 '--anchored',
 '--author',
 '--before',
 '--color-moved-ws',
 '--committer',
 '--date',
 '--diff-algorithm',
 '--diff-filter',
 '--diff-merges',
 '--dst-prefix',
 '--encoding',
 '--exclude',
 '--exclude-hidden',
 '--filter',
 '--find-object',
 '--format',
 '--glob',
 '--graph-lane-limit',
 '--grep',
 '--grep-reflog',
 '--ignore-matching-lines',
 '--inter-hunk-context',
 '--line-prefix',
 '--max-age',
 '--max-count',
 '--max-count-oldest',
 '--max-depth',
 '--max-parents',
 '--min-age',
 '--min-parents',
 '--output',
 '--output-indicator-context',
 '--output-indicator-new',
 '--output-indicator-old',
 '--rotate-to',
 '--since',
 '--since-as-filter',
 '--skip',
 '--skip-to',
 '--src-prefix',
 '--stat-count',
 '--stat-graph-width',
 '--stat-name-width',
 '--stat-width',
 '--until',
 '--word-diff-regex',
 '--ws-error-highlight',
 '-G',
 '-I',
 '-O',
 '-S',
 '-l',
 '-n']

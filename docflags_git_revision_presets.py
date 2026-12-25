"""Git 2.56.1 revision and diff option registries."""

GIT_REVISION_PRESET = {'aliases': {'git diff': {'-B': '--break-rewrites',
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
                          '-i': '--regexp-ignore-case',
                          '-n': '--max-count',
                          '-p': '--patch',
                          '-s': '--no-patch',
                          '-w': '--ignore-all-space'},
             'git log': {'-B': '--break-rewrites',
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
             'git show': {'-B': '--break-rewrites',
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
                          '-w': '--ignore-all-space'}},
 'commands': {'git diff': 'abbrev abbrev-commit after= all all-match alternate-refs always ancestry-path '
                          'anchored= author= author-date-order base basic-regexp before= binary bisect '
                          'boundary branches break-rewrites cached cc check cherry cherry-mark cherry-pick '
                          'children color color-moved color-moved-ws= color-words combined-all-paths '
                          'committer= compact-summary count cumulative date= date-order dd default= '
                          'default-prefix dense diff-algorithm= diff-filter= diff-merges= dirstat '
                          'dirstat-by-file do-walk dst-prefix= encode-email-headers encoding= end-of-options '
                          'exclude= exclude-first-parent-only exclude-hidden= exit-code expand-tabs ext-diff '
                          'extended-regexp filter find-copies find-copies-harder find-object= find-renames '
                          'first-parent fixed-strings follow format full-diff full-history full-index '
                          'function-context glob= graph graph-indent graph-lane-limit grep= grep-reflog= '
                          'help help-all histogram ignore-all-space ignore-blank-lines ignore-cr-at-eol '
                          'ignore-matching-lines= ignore-missing ignore-space-at-eol ignore-space-change '
                          'ignore-submodules in-commit-order indent-heuristic indexed-objects '
                          'inter-hunk-context= invert-grep irreversible-delete ita-invisible-in-index '
                          'ita-visible-in-index left-only left-right line-prefix= log-size max-age= '
                          'max-count= max-count-oldest max-depth= max-parents maximal-only merge merge-base '
                          'merges min-age= min-parents minimal name-only name-status no-abbrev '
                          'no-abbrev-commit no-color no-color-moved no-color-moved-ws no-commit-id '
                          'no-compact-summary no-diff-merges no-encode-email-headers no-exit-code '
                          'no-expand-tabs no-ext-diff no-filter no-find-copies-harder no-follow '
                          'no-full-index no-function-context no-graph no-graph-indent '
                          'no-ignore-matching-lines no-indent-heuristic no-index no-kept-objects '
                          'no-max-parents no-merges no-min-parents no-notes no-patch no-prefix no-quiet '
                          'no-relative no-rename-empty no-renames no-show-signature no-standard-notes '
                          'no-text no-textconv no-walk not notes numstat objects objects-edge '
                          'objects-edge-aggressive oneline ours output= output-indicator-context= '
                          'output-indicator-new= output-indicator-old= parents patch patch-with-raw '
                          'patch-with-stat patience perl-regexp pickaxe-all pickaxe-regex pretty quiet raw '
                          'reflog regexp-ignore-case relative relative-date remerge-diff remotes '
                          'remove-empty rename-empty reverse right-only root rotate-to= shortstat '
                          'show-linear-break show-notes show-notes-by-default show-pulls show-signature '
                          'simplify-by-decoration simplify-merges since= since-as-filter= single-worktree '
                          'skip= skip-to= sparse src-prefix= staged standard-notes stat stat-count= '
                          'stat-graph-width= stat-name-width= stat-width= stdin submodule summary tags text '
                          'textconv theirs topo-order unified unpacked until= verify-objects walk-reflogs '
                          'word-diff word-diff-regex= ws-error-highlight= -G= -O= -R -S= -c -h -l= -m -q -r '
                          '-t -u -v -z',
              'git log': 'abbrev abbrev-commit after= all all-match alternate-refs always ancestry-path '
                         'anchored= author= author-date-order basic-regexp before= binary bisect boundary '
                         'branches break-rewrites cc check cherry cherry-mark cherry-pick children '
                         'clear-decorations color color-moved color-moved-ws= color-words combined-all-paths '
                         'committer= compact-summary count cumulative date= date-order dd decorate '
                         'decorate-refs= decorate-refs-exclude= default= default-prefix dense '
                         'diff-algorithm= diff-filter= diff-merges= dirstat dirstat-by-file do-walk '
                         'dst-prefix= encode-email-headers encoding= end-of-options exclude= '
                         'exclude-first-parent-only exclude-hidden= exit-code expand-tabs ext-diff '
                         'extended-regexp filter find-copies find-copies-harder find-object= find-renames '
                         'first-parent fixed-strings follow format full-diff full-history full-index '
                         'function-context glob= graph graph-indent graph-lane-limit grep= grep-reflog= help '
                         'help-all histogram i-still-use-this ignore-all-space ignore-blank-lines '
                         'ignore-cr-at-eol ignore-matching-lines= ignore-missing ignore-space-at-eol '
                         'ignore-space-change ignore-submodules in-commit-order indent-heuristic '
                         'indexed-objects inter-hunk-context= invert-grep irreversible-delete '
                         'ita-invisible-in-index ita-visible-in-index left-only left-right line-prefix= '
                         'log-size mailmap max-age= max-count= max-count-oldest max-depth= max-parents '
                         'maximal-only merge merges min-age= min-parents minimal name-only name-status '
                         'no-abbrev no-abbrev-commit no-color no-color-moved no-color-moved-ws no-commit-id '
                         'no-compact-summary no-decorate no-decorate-refs no-decorate-refs-exclude '
                         'no-diff-merges no-encode-email-headers no-exit-code no-expand-tabs no-ext-diff '
                         'no-filter no-find-copies-harder no-follow no-full-index no-function-context '
                         'no-graph no-graph-indent no-i-still-use-this no-ignore-matching-lines '
                         'no-indent-heuristic no-kept-objects no-mailmap no-max-parents no-merges '
                         'no-min-parents no-notes no-patch no-prefix no-quiet no-relative no-rename-empty '
                         'no-renames no-show-signature no-source no-standard-notes no-text no-textconv '
                         'no-use-mailmap no-walk not notes numstat objects objects-edge '
                         'objects-edge-aggressive oneline output= output-indicator-context= '
                         'output-indicator-new= output-indicator-old= parents patch patch-with-raw '
                         'patch-with-stat patience perl-regexp pickaxe-all pickaxe-regex pretty quiet raw '
                         'reflog regexp-ignore-case relative relative-date remerge-diff remotes remove-empty '
                         'rename-empty reverse right-only root rotate-to= shortstat show-linear-break '
                         'show-notes show-notes-by-default show-pulls show-signature simplify-by-decoration '
                         'simplify-merges since= since-as-filter= single-worktree skip= skip-to= source '
                         'sparse src-prefix= standard-notes stat stat-count= stat-graph-width= '
                         'stat-name-width= stat-width= stdin submodule summary tags text textconv topo-order '
                         'unified unpacked until= use-mailmap verify-objects walk-reflogs word-diff '
                         'word-diff-regex= ws-error-highlight= -G= -L= -O= -R -S= -c -l= -m -r -t -u -v -z',
              'git show': 'abbrev abbrev-commit after= all all-match alternate-refs always ancestry-path '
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
                          'no-abbrev no-abbrev-commit no-color no-color-moved no-color-moved-ws no-commit-id '
                          'no-compact-summary no-decorate no-decorate-refs no-decorate-refs-exclude '
                          'no-diff-merges no-encode-email-headers no-exit-code no-expand-tabs no-ext-diff '
                          'no-filter no-find-copies-harder no-follow no-full-index no-function-context '
                          'no-graph no-graph-indent no-i-still-use-this no-ignore-matching-lines '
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
                          'stat-graph-width= stat-name-width= stat-width= stdin submodule summary tags text '
                          'textconv topo-order unified unpacked until= use-mailmap verify-objects '
                          'walk-reflogs word-diff word-diff-regex= ws-error-highlight= -G= -L= -O= -R -S= -c '
                          '-l= -m -r -t -u -v -z'},
 'sources': {'git diff': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-diff.adoc',
                          'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/revision.c',
                          'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/diff.c',
                          'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/diff-merges.c',
                          'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/diff.c'),
             'git log': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-log.adoc',
                         'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/revision.c',
                         'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/diff.c',
                         'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/diff-merges.c',
                         'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/log.c'),
             'git show': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-show.adoc',
                          'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/revision.c',
                          'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/diff.c',
                          'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/diff-merges.c',
                          'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/builtin/log.c')}}

GIT_REVISION_NO_INDEX = ['--abbrev',
 '--anchored',
 '--binary',
 '--break-rewrites',
 '--check',
 '--color',
 '--color-moved',
 '--color-moved-ws',
 '--color-words',
 '--compact-summary',
 '--cumulative',
 '--default-prefix',
 '--diff-algorithm',
 '--diff-filter',
 '--dirstat',
 '--dirstat-by-file',
 '--dst-prefix',
 '--end-of-options',
 '--exit-code',
 '--ext-diff',
 '--find-copies',
 '--find-copies-harder',
 '--find-object',
 '--find-renames',
 '--follow',
 '--full-index',
 '--function-context',
 '--help',
 '--help-all',
 '--histogram',
 '--ignore-all-space',
 '--ignore-blank-lines',
 '--ignore-cr-at-eol',
 '--ignore-matching-lines',
 '--ignore-space-at-eol',
 '--ignore-space-change',
 '--ignore-submodules',
 '--indent-heuristic',
 '--inter-hunk-context',
 '--irreversible-delete',
 '--ita-invisible-in-index',
 '--ita-visible-in-index',
 '--line-prefix',
 '--max-depth',
 '--minimal',
 '--name-only',
 '--name-status',
 '--no-abbrev',
 '--no-color',
 '--no-color-moved',
 '--no-color-moved-ws',
 '--no-compact-summary',
 '--no-exit-code',
 '--no-ext-diff',
 '--no-find-copies-harder',
 '--no-follow',
 '--no-full-index',
 '--no-function-context',
 '--no-ignore-matching-lines',
 '--no-indent-heuristic',
 '--no-index',
 '--no-patch',
 '--no-prefix',
 '--no-quiet',
 '--no-relative',
 '--no-rename-empty',
 '--no-renames',
 '--no-text',
 '--no-textconv',
 '--numstat',
 '--output',
 '--output-indicator-context',
 '--output-indicator-new',
 '--output-indicator-old',
 '--patch',
 '--patch-with-raw',
 '--patch-with-stat',
 '--patience',
 '--pickaxe-all',
 '--pickaxe-regex',
 '--quiet',
 '--raw',
 '--relative',
 '--rename-empty',
 '--rotate-to',
 '--shortstat',
 '--skip-to',
 '--src-prefix',
 '--stat',
 '--stat-count',
 '--stat-graph-width',
 '--stat-name-width',
 '--stat-width',
 '--submodule',
 '--summary',
 '--text',
 '--textconv',
 '--unified',
 '--word-diff',
 '--word-diff-regex',
 '--ws-error-highlight',
 '-B',
 '-C',
 '-D',
 '-G',
 '-I',
 '-M',
 '-O',
 '-R',
 '-S',
 '-U',
 '-W',
 '-X',
 '-a',
 '-b',
 '-h',
 '-l',
 '-p',
 '-s',
 '-u',
 '-w',
 '-z']

GIT_REVISION_SHORT_OPTIONAL = ['-B', '-C', '-M', '-U', '-X']

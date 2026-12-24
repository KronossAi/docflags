"""Git 2.56.1 option inventory from upstream --help-all and exact tagged docs."""

GIT_PRESETS = {'git-2.56.1': {'aliases': {'git add': {'-A': '--all',
                                        '-N': '--intent-to-add',
                                        '-U': '--unified',
                                        '-e': '--edit',
                                        '-f': '--force',
                                        '-h': '--help',
                                        '-i': '--interactive',
                                        '-n': '--dry-run',
                                        '-p': '--patch',
                                        '-u': '--update',
                                        '-v': '--verbose'},
                            'git am': {'-3': '--3way',
                                       '-S': '--gpg-sign',
                                       '-b': '--binary',
                                       '-c': '--scissors',
                                       '-h': '--help',
                                       '-i': '--interactive',
                                       '-k': '--keep',
                                       '-m': '--message-id',
                                       '-n': '--no-verify',
                                       '-q': '--quiet',
                                       '-r': '--resolved',
                                       '-s': '--signoff',
                                       '-u': '--utf8'},
                            'git archive': {'-h': '--help',
                                            '-l': '--list',
                                            '-o': '--output',
                                            '-v': '--verbose'},
                            'git branch': {'-a': '--all',
                                           '-c': '--copy',
                                           '-d': '--delete',
                                           '-f': '--force',
                                           '-h': '--help',
                                           '-i': '--ignore-case',
                                           '-l': '--list',
                                           '-m': '--move',
                                           '-q': '--quiet',
                                           '-r': '--remotes',
                                           '-t': '--track',
                                           '-u': '--set-upstream-to',
                                           '-v': '--verbose'},
                            'git checkout': {'-2': '--ours',
                                             '-3': '--theirs',
                                             '-U': '--unified',
                                             '-d': '--detach',
                                             '-f': '--force',
                                             '-h': '--help',
                                             '-m': '--merge',
                                             '-p': '--patch',
                                             '-q': '--quiet',
                                             '-t': '--track'},
                            'git cherry-pick': {'-S': '--gpg-sign',
                                                '-X': '--strategy-option',
                                                '-e': '--edit',
                                                '-h': '--help',
                                                '-m': '--mainline',
                                                '-n': '--no-commit',
                                                '-s': '--signoff'},
                            'git clean': {'-e': '--exclude',
                                          '-f': '--force',
                                          '-h': '--help',
                                          '-i': '--interactive',
                                          '-n': '--dry-run',
                                          '-q': '--quiet'},
                            'git clone': {'-4': '--ipv4',
                                          '-6': '--ipv6',
                                          '-b': '--branch',
                                          '-c': '--config',
                                          '-h': '--help',
                                          '-j': '--jobs',
                                          '-l': '--local',
                                          '-n': '--no-checkout',
                                          '-o': '--origin',
                                          '-q': '--quiet',
                                          '-s': '--shared',
                                          '-u': '--upload-pack',
                                          '-v': '--verbose'},
                            'git commit': {'-C': '--reuse-message',
                                           '-F': '--file',
                                           '-S': '--gpg-sign',
                                           '-U': '--unified',
                                           '-a': '--all',
                                           '-c': '--reedit-message',
                                           '-e': '--edit',
                                           '-h': '--help',
                                           '-i': '--include',
                                           '-m': '--message',
                                           '-n': '--no-verify',
                                           '-o': '--only',
                                           '-p': '--patch',
                                           '-q': '--quiet',
                                           '-s': '--signoff',
                                           '-t': '--template',
                                           '-u': '--untracked-files',
                                           '-v': '--verbose',
                                           '-z': '--null'},
                            'git describe': {'-h': '--help'},
                            'git fetch': {'-4': '--ipv4',
                                          '-6': '--ipv6',
                                          '-P': '--prune-tags',
                                          '-a': '--append',
                                          '-f': '--force',
                                          '-h': '--help',
                                          '-j': '--jobs',
                                          '-k': '--keep',
                                          '-m': '--multiple',
                                          '-o': '--server-option',
                                          '-p': '--prune',
                                          '-q': '--quiet',
                                          '-t': '--tags',
                                          '-u': '--update-head-ok',
                                          '-v': '--verbose'},
                            'git grep': {'-A': '--after-context',
                                         '-B': '--before-context',
                                         '-C': '--context',
                                         '-E': '--extended-regexp',
                                         '-F': '--fixed-strings',
                                         '-G': '--basic-regexp',
                                         '-L': '--files-without-match',
                                         '-O': '--open-files-in-pager',
                                         '-P': '--perl-regexp',
                                         '-W': '--function-context',
                                         '-a': '--text',
                                         '-c': '--count',
                                         '-i': '--ignore-case',
                                         '-l': '--files-with-matches',
                                         '-m': '--max-count',
                                         '-n': '--line-number',
                                         '-o': '--only-matching',
                                         '-p': '--show-function',
                                         '-q': '--quiet',
                                         '-r': '--recursive',
                                         '-v': '--invert-match',
                                         '-w': '--word-regexp',
                                         '-z': '--null'},
                            'git init': {'-b': '--initial-branch', '-h': '--help', '-q': '--quiet'},
                            'git merge': {'-F': '--file',
                                          '-S': '--gpg-sign',
                                          '-X': '--strategy-option',
                                          '-e': '--edit',
                                          '-h': '--help',
                                          '-m': '--message',
                                          '-q': '--quiet',
                                          '-s': '--strategy',
                                          '-v': '--verbose'},
                            'git mv': {'-f': '--force', '-h': '--help', '-n': '--dry-run', '-v': '--verbose'},
                            'git pull': {'-4': '--ipv4',
                                         '-6': '--ipv6',
                                         '-S': '--gpg-sign',
                                         '-X': '--strategy-option',
                                         '-a': '--append',
                                         '-f': '--force',
                                         '-h': '--help',
                                         '-j': '--jobs',
                                         '-k': '--keep',
                                         '-o': '--server-option',
                                         '-p': '--prune',
                                         '-q': '--quiet',
                                         '-r': '--rebase',
                                         '-s': '--strategy',
                                         '-t': '--tags',
                                         '-v': '--verbose'},
                            'git push': {'-4': '--ipv4',
                                         '-6': '--ipv6',
                                         '-d': '--delete',
                                         '-f': '--force',
                                         '-h': '--help',
                                         '-n': '--dry-run',
                                         '-o': '--push-option',
                                         '-q': '--quiet',
                                         '-u': '--set-upstream',
                                         '-v': '--verbose'},
                            'git rebase': {'-S': '--gpg-sign',
                                           '-X': '--strategy-option',
                                           '-f': '--force-rebase',
                                           '-h': '--help',
                                           '-i': '--interactive',
                                           '-k': '--keep-empty',
                                           '-m': '--merge',
                                           '-n': '--no-stat',
                                           '-p': '--preserve-merges',
                                           '-q': '--quiet',
                                           '-r': '--rebase-merges',
                                           '-s': '--strategy',
                                           '-v': '--verbose',
                                           '-x': '--exec'},
                            'git remote add': {'-f': '--fetch',
                                               '-h': '--help',
                                               '-m': '--master',
                                               '-t': '--track'},
                            'git remote remove': {'-h': '--help'},
                            'git remote rename': {'-h': '--help'},
                            'git remote set-url': {'-h': '--help'},
                            'git remote show': {'-h': '--help'},
                            'git reset': {'-N': '--intent-to-add',
                                          '-U': '--unified',
                                          '-h': '--help',
                                          '-p': '--patch',
                                          '-q': '--quiet'},
                            'git restore': {'-2': '--ours',
                                            '-3': '--theirs',
                                            '-S': '--staged',
                                            '-U': '--unified',
                                            '-W': '--worktree',
                                            '-h': '--help',
                                            '-m': '--merge',
                                            '-p': '--patch',
                                            '-q': '--quiet',
                                            '-s': '--source'},
                            'git revert': {'-S': '--gpg-sign',
                                           '-X': '--strategy-option',
                                           '-e': '--edit',
                                           '-h': '--help',
                                           '-m': '--mainline',
                                           '-n': '--no-commit',
                                           '-s': '--signoff'},
                            'git rm': {'-f': '--force', '-h': '--help', '-n': '--dry-run', '-q': '--quiet'},
                            'git sparse-checkout disable': {'-h': '--help'},
                            'git sparse-checkout init': {'-h': '--help'},
                            'git sparse-checkout set': {'-h': '--help'},
                            'git stash apply': {'-h': '--help', '-q': '--quiet'},
                            'git stash pop': {'-h': '--help', '-q': '--quiet'},
                            'git stash push': {'-S': '--staged',
                                               '-U': '--unified',
                                               '-a': '--all',
                                               '-h': '--help',
                                               '-k': '--keep-index',
                                               '-m': '--message',
                                               '-p': '--patch',
                                               '-q': '--quiet',
                                               '-u': '--include-untracked'},
                            'git status': {'-M': '--find-renames',
                                           '-b': '--branch',
                                           '-h': '--help',
                                           '-s': '--short',
                                           '-u': '--untracked-files',
                                           '-v': '--verbose',
                                           '-z': '--null'},
                            'git switch': {'-C': '--force-create',
                                           '-c': '--create',
                                           '-d': '--detach',
                                           '-f': '--force',
                                           '-h': '--help',
                                           '-m': '--merge',
                                           '-q': '--quiet',
                                           '-t': '--track'},
                            'git tag': {'-F': '--file',
                                        '-a': '--annotate',
                                        '-d': '--delete',
                                        '-e': '--edit',
                                        '-f': '--force',
                                        '-h': '--help',
                                        '-i': '--ignore-case',
                                        '-l': '--list',
                                        '-m': '--message',
                                        '-s': '--sign',
                                        '-u': '--local-user',
                                        '-v': '--verify'},
                            'git worktree add': {'-d': '--detach',
                                                 '-f': '--force',
                                                 '-h': '--help',
                                                 '-q': '--quiet'},
                            'git worktree list': {'-h': '--help', '-v': '--verbose'},
                            'git worktree remove': {'-f': '--force', '-h': '--help'}},
                'commands': {'git add': 'all auto-advance chmod dry-run edit force help help-all ignore-errors '
                                        'ignore-missing ignore-removal intent-to-add inter-hunk-context= '
                                        'interactive no-all no-auto-advance no-chmod no-dry-run no-edit '
                                        'no-force no-ignore-errors no-ignore-missing no-ignore-removal '
                                        'no-intent-to-add no-interactive no-patch no-pathspec-file-nul '
                                        'no-pathspec-from-file no-refresh no-renormalize no-resolved no-sparse '
                                        'no-update no-verbose no-warn-embedded-repo patch pathspec-file-nul '
                                        'pathspec-from-file= refresh renormalize resolved sparse unified= '
                                        'update verbose warn-embedded-repo',
                             'git am': '-C= -p= 3way abort allow-empty binary committer-date-is-author-date '
                                       'continue directory= empty= exclude= gpg-sign help help-all ignore-date '
                                       'ignore-space-change ignore-whitespace include= interactive keep '
                                       'keep-cr keep-non-patch message-id no-3way no-binary '
                                       'no-committer-date-is-author-date no-directory no-exclude no-gpg-sign '
                                       'no-ignore-date no-ignore-space-change no-ignore-whitespace no-include '
                                       'no-interactive no-keep no-keep-cr no-keep-non-patch no-message-id '
                                       'no-patch-format no-quiet no-rebasing no-reject no-rerere-autoupdate '
                                       'no-resolvemsg no-scissors no-signoff no-utf8 no-verify no-whitespace '
                                       'patch-format= quiet quit quoted-cr= rebasing reject rerere-autoupdate '
                                       'resolved resolvemsg retry scissors show-current-patch signoff skip '
                                       'utf8 verify whitespace=',
                             'git archive': 'add-file= add-virtual-file= exec= format= help help-all list '
                                            'mtime= no-add-file no-add-virtual-file no-exec no-format no-list '
                                            'no-output no-prefix no-remote no-verbose no-worktree-attributes '
                                            'output= prefix= remote= verbose worktree-attributes',
                             'git branch': '-C -D -M abbrev all color column contains= copy create-reflog '
                                           'delete delete-merged= dry-run edit-description force forked= '
                                           'format= help help-all ignore-case list merged= move no-abbrev '
                                           'no-color no-column no-contains= no-copy no-create-reflog no-delete '
                                           'no-dry-run no-edit-description no-force no-format no-ignore-case '
                                           'no-list no-merged= no-move no-omit-empty no-points-at no-quiet '
                                           'no-recurse-submodules no-set-upstream no-set-upstream-to '
                                           'no-show-current no-sort no-track no-unset-upstream no-verbose '
                                           'omit-empty points-at= quiet recurse-submodules remotes '
                                           'set-upstream set-upstream-to= show-current sort= track '
                                           'unset-upstream verbose with= without=',
                             'git checkout': '-B= -b= -l auto-advance conflict= detach force guess help '
                                             'help-all ignore-other-worktrees ignore-skip-worktree-bits '
                                             'inter-hunk-context= merge no-auto-advance no-conflict no-detach '
                                             'no-force no-guess no-ignore-other-worktrees '
                                             'no-ignore-skip-worktree-bits no-merge no-orphan no-overlay '
                                             'no-overwrite-ignore no-patch no-pathspec-file-nul '
                                             'no-pathspec-from-file no-progress no-quiet no-recurse-submodules '
                                             'no-track orphan= ours overlay overwrite-ignore patch '
                                             'pathspec-file-nul pathspec-from-file= progress quiet '
                                             'recurse-submodules theirs track unified=',
                             'git cherry-pick': '-r -x abort allow-empty allow-empty-message cleanup= commit '
                                                'continue edit empty= ff gpg-sign help help-all '
                                                'keep-redundant-commits mainline= no-allow-empty '
                                                'no-allow-empty-message no-cleanup no-commit no-edit no-ff '
                                                'no-gpg-sign no-keep-redundant-commits no-mainline '
                                                'no-rerere-autoupdate no-signoff no-strategy '
                                                'no-strategy-option quit rerere-autoupdate signoff skip '
                                                'strategy-option= strategy=',
                             'git clean': '-X -d -x dry-run exclude= force help help-all interactive '
                                          'no-dry-run no-force no-interactive no-quiet quiet',
                             'git clone': 'also-filter-submodules bare branch= bundle-uri= checkout config= '
                                          'depth= dissociate filter= hardlinks help help-all ipv4 ipv6 jobs= '
                                          'local mirror naked no-also-filter-submodules no-bare no-branch '
                                          'no-bundle-uri no-checkout no-config no-depth no-dissociate '
                                          'no-filter no-hardlinks no-jobs no-local no-mirror no-naked '
                                          'no-origin no-progress no-quiet no-recurse-submodules no-recursive '
                                          'no-ref-format no-reference no-reference-if-able no-reject-shallow '
                                          'no-remote-submodules no-revision no-separate-git-dir '
                                          'no-server-option no-shallow-exclude no-shallow-since '
                                          'no-shallow-submodules no-shared no-single-branch no-sparse no-tags '
                                          'no-template no-upload-pack no-verbose origin= progress quiet '
                                          'recurse-submodules recursive ref-format= reference-if-able= '
                                          'reference= reject-shallow remote-submodules revision= '
                                          'separate-git-dir= server-option= shallow-exclude= shallow-since= '
                                          'shallow-submodules shared single-branch sparse tags template= '
                                          'upload-pack= verbose',
                             'git commit': 'ahead-behind all allow-empty allow-empty-message amend author= '
                                           'branch cleanup= date= dry-run edit file= fixup gpg-sign help '
                                           'help-all include inter-hunk-context= interactive long message= '
                                           'no-ahead-behind no-all no-allow-empty no-allow-empty-message '
                                           'no-amend no-author no-branch no-cleanup no-date no-dry-run no-edit '
                                           'no-file no-fixup no-gpg-sign no-include no-interactive no-long '
                                           'no-message no-null no-only no-patch no-pathspec-file-nul '
                                           'no-pathspec-from-file no-porcelain no-post-rewrite no-quiet '
                                           'no-reedit-message no-reset-author no-reuse-message no-short '
                                           'no-signoff no-squash no-status no-template no-trailer '
                                           'no-untracked-files no-verbose no-verify null only patch '
                                           'pathspec-file-nul pathspec-from-file= porcelain post-rewrite quiet '
                                           'reedit-message= reset-author reuse-message= short signoff squash= '
                                           'status template= trailer= unified= untracked-files verbose verify',
                             'git describe': 'abbrev all always broken candidates= contains debug dirty '
                                             'exact-match exclude= first-parent help help-all long match= '
                                             'no-abbrev no-all no-always no-broken no-candidates no-contains '
                                             'no-debug no-dirty no-exact-match no-exclude no-first-parent '
                                             'no-long no-match no-tags tags',
                             'git fetch': '-n all append atomic auto-gc auto-maintenance deepen= depth= '
                                          'dry-run filter= force help help-all ipv4 ipv6 jobs= keep multiple '
                                          'negotiate-only negotiation-include= negotiation-restrict= '
                                          'negotiation-tip= no-all no-append no-atomic no-auto-gc '
                                          'no-auto-maintenance no-deepen no-depth no-dry-run no-filter '
                                          'no-force no-jobs no-keep no-multiple no-negotiate-only '
                                          'no-negotiation-include no-negotiation-restrict no-negotiation-tip '
                                          'no-porcelain no-prefetch no-progress no-prune no-prune-tags '
                                          'no-quiet no-recurse-submodules no-recurse-submodules-default '
                                          'no-server-option no-set-upstream no-shallow-exclude '
                                          'no-shallow-since no-show-forced-updates no-stdin '
                                          'no-submodule-prefix no-tags no-update-head-ok no-update-shallow '
                                          'no-upload-pack no-verbose no-write-commit-graph no-write-fetch-head '
                                          'porcelain prefetch progress prune prune-tags quiet '
                                          'recurse-submodules recurse-submodules-default= refetch refmap= '
                                          'server-option= set-upstream shallow-exclude= shallow-since= '
                                          'show-forced-updates stdin submodule-prefix= tags unshallow '
                                          'update-head-ok update-shallow upload-pack= verbose '
                                          'write-commit-graph write-fetch-head',
                             'git grep': '-H -I -e= -f= -h after-context= all-match and basic-regexp '
                                         'before-context= break cached color column context= count '
                                         'exclude-standard ext-grep extended-regexp files-with-matches '
                                         'files-without-match fixed-strings full-name function-context heading '
                                         'help help-all ignore-case index invert-match line-number max-count= '
                                         'max-depth= name-only no-all-match no-basic-regexp no-break no-cached '
                                         'no-color no-column no-context no-count no-exclude-standard '
                                         'no-ext-grep no-extended-regexp no-files-with-matches '
                                         'no-files-without-match no-fixed-strings no-full-name '
                                         'no-function-context no-heading no-ignore-case no-index '
                                         'no-invert-match no-line-number no-max-count no-name-only no-null '
                                         'no-only-matching no-open-files-in-pager no-perl-regexp no-quiet '
                                         'no-recurse-submodules no-recursive no-show-function no-text '
                                         'no-textconv no-threads no-untracked no-word-regexp not null '
                                         'only-matching open-files-in-pager or perl-regexp quiet '
                                         'recurse-submodules recursive show-function text textconv threads= '
                                         'untracked word-regexp',
                             'git init': 'bare help help-all initial-branch= no-bare no-initial-branch '
                                         'no-object-format no-quiet no-ref-format no-separate-git-dir '
                                         'no-template object-format= quiet ref-format= separate-git-dir= '
                                         'shared template=',
                             'git merge': '-n abort allow-unrelated-histories autostash cleanup= commit '
                                          'compact-summary continue edit ff ff-only file= gpg-sign help '
                                          'help-all into-name= log message= no-abort '
                                          'no-allow-unrelated-histories no-autostash no-cleanup no-commit '
                                          'no-compact-summary no-continue no-edit no-ff no-gpg-sign '
                                          'no-into-name no-log no-message no-overwrite-ignore no-progress '
                                          'no-quiet no-quit no-rerere-autoupdate no-signoff no-squash no-stat '
                                          'no-strategy no-strategy-option no-summary no-verbose no-verify '
                                          'no-verify-signatures overwrite-ignore progress quiet quit '
                                          'rerere-autoupdate signoff squash stat strategy-option= strategy= '
                                          'summary verbose verify verify-signatures',
                             'git mv': '-k dry-run force help help-all no-dry-run no-force no-sparse '
                                       'no-verbose sparse verbose',
                             'git pull': '-n all allow-unrelated-histories append autostash cleanup= commit '
                                         'compact-summary deepen= depth= dry-run edit ff ff-only force '
                                         'gpg-sign help help-all ipv4 ipv6 jobs keep log negotiation-include= '
                                         'negotiation-restrict= negotiation-tip= no-all '
                                         'no-allow-unrelated-histories no-append no-autostash no-cleanup '
                                         'no-commit no-compact-summary no-deepen no-depth no-dry-run no-edit '
                                         'no-ff no-force no-gpg-sign no-ipv4 no-ipv6 no-jobs no-keep no-log '
                                         'no-negotiation-include no-negotiation-restrict no-negotiation-tip '
                                         'no-progress no-prune no-quiet no-rebase no-recurse-submodules '
                                         'no-server-option no-set-upstream no-shallow-exclude no-shallow-since '
                                         'no-show-forced-updates no-signoff no-squash no-stat no-strategy '
                                         'no-strategy-option no-summary no-tags no-update-shallow '
                                         'no-upload-pack no-verbose no-verify no-verify-signatures progress '
                                         'prune quiet rebase recurse-submodules refmap= server-option= '
                                         'set-upstream shallow-exclude= shallow-since= show-forced-updates '
                                         'signoff squash stat strategy-option= strategy= summary tags '
                                         'unshallow update-shallow upload-pack= verbose verify '
                                         'verify-signatures',
                             'git push': 'all atomic branches delete dry-run exec= follow-tags force '
                                         'force-if-includes force-with-lease help help-all ipv4 ipv6 mirror '
                                         'no-all no-atomic no-branches no-delete no-dry-run no-exec '
                                         'no-follow-tags no-force no-force-if-includes no-force-with-lease '
                                         'no-mirror no-porcelain no-progress no-prune no-push-option no-quiet '
                                         'no-receive-pack no-recurse-submodules no-repo no-set-upstream '
                                         'no-signed no-tags no-thin no-verbose no-verify porcelain progress '
                                         'prune push-option= quiet receive-pack= recurse-submodules= repo= '
                                         'set-upstream signed tags thin verbose verify',
                             'git rebase': '-C= abort allow-empty-message apply autosquash autostash '
                                           'committer-date-is-author-date continue edit-todo empty= exec= ff '
                                           'force-rebase fork-point gpg-sign help help-all ignore-date '
                                           'ignore-whitespace interactive keep-base keep-empty merge '
                                           'no-allow-empty-message no-autosquash no-autostash '
                                           'no-committer-date-is-author-date no-exec no-ff no-force-rebase '
                                           'no-fork-point no-gpg-sign no-ignore-date no-ignore-whitespace '
                                           'no-keep-base no-keep-empty no-onto no-preserve-merges no-quiet '
                                           'no-reapply-cherry-picks no-rebase-merges no-rerere-autoupdate '
                                           'no-reschedule-failed-exec no-reset-author-date no-root no-signoff '
                                           'no-stat no-strategy no-strategy-option no-trailer no-update-refs '
                                           'no-verbose no-verify no-whitespace onto= preserve-merges quiet '
                                           'quit reapply-cherry-picks rebase-merges rerere-autoupdate '
                                           'reschedule-failed-exec reset-author-date root show-current-patch '
                                           'signoff skip stat strategy-option= strategy= trailer= update-refs '
                                           'verbose verify whitespace=',
                             'git remote add': 'fetch help help-all master= mirror no-fetch no-master '
                                               'no-mirror no-tags no-track tags track=',
                             'git remote remove': 'help help-all',
                             'git remote rename': 'help help-all no-progress progress',
                             'git remote set-url': 'add delete help help-all no-add no-delete no-push push',
                             'git remote show': '-n help help-all',
                             'git reset': 'auto-advance hard help help-all intent-to-add inter-hunk-context= '
                                          'keep merge mixed no-auto-advance no-intent-to-add no-patch '
                                          'no-pathspec-file-nul no-pathspec-from-file no-quiet '
                                          'no-recurse-submodules no-refresh patch pathspec-file-nul '
                                          'pathspec-from-file= quiet recurse-submodules refresh soft unified=',
                             'git restore': 'conflict= help help-all ignore-skip-worktree-bits ignore-unmerged '
                                            'inter-hunk-context= merge no-conflict '
                                            'no-ignore-skip-worktree-bits no-ignore-unmerged no-merge '
                                            'no-overlay no-patch no-pathspec-file-nul no-pathspec-from-file '
                                            'no-progress no-quiet no-recurse-submodules no-source no-staged '
                                            'no-worktree ours overlay patch pathspec-file-nul '
                                            'pathspec-from-file= progress quiet recurse-submodules source= '
                                            'staged theirs unified= worktree',
                             'git revert': '-r abort cleanup= commit continue edit gpg-sign help help-all '
                                           'mainline= no-cleanup no-commit no-edit no-gpg-sign no-mainline '
                                           'no-reference no-rerere-autoupdate no-signoff no-strategy '
                                           'no-strategy-option quit reference rerere-autoupdate signoff skip '
                                           'strategy-option= strategy=',
                             'git rm': '-r cached dry-run force help help-all ignore-unmatch no-cached '
                                       'no-dry-run no-force no-ignore-unmatch no-pathspec-file-nul '
                                       'no-pathspec-from-file no-quiet no-sparse pathspec-file-nul '
                                       'pathspec-from-file= quiet sparse',
                             'git sparse-checkout disable': 'help help-all',
                             'git sparse-checkout init': 'cone help help-all no-cone no-sparse-index '
                                                         'sparse-index',
                             'git sparse-checkout set': 'cone help help-all no-cone no-sparse-index '
                                                        'skip-checks sparse-index stdin',
                             'git stash apply': 'help help-all index label-base= label-ours= label-theirs= '
                                                'no-index no-label-base no-label-ours no-label-theirs no-quiet '
                                                'quiet',
                             'git stash pop': 'help help-all index no-index no-quiet quiet',
                             'git stash push': 'all auto-advance help help-all include-untracked '
                                               'inter-hunk-context= keep-index message= no-all no-auto-advance '
                                               'no-include-untracked no-keep-index no-message no-patch '
                                               'no-pathspec-file-nul no-pathspec-from-file no-quiet no-staged '
                                               'patch pathspec-file-nul pathspec-from-file= quiet staged '
                                               'unified=',
                             'git status': 'ahead-behind branch column find-renames help help-all '
                                           'ignore-submodules ignored long no-ahead-behind no-branch no-column '
                                           'no-ignore-submodules no-ignored no-long no-null no-porcelain '
                                           'no-renames no-short no-show-stash no-untracked-files no-verbose '
                                           'null porcelain renames short show-stash untracked-files verbose',
                             'git switch': 'conflict= create= detach discard-changes force force-create= guess '
                                           'help help-all ignore-other-worktrees merge no-conflict no-create '
                                           'no-detach no-discard-changes no-force no-force-create no-guess '
                                           'no-ignore-other-worktrees no-merge no-orphan no-overwrite-ignore '
                                           'no-progress no-quiet no-recurse-submodules no-track orphan= '
                                           'overwrite-ignore progress quiet recurse-submodules track',
                             'git tag': '-n annotate cleanup= color column contains= create-reflog delete edit '
                                        'file= force format= help help-all ignore-case list local-user= '
                                        'merged= message= no-annotate no-cleanup no-color no-column '
                                        'no-contains= no-create-reflog no-edit no-file no-force no-format '
                                        'no-ignore-case no-local-user no-merged= no-omit-empty no-points-at '
                                        'no-sign no-sort no-trailer omit-empty points-at= sign sort= trailer= '
                                        'verify with= without=',
                             'git worktree add': '-B= -b= checkout detach force guess-remote help help-all '
                                                 'lock no-checkout no-detach no-force no-guess-remote no-lock '
                                                 'no-orphan no-quiet no-reason no-relative-paths no-track '
                                                 'orphan quiet reason= relative-paths track',
                             'git worktree list': '-z expire= help help-all no-expire no-porcelain no-verbose '
                                                  'porcelain verbose',
                             'git worktree remove': 'force help help-all no-force'},
                'sources': {'git add': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-add.adoc',
                                        'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git am': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-am.adoc',
                                       'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git archive': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-archive.adoc',
                                            'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git branch': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-branch.adoc',
                                           'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git checkout': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-checkout.adoc',
                                             'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git cherry-pick': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-cherry-pick.adoc',
                                                'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git clean': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-clean.adoc',
                                          'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git clone': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-clone.adoc',
                                          'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git commit': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-commit.adoc',
                                           'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git describe': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-describe.adoc',
                                             'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git fetch': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-fetch.adoc',
                                          'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git grep': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-grep.adoc',
                                         'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git init': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-init.adoc',
                                         'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git merge': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-merge.adoc',
                                          'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git mv': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-mv.adoc',
                                       'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git pull': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-pull.adoc',
                                         'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git push': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-push.adoc',
                                         'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git rebase': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-rebase.adoc',
                                           'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git remote add': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-remote.adoc',
                                               'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git remote remove': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-remote.adoc',
                                                  'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git remote rename': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-remote.adoc',
                                                  'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git remote set-url': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-remote.adoc',
                                                   'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git remote show': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-remote.adoc',
                                                'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git reset': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-reset.adoc',
                                          'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git restore': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-restore.adoc',
                                            'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git revert': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-revert.adoc',
                                           'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git rm': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-rm.adoc',
                                       'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git sparse-checkout disable': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-sparse-checkout.adoc',
                                                            'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git sparse-checkout init': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-sparse-checkout.adoc',
                                                         'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git sparse-checkout set': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-sparse-checkout.adoc',
                                                        'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git stash apply': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-stash.adoc',
                                                'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git stash pop': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-stash.adoc',
                                              'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git stash push': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-stash.adoc',
                                               'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git status': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-status.adoc',
                                           'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git switch': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-switch.adoc',
                                           'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git tag': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-tag.adoc',
                                        'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git worktree add': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-worktree.adoc',
                                                 'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git worktree list': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-worktree.adoc',
                                                  'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c'),
                            'git worktree remove': ('https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/Documentation/git-worktree.adoc',
                                                    'https://github.com/git/git/blob/03b41523c576f26ad34085378717a0c1b287470f/parse-options.c')}}}

# Git root options are prefix-local, not leaf flags.
GIT_ROOT_OPTIONS = {'--bare': ('--bare', False),
 '--config-env': ('--config-env', True),
 '--git-dir': ('--git-dir', True),
 '--namespace': ('--namespace', True),
 '--no-advice': ('--no-advice', False),
 '--no-lazy-fetch': ('--no-lazy-fetch', False),
 '--no-optional-locks': ('--no-optional-locks', False),
 '--no-pager': ('--no-pager', False),
 '--no-replace-objects': ('--no-replace-objects', False),
 '--paginate': ('--paginate', False),
 '--work-tree': ('--work-tree', True),
 '-C': ('-C', True),
 '-P': ('-P', False),
 '-c': ('-c', True),
 '-p': ('-p', False)}

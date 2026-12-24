"""Cargo 1.101.0 help facts captured from verified Rust component."""

CARGO_PRESETS = {'cargo-1.101.0': {'aliases': {'cargo add': {'-F': '--features',
                                             '-h': '--help',
                                             '-m': '--manifest-path',
                                             '-n': '--dry-run',
                                             '-p': '--package',
                                             '-q': '--quiet',
                                             '-v': '--verbose'},
                               'cargo b': {'-F': '--features',
                                           '-h': '--help',
                                           '-j': '--jobs',
                                           '-m': '--manifest-path',
                                           '-p': '--package',
                                           '-q': '--quiet',
                                           '-r': '--release',
                                           '-v': '--verbose'},
                               'cargo bench': {'-F': '--features',
                                               '-h': '--help',
                                               '-j': '--jobs',
                                               '-m': '--manifest-path',
                                               '-p': '--package',
                                               '-q': '--quiet',
                                               '-v': '--verbose'},
                               'cargo build': {'-F': '--features',
                                               '-h': '--help',
                                               '-j': '--jobs',
                                               '-m': '--manifest-path',
                                               '-p': '--package',
                                               '-q': '--quiet',
                                               '-r': '--release',
                                               '-v': '--verbose'},
                               'cargo c': {'-F': '--features',
                                           '-h': '--help',
                                           '-j': '--jobs',
                                           '-m': '--manifest-path',
                                           '-p': '--package',
                                           '-q': '--quiet',
                                           '-r': '--release',
                                           '-v': '--verbose'},
                               'cargo check': {'-F': '--features',
                                               '-h': '--help',
                                               '-j': '--jobs',
                                               '-m': '--manifest-path',
                                               '-p': '--package',
                                               '-q': '--quiet',
                                               '-r': '--release',
                                               '-v': '--verbose'},
                               'cargo clean': {'-h': '--help',
                                               '-m': '--manifest-path',
                                               '-n': '--dry-run',
                                               '-p': '--package',
                                               '-q': '--quiet',
                                               '-r': '--release',
                                               '-v': '--verbose'},
                               'cargo d': {'-F': '--features',
                                           '-h': '--help',
                                           '-j': '--jobs',
                                           '-m': '--manifest-path',
                                           '-p': '--package',
                                           '-q': '--quiet',
                                           '-r': '--release',
                                           '-v': '--verbose'},
                               'cargo doc': {'-F': '--features',
                                             '-h': '--help',
                                             '-j': '--jobs',
                                             '-m': '--manifest-path',
                                             '-p': '--package',
                                             '-q': '--quiet',
                                             '-r': '--release',
                                             '-v': '--verbose'},
                               'cargo fetch': {'-h': '--help',
                                               '-m': '--manifest-path',
                                               '-q': '--quiet',
                                               '-v': '--verbose'},
                               'cargo fix': {'-F': '--features',
                                             '-h': '--help',
                                             '-j': '--jobs',
                                             '-m': '--manifest-path',
                                             '-p': '--package',
                                             '-q': '--quiet',
                                             '-r': '--release',
                                             '-v': '--verbose'},
                               'cargo generate-lockfile': {'-h': '--help',
                                                           '-m': '--manifest-path',
                                                           '-q': '--quiet',
                                                           '-v': '--verbose'},
                               'cargo info': {'-h': '--help', '-q': '--quiet', '-v': '--verbose'},
                               'cargo init': {'-h': '--help', '-q': '--quiet', '-v': '--verbose'},
                               'cargo install': {'-F': '--features',
                                                 '-f': '--force',
                                                 '-h': '--help',
                                                 '-j': '--jobs',
                                                 '-n': '--dry-run',
                                                 '-q': '--quiet',
                                                 '-v': '--verbose'},
                               'cargo locate-project': {'-h': '--help',
                                                        '-m': '--manifest-path',
                                                        '-q': '--quiet',
                                                        '-v': '--verbose'},
                               'cargo login': {'-h': '--help', '-q': '--quiet', '-v': '--verbose'},
                               'cargo logout': {'-h': '--help', '-q': '--quiet', '-v': '--verbose'},
                               'cargo metadata': {'-F': '--features',
                                                  '-h': '--help',
                                                  '-m': '--manifest-path',
                                                  '-q': '--quiet',
                                                  '-v': '--verbose'},
                               'cargo new': {'-h': '--help', '-q': '--quiet', '-v': '--verbose'},
                               'cargo owner': {'-a': '--add',
                                               '-h': '--help',
                                               '-l': '--list',
                                               '-q': '--quiet',
                                               '-r': '--remove',
                                               '-v': '--verbose'},
                               'cargo package': {'-F': '--features',
                                                 '-h': '--help',
                                                 '-j': '--jobs',
                                                 '-l': '--list',
                                                 '-m': '--manifest-path',
                                                 '-p': '--package',
                                                 '-q': '--quiet',
                                                 '-v': '--verbose'},
                               'cargo pkgid': {'-h': '--help',
                                               '-m': '--manifest-path',
                                               '-p': '--package',
                                               '-q': '--quiet',
                                               '-v': '--verbose'},
                               'cargo publish': {'-F': '--features',
                                                 '-h': '--help',
                                                 '-j': '--jobs',
                                                 '-m': '--manifest-path',
                                                 '-n': '--dry-run',
                                                 '-p': '--package',
                                                 '-q': '--quiet',
                                                 '-v': '--verbose'},
                               'cargo r': {'-F': '--features',
                                           '-h': '--help',
                                           '-j': '--jobs',
                                           '-m': '--manifest-path',
                                           '-p': '--package',
                                           '-q': '--quiet',
                                           '-r': '--release',
                                           '-v': '--verbose'},
                               'cargo remove': {'-h': '--help',
                                                '-m': '--manifest-path',
                                                '-n': '--dry-run',
                                                '-p': '--package',
                                                '-q': '--quiet',
                                                '-v': '--verbose'},
                               'cargo report future-incompatibilities': {'-h': '--help',
                                                                         '-p': '--package',
                                                                         '-q': '--quiet',
                                                                         '-v': '--verbose'},
                               'cargo rm': {'-h': '--help',
                                            '-m': '--manifest-path',
                                            '-n': '--dry-run',
                                            '-p': '--package',
                                            '-q': '--quiet',
                                            '-v': '--verbose'},
                               'cargo run': {'-F': '--features',
                                             '-h': '--help',
                                             '-j': '--jobs',
                                             '-m': '--manifest-path',
                                             '-p': '--package',
                                             '-q': '--quiet',
                                             '-r': '--release',
                                             '-v': '--verbose'},
                               'cargo rustc': {'-F': '--features',
                                               '-h': '--help',
                                               '-j': '--jobs',
                                               '-m': '--manifest-path',
                                               '-p': '--package',
                                               '-q': '--quiet',
                                               '-r': '--release',
                                               '-v': '--verbose'},
                               'cargo rustdoc': {'-F': '--features',
                                                 '-h': '--help',
                                                 '-j': '--jobs',
                                                 '-m': '--manifest-path',
                                                 '-p': '--package',
                                                 '-q': '--quiet',
                                                 '-r': '--release',
                                                 '-v': '--verbose'},
                               'cargo search': {'-h': '--help', '-q': '--quiet', '-v': '--verbose'},
                               'cargo t': {'-F': '--features',
                                           '-h': '--help',
                                           '-j': '--jobs',
                                           '-m': '--manifest-path',
                                           '-p': '--package',
                                           '-q': '--quiet',
                                           '-r': '--release',
                                           '-v': '--verbose'},
                               'cargo test': {'-F': '--features',
                                              '-h': '--help',
                                              '-j': '--jobs',
                                              '-m': '--manifest-path',
                                              '-p': '--package',
                                              '-q': '--quiet',
                                              '-r': '--release',
                                              '-v': '--verbose'},
                               'cargo tree': {'-F': '--features',
                                              '-d': '--duplicates',
                                              '-e': '--edges',
                                              '-f': '--format',
                                              '-h': '--help',
                                              '-i': '--invert',
                                              '-m': '--manifest-path',
                                              '-p': '--package',
                                              '-q': '--quiet',
                                              '-v': '--verbose'},
                               'cargo uninstall': {'-h': '--help',
                                                   '-p': '--package',
                                                   '-q': '--quiet',
                                                   '-v': '--verbose'},
                               'cargo update': {'-h': '--help',
                                                '-m': '--manifest-path',
                                                '-n': '--dry-run',
                                                '-q': '--quiet',
                                                '-v': '--verbose',
                                                '-w': '--workspace'},
                               'cargo vendor': {'-h': '--help',
                                                '-m': '--manifest-path',
                                                '-q': '--quiet',
                                                '-s': '--sync',
                                                '-v': '--verbose'},
                               'cargo yank': {'-h': '--help', '-q': '--quiet', '-v': '--verbose'}},
                   'commands': {'cargo add': 'base= branch= build color= config= default-features dev dry-run '
                                             'features= frozen git= help ignore-rust-version locked '
                                             'manifest-path= no-default-features no-optional no-public offline '
                                             'optional package path= public quiet registry= rename= rev= tag= '
                                             'target= verbose -Z=',
                                'cargo b': 'all all-features all-targets artifact-dir= bench benches bin bins '
                                           'color= config= example examples exclude= features= frozen '
                                           'future-incompat-report help ignore-rust-version jobs= keep-going '
                                           'lib locked manifest-path= message-format= no-default-features '
                                           'offline package profile= quiet release target target-dir= test '
                                           'tests timings unit-graph verbose workspace -Z=',
                                'cargo bench': 'all all-features all-targets bench benches bin bins color= '
                                               'config= example examples exclude= features= frozen help '
                                               'ignore-rust-version jobs= lib locked manifest-path= '
                                               'message-format= no-default-features no-fail-fast no-run '
                                               'offline package profile= quiet target target-dir= test tests '
                                               'timings unit-graph verbose workspace -Z=',
                                'cargo build': 'all all-features all-targets artifact-dir= bench benches bin '
                                               'bins color= config= example examples exclude= features= frozen '
                                               'future-incompat-report help ignore-rust-version jobs= '
                                               'keep-going lib locked manifest-path= message-format= '
                                               'no-default-features offline package profile= quiet release '
                                               'target target-dir= test tests timings unit-graph verbose '
                                               'workspace -Z=',
                                'cargo c': 'all all-features all-targets bench benches bin bins color= config= '
                                           'example examples exclude= features= frozen future-incompat-report '
                                           'help ignore-rust-version jobs= keep-going lib locked '
                                           'manifest-path= message-format= no-default-features offline package '
                                           'profile= quiet release target target-dir= test tests timings '
                                           'unit-graph verbose workspace -Z=',
                                'cargo check': 'all all-features all-targets bench benches bin bins color= '
                                               'config= example examples exclude= features= frozen '
                                               'future-incompat-report help ignore-rust-version jobs= '
                                               'keep-going lib locked manifest-path= message-format= '
                                               'no-default-features offline package profile= quiet release '
                                               'target target-dir= test tests timings unit-graph verbose '
                                               'workspace -Z=',
                                'cargo clean': 'color= config= doc dry-run frozen help locked manifest-path= '
                                               'offline package profile= quiet release target target-dir= '
                                               'verbose workspace -Z=',
                                'cargo d': 'all all-features bin bins color= config= document-private-items '
                                           'example examples exclude= features= frozen help '
                                           'ignore-rust-version jobs= keep-going lib locked manifest-path= '
                                           'message-format= no-default-features no-deps offline open '
                                           'output-format= package profile= quiet release target target-dir= '
                                           'timings unit-graph verbose workspace -Z=',
                                'cargo doc': 'all all-features bin bins color= config= document-private-items '
                                             'example examples exclude= features= frozen help '
                                             'ignore-rust-version jobs= keep-going lib locked manifest-path= '
                                             'message-format= no-default-features no-deps offline open '
                                             'output-format= package profile= quiet release target target-dir= '
                                             'timings unit-graph verbose workspace -Z=',
                                'cargo fetch': 'color= config= frozen help locked manifest-path= offline quiet '
                                               'target verbose -Z=',
                                'cargo fix': 'all all-features all-targets allow-dirty allow-no-vcs '
                                             'allow-staged bench benches bin bins broken-code color= config= '
                                             'edition edition-idioms example examples exclude= features= '
                                             'frozen help ignore-rust-version jobs= keep-going lib locked '
                                             'manifest-path= message-format= no-default-features offline '
                                             'package profile= quiet release target target-dir= test tests '
                                             'timings verbose workspace -Z=',
                                'cargo generate-lockfile': 'color= config= frozen help ignore-rust-version '
                                                           'locked manifest-path= offline publish-time= quiet '
                                                           'verbose -Z=',
                                'cargo info': 'color= config= frozen help index= locked offline quiet '
                                              'registry= verbose -Z=',
                                'cargo init': 'bin color= config= edition= frozen help lib locked name= '
                                              'offline quiet registry= vcs= verbose -Z=',
                                'cargo install': 'all-features bin bins branch= color= config= debug dry-run '
                                                 'example examples features= force frozen git= help '
                                                 'ignore-rust-version index= jobs= keep-going list locked '
                                                 'message-format= no-default-features no-track offline path= '
                                                 'profile= quiet registry= rev= root= tag= target target-dir= '
                                                 'timings verbose version= -Z=',
                                'cargo locate-project': 'color= config= frozen help locked manifest-path= '
                                                        'message-format= offline quiet verbose workspace -Z=',
                                'cargo login': 'color= config= frozen help locked offline quiet registry= '
                                               'verbose -Z=',
                                'cargo logout': 'color= config= frozen help locked offline quiet registry= '
                                                'verbose -Z=',
                                'cargo metadata': 'all-features color= config= features= filter-platform= '
                                                  'format-version= frozen help locked manifest-path= '
                                                  'no-default-features no-deps offline quiet verbose -Z=',
                                'cargo new': 'bin color= config= edition= frozen help lib locked name= offline '
                                             'quiet registry= vcs= verbose -Z=',
                                'cargo owner': 'add= color= config= frozen help index= list locked offline '
                                               'quiet registry= remove= token= verbose -Z=',
                                'cargo package': 'all-features allow-dirty color= config= exclude= '
                                                 'exclude-lockfile features= frozen help index= jobs= '
                                                 'keep-going list locked manifest-path= message-format= '
                                                 'no-default-features no-metadata no-verify offline package '
                                                 'quiet registry= target target-dir= verbose workspace -Z=',
                                'cargo pkgid': 'color= config= frozen help locked manifest-path= offline '
                                               'package quiet verbose -Z=',
                                'cargo publish': 'all-features allow-dirty color= config= dry-run exclude= '
                                                 'features= frozen help index= jobs= keep-going locked '
                                                 'manifest-path= no-default-features no-verify offline package '
                                                 'quiet registry= target target-dir= verbose workspace -Z=',
                                'cargo r': 'all-features bin color= config= example features= frozen help '
                                           'ignore-rust-version jobs= keep-going locked manifest-path= '
                                           'message-format= no-default-features offline package profile= quiet '
                                           'release target target-dir= timings unit-graph verbose -Z=',
                                'cargo remove': 'build color= config= dev dry-run frozen help locked '
                                                'manifest-path= offline package quiet target= verbose -Z=',
                                'cargo report future-incompatibilities': 'color= config= frozen help id= '
                                                                         'locked offline package quiet verbose '
                                                                         '-Z=',
                                'cargo rm': 'build color= config= dev dry-run frozen help locked '
                                            'manifest-path= offline package quiet target= verbose -Z=',
                                'cargo run': 'all-features bin color= config= example features= frozen help '
                                             'ignore-rust-version jobs= keep-going locked manifest-path= '
                                             'message-format= no-default-features offline package profile= '
                                             'quiet release target target-dir= timings unit-graph verbose -Z=',
                                'cargo rustc': 'all-features all-targets bench benches bin bins color= config= '
                                               'crate-type= example examples features= frozen '
                                               'future-incompat-report help ignore-rust-version jobs= '
                                               'keep-going lib locked manifest-path= message-format= '
                                               'no-default-features offline package print= profile= quiet '
                                               'release target target-dir= test tests timings unit-graph '
                                               'verbose -Z=',
                                'cargo rustdoc': 'all-features all-targets bench benches bin bins color= '
                                                 'config= example examples features= frozen help '
                                                 'ignore-rust-version jobs= keep-going lib locked '
                                                 'manifest-path= message-format= no-default-features offline '
                                                 'open output-format= package profile= quiet release target '
                                                 'target-dir= test tests timings unit-graph verbose -Z=',
                                'cargo search': 'color= config= frozen help index= limit= locked offline quiet '
                                                'registry= verbose -Z=',
                                'cargo t': 'all all-features all-targets bench benches bin bins color= config= '
                                           'doc example examples exclude= features= frozen '
                                           'future-incompat-report help ignore-rust-version jobs= lib locked '
                                           'manifest-path= message-format= no-default-features no-fail-fast '
                                           'no-run offline package profile= quiet release target target-dir= '
                                           'test tests timings unit-graph verbose workspace -Z=',
                                'cargo test': 'all all-features all-targets bench benches bin bins color= '
                                              'config= doc example examples exclude= features= frozen '
                                              'future-incompat-report help ignore-rust-version jobs= lib '
                                              'locked manifest-path= message-format= no-default-features '
                                              'no-fail-fast no-run offline package profile= quiet release '
                                              'target target-dir= test tests timings unit-graph verbose '
                                              'workspace -Z=',
                                'cargo tree': 'all-features charset= color= config= depth= duplicates edges= '
                                              'exclude= features= format= frozen help invert locked '
                                              'manifest-path= no-dedupe no-default-features offline package '
                                              'prefix= prune= quiet target verbose workspace -Z=',
                                'cargo uninstall': 'bin= color= config= frozen help locked offline package '
                                                   'quiet root= verbose -Z=',
                                'cargo update': 'color= config= dry-run frozen help ignore-rust-version locked '
                                                'manifest-path= offline precise= quiet recursive verbose '
                                                'workspace -Z=',
                                'cargo vendor': 'color= config= frozen help locked manifest-path= no-delete '
                                                'offline quiet respect-source-config sync= verbose '
                                                'versioned-dirs -Z=',
                                'cargo yank': 'color= config= frozen help index= locked offline quiet '
                                              'registry= token= undo verbose version= -Z='},
                   'sources': {'cargo add': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                             'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                             'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-add.html'),
                               'cargo b': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                           'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                           'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-build.html'),
                               'cargo bench': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                               'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                               'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-bench.html'),
                               'cargo build': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                               'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                               'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-build.html'),
                               'cargo c': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                           'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                           'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-check.html'),
                               'cargo check': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                               'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                               'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-check.html'),
                               'cargo clean': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                               'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                               'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-clean.html'),
                               'cargo d': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                           'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                           'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-doc.html'),
                               'cargo doc': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                             'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                             'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-doc.html'),
                               'cargo fetch': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                               'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                               'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-fetch.html'),
                               'cargo fix': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                             'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                             'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-fix.html'),
                               'cargo generate-lockfile': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                                           'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                                           'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-generate-lockfile.html'),
                               'cargo info': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                              'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                              'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-info.html'),
                               'cargo init': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                              'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                              'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-init.html'),
                               'cargo install': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                                 'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                                 'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-install.html'),
                               'cargo locate-project': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                                        'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                                        'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-locate-project.html'),
                               'cargo login': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                               'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                               'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-login.html'),
                               'cargo logout': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                                'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                                'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-logout.html'),
                               'cargo metadata': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                                  'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                                  'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-metadata.html'),
                               'cargo new': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                             'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                             'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-new.html'),
                               'cargo owner': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                               'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                               'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-owner.html'),
                               'cargo package': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                                 'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                                 'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-package.html'),
                               'cargo pkgid': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                               'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                               'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-pkgid.html'),
                               'cargo publish': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                                 'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                                 'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-publish.html'),
                               'cargo r': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                           'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                           'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-run.html'),
                               'cargo remove': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                                'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                                'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-remove.html'),
                               'cargo report future-incompatibilities': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                                                         'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                                                         'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-report-future-incompatibilities.html'),
                               'cargo rm': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                            'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                            'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-remove.html'),
                               'cargo run': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                             'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                             'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-run.html'),
                               'cargo rustc': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                               'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                               'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-rustc.html'),
                               'cargo rustdoc': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                                 'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                                 'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-rustdoc.html'),
                               'cargo search': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                                'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                                'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-search.html'),
                               'cargo t': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                           'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                           'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-test.html'),
                               'cargo test': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                              'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                              'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-test.html'),
                               'cargo tree': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                              'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                              'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-tree.html'),
                               'cargo uninstall': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                                   'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                                   'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-uninstall.html'),
                               'cargo update': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                                'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                                'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-update.html'),
                               'cargo vendor': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                                'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                                'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-vendor.html'),
                               'cargo yank': ('https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                                              'https://github.com/rust-lang/cargo/tree/6b5fa4792519f6f5da5af5cc67d7f00ae8170532/src/bin/cargo/commands',
                                              'https://doc.rust-lang.org/1.101.0/cargo/commands/cargo-yank.html')}}}

CARGO_ROOT_OPTIONS = {'--color': ('--color', True),
 '--config': ('--config', True),
 '--frozen': ('--frozen', False),
 '--locked': ('--locked', False),
 '--offline': ('--offline', False),
 '--quiet': ('--quiet', False),
 '--verbose': ('--verbose', False),
 '-C': ('-C', True),
 '-Z': ('-Z', True),
 '-q': ('--quiet', False),
 '-v': ('--verbose', False)}

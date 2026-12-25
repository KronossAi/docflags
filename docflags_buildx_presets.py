"""Exact Buildx v0.20.1 command and inherited-flag metadata."""

BUILDX_PRESETS = {'buildx-0.20.1': {'aliases': {'docker build': {},
                               'docker builder build': {},
                               'docker builder prune': {'--keep-storage': '--reserved-space'},
                               'docker buildx b': {},
                               'docker buildx bake': {},
                               'docker buildx build': {},
                               'docker buildx create': {'--config': '--buildkitd-config'},
                               'docker buildx dial-stdio': {},
                               'docker buildx du': {},
                               'docker buildx f': {},
                               'docker buildx history inspect': {},
                               'docker buildx history inspect attachment': {},
                               'docker buildx history logs': {},
                               'docker buildx history ls': {},
                               'docker buildx history open': {},
                               'docker buildx history rm': {},
                               'docker buildx imagetools create': {},
                               'docker buildx imagetools inspect': {},
                               'docker buildx inspect': {},
                               'docker buildx ls': {},
                               'docker buildx prune': {'--keep-storage': '--reserved-space'},
                               'docker buildx rm': {},
                               'docker buildx stop': {},
                               'docker buildx use': {},
                               'docker buildx version': {},
                               'docker image build': {}},
                   'commands': {'docker build': 'add-host= allow= annotation= attest= build-arg= '
                                                'build-context= builder= cache-from= cache-to= call= '
                                                'cgroup-parent= check compress cpu-period= cpu-quota= '
                                                'c:cpu-shares= cpuset-cpus= cpuset-mems= D:debug f:file= '
                                                'force-rm h:help iidfile= isolation= label= load m:memory= '
                                                'memory-swap= metadata-file= network= no-cache '
                                                'no-cache-filter= o:output= platform= print= progress= '
                                                'provenance= pull push q:quiet rm sbom= secret= '
                                                'security-opt= shm-size= squash ssh= t:tag= target= ulimit=',
                                'docker builder build': 'add-host= allow= annotation= attest= build-arg= '
                                                        'build-context= builder= cache-from= cache-to= call= '
                                                        'cgroup-parent= check compress cpu-period= '
                                                        'cpu-quota= c:cpu-shares= cpuset-cpus= cpuset-mems= '
                                                        'D:debug f:file= force-rm h:help iidfile= isolation= '
                                                        'label= load m:memory= memory-swap= metadata-file= '
                                                        'network= no-cache no-cache-filter= o:output= '
                                                        'platform= print= progress= provenance= pull push '
                                                        'q:quiet rm sbom= secret= security-opt= shm-size= '
                                                        'squash ssh= t:tag= target= ulimit=',
                                'docker builder prune': 'a:all builder= D:debug filter= f:force h:help '
                                                        'max-used-space= min-free-space= reserved-space= '
                                                        'verbose',
                                'docker buildx b': 'add-host= allow= annotation= attest= build-arg= '
                                                   'build-context= builder= cache-from= cache-to= call= '
                                                   'cgroup-parent= check compress cpu-period= cpu-quota= '
                                                   'c:cpu-shares= cpuset-cpus= cpuset-mems= D:debug f:file= '
                                                   'force-rm h:help iidfile= isolation= label= load '
                                                   'm:memory= memory-swap= metadata-file= network= no-cache '
                                                   'no-cache-filter= o:output= platform= print= progress= '
                                                   'provenance= pull push q:quiet rm sbom= secret= '
                                                   'security-opt= shm-size= squash ssh= t:tag= target= '
                                                   'ulimit=',
                                'docker buildx bake': 'allow= builder= call= check D:debug f:file= h:help '
                                                      'list= list-targets list-variables load metadata-file= '
                                                      'no-cache print progress= provenance= pull push sbom= '
                                                      'set=',
                                'docker buildx build': 'add-host= allow= annotation= attest= build-arg= '
                                                       'build-context= builder= cache-from= cache-to= call= '
                                                       'cgroup-parent= check compress cpu-period= cpu-quota= '
                                                       'c:cpu-shares= cpuset-cpus= cpuset-mems= D:debug '
                                                       'f:file= force-rm h:help iidfile= isolation= label= '
                                                       'load m:memory= memory-swap= metadata-file= network= '
                                                       'no-cache no-cache-filter= o:output= platform= print= '
                                                       'progress= provenance= pull push q:quiet rm sbom= '
                                                       'secret= security-opt= shm-size= squash ssh= t:tag= '
                                                       'target= ulimit=',
                                'docker buildx create': 'append bootstrap builder= buildkitd-config= '
                                                        'buildkitd-flags= D:debug driver= driver-opt= h:help '
                                                        'leave name= node= platform= use',
                                'docker buildx dial-stdio': 'builder= D:debug h:help platform= progress=',
                                'docker buildx du': 'builder= D:debug filter= h:help verbose',
                                'docker buildx f': 'allow= builder= call= check D:debug f:file= h:help list= '
                                                   'list-targets list-variables load metadata-file= no-cache '
                                                   'print progress= provenance= pull push sbom= set=',
                                'docker buildx history inspect': 'builder= D:debug h:help',
                                'docker buildx history inspect attachment': 'builder= D:debug h:help '
                                                                            'platform= type=',
                                'docker buildx history logs': 'builder= D:debug h:help progress=',
                                'docker buildx history ls': 'builder= D:debug format= h:help no-trunc',
                                'docker buildx history open': 'builder= D:debug h:help',
                                'docker buildx history rm': 'all builder= D:debug h:help',
                                'docker buildx imagetools create': 'annotation= append builder= D:debug '
                                                                   'dry-run f:file= h:help prefer-index '
                                                                   'progress= t:tag=',
                                'docker buildx imagetools inspect': 'builder= D:debug format= h:help raw',
                                'docker buildx inspect': 'bootstrap builder= D:debug h:help',
                                'docker buildx ls': 'builder= D:debug format= h:help no-trunc',
                                'docker buildx prune': 'a:all builder= D:debug filter= f:force h:help '
                                                       'max-used-space= min-free-space= reserved-space= '
                                                       'verbose',
                                'docker buildx rm': 'all-inactive builder= D:debug f:force h:help '
                                                    'keep-daemon keep-state',
                                'docker buildx stop': 'builder= D:debug h:help',
                                'docker buildx use': 'builder= D:debug default global h:help',
                                'docker buildx version': 'builder= D:debug h:help',
                                'docker image build': 'add-host= allow= annotation= attest= build-arg= '
                                                      'build-context= builder= cache-from= cache-to= call= '
                                                      'cgroup-parent= check compress cpu-period= cpu-quota= '
                                                      'c:cpu-shares= cpuset-cpus= cpuset-mems= D:debug '
                                                      'f:file= force-rm h:help iidfile= isolation= label= '
                                                      'load m:memory= memory-swap= metadata-file= network= '
                                                      'no-cache no-cache-filter= o:output= platform= print= '
                                                      'progress= provenance= pull push q:quiet rm sbom= '
                                                      'secret= security-opt= shm-size= squash ssh= t:tag= '
                                                      'target= ulimit='},
                   'sources': {'docker build': ('https://github.com/docker/buildx/releases/download/v0.20.1/buildx-v0.20.1.linux-amd64',
                                                'https://github.com/docker/buildx/blob/v0.20.1/commands/root.go',
                                                'https://github.com/docker/cli/blob/v27.5.1/cmd/docker/builder.go'),
                               'docker builder build': ('https://github.com/docker/buildx/releases/download/v0.20.1/buildx-v0.20.1.linux-amd64',
                                                        'https://github.com/docker/buildx/blob/v0.20.1/commands/root.go',
                                                        'https://github.com/docker/cli/blob/v27.5.1/cmd/docker/builder.go'),
                               'docker builder prune': ('https://github.com/docker/buildx/releases/download/v0.20.1/buildx-v0.20.1.linux-amd64',
                                                        'https://github.com/docker/buildx/blob/v0.20.1/commands/root.go',
                                                        'https://github.com/docker/cli/blob/v27.5.1/cmd/docker/builder.go'),
                               'docker buildx b': ('https://github.com/docker/buildx/releases/download/v0.20.1/buildx-v0.20.1.linux-amd64',
                                                   'https://github.com/docker/buildx/blob/v0.20.1/commands/root.go'),
                               'docker buildx bake': ('https://github.com/docker/buildx/releases/download/v0.20.1/buildx-v0.20.1.linux-amd64',
                                                      'https://github.com/docker/buildx/blob/v0.20.1/commands/root.go'),
                               'docker buildx build': ('https://github.com/docker/buildx/releases/download/v0.20.1/buildx-v0.20.1.linux-amd64',
                                                       'https://github.com/docker/buildx/blob/v0.20.1/commands/root.go'),
                               'docker buildx create': ('https://github.com/docker/buildx/releases/download/v0.20.1/buildx-v0.20.1.linux-amd64',
                                                        'https://github.com/docker/buildx/blob/v0.20.1/commands/root.go'),
                               'docker buildx dial-stdio': ('https://github.com/docker/buildx/releases/download/v0.20.1/buildx-v0.20.1.linux-amd64',
                                                            'https://github.com/docker/buildx/blob/v0.20.1/commands/root.go'),
                               'docker buildx du': ('https://github.com/docker/buildx/releases/download/v0.20.1/buildx-v0.20.1.linux-amd64',
                                                    'https://github.com/docker/buildx/blob/v0.20.1/commands/root.go'),
                               'docker buildx f': ('https://github.com/docker/buildx/releases/download/v0.20.1/buildx-v0.20.1.linux-amd64',
                                                   'https://github.com/docker/buildx/blob/v0.20.1/commands/root.go'),
                               'docker buildx history inspect': ('https://github.com/docker/buildx/releases/download/v0.20.1/buildx-v0.20.1.linux-amd64',
                                                                 'https://github.com/docker/buildx/blob/v0.20.1/commands/root.go'),
                               'docker buildx history inspect attachment': ('https://github.com/docker/buildx/releases/download/v0.20.1/buildx-v0.20.1.linux-amd64',
                                                                            'https://github.com/docker/buildx/blob/v0.20.1/commands/root.go'),
                               'docker buildx history logs': ('https://github.com/docker/buildx/releases/download/v0.20.1/buildx-v0.20.1.linux-amd64',
                                                              'https://github.com/docker/buildx/blob/v0.20.1/commands/root.go'),
                               'docker buildx history ls': ('https://github.com/docker/buildx/releases/download/v0.20.1/buildx-v0.20.1.linux-amd64',
                                                            'https://github.com/docker/buildx/blob/v0.20.1/commands/root.go'),
                               'docker buildx history open': ('https://github.com/docker/buildx/releases/download/v0.20.1/buildx-v0.20.1.linux-amd64',
                                                              'https://github.com/docker/buildx/blob/v0.20.1/commands/root.go'),
                               'docker buildx history rm': ('https://github.com/docker/buildx/releases/download/v0.20.1/buildx-v0.20.1.linux-amd64',
                                                            'https://github.com/docker/buildx/blob/v0.20.1/commands/root.go'),
                               'docker buildx imagetools create': ('https://github.com/docker/buildx/releases/download/v0.20.1/buildx-v0.20.1.linux-amd64',
                                                                   'https://github.com/docker/buildx/blob/v0.20.1/commands/root.go'),
                               'docker buildx imagetools inspect': ('https://github.com/docker/buildx/releases/download/v0.20.1/buildx-v0.20.1.linux-amd64',
                                                                    'https://github.com/docker/buildx/blob/v0.20.1/commands/root.go'),
                               'docker buildx inspect': ('https://github.com/docker/buildx/releases/download/v0.20.1/buildx-v0.20.1.linux-amd64',
                                                         'https://github.com/docker/buildx/blob/v0.20.1/commands/root.go'),
                               'docker buildx ls': ('https://github.com/docker/buildx/releases/download/v0.20.1/buildx-v0.20.1.linux-amd64',
                                                    'https://github.com/docker/buildx/blob/v0.20.1/commands/root.go'),
                               'docker buildx prune': ('https://github.com/docker/buildx/releases/download/v0.20.1/buildx-v0.20.1.linux-amd64',
                                                       'https://github.com/docker/buildx/blob/v0.20.1/commands/root.go'),
                               'docker buildx rm': ('https://github.com/docker/buildx/releases/download/v0.20.1/buildx-v0.20.1.linux-amd64',
                                                    'https://github.com/docker/buildx/blob/v0.20.1/commands/root.go'),
                               'docker buildx stop': ('https://github.com/docker/buildx/releases/download/v0.20.1/buildx-v0.20.1.linux-amd64',
                                                      'https://github.com/docker/buildx/blob/v0.20.1/commands/root.go'),
                               'docker buildx use': ('https://github.com/docker/buildx/releases/download/v0.20.1/buildx-v0.20.1.linux-amd64',
                                                     'https://github.com/docker/buildx/blob/v0.20.1/commands/root.go'),
                               'docker buildx version': ('https://github.com/docker/buildx/releases/download/v0.20.1/buildx-v0.20.1.linux-amd64',
                                                         'https://github.com/docker/buildx/blob/v0.20.1/commands/root.go'),
                               'docker image build': ('https://github.com/docker/buildx/releases/download/v0.20.1/buildx-v0.20.1.linux-amd64',
                                                      'https://github.com/docker/buildx/blob/v0.20.1/commands/root.go',
                                                      'https://github.com/docker/cli/blob/v27.5.1/cmd/docker/builder.go')}}}

BUILDX_ROUTES = {'docker buildx b': {2: ['--builder', '--debug', '-D']},
 'docker buildx bake': {2: ['--builder', '--debug', '-D']},
 'docker buildx build': {2: ['--builder', '--debug', '-D']},
 'docker buildx create': {2: ['--builder', '--debug', '-D']},
 'docker buildx dial-stdio': {2: ['--builder', '--debug', '-D']},
 'docker buildx du': {2: ['--builder', '--debug', '-D']},
 'docker buildx f': {2: ['--builder', '--debug', '-D']},
 'docker buildx history inspect': {2: ['--builder', '--debug', '-D'], 3: ['--builder', '--debug', '-D']},
 'docker buildx history inspect attachment': {2: ['--builder', '--debug', '-D'],
                                              3: ['--builder', '--debug', '-D'],
                                              4: ['--builder', '--debug', '-D']},
 'docker buildx history logs': {2: ['--builder', '--debug', '-D'], 3: ['--builder', '--debug', '-D']},
 'docker buildx history ls': {2: ['--builder', '--debug', '-D'], 3: ['--builder', '--debug', '-D']},
 'docker buildx history open': {2: ['--builder', '--debug', '-D'], 3: ['--builder', '--debug', '-D']},
 'docker buildx history rm': {2: ['--builder', '--debug', '-D'], 3: ['--builder', '--debug', '-D']},
 'docker buildx imagetools create': {2: ['--builder', '--debug', '-D'], 3: ['--builder', '--debug', '-D']},
 'docker buildx imagetools inspect': {2: ['--builder', '--debug', '-D'], 3: ['--builder', '--debug', '-D']},
 'docker buildx inspect': {2: ['--builder', '--debug', '-D']},
 'docker buildx ls': {2: ['--builder', '--debug', '-D']},
 'docker buildx prune': {2: ['--builder', '--debug', '-D']},
 'docker buildx rm': {2: ['--builder', '--debug', '-D']},
 'docker buildx stop': {2: ['--builder', '--debug', '-D']},
 'docker buildx use': {2: ['--builder', '--debug', '-D']},
 'docker buildx version': {2: ['--builder', '--debug', '-D']}}

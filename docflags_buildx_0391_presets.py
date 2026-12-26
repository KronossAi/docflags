"""Verified explicit Buildx 0.39.1 plugin inventory (no Docker forwarding claim)."""

BUILDX_0391_PRESETS = {'buildx-0.39.1': {'aliases': {'docker buildx b': {},
                               'docker buildx bake': {},
                               'docker buildx build': {},
                               'docker buildx create': {'--config': '--buildkitd-config'},
                               'docker buildx dap build': {},
                               'docker buildx dial-stdio': {},
                               'docker buildx du': {},
                               'docker buildx f': {},
                               'docker buildx history export': {},
                               'docker buildx history import': {},
                               'docker buildx history inspect': {},
                               'docker buildx history inspect attachment': {},
                               'docker buildx history logs': {},
                               'docker buildx history ls': {},
                               'docker buildx history open': {},
                               'docker buildx history rm': {},
                               'docker buildx history trace': {},
                               'docker buildx imagetools create': {},
                               'docker buildx imagetools inspect': {},
                               'docker buildx inspect': {},
                               'docker buildx ls': {},
                               'docker buildx policy eval': {'--filename': '--file'},
                               'docker buildx policy test': {},
                               'docker buildx prune': {'--keep-storage': '--reserved-space'},
                               'docker buildx rm': {},
                               'docker buildx stop': {},
                               'docker buildx use': {},
                               'docker buildx version': {}},
                   'commands': {'docker buildx b': 'add-host= allow= annotation= attest= build-arg= '
                                                   'build-context= builder= cache-from= cache-to= call= '
                                                   'cgroup-parent= check compress cpu-period= cpu-quota= '
                                                   'c:cpu-shares= cpuset-cpus= cpuset-mems= D:debug f:file= '
                                                   'force-rm h:help iidfile= isolation= label= load '
                                                   'm:memory= memory-swap= metadata-file= network= no-cache '
                                                   'no-cache-filter= o:output= platform= policy= print= '
                                                   'progress= provenance= pull push q:quiet resource= rm '
                                                   'sbom= secret= security-opt= shm-size= squash ssh= t:tag= '
                                                   'target= ulimit=',
                                'docker buildx bake': 'allow= builder= call= check D:debug f:file= h:help '
                                                      'j:jobs= list= list-targets list-variables load '
                                                      'metadata-file= no-cache policy= print progress= '
                                                      'provenance= pull push sbom= set= var=',
                                'docker buildx build': 'add-host= allow= annotation= attest= build-arg= '
                                                       'build-context= builder= cache-from= cache-to= call= '
                                                       'cgroup-parent= check compress cpu-period= cpu-quota= '
                                                       'c:cpu-shares= cpuset-cpus= cpuset-mems= D:debug '
                                                       'f:file= force-rm h:help iidfile= isolation= label= '
                                                       'load m:memory= memory-swap= metadata-file= network= '
                                                       'no-cache no-cache-filter= o:output= platform= '
                                                       'policy= print= progress= provenance= pull push '
                                                       'q:quiet resource= rm sbom= secret= security-opt= '
                                                       'shm-size= squash ssh= t:tag= target= ulimit=',
                                'docker buildx create': 'append bootstrap builder= buildkitd-config= '
                                                        'buildkitd-flags= D:debug driver= driver-opt= h:help '
                                                        'leave name= node= platform= timeout= use',
                                'docker buildx dap build': 'add-host= allow= annotation= attest= build-arg= '
                                                           'build-context= builder= cache-from= cache-to= '
                                                           'call= cgroup-parent= check D:debug f:file= '
                                                           'h:help iidfile= label= load metadata-file= '
                                                           'network= no-cache no-cache-filter= o:output= '
                                                           'platform= policy= progress= provenance= pull '
                                                           'push q:quiet resource= sbom= secret= shm-size= '
                                                           'ssh= t:tag= target= ulimit=',
                                'docker buildx dial-stdio': 'builder= D:debug h:help platform= progress=',
                                'docker buildx du': 'builder= D:debug filter= format= h:help timeout= '
                                                    'verbose',
                                'docker buildx f': 'allow= builder= call= check D:debug f:file= h:help '
                                                   'j:jobs= list= list-targets list-variables load '
                                                   'metadata-file= no-cache policy= print progress= '
                                                   'provenance= pull push sbom= set= var=',
                                'docker buildx history export': 'all builder= D:debug finalize h:help '
                                                                'o:output=',
                                'docker buildx history import': 'builder= D:debug f:file= h:help',
                                'docker buildx history inspect': 'builder= D:debug format= h:help',
                                'docker buildx history inspect attachment': 'builder= D:debug h:help '
                                                                            'platform= type=',
                                'docker buildx history logs': 'builder= D:debug h:help progress=',
                                'docker buildx history ls': 'builder= D:debug filter= format= h:help local '
                                                            'no-trunc',
                                'docker buildx history open': 'builder= D:debug h:help',
                                'docker buildx history rm': 'all builder= D:debug h:help',
                                'docker buildx history trace': 'addr= builder= compare= D:debug h:help',
                                'docker buildx imagetools create': 'annotation= append builder= D:debug '
                                                                   'dry-run f:file= h:help metadata-file= '
                                                                   'p:platform= prefer-index progress= '
                                                                   't:tag=',
                                'docker buildx imagetools inspect': 'builder= D:debug format= h:help raw',
                                'docker buildx inspect': 'bootstrap builder= D:debug h:help timeout=',
                                'docker buildx ls': 'builder= D:debug format= h:help no-trunc timeout=',
                                'docker buildx policy eval': 'builder= D:debug fields= f:file= h:help '
                                                             'platform= print',
                                'docker buildx policy test': 'builder= D:debug filename= h:help run=',
                                'docker buildx prune': 'a:all builder= D:debug filter= f:force h:help '
                                                       'max-used-space= min-free-space= reserved-space= '
                                                       'timeout= verbose',
                                'docker buildx rm': 'all-inactive builder= D:debug f:force h:help '
                                                    'keep-daemon keep-state timeout=',
                                'docker buildx stop': 'builder= D:debug h:help',
                                'docker buildx use': 'builder= D:debug default global h:help',
                                'docker buildx version': 'builder= D:debug h:help'},
                   'sources': {'docker buildx b': ('https://github.com/docker/buildx/releases/download/v0.39.1/buildx-v0.39.1.linux-amd64',
                                                   'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/root.go',
                                                   'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/build.go'),
                               'docker buildx bake': ('https://github.com/docker/buildx/releases/download/v0.39.1/buildx-v0.39.1.linux-amd64',
                                                      'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/root.go',
                                                      'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/bake.go'),
                               'docker buildx build': ('https://github.com/docker/buildx/releases/download/v0.39.1/buildx-v0.39.1.linux-amd64',
                                                       'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/root.go',
                                                       'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/build.go'),
                               'docker buildx create': ('https://github.com/docker/buildx/releases/download/v0.39.1/buildx-v0.39.1.linux-amd64',
                                                        'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/root.go',
                                                        'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/create.go'),
                               'docker buildx dap build': ('https://github.com/docker/buildx/releases/download/v0.39.1/buildx-v0.39.1.linux-amd64',
                                                           'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/root.go'),
                               'docker buildx dial-stdio': ('https://github.com/docker/buildx/releases/download/v0.39.1/buildx-v0.39.1.linux-amd64',
                                                            'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/root.go'),
                               'docker buildx du': ('https://github.com/docker/buildx/releases/download/v0.39.1/buildx-v0.39.1.linux-amd64',
                                                    'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/root.go'),
                               'docker buildx f': ('https://github.com/docker/buildx/releases/download/v0.39.1/buildx-v0.39.1.linux-amd64',
                                                   'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/root.go',
                                                   'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/bake.go'),
                               'docker buildx history export': ('https://github.com/docker/buildx/releases/download/v0.39.1/buildx-v0.39.1.linux-amd64',
                                                                'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/root.go'),
                               'docker buildx history import': ('https://github.com/docker/buildx/releases/download/v0.39.1/buildx-v0.39.1.linux-amd64',
                                                                'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/root.go'),
                               'docker buildx history inspect': ('https://github.com/docker/buildx/releases/download/v0.39.1/buildx-v0.39.1.linux-amd64',
                                                                 'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/root.go'),
                               'docker buildx history inspect attachment': ('https://github.com/docker/buildx/releases/download/v0.39.1/buildx-v0.39.1.linux-amd64',
                                                                            'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/root.go'),
                               'docker buildx history logs': ('https://github.com/docker/buildx/releases/download/v0.39.1/buildx-v0.39.1.linux-amd64',
                                                              'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/root.go'),
                               'docker buildx history ls': ('https://github.com/docker/buildx/releases/download/v0.39.1/buildx-v0.39.1.linux-amd64',
                                                            'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/root.go'),
                               'docker buildx history open': ('https://github.com/docker/buildx/releases/download/v0.39.1/buildx-v0.39.1.linux-amd64',
                                                              'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/root.go'),
                               'docker buildx history rm': ('https://github.com/docker/buildx/releases/download/v0.39.1/buildx-v0.39.1.linux-amd64',
                                                            'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/root.go'),
                               'docker buildx history trace': ('https://github.com/docker/buildx/releases/download/v0.39.1/buildx-v0.39.1.linux-amd64',
                                                               'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/root.go'),
                               'docker buildx imagetools create': ('https://github.com/docker/buildx/releases/download/v0.39.1/buildx-v0.39.1.linux-amd64',
                                                                   'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/root.go'),
                               'docker buildx imagetools inspect': ('https://github.com/docker/buildx/releases/download/v0.39.1/buildx-v0.39.1.linux-amd64',
                                                                    'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/root.go'),
                               'docker buildx inspect': ('https://github.com/docker/buildx/releases/download/v0.39.1/buildx-v0.39.1.linux-amd64',
                                                         'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/root.go'),
                               'docker buildx ls': ('https://github.com/docker/buildx/releases/download/v0.39.1/buildx-v0.39.1.linux-amd64',
                                                    'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/root.go',
                                                    'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/ls.go'),
                               'docker buildx policy eval': ('https://github.com/docker/buildx/releases/download/v0.39.1/buildx-v0.39.1.linux-amd64',
                                                             'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/root.go',
                                                             'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/policy/eval.go'),
                               'docker buildx policy test': ('https://github.com/docker/buildx/releases/download/v0.39.1/buildx-v0.39.1.linux-amd64',
                                                             'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/root.go'),
                               'docker buildx prune': ('https://github.com/docker/buildx/releases/download/v0.39.1/buildx-v0.39.1.linux-amd64',
                                                       'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/root.go',
                                                       'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/prune.go'),
                               'docker buildx rm': ('https://github.com/docker/buildx/releases/download/v0.39.1/buildx-v0.39.1.linux-amd64',
                                                    'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/root.go'),
                               'docker buildx stop': ('https://github.com/docker/buildx/releases/download/v0.39.1/buildx-v0.39.1.linux-amd64',
                                                      'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/root.go'),
                               'docker buildx use': ('https://github.com/docker/buildx/releases/download/v0.39.1/buildx-v0.39.1.linux-amd64',
                                                     'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/root.go'),
                               'docker buildx version': ('https://github.com/docker/buildx/releases/download/v0.39.1/buildx-v0.39.1.linux-amd64',
                                                         'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/root.go',
                                                         'https://github.com/docker/buildx/blob/334b63fe2bb0f0e89a8fd067704a0d113f57ec25/commands/version.go')}}}

BUILDX_0391_ROUTES = {'docker buildx b': {2: ['--builder', '--debug', '-D']},
 'docker buildx bake': {2: ['--builder', '--debug', '-D']},
 'docker buildx build': {2: ['--builder', '--debug', '-D']},
 'docker buildx create': {2: ['--builder', '--debug', '-D']},
 'docker buildx dap build': {2: ['--builder', '--debug', '-D'], 3: ['--builder', '--debug', '-D']},
 'docker buildx dial-stdio': {2: ['--builder', '--debug', '-D']},
 'docker buildx du': {2: ['--builder', '--debug', '-D']},
 'docker buildx f': {2: ['--builder', '--debug', '-D']},
 'docker buildx history export': {2: ['--builder', '--debug', '-D'], 3: ['--builder', '--debug', '-D']},
 'docker buildx history import': {2: ['--builder', '--debug', '-D'], 3: ['--builder', '--debug', '-D']},
 'docker buildx history inspect': {2: ['--builder', '--debug', '-D'], 3: ['--builder', '--debug', '-D']},
 'docker buildx history inspect attachment': {2: ['--builder', '--debug', '-D'],
                                              3: ['--builder', '--debug', '-D'],
                                              4: ['--builder', '--debug', '-D']},
 'docker buildx history logs': {2: ['--builder', '--debug', '-D'], 3: ['--builder', '--debug', '-D']},
 'docker buildx history ls': {2: ['--builder', '--debug', '-D'], 3: ['--builder', '--debug', '-D']},
 'docker buildx history open': {2: ['--builder', '--debug', '-D'], 3: ['--builder', '--debug', '-D']},
 'docker buildx history rm': {2: ['--builder', '--debug', '-D'], 3: ['--builder', '--debug', '-D']},
 'docker buildx history trace': {2: ['--builder', '--debug', '-D'], 3: ['--builder', '--debug', '-D']},
 'docker buildx imagetools create': {2: ['--builder', '--debug', '-D'], 3: ['--builder', '--debug', '-D']},
 'docker buildx imagetools inspect': {2: ['--builder', '--debug', '-D'], 3: ['--builder', '--debug', '-D']},
 'docker buildx inspect': {2: ['--builder', '--debug', '-D']},
 'docker buildx ls': {2: ['--builder', '--debug', '-D']},
 'docker buildx policy eval': {2: ['--builder', '--debug', '-D'], 3: ['--builder', '--debug', '-D']},
 'docker buildx policy test': {2: ['--builder', '--debug', '-D'], 3: ['--builder', '--debug', '-D']},
 'docker buildx prune': {2: ['--builder', '--debug', '-D']},
 'docker buildx rm': {2: ['--builder', '--debug', '-D']},
 'docker buildx stop': {2: ['--builder', '--debug', '-D']},
 'docker buildx use': {2: ['--builder', '--debug', '-D']},
 'docker buildx version': {2: ['--builder', '--debug', '-D']}}

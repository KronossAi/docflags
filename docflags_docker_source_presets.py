"""Supplemental Docker CLI 27.5.1 source-attested flags and aliases."""

DOCKER_ROOT_OPTIONS = {'--config': ('--config', True),
 '--context': ('--context', True),
 '--debug': ('--debug', False),
 '--host': ('--host', True),
 '--log-level': ('--log-level', True),
 '--tls': ('--tls', False),
 '--tlscacert': ('--tlscacert', True),
 '--tlscert': ('--tlscert', True),
 '--tlskey': ('--tlskey', True),
 '--tlsverify': ('--tlsverify', False),
 '-D': ('--debug', False),
 '-H': ('--host', True),
 '-c': ('--context', True),
 '-l': ('--log-level', True)}

DOCKER_SOURCE_EXTRA = {'docker create': {'--dns-opt': ('--dns-option', True),
                   '--net': ('--network', True),
                   '--net-alias': ('--network-alias', True)},
 'docker exec': {'-h': ('--help', False)},
 'docker images': {'-h': ('--help', False)},
 'docker inspect': {'-h': ('--help', False)},
 'docker login': {'-h': ('--help', False)},
 'docker logs': {'-h': ('--help', False)},
 'docker network create': {'--internal': ('--internal', False),
                           '--ipv6': ('--ipv6', False),
                           '-h': ('--help', False)},
 'docker network ls': {'-h': ('--help', False)},
 'docker pull': {'-h': ('--help', False)},
 'docker push': {'-h': ('--help', False)},
 'docker restart': {'-h': ('--help', False)},
 'docker rm': {'-h': ('--help', False)},
 'docker rmi': {'-h': ('--help', False)},
 'docker run': {'--dns-opt': ('--dns-option', True),
                '--net': ('--network', True),
                '--net-alias': ('--network-alias', True)},
 'docker start': {'-h': ('--help', False)},
 'docker stop': {'-h': ('--help', False)},
 'docker volume create': {'--name': ('--name', True), '-h': ('--help', False)},
 'docker volume ls': {'-h': ('--help', False)}}

DOCKER_SOURCE_ALIASES = {'docker container create': 'docker create',
 'docker container exec': 'docker exec',
 'docker container list': 'docker ps',
 'docker container logs': 'docker logs',
 'docker container ls': 'docker ps',
 'docker container ps': 'docker ps',
 'docker container remove': 'docker rm',
 'docker container restart': 'docker restart',
 'docker container rm': 'docker rm',
 'docker container run': 'docker run',
 'docker container start': 'docker start',
 'docker container stop': 'docker stop',
 'docker container update': 'docker update',
 'docker image list': 'docker images',
 'docker image ls': 'docker images',
 'docker image pull': 'docker pull',
 'docker image push': 'docker push',
 'docker image remove': 'docker rmi',
 'docker image rm': 'docker rmi',
 'docker image rmi': 'docker rmi',
 'docker network list': 'docker network ls',
 'docker remove': 'docker rm',
 'docker volume list': 'docker volume ls'}

DOCKER_SOURCE_NEW = {'docker container inspect': 'f:format= h:help s:size',
 'docker create': 'add-host= annotation= a:attach= blkio-weight= blkio-weight-device= cap-add= '
                  'cap-drop= cgroup-parent= cgroupns= cidfile= cpu-count= cpu-percent= cpu-period= '
                  'cpu-quota= cpu-rt-period= cpu-rt-runtime= c:cpu-shares= cpus= cpuset-cpus= '
                  'cpuset-mems= device= device-cgroup-rule= device-read-bps= device-read-iops= '
                  'device-write-bps= device-write-iops= disable-content-trust dns= dns-option= '
                  'dns-search= domainname= entrypoint= e:env= env-file= expose= gpus= group-add= '
                  'health-cmd= health-interval= health-retries= health-start-interval= '
                  'health-start-period= health-timeout= help h:hostname= init i:interactive '
                  'io-maxbandwidth= io-maxiops= ip= ip6= ipc= isolation= kernel-memory= l:label= '
                  'label-file= link= link-local-ip= log-driver= log-opt= mac-address= m:memory= '
                  'memory-reservation= memory-swap= memory-swappiness= mount= name= network= '
                  'network-alias= no-healthcheck oom-kill-disable oom-score-adj= pid= pids-limit= '
                  'platform= privileged p:publish= P:publish-all pull= q:quiet read-only restart= '
                  'rm runtime= security-opt= shm-size= stop-signal= stop-timeout= storage-opt= '
                  'sysctl= tmpfs= t:tty ulimit= u:user= userns= uts= v:volume= volume-driver= '
                  'volumes-from= w:workdir=',
 'docker image inspect': 'f:format= h:help',
 'docker update': 'blkio-weight= cpu-period= cpu-quota= cpu-rt-period= cpu-rt-runtime= '
                  'c:cpu-shares= cpus= cpuset-cpus= cpuset-mems= h:help kernel-memory= m:memory= '
                  'memory-reservation= memory-swap= pids-limit= restart='}

DOCKER_NEW_SOURCES = {'docker container inspect': 'https://github.com/docker/cli/blob/v27.5.1/cli/command/container/inspect.go',
 'docker create': 'https://github.com/docker/cli/blob/v27.5.1/cli/command/container/create.go',
 'docker image inspect': 'https://github.com/docker/cli/blob/v27.5.1/cli/command/image/inspect.go',
 'docker update': 'https://github.com/docker/cli/blob/v27.5.1/cli/command/container/update.go'}

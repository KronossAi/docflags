"""Resolve commands using freshly exported static source graph evidence."""
from collections import defaultdict
import re
from docflags_shell import OPAQUE
MAX_CHILDREN=32


def subcommand_list(children, *, closed=False):
    truncated=len(children)>MAX_CHILDREN
    return {'known_subcommands':children[:MAX_CHILDREN], 'subcommands_truncated':truncated,
            'subcommands_complete':closed and not truncated, 'subcommand_graph_complete':closed}


TOKEN=re.compile(r'[A-Za-z][A-Za-z0-9._-]{0,63}\Z');CHILD=re.compile(r'[a-z][a-z0-9_-]{0,63}\Z')

def _names(report,family):
    for entry in report.get('entrypoints',[]):yield entry.get('entrypoint') if family=='python' else entry.get('command')
    yield report.get('binary');yield from report.get('binaries',[])

class SourceCommandResolver:
    def __init__(self,exports,selected_roots=(),ambiguous=()):
        self.graphs={};identities=defaultdict(set);self.selected=set(selected_roots);self.ambiguous={key[0] for key in ambiguous if key}
        for family,report,export in exports:
            for name in _names(report,family):
                if isinstance(name,str) and TOKEN.fullmatch(name):identities[name].add(family)
            for name,row in export.get('commands',{}).items():
                key=tuple(name.split())
                if not key or len(key)>32 or not all(TOKEN.fullmatch(part) for part in key):continue
                identities[key[0]].add(family);self.graphs.setdefault((key[0],family),{})[key]=row
        self.ambiguous.update(root for root,families in identities.items() if len(families)>1)
        self.by_root={root:(family,rows) for (root,family),rows in self.graphs.items() if (root,) in rows and root not in self.ambiguous};self.known_roots=set(identities)
    def positive_prefix(self,words):
        if not words or words[0] in self.selected or words[0] not in self.by_root:return None
        _,rows=self.by_root[words[0]]
        return next((tuple(words[:n]) for n in range(min(len(words),32),0,-1) if tuple(words[:n]) in rows),None)
    def expected_children(self,name):
        key=tuple(name.split())
        if not key or key[0] not in self.by_root:return []
        _,rows=self.by_root[key[0]]
        # Retain one overflow item internally to distinguish exactly full lists.
        return sorted(child[-1] for child in rows if len(child)==len(key)+1 and child[:-1]==key)[:MAX_CHILDREN+1]
    def resolve(self,words):
        if not words:return None
        root=str(words[0]);key=(root,)
        if root in self.selected:return None
        if root in self.ambiguous:return root,'source-command-ambiguous'
        if root not in self.by_root:return (root,'source-command-unresolved') if root in self.known_roots else None
        family,rows=self.by_root[root];i=1
        while True:
            row=rows[key];parent=row.get('is_parent') is True
            if not parent:return ' '.join(key),'source-command-resolved'
            contract=row.get('argparse_contract',{}) if family=='python' else {};required=contract.get('required_subcommand') is True
            if i>=len(words):return ' '.join(key),'source-subcommand-missing' if required else 'source-command-resolved'
            token=str(words[i]);name,sep,_=token.partition('=')
            if token=='--' or OPAQUE in token:return ' '.join(key),'source-subcommand-unresolved'
            if token.startswith('-'):
                if name in set(contract.get('early_options',()))|{'--help','-h'} and not sep and name in row.get('options',{}):return ' '.join(key),'source-command-resolved'
                if family!='python' or not contract:return ' '.join(key),'source-subcommand-unresolved'
                spec=row.get('options',{}).get(name)
                if not spec or type(spec[1]) is not bool or (sep and not spec[1]):return ' '.join(key),'source-subcommand-unresolved'
                if spec[1] and not sep:
                    i+=1
                    if i>=len(words) or str(words[i]).startswith('-') or OPAQUE in str(words[i]):return ' '.join(key),'source-subcommand-unresolved'
                i+=1;continue
            child=(*key,token)
            if child in rows:key=child;i+=1;continue
            if required and CHILD.fullmatch(token):return ' '.join(key),'source-subcommand-rejected'
            return ' '.join(key),'source-subcommand-unresolved'

# Exact Azure 2.94.1 native registration and help controls; seven
# mismatching groups were excluded. Installed extensions are not inferred.
AZURE_BUILTIN_CHILDREN = {'az account': ('clear',
                'get-access-token',
                'list',
                'list-locations',
                'lock',
                'management-group',
                'set',
                'show'),
 'az acr': ('agentpool',
            'artifact-streaming',
            'build',
            'cache',
            'check-health',
            'check-name',
            'config',
            'connected-registry',
            'create',
            'credential',
            'credential-set',
            'delete',
            'encryption',
            'helm',
            'identity',
            'import',
            'list',
            'login',
            'manifest',
            'network-rule',
            'pack',
            'private-endpoint-connection',
            'private-link-resource',
            'replication',
            'repository',
            'run',
            'scope-map',
            'show',
            'show-endpoints',
            'show-usage',
            'task',
            'taskrun',
            'token',
            'update',
            'webhook'),
 'az ad': ('app', 'group', 'signed-in-user', 'sp', 'user'),
 'az aks': ('approuting',
            'browse',
            'check-acr',
            'command',
            'connection',
            'create',
            'delete',
            'disable-addons',
            'enable-addons',
            'get-credentials',
            'get-upgrades',
            'get-versions',
            'identity-binding',
            'install-cli',
            'install-desktop',
            'list',
            'machine',
            'maintenanceconfiguration',
            'mesh',
            'namespace',
            'nodepool',
            'oidc-issuer',
            'operation-abort',
            'remove-dev-spaces',
            'rotate-certs',
            'safeguards',
            'scale',
            'show',
            'snapshot',
            'start',
            'stop',
            'trustedaccess',
            'update',
            'update-credentials',
            'upgrade',
            'use-dev-spaces',
            'wait'),
 'az appconfig': ('create',
                  'credential',
                  'delete',
                  'enhanced-feature-flag',
                  'feature',
                  'identity',
                  'kv',
                  'list',
                  'list-deleted',
                  'network-security-perimeter-configuration',
                  'purge',
                  'recover',
                  'replica',
                  'revision',
                  'show',
                  'show-deleted',
                  'snapshot',
                  'update'),
 'az appservice': ('ase', 'domain', 'hybrid-connection', 'list-locations', 'plan', 'vnet-integration'),
 'az container': ('attach',
                  'container-group-profile',
                  'create',
                  'delete',
                  'exec',
                  'export',
                  'list',
                  'logs',
                  'restart',
                  'show',
                  'start',
                  'stop'),
 'az cosmosdb': ('cassandra',
                 'check-name-exists',
                 'collection',
                 'create',
                 'database',
                 'delete',
                 'failover-priority-change',
                 'fleet',
                 'fleetspace',
                 'gremlin',
                 'identity',
                 'keys',
                 'list',
                 'list-connection-strings',
                 'list-keys',
                 'list-read-only-keys',
                 'locations',
                 'mongodb',
                 'network-rule',
                 'offline-region',
                 'postgres',
                 'private-endpoint-connection',
                 'private-link-resource',
                 'regenerate-key',
                 'restorable-database-account',
                 'restore',
                 'service',
                 'show',
                 'sql',
                 'table',
                 'update'),
 'az deployment': ('cancel',
                   'create',
                   'delete',
                   'export',
                   'group',
                   'list',
                   'mg',
                   'operation',
                   'show',
                   'sub',
                   'tenant',
                   'validate',
                   'wait'),
 'az eventgrid': ('domain',
                  'event-subscription',
                  'extension-topic',
                  'partner',
                  'system-topic',
                  'topic',
                  'topic-type'),
 'az eventhubs': ('cluster', 'eventhub', 'georecovery-alias', 'namespace'),
 'az functionapp': ('config',
                    'connection',
                    'cors',
                    'create',
                    'delete',
                    'deploy',
                    'deployment',
                    'flex-migration',
                    'function',
                    'hybrid-connection',
                    'identity',
                    'keys',
                    'list',
                    'list-consumption-locations',
                    'list-flexconsumption-locations',
                    'list-flexconsumption-runtimes',
                    'list-runtimes',
                    'log',
                    'plan',
                    'restart',
                    'runtime',
                    'scale',
                    'show',
                    'start',
                    'stop',
                    'update',
                    'update-strategy',
                    'vnet-integration'),
 'az group': ('create',
              'delete',
              'deployment',
              'exists',
              'export',
              'list',
              'lock',
              'show',
              'update',
              'wait'),
 'az keyvault': ('backup',
                 'certificate',
                 'check-name',
                 'create',
                 'delete',
                 'delete-policy',
                 'ekm-connection',
                 'key',
                 'list',
                 'list-deleted',
                 'network-rule',
                 'private-endpoint-connection',
                 'private-link-resource',
                 'purge',
                 'recover',
                 'region',
                 'restore',
                 'role',
                 'secret',
                 'security-domain',
                 'set-policy',
                 'setting',
                 'show',
                 'show-deleted',
                 'update',
                 'update-hsm',
                 'wait',
                 'wait-hsm'),
 'az lock': ('create', 'delete', 'list', 'show', 'update'),
 'az monitor': ('account',
                'action-group',
                'activity-log',
                'autoscale',
                'clone',
                'dashboard',
                'diagnostic-settings',
                'log-analytics',
                'log-profiles',
                'metrics',
                'private-link-scope',
                'sli',
                'trace-association'),
 'az policy': ('assignment',
               'attestation',
               'definition',
               'enrollment',
               'event',
               'exemption',
               'metadata',
               'remediation',
               'set-definition',
               'state'),
 'az redis': ('access-policy',
              'access-policy-assignment',
              'create',
              'delete',
              'export',
              'firewall-rules',
              'flush',
              'force-reboot',
              'identity',
              'import',
              'import-method',
              'list',
              'list-keys',
              'patch-schedule',
              'regenerate-keys',
              'server-link',
              'show',
              'update'),
 'az resource': ('create',
                 'delete',
                 'invoke-action',
                 'link',
                 'list',
                 'lock',
                 'move',
                 'patch',
                 'show',
                 'tag',
                 'update',
                 'wait'),
 'az role': ('assignment', 'definition', 'deny-assignment'),
 'az sql': ('db',
            'dw',
            'elastic-pool',
            'failover-group',
            'instance-failover-group',
            'instance-pool',
            'list-usages',
            'mi',
            'midb',
            'recoverable-midb',
            'server',
            'show-usage',
            'stg',
            'virtual-cluster',
            'vm'),
 'az tag': ('add-value', 'create', 'delete', 'list', 'remove-value', 'update'),
 'az webapp': ('auth',
               'browse',
               'config',
               'connection',
               'cors',
               'create',
               'create-remote-connection',
               'delete',
               'deleted',
               'deploy',
               'deployment',
               'exec',
               'hybrid-connection',
               'identity',
               'last-known-good',
               'list',
               'list-instances',
               'list-runtimes',
               'log',
               'managed-traffic',
               'restart',
               'secure-build',
               'show',
               'silo',
               'sitecontainers',
               'ssh',
               'start',
               'stop',
               'traffic-routing',
               'troubleshoot',
               'up',
               'update',
               'vnet-integration',
               'webjob')}

KIND_ROOTS=frozenset({'build','completion','create','delete','export','get','help','load','version','__complete','__completeNoDesc'})
def builtin_command_resolution(words,selected):
    if not words:return None
    if words[0]=='az' and 'azure-cli-2.94.1' in selected and len(words)>=3:
        group=' '.join(map(str,words[:2]));child=str(words[2]);children=AZURE_BUILTIN_CHILDREN.get(group)
        if children and CHILD.fullmatch(child) and child not in children:
            # Native absence is proven only in the isolated built-in registry.
            # A locally installed extension may supply an additional command.
            return group,'catalog-subcommand-absent-built-in'
    if words[0]!='kind' or 'kind-0.33.0' not in selected:return None
    i=1
    while i<len(words):
        token=str(words[i])
        if token in {'--help','-h','--version','--'} or OPAQUE in token:return None
        if token in {'--quiet','-q'}:i+=1;continue
        if token in {'--verbosity','-v'}:
            i+=1
            if i>=len(words) or not re.fullmatch(r'[0-9]{1,9}',str(words[i])):return None
            i+=1;continue
        if re.fullmatch(r'--verbosity=[0-9]{1,9}',token):i+=1;continue
        if token.startswith('-'):return None
        if token in KIND_ROOTS:
            return ('kind '+token,'catalog-command-resolved') if i+1==len(words) or str(words[i+1]) in {'-h','--help'} else None
        if CHILD.fullmatch(token):return 'kind','catalog-subcommand-rejected'
        return None
    return None

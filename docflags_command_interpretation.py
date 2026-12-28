"""Bounded definitions and argument checks for automatically resolved commands.

Freshly extracted source catalogs and explicitly selected exact version catalogs
are the only sources of authority. Never import project code, execute examples,
infer runtime versions, or retain supplied argument values.
"""
from collections import Counter
from docflags import ContractWords,compile_scan,route_record,source_lint
from docflags_presets import PRESETS
from docflags_shell import OPAQUE
from docflags_command_detection import subcommand_list

MAX_DEFINITIONS=256
MAX_OPTIONS=8192
MAX_PER_DEFINITION=1024
MAX_FINDINGS=256
MAX_REFERENCES=8


def materialize(family,export):
    if family=='python':from docflags_source_catalog import _materialize_verified_export as load
    elif family=='cobra':from docflags_cobra import _materialize_verified_export as load
    elif family=='commander':from docflags_commander import _materialize_verified_export as load
    elif family=='clap':from docflags_clap import _materialize_verified_export as load
    elif family=='picocli':from docflags_picocli import _materialize_verified_export as load
    elif family=='dotnet':from docflags_dotnet import _materialize_verified_export as load
    elif family=='yargs':from docflags_yargs import _materialize_verified_export as load
    else:raise ValueError('unsupported verified source family')
    return load(export)


class CommandInterpreter:
    def __init__(self,specs,plan,exports,resolver):
        self.specs=specs;self.plan=plan;self.resolver=resolver;self.sources={};self.source_metadata={}
        for family,_,export in exports:
            if not export.get('commands'):continue
            source=materialize(family,export)
            self.sources[family]=(source,compile_scan(source,'structured'))
            self.source_metadata[family]={k:v for k,v in export.items() if k.endswith('_version') and isinstance(v,str) and len(v)<=32 and all(c.isdigit() or c=='.' for c in v)}
        self.definitions={};self.counts=Counter();self.findings=[];self.option_count=0;self.truncated=False;self.standalone_sources={};self.help_observations=[];self.repository_help_observations=[];self.repository_completion_observations=[];self.repository_cross_reference_observations=[]

    def resolve_routed(self,words):
        """Use established framework-specific routing, never guess parent arity."""
        if not words or words[0] in self.resolver.selected or words[0] not in self.resolver.by_root:return None
        family,_=self.resolver.by_root[words[0]]
        if family not in self.sources:return None
        _,plan=self.sources[family];_,key=route_record(words,plan,structured=True)
        if key is not None and len(key)>1:return ' '.join(key),'source-command-resolved'
        return None

    def _scope(self,name,status,key):
        parts=tuple(name.split())
        if status in {'selected-catalog-prefix','opaque-arguments-known-prefix'} and (key or parts) in self.specs:
            target=key or parts
            if target!=parts:return None
            owner=self.plan.owners.get(target)
            if not owner:return None
            return self.specs,self.plan,target,owner,None
        if status in {'source-command-resolved','source-subcommand-rejected','source-subcommand-missing','source-subcommand-unresolved','opaque-arguments-known-prefix'} and parts and parts[0] in self.resolver.by_root:
            family,rows=self.resolver.by_root[parts[0]]
            if family in self.sources and parts in rows:
                specs,plan=self.sources[family]
                if parts in specs:return specs,plan,parts,family,rows[parts]
        return None

    def _definition(self,scope,display_name=None,children_override=None):
        specs,plan,key,owner,row=scope;name=display_name or ' '.join(key);identity=(name,owner)
        if identity in self.definitions:return
        if len(self.definitions)>=MAX_DEFINITIONS:self.truncated=True;return
        flags=specs[key];contract=getattr(flags,'argparse_contract',{});enums=getattr(flags,'enum_contract',{}).get('choices',{})
        conditional=getattr(flags,'conditional_options',{})
        required={a for r in contract.get('required_options',[]) for a in r['aliases']}
        choices=contract.get('literal_choices',{});numbers=contract.get('numeric_types',{})
        refs=[];children=[]
        if row is None:
            refs=list(PRESETS[owner]['sources'].get(name,()))[:MAX_REFERENCES]
            # Selected parent scopes may only have a partial command inventory.
            children=sorted({p[len(key)] for p in specs if p[:len(key)]==key and len(p)>len(key)})
            family,version=owner.rsplit('-',1)
            provenance={'kind':'exact-versioned-catalog','preset':owner,'family':family,'version':'1.35.0' if owner=='kubectl-1.35' else version,'source_urls':refs}
        else:
            source=row.get('source') or {};provenance={'kind':'static-project-source','framework':owner,**self.source_metadata.get(owner,{})}
            if isinstance(source,dict):provenance['source']={k:source[k] for k in ('file','sha256','line') if k in source}
            deps=row.get('source_dependencies',[])
            if isinstance(deps,list):provenance['dependencies']=[{k:d[k] for k in ('file','sha256') if k in d} for d in deps[:MAX_REFERENCES] if isinstance(d,dict)]
            children=self.resolver.expected_children(name) if children_override is None else children_override
        options=[]
        for flag,(canonical,takes) in sorted(flags.items()):
            if self.option_count>=MAX_OPTIONS or len(options)>=MAX_PER_DEFINITION:self.truncated=True;break
            option={'spelling':flag,'canonical':canonical,'arity':'one-value' if takes is True else 'no-required-separate-value' if takes is False else 'unknown'}
            if flag in conditional:option['availability']='conditional'
            if flag in required:option['required']=True
            if flag in numbers:option['value_type']=numbers[flag]
            if flag in choices:option['literal_choices']=choices[flag][:64]
            elif flag in enums:option['literal_choices']=enums[flag][:64]
            if flag in contract.get('integer_choices',{}):option['integer_choices']=contract['integer_choices'][flag][:64]
            if flag in contract.get('early_options',[]):option['terminates_parser']=True
            options.append(option);self.option_count+=1
        self.definitions[identity]={'command':name,'provenance':provenance,'known_option_spellings':len(flags),'options':options,
            'options_truncated':len(options)<len(flags),**subcommand_list(children,closed=row is not None),
            'required_subcommand':True if contract.get('required_subcommand') is True else None,
            'scope_kind':'parent' if (row is not None and row.get('is_parent') is True) or children else 'leaf-or-unobserved-children',
            'positional_semantics':'not-inferred','runtime_behavior':'not-validated'}

    def consume_document_target(self,resolved,line,location):
        self.counts['records']+=1
        self.counts[resolved['status']]+=1
        scope=resolved['scope']
        if scope is None:
            self.counts['definition-unresolved']+=1
            return
        self._definition(scope)
        start=len(self.findings)
        self._check_scope(scope,resolved['words'],line,location)
        for finding in self.findings[start:]:
            finding['preset']=scope[3]
            finding['version_target']=resolved['target']

    def consume_supplied_help(self,target,specs,provenance,words,location,opaque):
        """Recognize only literal spellings; an incomplete help list is not a parser."""
        name=' '.join(target);identity=(name,provenance[target]['kind']);flags=specs[target]
        repository=identity[1]=='repository-help-reference'
        completion=identity[1]=='repository-completion-reference'
        cross=identity[1]=='repository-cross-reference'
        counter='repository-cross-reference' if cross else 'repository-completion' if completion else 'repository-help' if repository else 'supplied-help'
        observations=self.repository_cross_reference_observations if cross else self.repository_completion_observations if completion else self.repository_help_observations if repository else self.help_observations
        self.counts['records']+=1
        self.counts[counter+'-prefix']+=1
        self.counts['definition-unresolved']+=1
        if identity not in self.definitions:
            if len(self.definitions)>=MAX_DEFINITIONS:self.truncated=True
            else:
                options=[]
                for flag,(canonical,takes) in sorted(flags.items()):
                    if self.option_count>=MAX_OPTIONS or len(options)>=MAX_PER_DEFINITION:self.truncated=True;break
                    option={'spelling':flag,'canonical':canonical,
                        'arity':'unknown' if cross else ('completion-suggests-value' if takes is True else 'unknown') if completion else 'documented-value' if takes is True else 'no-documented-required-separate-value'}
                    if cross:option['reference_evidence']=flags.reference_details[flag]
                    options.append(option)
                    self.option_count+=1
                self.definitions[identity]={'command':name,'provenance':provenance[target],
                    'known_option_spellings':len(flags),'options':options,'options_truncated':len(options)<len(flags),
                    **subcommand_list(sorted({k[len(target)] for k in specs if k[:len(target)]==target and len(k)>len(target)})),
                    'scope_kind':'cross-reference-evidence-only' if cross else 'completion-suggestions-only' if completion else 'help-snapshot-only',
                    'argument_contract':'positive-evidence-only','positional_semantics':'not-inferred','runtime_behavior':'not-validated'}
        if opaque:
            self.counts['arguments-opaque']+=1
            return
        tail=words[len(target):]
        # Record spellings along a conservative leading option run. Never
        # report values, infer clusters, or claim the parser reached a token.
        from docflags_discovery import OPAQUE_NAME
        import re
        i=0
        while i<len(tail):
            token=str(tail[i]);flag,sep,_=token.partition('=')
            if flag=='--' or not re.fullmatch(r'--?[A-Za-z0-9][A-Za-z0-9_-]{0,63}',flag) or OPAQUE_NAME.fullmatch(flag.lstrip('-')):
                break
            # A multi-character short form might be a cluster or attached
            # argument, so only observe it if the exact spelling is listed.
            if not flag.startswith('--') and len(flag)>2 and flag not in flags:break
            status=(flags.reference_details[flag]['status'] if cross else 'suggested-spelling' if completion else 'documented-spelling') if flag in flags else 'spelling-not-observed'
            self.counts[counter+':'+status]+=1
            if len(self.help_observations)+len(self.repository_help_observations)+len(self.repository_completion_observations)+len(self.repository_cross_reference_observations)>=MAX_FINDINGS:self.truncated=True
            else:
                observation={**location,'command':name,'flag':flag,'status':status}
                if cross and flag in flags:observation['reference_evidence']=flags.reference_details[flag]
                observations.append(observation)
            if flag not in flags or flag in {'-h','--help','--version'} or completion or cross:break
            i+=1
            if flags[flag][1] is True and not sep:
                if i>=len(tail) or str(tail[i]).startswith('-'):break
                i+=1
            elif sep and flags[flag][1] is not True:break

    def consume_project_task(self, task, words, line, location, project_tasks):
        self.counts['records'] += 1
        self.counts['project-task-declared'] += 1
        name=task['command'];family=task['family'];identity=(name,family)
        definition=self.definitions.get(identity)
        if definition is None:
            if len(self.definitions)>=MAX_DEFINITIONS:
                self.truncated=True
                return
            definition={'command':name,'provenance':{'kind':'static-project-task',
                        'declaration_kind':family,'source':task['source']},
                        'known_option_spellings':None,'options':[],
                        'options_truncated':False,'known_subcommands':[],
                        'subcommands_complete':False,'runtime_behavior':'not-validated',
                        'positional_semantics':'not-inferred','scope_kind':'project-task',
                        'argument_contract':'declaration-only'}
            self.definitions[identity]=definition
        # A wrapper must be an exact, known command prefix with no fixed
        # arguments; otherwise flags could belong to a different parser.
        tail=words[task['prefix_length']:]
        body=project_tasks.bodies.get(task['name']) if task['forwardable'] else None
        scope=None
        if body:
            source=self.resolver.positive_prefix(body)
            if source==tuple(body):
                scope=self._scope(' '.join(body),'source-command-resolved',None)
            if scope is None:
                _,key=route_record(body,self.plan,structured=True)
                if key==tuple(body):
                    scope=self._scope(' '.join(body),'selected-catalog-prefix',key)
        if scope is None or (tail and tail[0]!='--'):
            self.counts['project-task-argument-unresolved']+=1
            return
        combined=list(body)+list(tail[1:] if tail else [])
        # A forwarded subcommand or dispatcher option can select a different
        # parser. Preserve the existing routing rules; do not check it as
        # part of the original root if its identity changes.
        _,scope_plan,target,_,row=scope
        if row is None:
            combined,routed=route_record(combined,scope_plan,structured=True)
            if routed!=target:
                self.counts['project-task-argument-unresolved']+=1
                return
        definition['argument_contract']='literal-npm-forwarding'
        definition['delegated_command']=' '.join(body)
        self._definition(scope)
        self.counts['project-task-delegated-check']+=1
        self._check_scope(scope,combined,line,location,task_name=name)

    def consume_local_file(self,name,definition):
        self.counts['records']+=1
        self.counts['local-source-file-declared']+=1
        self.counts['definition-unresolved']+=1
        identity=(name,'local-file')
        if identity not in self.definitions:
            if len(self.definitions)>=MAX_DEFINITIONS:
                self.truncated=True;return
            self.definitions[identity]={'command':name,'provenance':{'kind':'static-project-source','source':definition['source'],'source_kind':definition['source_kind']},
                'known_option_spellings':None,'options':[],'options_truncated':False,
                'scope_kind':'local-file-declaration','argument_contract':'not-established',
                'known_subcommands':[],'subcommands_complete':False,
                'positional_semantics':'not-inferred','runtime_behavior':'not-validated'}

    def consume_local_script(self,name,contract,words,line,location):
        from docflags_local_scripts import check_getopts,check_case_parser
        framework=contract.get('framework','shell-getopts')
        self.counts['records']+=1
        self.counts['local-script-contract']+=1
        identity=(name,framework)
        if identity not in self.definitions:
            options=[]
            if len(self.definitions)>=MAX_DEFINITIONS:
                self.truncated=True
            else:
                for flag,takes in sorted(contract['options'].items()):
                    if self.option_count>=MAX_OPTIONS:
                        self.truncated=True;break
                    option={'spelling':flag,'canonical':contract.get('canonical',{}).get(flag,flag),'arity':'one-value' if takes else 'no-required-separate-value'}
                    if framework=='node-util-parseargs':
                        option['accepted_forms']=['separate-value','attached-value'] if takes else ['switch']
                    if framework=='go-stdlib-flag':
                        typ=contract['types'].get(flag.lstrip('-'))
                        if typ is not None:option['value_type']=typ
                        option['accepted_forms']=['separate-value','attached-value'] if takes else ['switch','attached-value']
                        if flag in contract['early_options']:option['terminates_parser']=True
                    if framework=='shell-case-argv':
                        option['accepted_forms']=contract['modes'][flag]
                        if flag in contract['early_options']:option['terminates_parser']=True
                    options.append(option)
                    self.option_count+=1
                self.definitions[identity]={'command':name,'provenance':{'kind':'static-project-source','framework':framework,'source':contract['source']},
                    'known_option_spellings':len(contract['options']),'options':options,'options_truncated':len(options)<len(contract['options']),
                    'scope_kind':contract.get('scope_kind','initial-getopts-parser'),'known_subcommands':[],'subcommands_complete':False,
                    'positional_semantics':'not-inferred','runtime_behavior':'not-validated'}
                if framework=='node-util-parseargs':
                    definition=self.definitions[identity]
                    definition['positional_semantics']='allowed' if contract['allow_positionals'] else 'rejected'
                    if 'manifest' in contract:definition['provenance']['manifest']=contract['manifest']
                    if 'module_manifest' in contract:definition['provenance']['module_manifest']=contract['module_manifest']
                elif framework=='go-stdlib-flag':
                    self.definitions[identity]['positional_semantics']='first-positional-ends-flag-parsing'
        if framework=='go-stdlib-flag':
            from docflags_go_flag import check_go_flag
            state,flag=check_go_flag(words,contract)
        elif framework=='node-util-parseargs':
            from docflags_node_parseargs import check_node_parseargs
            state,flag=check_node_parseargs(words,contract)
        elif framework=='shell-case-argv':state,flag=check_case_parser(words,contract)
        else:state,flag=check_getopts(words,contract['options'])
        self.counts['argument-check-attempted']+=1
        self.counts['parser:'+state]+=1
        if flag is not None:
            self.counts['records-with-findings']+=1
            self.counts['findings']+=1
            if len(self.findings)>=MAX_FINDINGS:self.truncated=True
            else:self.findings.append({'file':location['file'],'line':line,'command':name,'flag':flag,'kind':state})

    def standalone_python_resolution(self,export,arguments,invocation):
        from docflags_command_detection import SourceCommandResolver
        rootrow=export['commands']['standalone-python'];source=rootrow['source']
        identity=(source.get('file'),source.get('sha256'))
        if identity not in self.standalone_sources:
            if len(self.standalone_sources)>=64:return None
            specs=materialize('python',export);plan=compile_scan(specs,'structured')
            resolver=SourceCommandResolver([('python',{},export)])
            self.standalone_sources[identity]=(specs,plan,resolver)
        specs,plan,resolver=self.standalone_sources[identity]
        words=['standalone-python',*arguments]
        resolution=resolver.resolve(words)
        _,key=route_record(words,plan,structured=True)
        if key is not None and len(key)>1:
            resolution=(' '.join(key),'source-command-resolved')
        if resolution is None:return None
        command,status=resolution;key=tuple(command.split());row=export['commands'].get(command)
        if row is None:return None
        name=invocation+(' '+ ' '.join(key[1:]) if len(key)>1 else '')
        return {'name':name,'status':status,'scope':(specs,plan,key,'python',row),'words':words,
                'children':resolver.expected_children(command)}

    def consume_standalone_python(self,resolved,line,location):
        self.counts['records']+=1;self.counts['standalone-python-contract']+=1
        name,status,scope=resolved['name'],resolved['status'],resolved['scope']
        self._definition(scope,display_name=name,children_override=resolved['children'])
        if status in {'source-subcommand-rejected','source-subcommand-missing'}:
            self.counts['command-rejected']+=1;return
        if status!='source-command-resolved':self.counts['definition-unresolved']+=1;return
        self._check_scope(scope,resolved['words'],line,location,display_name=name)

    def consume(self,name,status,words,key,line,location,opaque):
        self.counts['records']+=1
        scope=self._scope(name,status,key)
        if scope:self._definition(scope)
        elif status in {'catalog-command-resolved','catalog-subcommand-rejected'}:
            from docflags_command_detection import KIND_ROOTS
            ident=('kind','kind-0.33.0')
            if ident not in self.definitions and len(self.definitions)<MAX_DEFINITIONS:
                self.definitions[ident]={'command':'kind','provenance':{'kind':'exact-versioned-command-inventory','preset':'kind-0.33.0','source_urls':['https://github.com/kubernetes-sigs/kind/blob/407a9675e6d9af1200b5f57f9ca52ec6cdacce74/pkg/cmd/kind/root.go']},'known_subcommands':sorted(KIND_ROOTS),'known_option_spellings':None,'options':[],'options_truncated':False,'runtime_behavior':'not-validated'}
        elif status=='catalog-subcommand-absent-built-in':
            from docflags_command_detection import AZURE_BUILTIN_CHILDREN
            ident=(name,'azure-cli-2.94.1')
            if ident not in self.definitions and len(self.definitions)<MAX_DEFINITIONS:
                self.definitions[ident]={'command':name,'provenance':{'kind':'exact-versioned-built-in-command-inventory','preset':'azure-cli-2.94.1','source_urls':['https://pypi.org/project/azure-cli/2.94.1/#files','https://pypi.org/project/azure-cli-core/2.94.1/#files']},'known_subcommands':list(AZURE_BUILTIN_CHILDREN[name]),'known_option_spellings':None,'options':[],'options_truncated':False,'scope_kind':'built-in-only','runtime_behavior':'not-validated','external_extensions':'not-evaluated'}
            self.counts['built-in-subcommand-absent']+=1
            self.counts['definition-unresolved']+=1
            return
        if status in {'source-subcommand-rejected','source-subcommand-missing','catalog-subcommand-rejected'}:
            self.counts['command-rejected']+=1;return
        if opaque:
            self.counts['arguments-opaque']+=1
            if scope:self._check_literal_prefix(scope,words,line,location)
            return
        if not scope or status not in {'selected-catalog-prefix','source-command-resolved'}:
            self.counts['definition-unresolved']+=1;return
        self._check_scope(scope,words,line,location)

    def _check_literal_prefix(self,scope,words,line,location):
        specs,plan,target,owner,row=scope
        if row is not None or owner not in {'docker-27.5.1','buildx-0.20.1','buildx-0.39.1'}:return
        if not any(str(word).startswith('-') and word!='--' for word in words[len(target):]):return
        routed,key=route_record(words,plan,structured=True)
        if key!=target:return
        found,matched=source_lint('',specs,shell_mode='structured',strict_options=True,
                                  records=[(line,routed,target)],scan_plan=plan)
        if matched!=1:return
        self.counts['prefix-option-check-attempted']+=1
        # The omitted word may have fulfilled a required value or changed the
        # later parser state. Only proven earlier unknown spellings survive.
        confirmed=[f for f in found if f.get('kind','unknown-option') in {'unknown-option','unknown-short-option'}]
        self.counts['prefix-option-findings']+=len(confirmed)
        self._record_findings(confirmed,' '.join(target),line,location,validation_scope='literal-prefix-only')

    def _check_scope(self,scope,words,line,location,task_name=None,display_name=None):
        specs,plan,target,owner,row=scope
        name=display_name or ' '.join(target)
        if row is not None:
            original=words;words,routed=route_record(words,plan,structured=True)
            if routed!=target:self.counts['argument-routing-unresolved']+=1;return
            if hasattr(specs.get((original[0],)),'argparse_contract'):words=ContractWords(words,original)
        findings,matched=source_lint('',specs,shell_mode='structured',strict_options=True,records=[(line,words,target)],scan_plan=plan,on_check_status=lambda _,state:self.counts.update(['parser:'+state]))
        if matched!=1: self.counts['argument-routing-unresolved']+=1;return
        self.counts['argument-check-attempted']+=1
        if display_name:
            findings=[{**f,'command':display_name} for f in findings]
        self._record_findings(findings,name,line,location,task_name=task_name)

    def _record_findings(self,findings,name,line,location,task_name=None,validation_scope=None):
        if findings:self.counts['records-with-findings']+=1
        for f in findings:
            self.counts['findings']+=1
            if len(self.findings)>=MAX_FINDINGS:self.truncated=True;continue
            # Existing linter emits names, not values; retain only bounded
            # spelling and position. Never include pasted arguments or text.
            from docflags_discovery import OPAQUE_NAME
            flag=str(f.get('flag',''))
            flag=flag if len(flag)<=128 and not OPAQUE_NAME.fullmatch(flag.lstrip('-')) and OPAQUE not in flag else '<redacted>'
            result={'file':location['file'],'line':f.get('flag_line',line),'command':f.get('command',name),'flag':flag,'kind':f.get('kind','unknown-option')}
            if task_name is not None:result['project_task']=task_name
            if validation_scope is not None:result['validation_scope']=validation_scope
            if 'column' in f:result['column']=f['column']
            if f.get('suggestion'):result['suggestion']=f['suggestion']
            self.findings.append(result)

    def report(self):
        return {'schema':'docflags-command-interpretation/v1','definition':'Command definitions and attempted option checks from exact catalog or freshly verified static source; supplied help, discovered manuals and completion reference files are positive evidence only. Unresolved data stays unknown; no argument values, project execution, or inferred runtime success.','summary':dict(sorted(self.counts.items())),
                'definitions':sorted(self.definitions.values(),key=lambda d:(d['command'],str(d['provenance']))),'findings':self.findings,'truncated':self.truncated,**({'supplied_help_observations':self.help_observations} if self.help_observations else {}),**({'repository_help_observations':self.repository_help_observations} if self.repository_help_observations else {}),**({'repository_completion_observations':self.repository_completion_observations} if self.repository_completion_observations else {}),**({'repository_cross_reference_observations':self.repository_cross_reference_observations} if self.repository_cross_reference_observations else {})}

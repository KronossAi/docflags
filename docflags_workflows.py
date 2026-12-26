"""Bounded, data-only GitHub Actions run-step extraction using optional PyYAML.

Only parser events and scalar/node structure are inspected; no constructors,
expressions, workflow actions, user code or commands execute. YAML aliases,
anchors, duplicate keys, explicit tags and complex or folded scalars abstain.
"""
import re

MAX_BYTES=256*1024
MAX_EVENTS=20000
MAX_DEPTH=32
MAX_RUN=16384
_SHELLS={'bash','sh','pwsh','powershell','cmd'}
_RUNNER=re.compile(r'(ubuntu-(?:latest|[0-9]{2}\.[0-9]{2})(?:-arm)?|macos-(?:latest|[0-9]+)(?:-intel)?|windows-(?:latest|2022|2025|2025-vs2026))\Z')


def blocks(text,scope_events=None):
    """Yield original physical start, shell label, exact lines and indentation."""
    def event(name):
        if scope_events is not None:scope_events[name]+=1
    try:import yaml
    except ImportError as exc:
        raise ValueError('GitHub workflow analysis requires docflags[workflows] (PyYAML 6.0.3)') from exc
    if len(text.encode('utf-8'))>MAX_BYTES:
        event('workflow-input-limit');yield 1,'workflow-input-limit',[''],0;return
    try:
        depth=0;docs=0
        for index,e in enumerate(yaml.parse(text,Loader=yaml.BaseLoader)):
            if index>=MAX_EVENTS:raise ValueError('event limit')
            if isinstance(e,yaml.events.AliasEvent) or getattr(e,'anchor',None) is not None or getattr(e,'tag',None) is not None:raise ValueError('unknown YAML semantics')
            if isinstance(e,yaml.events.DocumentStartEvent):
                docs+=1
                if docs>1 or e.version or e.tags:raise ValueError('multiple documents or directives')
            if isinstance(e,(yaml.events.MappingStartEvent,yaml.events.SequenceStartEvent)):
                depth+=1
                if depth>MAX_DEPTH:raise ValueError('nesting limit')
            elif isinstance(e,(yaml.events.MappingEndEvent,yaml.events.SequenceEndEvent)):depth-=1
            elif isinstance(e,yaml.events.ScalarEvent) and len(e.value)>MAX_RUN:raise ValueError('scalar limit')
        root=yaml.compose(text,Loader=yaml.BaseLoader)
        def mapping(node):
            if not isinstance(node,yaml.nodes.MappingNode):return {}
            out={}
            for k,v in node.value:
                if not isinstance(k,yaml.nodes.ScalarNode) or k.value in out or k.value=='<<':raise ValueError('ambiguous mapping')
                out[k.value]=v
            return out
        def visit(node):
            if isinstance(node,yaml.nodes.MappingNode):
                for child in mapping(node).values():visit(child)
            elif isinstance(node,yaml.nodes.SequenceNode):
                for child in node.value:visit(child)
        visit(root);workflow=mapping(root)
    except (yaml.YAMLError,ValueError,RecursionError):
        event('workflow-ambiguous-yaml');yield 1,'workflow-ambiguous-yaml',[''],0;return
    def scalar(node):return node.value if isinstance(node,yaml.nodes.ScalarNode) else None
    def default_shell(parent):
        if 'defaults' in parent and not isinstance(parent['defaults'],yaml.nodes.MappingNode):return True,None
        defaults=mapping(parent.get('defaults'))
        if 'run' in defaults and not isinstance(defaults['run'],yaml.nodes.MappingNode):return True,None
        run=mapping(defaults.get('run'))
        return ('shell' in run,scalar(run.get('shell')))
    def body(node):
        if not isinstance(node,yaml.nodes.ScalarNode) or '${{' in node.value:return None
        raw=text[node.start_mark.index:node.end_mark.index]
        if node.style is None and '\n' not in raw and raw==node.value:
            return node.start_mark.line+1,[raw],node.start_mark.column
        if node.style in ('"',"'") and '\n' not in raw and raw[1:-1]==node.value:
            return node.start_mark.line+1,[node.value],node.start_mark.column+1
        if node.style!='|':return None
        physical=raw.splitlines()[1:]
        nonblank=[len(x)-len(x.lstrip(' ')) for x in physical if x.strip()]
        if not nonblank:return None
        indent=min(nonblank);values=[x[indent:] if x.strip() else '' for x in physical]
        # Compare actual YAML-decoded content, not a heuristic reconstruction.
        expected=node.value.splitlines()
        while values and values[-1]=='':values.pop()
        while expected and expected[-1]=='':expected.pop()
        if values!=expected:return None
        return node.start_mark.line+2,values,indent
    wf_default=default_shell(workflow)
    for job_node in mapping(workflow.get('jobs')).values():
        job=mapping(job_node);steps=job.get('steps')
        if not isinstance(steps,yaml.nodes.SequenceNode):continue
        runner=scalar(job.get('runs-on')) or '';job_default=default_shell(job)
        for step_node in steps.value:
            step=mapping(step_node)
            if 'run' not in step:continue
            run=step['run'];line=run.start_mark.line+1
            if 'uses' in step or 'uses' in job:
                event('workflow-ambiguous-run-step');yield line,'workflow-ambiguous-run-step',[''],0;continue
            if 'shell' in step:shell=scalar(step['shell'])
            elif job_default[0]:shell=job_default[1]
            elif wf_default[0]:shell=wf_default[1]
            elif _RUNNER.fullmatch(runner):
                shell='pwsh' if runner.startswith('windows-') else 'sh' if 'container' in job else 'bash'
                if 'container' in job and not runner.startswith('ubuntu-'):shell=None
            else:shell=None
            if _RUNNER.fullmatch(runner) and ((shell in {'cmd','powershell'} and not runner.startswith('windows-')) or (shell=='sh' and runner.startswith('windows-'))):shell=None
            if shell not in _SHELLS:
                event('workflow-unverified-shell');yield line,'workflow-unverified-shell',[''],0;continue
            extracted=body(run)
            if extracted is None:
                event('workflow-unverified-run-scalar');yield line,'workflow-unverified-run-scalar',[''],0;continue
            start,values,indent=extracted
            yield start,shell,values,indent

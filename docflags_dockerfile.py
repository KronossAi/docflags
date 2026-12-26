"""Bounded Dockerfile RUN extraction. No build, image pull, shell or target code runs."""
import json
import re
from docflags_shell import LocatedWord

_INSTRUCTION=re.compile(r'^\s*([A-Za-z]+)[ \t]+(.*)$')
_HEREDOC=re.compile(r'<<(-?)([A-Za-z_][A-Za-z0-9_]{0,63})(?=[ \t]|$)')
_SHELLS={('/bin/sh','-c'):'sh',('sh','-c'):'sh',('/bin/bash','-c'):'bash',('bash','-c'):'bash',
         ('/bin/bash','-o','pipefail','-c'):'bash',('bash','-o','pipefail','-c'):'bash',('/bin/zsh','-c'):'zsh',('zsh','-c'):'zsh',
         ('cmd','/S','/C'):'cmd',('cmd.exe','/S','/C'):'cmd',('powershell','-Command'):'powershell',('pwsh','-Command'):'pwsh'}
MAX_LOGICAL=16384
MAX_CONTINUATIONS=512


def exec_tokens(line,*,positions=False,origins=None,reasons=None):
    """Decode only a literal JSON argv array, without shell expansion or wrappers."""
    def reject():
        if reasons is not None:reasons.append('unsupported-dockerfile-exec-array')
        return []
    if len(line)>MAX_LOGICAL:return reject()
    decoder=json.JSONDecoder();source=(line,origins,[x[0] for x in origins]) if positions and origins else None
    words=[];i=0
    def space():
        nonlocal i
        while i<len(line) and line[i] in ' \t':i+=1
    space()
    if i>=len(line) or line[i]!='[':return reject()
    i+=1;space()
    while i<len(line):
        if line[i]!='"' or len(words)>=2048:return reject()
        start=i
        try:value,i=decoder.raw_decode(line,i)
        except (ValueError,RecursionError):return reject()
        if not isinstance(value,str) or any(ord(c)<32 or 0xD800<=ord(c)<=0xDFFF for c in value):return reject()
        words.append(LocatedWord(value,start+1,i-1,source) if positions and value.startswith('-') else value)
        space()
        if i<len(line) and line[i]==']':
            i+=1;space()
            return words if i==len(line) and words and words[0] else reject()
        if i>=len(line) or line[i]!=',':return reject()
        i+=1;space()
    return reject()


def records(text,scope_events=None):
    """Yield RUN's literal argv or explicitly identified shell body with coordinates.

    Unknown/inherited shells, frontend flags and heredocs are explicit skipped
    records. The interpreter is reset at FROM; no image configuration is read.
    """
    def event(name):
        if scope_events is not None:scope_events[name]+=1
    lines=text.splitlines();i=0;shell=None;stage=False;explicit_shell=False;declared_shell=None
    while i<len(lines):
        raw=lines[i];stripped=raw.strip();i+=1
        if not stripped:continue
        if stripped.startswith('#'):
            if re.match(r'^#\s*escape\s*=',stripped,re.I) and not re.fullmatch(r'#\s*escape\s*=\s*\\',stripped,re.I):
                event('dockerfile-unsupported-parser-directive');return
            if re.match(r'^#\s*syntax\s*=',stripped,re.I) and not re.fullmatch(r'#\s*syntax\s*=\s*(?:docker\.io/)?docker/dockerfile(?::[A-Za-z0-9_.-]+)?',stripped,re.I):
                event('dockerfile-unsupported-parser-directive');return
            if stage and (match:=re.fullmatch(r'# docflags:shell=(sh|bash|zsh|cmd|powershell|pwsh)',stripped)):
                # Explicit documentation target, not a discovery of image config.
                if explicit_shell:
                    if shell!=match[1]:event('dockerfile-conflicting-shell-declaration')
                elif declared_shell is None or declared_shell==match[1]:
                    declared_shell=match[1];shell=match[1];event('dockerfile-declared-shell')
                else:
                    declared_shell='conflicting';shell=None;event('dockerfile-conflicting-shell-declaration')
            continue
        match=_INSTRUCTION.fullmatch(raw)
        if not match:event('dockerfile-unrecognized-instruction');return
        instruction,body=match[1].upper(),match[2];first=i
        origins=[(0,i,match.start(2)+1)];parts=[body];size=len(body)
        ambiguous=False
        while parts[-1].rstrip().endswith('\\'):
            if not parts[-1].endswith('\\') or parts[-1].endswith('\\\\') or len(parts)>=MAX_CONTINUATIONS:
                ambiguous=True;break
            parts[-1]=parts[-1][:-1];size-=1
            while i<len(lines) and lines[i].lstrip().startswith('#'):i+=1
            if i>=len(lines) or not lines[i].strip():ambiguous=True;break
            value=lines[i];i+=1;origins.append((size,i,1));parts.append(value);size+=len(value)
            if size>MAX_LOGICAL:ambiguous=True;break
        if ambiguous or size>MAX_LOGICAL:
            event('dockerfile-ambiguous-continuation');return
        body=''.join(parts)
        if '<<' in body:
            if instruction=='RUN':yield first,'',[], 'dockerfile-heredoc'
            if body.count('<<')!=1 or not (header:=_HEREDOC.search(body)):
                event('dockerfile-ambiguous-heredoc');return
            delimiter=header[2]
            while i<len(lines) and (lines[i].lstrip('\t') if header[1] else lines[i])!=delimiter:i+=1
            if i>=len(lines):event('dockerfile-unterminated-heredoc');return
            i+=1;event('dockerfile-heredoc-skipped');continue
        if instruction=='FROM':shell=None;stage=True;explicit_shell=False;declared_shell=None;continue
        if instruction=='SHELL' and stage:
            values=exec_tokens(body);shell=_SHELLS.get(tuple(values));explicit_shell=True;continue
        if instruction!='RUN':continue
        if not stage:yield first,'',[],'dockerfile-unverified-shell';continue
        if body.startswith('--'):
            # Native BuildKit parser separates leading RUN frontend flags.
            # Only exact bounded simple literal forms, entirely on the first
            # physical line, can be removed without guessing an argv boundary.
            removed=0
            while body[removed:].startswith('--'):
                flag=re.match(r'(--(?:mount=[A-Za-z0-9_.,=:/@-]+|network=(?:default|none|host)|security=(?:sandbox|insecure)))[ \t]+',body[removed:])
                if not flag:break
                removed+=flag.end()
            if not removed or body[removed:].startswith('--') or (len(origins)>1 and removed>=origins[1][0]):
                yield first,'',[],'dockerfile-frontend-flags';continue
            body=body[removed:];origins=[(0,origins[0][1],origins[0][2]+removed),*((offset-removed,row,col) for offset,row,col in origins[1:])]
            event('dockerfile-literal-frontend-flags')
        if body.lstrip().startswith('['):
            yield first,body,origins,'dockerfile-exec';continue
        if shell is None:
            yield first,'',[],'dockerfile-unverified-shell';continue
        yield first,body,origins,shell

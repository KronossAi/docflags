"""Conservative literal subset of PowerShell native-command argument syntax.

No PowerShell engine or user code runs. Dynamic expressions, splatting, stop
parsing, redirection and compound commands are deliberately not inferred.
"""
import re
from docflags_shell import LocatedWord

LANGUAGES={'powershell','pwsh','ps1','posh','powershell-session','pwsh-session','azurepowershell','azurepowershell-interactive'}
PROMPT=re.compile(r'^PS(?: [^>\r\n]+)?>[ \t]+',re.I)
MAX_LINE=16384


def here_terminator(line):
    """Return a closing marker only for a header outside quotes and comments."""
    end=len(line.rstrip(' \t'))
    if end<2 or line[end-2:end] not in ('@"',"@'"):return None
    quote=None;i=0
    while i<end-2:
        c=line[i]
        if c=='`' and quote!="'":
            i+=2;continue
        if quote:
            if c==quote:
                if line[i+1]==quote:i+=2;continue
                quote=None
        elif c in "'\"":quote=c
        elif c=='#' and (not i or line[i-1].isspace()):return None
        elif line.startswith('<#',i):
            close=line.find('#>',i+2)
            if close<0:return None
            i=close+2;continue
        i+=1
    if not quote and i==end-2 and (not i or line[i-1].isspace() or line[i-1] in '=([{,;|'):
        return line[end-1]+'@'
    return None


def leading_comments(line):
    """Mask leading block comments without moving any subsequent tokens."""
    i=0
    while i<len(line):
        if line[i] in ' \t':i+=1;continue
        if not line.startswith('<#',i):break
        close=line.find('#>',i+2)
        if close<0:return None
        i=close+2
    return ' '*i+line[i:]


def tokens(logical,*,positions=False,origins=None, reasons=None):
    def reject(reason):
        if reasons is not None:
            reasons.append(reason)
        return []

    if len(logical)>MAX_LINE or any(c in logical for c in '\0\r\u2018\u2019\u201c\u201d'):return reject('powershell-limit-or-unsupported-character')
    words=[];word=None;start=0;quote=None;i=0
    source=(logical,origins,[x[0] for x in origins]) if positions and origins else None
    def flush(end):
        nonlocal word
        if word is None:return True
        val=''.join(word);word=None
        if val=='--%' or len(words)>=2048:return False
        words.append(LocatedWord(val,start,end,source) if positions and val.startswith('-') else val)
        return True
    while i<len(logical):
        c=logical[i];nextchar=logical[i+1:i+2]
        if quote!= "'" and c=='`' and nextchar=='\n':i+=2;continue
        if quote:
            if c==quote:
                if nextchar==quote:word.append(c);i+=2;continue
                quote=None;i+=1;continue
            if quote=='"' and c in '$`':return reject('unresolved-expansion')
            if c=='\n':return reject('unsupported-multiline-syntax')
            word.append(c);i+=1;continue
        if c in ' \t':
            if not flush(i):return reject('powershell-stop-parsing-or-limit')
            i+=1;continue
        if c=='#' and word is None:break
        if c in '\n`$|&;<>()[]{}' or (c=='@' and word is None):return reject('unsupported-powershell-syntax')
        if word is None:start=i;word=[]
        if c in "'\"":quote=c
        else:word.append(c)
        i+=1
    if quote:return reject('malformed-quoting-or-escape')
    if not flush(i):return reject('powershell-stop-parsing-or-limit')
    return words


def continues(line):
    if not line.endswith('`') or (len(line)-len(line.rstrip('`')))%2==0:return False
    quote=None;i=0;boundary=True
    while i<len(line):
        c=line[i];n=line[i+1:i+2]
        if quote:
            if c==quote:
                if n==quote:i+=2;continue
                quote=None
            elif quote=='"' and c=='`':
                if not n:return True
                i+=2;continue
            i+=1;continue
        if c=='#' and boundary:return False
        if c=='`':
            if not n:return True
            i+=2;boundary=False;continue
        if c in "'\"":quote=c;boundary=False
        else:boundary=c.isspace()
        i+=1
    return False

def may_open_multiline_data(line):
    """Stop a fence on ambiguous data/control constructs spanning lines."""
    quote=None;stack=[];i=0
    while i<len(line):
        c=line[i];n=line[i+1:i+2]
        if quote!='\'' and c=='`':i+=2;continue
        if quote:
            if c==quote:
                if n==quote:i+=2;continue
                quote=None
            i+=1;continue
        if c in "'\"":quote=c
        elif c=='#' and (i==0 or line[i-1].isspace()):break
        elif c=='<' and n=='#' and '#>' not in line[i+2:]:return True
        elif c in '({[':stack.append(c)
        elif c in ')}]' and stack:stack.pop()
        i+=1
    return quote is not None or bool(stack) or line[:i].rstrip().endswith(('|','&&','||'))


def filesystem_move_item(words, flags):
    """Check only literal Windows FileSystem cmdlet binding, not provider behavior.

    PowerShell binds named parameters case-insensitively and accepts unique
    abbreviations. Unknown-provider/dynamic or ambiguous shapes abstain.
    No command, file operation, or PowerShell engine is run.
    """
    path_pattern=re.compile(r'(?:[A-Za-z]:[\\/]|\.{1,2}[\\/])[^*?\[\]<>|:\x00\r\n]+\Z')
    lookup={name.casefold():spec for name,spec in flags.items()}
    paths=[];positional=[];unknown=None;seen=set();i=1
    while i<len(words):
        token=words[i];name,sep,value=str(token).partition(':')
        if str(token).startswith('-'):
            if not re.fullmatch(r'-[A-Za-z][A-Za-z0-9]{0,63}',name):return 'powershell-binding-unresolved',None
            folded=name.casefold();spec=lookup.get(folded)
            if spec is None:
                matches={v for k,v in lookup.items() if k.startswith(folded)}
                if len(matches)==1:spec=next(iter(matches))
                elif matches:return 'powershell-ambiguous-parameter',None
                else:
                    if unknown is not None or sep:return 'powershell-binding-unresolved',None
                    unknown=token;i+=1;continue
            canonical,takes=spec
            if canonical in seen:return 'powershell-binding-unresolved',None
            seen.add(canonical)
            if not takes:
                if sep:return 'powershell-binding-unresolved',None
            else:
                if not sep:
                    i+=1
                    if i>=len(words) or str(words[i]).startswith('-'):return 'powershell-binding-unresolved',None
                    value=str(words[i])
                if canonical in {'-Path','-LiteralPath','-Destination'}:
                    if not path_pattern.fullmatch(value):return 'powershell-provider-unresolved',None
                    paths.append((canonical,value))
                else:
                    # No value semantics or binding of specialized types claimed.
                    if not re.fullmatch(r'[A-Za-z0-9_.-]{1,128}',value):return 'powershell-binding-unresolved',None
        else:
            if not path_pattern.fullmatch(str(token)):return 'powershell-provider-unresolved',None
            positional.append(str(token))
        i+=1
    named={p for p,_ in paths}
    if '-Path' in named and '-LiteralPath' in named:return 'powershell-binding-unresolved',None
    if unknown is not None:
        # A native FileSystem WhatIf control established NamedParameterNotFound;
        # require a literal filesystem path shape, not an arbitrary provider.
        if not (paths or positional):return 'powershell-provider-unresolved',None
        return 'unknown-option',unknown
    # Destination is optional, but only two explicitly bound literal paths
    # reach the supported parser end in this bounded contract.
    required_positional=(not bool(named & {'-Path','-LiteralPath'}))+('-Destination' not in named)
    if len(positional)!=required_positional or ('-LiteralPath' in named and len(positional)>1):
        return 'powershell-binding-unresolved',None
    if len(paths)+len(positional)!=2:return 'powershell-binding-unresolved',None
    return 'scanned-to-parser-end',None

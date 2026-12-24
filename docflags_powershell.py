"""Conservative literal subset of PowerShell native-command argument syntax.

No PowerShell engine or user code runs. Dynamic expressions, splatting, stop
parsing, redirection and compound commands are deliberately not inferred.
"""
import re
from docflags_shell import LocatedWord

LANGUAGES={'powershell','pwsh','ps1','posh','powershell-session','pwsh-session','azurepowershell','azurepowershell-interactive'}
PROMPT=re.compile(r'^PS(?: [^>\r\n]+)?>[ \t]+',re.I)
HERE_HEADER=re.compile(r'@([\'\"])[ \t]*$')
MAX_LINE=16384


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

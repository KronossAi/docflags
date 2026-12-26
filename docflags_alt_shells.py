"""Conservative native-command subsets for explicitly labelled Fish and CMD.

No prompt inference, expansion, evaluation, control-flow or shell execution.
Fish reuses the POSIX tokenizer only after excluding divergent syntax. CMD
preserves Windows path separators and permits only simple double quotes.
"""
import re
from docflags_shell import LocatedWord,command_segments

FISH={'fish'}
CMD={'cmd','batch','bat'}
LANGUAGES=FISH|CMD
_FISH_CONTROL={'if','else','end','switch','case','for','while','function','begin','and','or','not','time','break','continue','return','exec','eval','source','command','builtin','set','read','sudo','env'}
_CMD_CONTROL={'if','else','for','call','goto','exit','setlocal','endlocal','set','shift','start','cmd','cmd.exe','powershell','pwsh','echo','rem','pause'}
_NAME=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]*\Z')


def comment(line,language):
    value=line.lstrip(' \t')
    return value.startswith('#') if language in FISH else bool(re.match(r'(?i)^(?:@?rem(?:[ \t]|$)|::)',value))


def multiline_boundary(line,language):
    """An excluded control/multiline line cannot turn its body into commands."""
    value=line.lstrip(' \t')
    first=value.split(None,1)[0].casefold() if value else ''
    if language in FISH:
        return first in _FISH_CONTROL or any(c in value for c in '();&|{}') or value.rstrip().endswith('\\') or value.count('"')%2 or value.count("'")%2
    return first.lstrip('@') in {'if','else','for','call','goto','exit'} or value.startswith(':') or any(c in value for c in '()&|') or value.rstrip().endswith('^') or value.count('"')%2


def tokens(logical,language,*,positions=False,origins=None,reasons=None):
    def reject(reason):
        if reasons is not None:reasons.append(reason)
        return []
    if len(logical)>16384 or any(ord(c)<32 and c!='\t' for c in logical):return reject('alternate-shell-limit-or-control-character')
    text=logical.lstrip(' \t')
    if not text or comment(text,language):return []
    if language in FISH:
        if any(c in logical for c in '\\$`~*?[]{}();&|<>'):return reject('unsupported-fish-syntax')
        first=text.split(None,1)[0]
        if not _NAME.fullmatch(first) or first in _FISH_CONTROL:return reject('unsupported-fish-control-or-wrapper')
        segments=command_segments(logical,positions=positions,origins=origins,reasons=reasons)
        return segments[0] if len(segments)==1 else []
    if language not in CMD:raise ValueError('unsupported alternate shell')
    if any(c in logical for c in "%!^&|<>()$`;'\u2018\u2019\u201c\u201d"):return reject('unsupported-cmd-syntax')
    # Windows backslash before a quote changes CRT parsing. Do not guess this
    # or mixed/concatenated quote syntax; ordinary Windows paths stay literal.
    if '\\"' in logical:return reject('ambiguous-cmd-quote-escape')
    words=[];i=0;source=(logical,origins,[x[0] for x in origins]) if positions and origins else None
    while i<len(logical):
        while i<len(logical) and logical[i] in ' \t':i+=1
        if i==len(logical):break
        start=i;plain=[]
        while i<len(logical) and logical[i] not in ' \t"':plain.append(logical[i]);i+=1
        if i<len(logical) and logical[i]=='"':
            if plain and not ''.join(plain).endswith('='):return reject('ambiguous-cmd-quote-concatenation')
            i+=1;close=logical.find('"',i)
            if close<0:return reject('malformed-cmd-quoting')
            plain.append(logical[i:close]);i=close+1
            if i<len(logical) and logical[i] not in ' \t':return reject('ambiguous-cmd-quote-concatenation')
        value=''.join(plain)
        if len(words)>=2048:return reject('alternate-shell-word-limit')
        words.append(LocatedWord(value,start,i,source) if positions and value.startswith('-') else value)
    if not words or not _NAME.fullmatch(words[0]) or words[0].casefold() in _CMD_CONTROL:return reject('unsupported-cmd-control-or-wrapper')
    return words

"""Conservative discovery of explicitly labeled shell documentation blocks."""
import re

SHELL_LANGUAGES = {'bash', 'sh', 'shell', 'zsh', 'console', 'shell-session', 'terminal','powershell','pwsh','ps1','posh','powershell-session','pwsh-session','azurecli','azurecli-interactive','azurepowershell','azurepowershell-interactive'}
FORMAT_EXTENSIONS = {'rst': {'.rst', '.rest'}, 'asciidoc': {'.adoc', '.asciidoc'}}
RST_DIRECTIVE = re.compile(r'^(?P<indent> *)\.\. (?:code-block|sourcecode|code)::(?:[ \t]+(?P<language>[^ \t]+))?[ \t]*$')
RST_OPTION = re.compile(r'^\s+:[\w-]+:(?:.*)$')
ADOC_STYLE = re.compile(r'^\[source,\s*(?P<language>[\w-]+)(?:,[^\]\n]+)?\]\s*$')
ADOC_LISTING = re.compile(r'^-{4,}$')
ADOC_OTHER = re.compile(r'^(?:/{4,}|\.{4,}|\+{4,})$')


def format_for_path(path):
    suffix = path.suffix.casefold()
    return next((kind for kind, extensions in FORMAT_EXTENSIONS.items() if suffix in extensions), 'markdown')


def _indent(line):
    return len(line) - len(line.lstrip(' '))


def rst_blocks(text, with_indent=False):
    lines=text.splitlines(); i=0
    while i<len(lines):
        line=lines[i]
        match=RST_DIRECTIVE.fullmatch(line)
        if not match:
            # Skip explicit comments, including directive-shaped examples in
            # their indented body. Don't skip actual note/admonition directives.
            if ((re.match(r'^ *\.\.(?:[ \t].*)?$',line) and '::' not in line)
                    or (line.rstrip().endswith('::') and not line.lstrip().startswith('.. '))):
                base=_indent(line); i+=1
                while i<len(lines) and (not lines[i].strip() or _indent(lines[i])>base):
                    i+=1
            else:
                i+=1
            continue
        base=len(match['indent']); language=(match['language'] or '').lower()
        j=i+1
        while j<len(lines) and RST_OPTION.match(lines[j]) and _indent(lines[j])>base:
            j+=1
        # A blank separator is required by the explicit code directive syntax.
        if j==len(lines) or lines[j].strip():
            i=j; continue
        while j<len(lines) and not lines[j].strip():
            j+=1
        start=j
        while j<len(lines) and (not lines[j].strip() or _indent(lines[j])>base):
            j+=1
        body=lines[start:j]
        nonblank=[_indent(value) for value in body if value.strip()]
        if language in SHELL_LANGUAGES and nonblank and min(nonblank)>base:
            level=min(nonblank)
            values=[value[level:] if value.strip() else '' for value in body]
            yield (start+1,language,values,level) if with_indent else (start+1,language,values)
        i=max(j,i+1)


def asciidoc_blocks(text, with_indent=False):
    lines=text.splitlines(); i=0
    while i<len(lines):
        style=ADOC_STYLE.fullmatch(lines[i])
        if style and i+1<len(lines) and ADOC_LISTING.fullmatch(lines[i+1]):
            delimiter=lines[i+1]; start=i+2; j=start
            while j<len(lines) and lines[j]!=delimiter:
                j+=1
            if j<len(lines) and style['language'].lower() in SHELL_LANGUAGES:
                block=(start+1,style['language'].lower(),lines[start:j])
                yield (*block,0) if with_indent else block
            i=j+1; continue
        # Unlabeled listing, literal, passthrough or comment blocks are not
        # shell source, even if they contain text resembling attributes.
        if ADOC_LISTING.fullmatch(lines[i]) or ADOC_OTHER.fullmatch(lines[i]):
            delimiter=lines[i]; i+=1
            while i<len(lines) and lines[i]!=delimiter:
                i+=1
        i+=1


def document_shell_lines(text, document_format, structured, markdown_shell_lines, prompted_fences=False, with_origins=False, with_language=False, with_literals=False, scope_events=None):
    """Reuse Markdown shell logic with original line coordinates for other formats."""
    if document_format=='markdown':
        yield from markdown_shell_lines(text,structured=structured,prompted_fences=prompted_fences,with_origins=with_origins,with_language=with_language,with_literals=with_literals,scope_events=scope_events)
        return
    if document_format not in FORMAT_EXTENSIONS:
        raise ValueError(f'unsupported document format {document_format!r}')
    extract = rst_blocks if document_format=='rst' else asciidoc_blocks
    for start, language, lines, indent in extract(text,with_indent=True):
        # A synthetic fence longer than any tilde run cannot be closed by
        # source content. Only extracted explicit code participates.
        lengths={c:max((len(m.group()) for line in lines for m in re.finditer(re.escape(c)+r'+',line)),default=0) for c in ('~','`')}
        marker=min(lengths,key=lengths.get);longest=lengths[marker]
        if longest>=16384:continue
        if language == 'terminal':
            language = 'console'
        fence=marker*max(3,longest+1)
        artificial=fence+language+'\n'+'\n'.join(lines)+'\n'+fence
        for record in markdown_shell_lines(artificial,structured=structured,with_origins=with_origins,with_language=with_language,with_literals=with_literals,scope_events=scope_events):
            lineno,command=record[:2]
            if with_origins:
                origins=[(offset,start+line-2,column+indent) for offset,line,column in record[2]]
                result=(start+lineno-2,command,origins)
                yield (*result,*record[3:])
            else:
                result=(start+lineno-2,command)
                yield (*result,*record[2:])

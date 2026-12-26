"""Conservative discovery of shell documentation blocks and explicit AWS examples."""
import re

SHELL_LANGUAGES = {'bash', 'sh', 'shell', 'zsh', 'console', 'shell-session', 'bash-session', 'sh-session', 'zsh-session', 'terminal','powershell','pwsh','ps1','posh','powershell-session','pwsh-session','azurecli','azurecli-interactive','azurepowershell','azurepowershell-interactive','fish','cmd','batch','bat'}
FORMAT_EXTENSIONS = {'rst': {'.rst', '.rest'}, 'asciidoc': {'.adoc', '.asciidoc'}, 'dockerfile': {'.dockerfile','.containerfile'}, 'github-workflow': {'.yml','.yaml'}}
RST_DIRECTIVE = re.compile(r'^(?P<indent> *)\.\. (?:code-block|sourcecode|code)::(?:[ \t]+(?P<language>[^ \t]+))?[ \t]*$')
AWS_RST_INTRO = re.compile(r"The following ``([a-z0-9][a-z0-9-]*)`` (?:example|command) (.+?)\s*::$")
AWS_RST_COMMAND = re.compile(r"aws[ \t]+[a-z0-9][a-z0-9-]*[ \t]+([a-z0-9][a-z0-9-]*)(?=[ \t]|$)")
AWS_RST_OUTPUT = re.compile(r"(?:output|response|result|log|transcript)\b|(?:shows?|displays?|returns?) (?:the |an? )?(?:output|response|result|log|transcript)\b",re.I)
RST_OPTION = re.compile(r'^\s+:[\w-]+:(?:.*)$')
ADOC_STYLE = re.compile(r'^\[source,\s*(?P<language>[\w-]+)(?:,[^\]\n]+)?\]\s*$')
ADOC_LISTING = re.compile(r'^-{4,}$')
ADOC_OTHER = re.compile(r'^(?:/{4,}|\.{4,}|\+{4,})$')


def format_for_path(path):
    suffix = path.suffix.casefold()
    if suffix in {'.yml','.yaml'}:
        return 'github-workflow' if path.parent.name=='workflows' and path.parent.parent.name=='.github' else 'markdown'
    if path.name.casefold() in {'dockerfile','containerfile'} or (path.name.casefold().startswith(('dockerfile.','containerfile.')) and suffix not in {'.md','.markdown','.mdown','.mdx','.rst','.rest','.adoc','.asciidoc'}):return 'dockerfile'
    return next((kind for kind, extensions in FORMAT_EXTENSIONS.items() if suffix in extensions), 'markdown')


def selected_document(path,include_formats):
    if path.suffix.casefold() in {'.md','.markdown','.mdown','.mkd','.mdx'}:return True
    return format_for_path(path) in include_formats


def allowed_hidden_document(path,include_formats):
    """Only a specifically opted-in workflow may traverse .github."""
    return 'github-workflow' in include_formats and format_for_path(path)=='github-workflow'


def _indent(line):
    return len(line) - len(line.lstrip(' '))


def _aws_rst_intro(lines, end):
    """Match only a bounded, top-level explicitly introduced AWS paragraph."""
    start = end
    while start > 0 and lines[start-1].strip():
        start -= 1
        if end-start >= 8 or lines[start].startswith((" ", "\t", "..")):
            return None
    if any(line.startswith((" ", "\t", "..")) for line in lines[start:end+1]):
        return None
    paragraph = " ".join(lines[start:end+1]).rstrip()
    if len(paragraph)>4096:
        return None
    matched = AWS_RST_INTRO.fullmatch(paragraph)
    if not matched or AWS_RST_OUTPUT.match(matched[2]):
        return None
    return matched[1]


def _aws_rst_literal(body, operation):
    """One literal AWS invocation with explicit Bourne line continuations.

    Do not infer unlabeled shell from output, prose, nested blocks, multiple
    commands or Windows/PowerShell continuations. The ordinary static lexer
    still checks shell syntax and rejects opaque constructs.
    """
    from docflags_shell import continues
    end=len(body)
    while end and not body[end-1].strip():
        end-=1
    body=body[:end]
    if not body or len(body)>64 or sum(map(len,body))>16384:
        return None
    if _indent(body[0])!=4 or any(not row.strip() or _indent(row)<4 for row in body):
        return None
    values=[row[4:] for row in body]
    prefix=AWS_RST_COMMAND.match(values[0])
    if not prefix or prefix[1]!=operation:
        return None
    logical=""
    for index,row in enumerate(values):
        logical+=row
        more=index<len(values)-1
        if more!=continues(logical):
            return None
        if more:
            logical+="\n"
        elif row.rstrip().endswith(("^","`")):
            return None
    return values


def rst_blocks(text, with_indent=False, *, aws_examples=False, scope_events=None):
    lines=text.splitlines(); i=0
    while i<len(lines):
        line=lines[i]
        match=RST_DIRECTIVE.fullmatch(line)
        if not match:
            # Skip explicit comments, including directive-shaped examples in
            # their indented body. Don't skip actual note/admonition directives.
            if ((re.match(r'^ *\.\.(?:[ \t].*)?$',line) and '::' not in line)
                    or (line.rstrip().endswith('::') and not line.lstrip().startswith('.. '))):
                base=_indent(line)
                operation=(_aws_rst_intro(lines,i) if aws_examples and base==0
                           and not line.startswith("..") and line.rstrip().endswith("::") else None)
                i+=1
                separated=i<len(lines) and not lines[i].strip()
                start=i
                while start<len(lines) and not lines[start].strip():
                    start+=1
                while i<len(lines) and (not lines[i].strip() or _indent(lines[i])>base):
                    i+=1
                if operation:
                    values=_aws_rst_literal(lines[start:i],operation) if separated else None
                    if values is not None:
                        block=(start+1,"aws-rst-example",values)
                        yield (*block,4) if with_indent else block
                    elif scope_events is not None:
                        scope_events["aws-rst-ambiguous-blocks"]+=1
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


def document_shell_lines(text, document_format, structured, markdown_shell_lines, prompted_fences=False, with_origins=False, with_language=False, with_literals=False, scope_events=None, aws_rst_examples=False, target_events=None, fence_events=None):
    """Reuse Markdown shell logic with original line coordinates for other formats."""
    if document_format=='dockerfile':
        if not structured:
            if scope_events is not None:scope_events['dockerfile-requires-structured']+=1
            return
        from docflags_dockerfile import records
        for lineno,line,origins,lang in records(text,scope_events):
            record=(lineno,line,origins) if with_origins else (lineno,line)
            if with_literals:record=(*record,frozenset())
            yield (*record,lang) if with_language else record
        return
    if document_format=='markdown':
        yield from markdown_shell_lines(text,structured=structured,prompted_fences=prompted_fences,with_origins=with_origins,with_language=with_language,with_literals=with_literals,scope_events=scope_events,target_events=target_events,fence_events=fence_events)
        return
    if document_format not in FORMAT_EXTENSIONS:
        raise ValueError(f'unsupported document format {document_format!r}')
    if document_format=='github-workflow':
        if not structured:
            if scope_events is not None:scope_events['workflow-requires-structured']+=1
            return
        from docflags_workflows import blocks as workflow_blocks
        blocks=workflow_blocks(text,scope_events)
    else:
        blocks=(rst_blocks(text,with_indent=True,aws_examples=aws_rst_examples,scope_events=scope_events)
                if document_format=='rst' else asciidoc_blocks(text,with_indent=True))
    for start, language, lines, indent in blocks:
        if language.startswith('workflow-'):
            result=(start,'',[]) if with_origins else (start,'')
            if with_literals:result=(*result,frozenset())
            yield (*result,language) if with_language else result
            continue
        # A synthetic fence longer than any tilde run cannot be closed by
        # source content. Only extracted explicit code participates.
        lengths={c:max((len(m.group()) for line in lines for m in re.finditer(re.escape(c)+r'+',line)),default=0) for c in ('~','`')}
        marker=min(lengths,key=lengths.get);longest=lengths[marker]
        if longest>=16384:continue
        aws_example=language=='aws-rst-example'
        if aws_example:
            language='bash'
        if language == 'terminal':
            language = 'console'
        fence=marker*max(3,longest+1)
        artificial=fence+language+'\n'+'\n'.join(lines)+'\n'+fence
        for record in markdown_shell_lines(artificial,structured=structured,with_origins=with_origins,with_language=with_language,with_literals=with_literals,scope_events=scope_events):
            lineno,command=record[:2]
            if aws_example and with_language:
                record=(*record[:-1],"aws-rst-example")
            if with_origins:
                origins=[(offset,start+line-2,column+indent) for offset,line,column in record[2]]
                result=(start+lineno-2,command,origins)
                yield (*result,*record[3:])
            else:
                result=(start+lineno-2,command)
                yield (*result,*record[2:])


def terminal_output_candidates(text):
    """Evidence for likely output within narrowly shaped Markdown shell fences.

    This is a detector presentation aid, not a lint exclusion. A mislabeled
    fence can contain both executable examples and output; only explicit
    completion/table/version or introduced configuration shapes are marked.
    No unprompted line is suppressed merely because another line has a prompt.
    """
    lines=text.splitlines()
    result={}
    i=0
    fence_re=re.compile(r'^ {0,3}(`{3,}|~{3,})([A-Za-z][A-Za-z0-9-]*)?[ \t]*$')
    completion=re.compile(r'^\$ [A-Za-z][^\n]{0,512}[ \t]\[tab\]\[tab\][ \t]*$',re.I)
    cells=re.compile(r'[ \t]{2,}')
    name=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}\Z')
    version=re.compile(r'[A-Za-z][A-Za-z -]{0,40} Version: v?[0-9]+\.[0-9]+(?:\.[0-9]+)(?:[-+][A-Za-z0-9.-]+)?\Z')
    config=re.compile(r'[A-Za-z][A-Za-z0-9_-]*(?:\.[A-Za-z0-9_-]+){2,}[ \t]+=[ \t]+[0-9]+\Z')
    while i<len(lines):
        start=fence_re.fullmatch(lines[i]);i+=1
        if not start:continue
        marker,lang=start.groups();begin=i
        while i<len(lines) and not re.fullmatch(r' {0,3}'+re.escape(marker[0])+r'{'+str(len(marker))+r',}[ \t]*',lines[i]):i+=1
        if i==len(lines):break
        end=i;i+=1
        if not lang or lang.lower() not in {'sh','shell','bash','zsh','azurecli','azurecli-interactive'} or end-begin>256:continue
        # Explicit prose immediately introduces a single config-style value.
        if begin>=3 and end==begin+1 and not lines[begin-2].strip() and lines[begin-3].strip().casefold()=='you should see:' and config.fullmatch(lines[begin].strip()):
            result[begin+1]='introduced-config-output-candidate'
        for j in range(begin,end):
            line=lines[j]
            if len(line)>1024:continue
            if completion.fullmatch(line) and j+1<end:
                values=cells.split(lines[j+1].strip())
                if 2<=len(values)<=32 and all(name.fullmatch(x) for x in values):
                    result[j+2]='completion-output-candidate'
            if line.startswith('$ ') and j+3<end:
                head=cells.split(lines[j+1].strip());divider=cells.split(lines[j+2].strip())
                if 2<=len(head)==len(divider)<=16 and all(name.fullmatch(x) for x in head) and all(re.fullmatch(r'-{2,128}',x) for x in divider):
                    rows=[]
                    for k in range(j+3,min(end,j+35)):
                        values=cells.split(lines[k].strip())
                        if len(values)!=len(head) or not all(name.fullmatch(x) for x in values):break
                        rows.append(k)
                    if rows:
                        for k in [j+1,j+2,*rows]:result[k+1]='table-output-candidate'
            if re.fullmatch(r'> [A-Za-z][A-Za-z0-9_.-]{0,63} version(?: --client)?',line) and j+2<end and version.fullmatch(lines[j+1]) and version.fullmatch(lines[j+2]):
                result[j+2]='version-output-candidate';result[j+3]='version-output-candidate'
    return result

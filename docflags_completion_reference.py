"""Static completion declarations, never executed or treated as parser contracts."""
import json
import re
from docflags_help import FlagSpecs
from docflags_io import reject_duplicate_keys

MAX_SCOPES = 128
MAX_OPTIONS = 8192
MAX_ROWS = 512
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}\Z")
OPTION = re.compile(r"--?[A-Za-z0-9?.][A-Za-z0-9_.?-]{0,63}\Z")
# Quoted words are data; no shell expansion, substitution, or evaluation.
WORD = re.compile(r"""(?:'(?:(?:\\['\\])|[^'\\])*'|"(?:[^"\\$\x60]|\\["\\])*"|[A-Za-z0-9_./?+-]+)""")
COMPLETION_DIRS = {"completions", "completion", "bash-completion", "fish", "fig", "autocomplete", "zsh", "site-functions", "vendor-completions"}


def candidate(path):
    name = path.name
    if name.endswith(".fig.json"):return name[:-9], "fig-json"
    if name.endswith(".fig.ts"):return name[:-7], "fig-ts"
    if name.endswith(".bash-completion"):return name[:-16], "bash-completion"
    if path.parent.name.casefold() in COMPLETION_DIRS:
        if path.suffix==".zsh":return path.stem.removeprefix("_"),"zsh-completion"
        if name.startswith("_") and not path.suffix:return name[1:],"zsh-completion"
        if path.suffix==".fish":return path.stem,"fish-completion"
        if path.suffix==".bash":return path.stem,"bash-completion"
        if path.suffix==".ts":return path.stem,"fig-ts"
    return None


def shell_words(line):
    out=[]
    i=0
    while i<len(line):
        if line[i].isspace():i+=1;continue
        if line[i]=="#":break
        match=WORD.match(line,i)
        if not match or (match.end()<len(line) and not line[match.end()].isspace()):
            raise ValueError("nonliteral completion statement")
        value=match[0]
        if value[0] in "'\"":
            q=value[0];value=value[1:-1]
            value=value.replace("\\"+q,q).replace("\\\\","\\")
        out.append(value)
        i=match.end()
    return out


def bash_specs(text,slug):
    from docflags_discovery import safe_name
    if not safe_name(slug):return None
    lines=[line.strip() for line in text.splitlines() if line.strip() and not line.lstrip().startswith("#")]
    if len(lines)!=1:return None
    tokens=shell_words(lines[0])
    if len(tokens)!=4 or tokens[:2]!=["complete","-W"] or tokens[-1]!=slug:return None
    flags={}
    for word in tokens[2].split():
        if OPTION.fullmatch(word):flags[word]=(word,None)
        elif not safe_name(word):return None
    return {(slug,):FlagSpecs(flags)} if flags else None


def fish_specs(text,slug):
    from docflags_discovery import safe_name
    if not safe_name(slug):return None
    flags={};rows=0
    arguments={"-c":"command","--command":"command","-s":"short","--short-option":"short",
               "-l":"long","--long-option":"long","-o":"old","--old-option":"old",
               "-d":"description","--description":"description","-a":"arguments","--arguments":"arguments",
               "-n":"condition","--condition":"condition"}
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):continue
        rows+=1
        if rows>MAX_ROWS:return None
        tokens=shell_words(line.strip())
        if not tokens or tokens[0]!="complete":return None
        fields={};options=[];requires=False;i=1
        while i<len(tokens):
            token=tokens[i];i+=1
            if token in {"-r","--require-parameter","-x","--exclusive"}:requires=True;continue
            if token in {"-f","--no-files","-F","--force-files","-k","--keep-order"}:continue
            if token not in arguments or i>=len(tokens):return None
            field=arguments[token];value=tokens[i];i+=1
            if field in {"short","long","old"}:
                if field=="short":
                    if not re.fullmatch(r"[A-Za-z0-9?]",value):return None
                    flag="-"+value
                else:
                    if not NAME.fullmatch(value):return None
                    flag=("--" if field=="long" else "-")+value
                options.append(flag)
            else:
                if field in fields:return None
                fields[field]=value
        if fields.get("command")!=slug:return None
        # Conditions can refer to arbitrary parser state. Positional
        # suggestions may be values, not subcommands; neither is inferred.
        if "condition" in fields:continue
        if not options:continue
        canonical=next((x for x in options if x.startswith("--")),options[0])
        entry=(canonical,True if requires else None)
        for option in options:
            if option in flags and flags[option]!=entry:return None
            flags[option]=entry
        if len(flags)>MAX_OPTIONS:return None
    return {(slug,):FlagSpecs(flags)} if flags else None


def fig_data(text,family):
    if family=="fig-json":
        return json.loads(text,object_pairs_hook=reject_duplicate_keys)
    from docflags_commander import lex, values, string
    from docflags_node_parseargs import literal_object
    from docflags_clap import group, split
    tokens,closed=lex(text)
    if not closed:return None
    # Require one literal Fig.Spec variable and its exact default export.
    v=values(tokens)
    if len(v)<11 or v[0]!="const" or v[2:7]!=[":","Fig",".","Spec","="] or v[7]!="{":return None
    if tokens[1][2]!="id":return None
    _,end=group(tokens,7)
    suffix=v[end:]
    if suffix[:1]==[";"]:suffix=suffix[1:]
    if suffix[-1:]==[";"]:suffix=suffix[:-1]
    if suffix!=["export","default",v[1]]:return None
    count=0
    def literal(parts,depth=0):
        nonlocal count
        count+=1
        if depth>16 or count>16000 or not parts:raise ValueError("literal complexity")
        p=values(parts)
        if p[0]=="{":
            return {k:literal(value,depth+1) for k,value in literal_object(parts).items()}
        if p[0]=="[":
            inner,last=group(parts,0)
            if last!=len(parts):raise ValueError("array tail")
            return [literal(x,depth+1) for x in split(inner)]
        if len(parts)==1 and parts[0][2]=="string":
            raw=parts[0][0]
            # Names with escapes are deliberately not reconstructed.
            if "\\" in raw:
                if raw[0]=='"':return json.loads(raw)
                raise ValueError("escaped single-quoted literal")
            return string(parts)
        if p in (["true"],["false"],["null"]):return {"true":True,"false":False,"null":None}[p[0]]
        if len(parts)==1 and parts[0][2]=="number":return json.loads(p[0])
        raise ValueError("dynamic specification")
    return literal(tokens[7:end])


def fig_specs(text,slug,family):
    from docflags_discovery import safe_name
    data=fig_data(text,family)
    result={};option_count=0
    def names(value,validator):
        values=[value] if isinstance(value,str) else value
        if not isinstance(values,list) or not 1<=len(values)<=32 or not all(isinstance(x,str) and validator(x) for x in values):
            raise ValueError("invalid literal name list")
        if len(set(values))!=len(values):raise ValueError("duplicate name")
        return values
    if not isinstance(data,dict) or slug not in names(data.get("name"),safe_name):return None
    def walk(row,key,depth=0):
        nonlocal option_count
        if depth>12 or key in result or len(result)>=MAX_SCOPES:raise ValueError("scope limit/duplicate")
        opts=row.get("options",[]);children=row.get("subcommands",[])
        if not isinstance(opts,list) or not isinstance(children,list):raise ValueError("dynamic completion lists")
        flags={}
        for option in opts:
            if not isinstance(option,dict):raise ValueError("invalid option")
            aliases=names(option.get("name"),lambda x:bool(OPTION.fullmatch(x)))
            canonical=next((x for x in aliases if x.startswith("--")),aliases[0])
            entry=(canonical,True if isinstance(option.get("args"),(dict,list)) else None)
            for alias in aliases:
                if alias in flags:raise ValueError("duplicate option")
                flags[alias]=entry
        option_count+=len(flags)
        if option_count>MAX_OPTIONS:raise ValueError("option limit")
        result[key]=FlagSpecs(flags)
        for child in children:
            if not isinstance(child,dict):raise ValueError("invalid subcommand")
            for alias in names(child.get("name"),safe_name):walk(child,(*key,alias),depth+1)
    walk(data,(slug,))
    return result


def completion_specs(text,slug,family):
    if family=="cobra-bash-v1":
        from docflags_generated_completions import cobra_bash_specs
        return cobra_bash_specs(text,slug)
    if family=="zsh-completion":
        from docflags_generated_completions import zsh_specs
        return zsh_specs(text,slug)
    if family=="bash-completion":return bash_specs(text,slug)
    if family=="fish-completion":return fish_specs(text,slug)
    if family in {"fig-json","fig-ts"}:return fig_specs(text,slug,family)
    return None

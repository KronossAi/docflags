"""Bounded Java Picocli annotation discovery. Never execute Java or build files."""
import re
from pathlib import Path
import xml.etree.ElementTree as ET

from docflags_clap import vals, group, split, literal
from docflags_discovery import safe_name
from docflags_help import FlagSpecs
from docflags_routes import RoutedCatalog
from docflags_source_catalog import read_local, valid_flag, MAX_MANIFEST_BYTES, MAX_SOURCE_BYTES, MAX_TOTAL_SOURCE_BYTES, MAX_TOTAL_OPTIONS, MAX_TOTAL_SCOPES

REPORT_SCHEMA="docflags-java-source-discovery/v1"
CATALOG_SCHEMA="docflags-java-source-catalog/v1"
DEFINITION="Literal Picocli annotations are source evidence; only a closed Java entrypoint with verified dependency metadata is exportable. No Java, Maven or Gradle code is executed."
VERIFIED={"4.7.7"}
ANNOTATIONS={"Command","Option","Parameters","Mixin","ParentCommand"}
MODIFIERS={"public","private","protected","static","final","abstract","synchronized","volatile","transient","native","strictfp","default"}
SCALARS={"String","int","long","short","byte","double","float","char","Integer","Long","Short","Byte","Double","Float","Character"}
ID=re.compile(r"[A-Za-z_$][A-Za-z0-9_$]{0,80}\Z")
TOKEN=re.compile(r'''(?P<space>\s+)|(?P<comment>//[^\n]*|/\*[\s\S]*?\*/)|(?P<textblock>"""(?:\\[\s\S]|(?!""")[\s\S])*?""")|(?P<string>"(?:\\[^\n]|[^"\\\r\n])*")|(?P<char>'(?:\\[^\n]|[^'\\\r\n])')|(?P<id>[A-Za-z_$][A-Za-z0-9_$]*)|(?P<number>[0-9][A-Za-z0-9_]*)|(?P<punct>\.\.\.|[^\s])''')


def lex(source):
    # Java's Unicode escapes are translated before tokenization and can
    # completely change comments and quotes. Refuse such sources conservatively.
    if re.search(r"\\u+[a-fA-F0-9]{4}",source):return [],False
    tokens=[];i=0;line=1
    while i<len(source) and len(tokens)<60000:
        m=TOKEN.match(source,i)
        if not m:return tokens,False
        kind=m.lastgroup;raw=m.group()
        if source.startswith("/*",i) and kind!="comment" or source[i] in ('"',"'") and kind not in {"string","char","textblock"}:return tokens,False
        if kind not in {"space","comment"}:tokens.append((raw,line,kind))
        line+=raw.count("\n");i=m.end()
    return tokens,i==len(source)


def path_name(tokens):
    v=vals(tokens)
    if not v or len(v)%2==0 or v[1::2]!=["."]*(len(v)//2) or not all(ID.fullmatch(x) for x in v[::2]):return None
    return ".".join(v[::2])


def annotations(tokens,i,bindings):
    rows=[]
    while i<len(tokens) and tokens[i][0]=="@":
        line=tokens[i][1];j=i+1
        if j>=len(tokens) or tokens[j][2]!="id":raise ValueError("annotation")
        j+=1
        while j+1<len(tokens) and tokens[j][0]=="." and tokens[j+1][2]=="id":j+=2
        name=path_name(tokens[i+1:j]);kind=None
        if name and name.startswith("picocli.CommandLine.") and name.split(".")[-1] in ANNOTATIONS:kind=name.split(".")[-1]
        elif name and name.startswith("CommandLine.") and "CommandLine" in bindings and name.split(".")[-1] in ANNOTATIONS:kind=name.split(".")[-1]
        elif name in bindings and name in ANNOTATIONS:kind=name
        elif name=="Override":kind="Override"
        props={};issues=set()
        if j<len(tokens) and tokens[j][0]=="(":
            inside,j=group(tokens,j)
            for part in split(inside):
                v=vals(part)
                if len(v)<3 or v[1]!="=" or not ID.fullmatch(v[0]) or v[0] in props:issues.add("unsupported-annotation-value");continue
                props[v[0]]=part[2:]
        rows.append((kind,props,issues,line));i=j
    return rows,i


def modifiers(tokens,i):
    v=[]
    while i<len(tokens) and tokens[i][0] in MODIFIERS:v.append(tokens[i][0]);i+=1
    return set(v),i


def string_list(tokens):
    v=literal(tokens)
    if v is not None:return [v]
    if vals(tokens[:1])==["{"]:
        try:
            body,end=group(tokens,0)
            if end!=len(tokens):return None
            values=[literal(p) for p in split(body)]
            return values if all(x is not None for x in values) else None
        except ValueError:return None
    return None


def bool_prop(props,key,default=False):
    if key not in props:return default
    v=vals(props[key])
    return True if v==["true"] else False if v==["false"] else None


def references(tokens):
    if not tokens:return []
    try:
        if vals(tokens[:1])==["{"]:
            body,end=group(tokens,0)
            if end!=len(tokens):return None
            parts=split(body)
        else:parts=[tokens]
        result=[]
        for p in parts:
            if vals(p[-2:])!=[".","class"]:return None
            v=path_name(p[:-2])
            if not v:return None
            result.append(v)
        return result
    except ValueError:return None


def option(annotation,field,path,strict_field,bindings):
    _,p,issues,line=annotation;issues=set(issues)
    names=string_list(p.get("names",[])) or []
    flags=[f for f in names if valid_flag(f)]
    if not flags or len(flags)!=len(names) or len(flags)!=len(set(flags)):issues.add("dynamic-or-invalid-names")
    base=next((x for x in flags if x.startswith("--")),flags[0] if flags else None)
    all_flags=list(flags)
    if bool_prop(p,"negatable") is True:
        long=[x for x in flags if x.startswith("--")]
        if field in (["boolean"],["Boolean"]) and len(long)==1 and not long[0].startswith("--no-"):
            inverse="--no-"+long[0][2:]
            if valid_flag(inverse):all_flags.append(inverse)
            else:issues.add("invalid-negation")
        else:issues.add("unsupported-negation")
    takes=None
    if field in (["boolean"],["Boolean"]):takes=False
    elif len(field)==1 and field[0] in SCALARS:takes=True
    if "arity" in p:
        arity=literal(p["arity"])
        if arity in {"0","1"} and takes is not None and (arity=="1" or not takes):takes=arity=="1"
        else:takes=None;issues.add("unsupported-arity")
    if takes is None:issues.add("unverified-option-arity")
    scope=vals(p.get("scope",[]));inherited=scope in (["ScopeType",".","INHERIT"],["CommandLine",".","ScopeType",".","INHERIT"],["picocli",".","CommandLine",".","ScopeType",".","INHERIT"])
    if scope[:1]==["ScopeType"] and "ScopeType" not in bindings:issues.add("unconfirmed-scope-binding")
    if scope[:1]==["CommandLine"] and "CommandLine" not in bindings:issues.add("unconfirmed-scope-binding")
    if scope and not inherited and scope not in (["ScopeType",".","LOCAL"],["CommandLine",".","ScopeType",".","LOCAL"]):issues.add("unsupported-scope")
    allowed={"names","description","paramLabel","required","hidden","negatable","arity","scope","defaultValue","usageHelp","versionHelp"}
    if set(p)-allowed:issues.add("unsupported-option-settings")
    for k in ("required","hidden","negatable","usageHelp","versionHelp"):
        if k in p and bool_prop(p,k) is None:issues.add("dynamic-option-setting")
    for k in ("description","paramLabel","defaultValue"):
        if k in p and string_list(p[k]) is None:issues.add("dynamic-option-metadata")
    if any(bool_prop(p,k) is True for k in ("usageHelp","versionHelp")) and takes is not False:issues.add("invalid-help-arity")
    if not strict_field:issues.add("nonclosed-field")
    return {"file":path,"line":line,"issues":sorted(issues),"options":[{"flag":f,"canonical":base,"takes_value":takes,"global":inherited,"file":path,"line":line} for f in sorted(set(all_flags))]}


def command(annotation):
    _,p,issues,line=annotation;issues=set(issues)
    name=literal(p.get("name",[]))
    if not safe_name(name):issues.add("dynamic-command-name");name=None
    aliases=string_list(p["aliases"]) if "aliases" in p else []
    if aliases is None or any(not safe_name(x) for x in aliases):issues.add("dynamic-alias");aliases=[]
    subs=references(p.get("subcommands",[]))
    if subs is None:issues.add("dynamic-subcommands");subs=[]
    help_options=bool_prop(p,"mixinStandardHelpOptions")
    if help_options is None:issues.add("dynamic-help-options")
    allowed={"name","aliases","subcommands","mixinStandardHelpOptions","version","description","header","footer","hidden"}
    if set(p)-allowed:issues.add("unsupported-command-settings")
    for k in ("version","description","header","footer"):
        if k in p and string_list(p[k]) is None:issues.add("dynamic-command-metadata")
    if "hidden" in p and bool_prop(p,"hidden") is None:issues.add("dynamic-command-setting")
    return name,aliases,subs,help_options,issues


def header(tokens):
    bindings=set();conflicts=set();issues=set();package=None;i=0
    while i<len(tokens) and tokens[i][0] in {"package","import"}:
        k=tokens[i][0];j=i+1
        while j<len(tokens) and tokens[j][0]!=";":j+=1
        if j>=len(tokens):raise ValueError("unterminated header")
        v=vals(tokens[i+1:j])
        if k=="package":
            package=path_name(tokens[i+1:j])
            if package is None:issues.add("invalid-package")
        elif v==["picocli",".","CommandLine"]:
            bindings.add("CommandLine")
        elif v[:4]==["picocli",".","CommandLine","."] and len(v)==5 and (v[-1] in ANNOTATIONS|{"ScopeType"} or v[-1]=="*"):
            if v[-1]=="*":bindings.update(ANNOTATIONS|{"ScopeType"})
            else:bindings.add(v[-1])
        else:
            issues.add("unsupported-import")
            if v and v[-1] in ANNOTATIONS|{"CommandLine","ScopeType"}:conflicts.add(v[-1])
        i=j+1
    return i,bindings-conflicts,package,issues


def declaration_end(tokens,i):
    j=i
    while j<len(tokens):
        t=tokens[j][0]
        if t in {"(","["}:_,j=group(tokens,j)
        elif t in {"{",";"}:return j
        else:j+=1
    return len(tokens)


def scan(source,path):
    tokens,complete=lex(source);rows=[];issues=set()
    try:
        i,bindings,package,header_issues=header(tokens);issues|=header_issues
        def walk(tokens,owner=None,depth=0):
            if depth>8:raise ValueError("nested type limit")
            pos=0
            while pos<len(tokens):
                start=pos
                if tokens[pos][0]==";":pos+=1;continue
                a,pos=annotations(tokens,pos,bindings);mods,pos=modifiers(tokens,pos)
                if pos>=len(tokens):raise ValueError("incomplete member")
                end=declaration_end(tokens,pos)
                if end>=len(tokens):raise ValueError("incomplete declaration")
                term=tokens[end][0]
                v=vals(tokens[pos:end])
                if v and v[0]=="class" and len(v)>=2 and ID.fullmatch(v[1]) and term=="{":
                    name=v[1];typ=(owner["type"]+"." if owner else "")+name
                    ca=[x for x in a if x[0]=="Command"]
                    if ca:
                        label,aliases,subs,mixin,ci=command(ca[0])
                        if len(ca)!=1:ci.add("duplicate-command")
                    else:label=None;aliases=[];subs=[];mixin=False;ci=set()
                    if any(x[0]!="Command" for x in a):ci.add("unknown-class-annotation")
                    if (v[2:]!=["implements","Runnable"] if ca else bool(v[2:])) or (owner is not None and "static" not in mods) or mods&{"abstract","native"} or owner is None and mods-{"public","final"}:ci.add("unsupported-class-shape")
                    row={"type":typ,"name":label,"aliases":aliases,"subcommands":subs,"standard_help":mixin,"file":path,"line":tokens[pos][1],"issues":ci,"options":[],"mixins":[],"main":False,"run":False,"command":bool(ca)}
                    rows.append(row)
                    if len(rows)>MAX_TOTAL_SCOPES:raise ValueError("declaration limit")
                    inside,j=group(tokens,end);walk(inside,row,depth+1);pos=j;continue
                if owner is None:
                    issues.add("unsupported-top-level")
                else:
                    option_attrs=[x for x in a if x[0]=="Option"]
                    if option_attrs:
                        field=v
                        if "=" in field:field=field[:field.index("=")]
                        strict_field=term==";" and len(field)>=2 and ID.fullmatch(field[-1]) and "=" not in v and not (mods&{"static","final"}) and len(a)==1
                        typ=field[:-1] if len(field)>=2 and ID.fullmatch(field[-1]) else []
                        for x in option_attrs:owner["options"].append(option(x,typ,path,bool(strict_field),bindings))
                    elif len(a)==1 and a[0][0]=="Mixin":
                        if term==";" and len(v)==2 and all(ID.fullmatch(x) for x in v) and not a[0][1] and not a[0][2] and not (mods&{"static","final"}):
                            owner["mixins"].append(v[0])
                        else:owner["issues"].add("unsupported-mixin")
                    elif term=="{" and v[:3]==["void","run","("] and v==["void","run","(",")"] and "public" in mods and not (mods-{"public","final","synchronized"}) and all(x[0]=="Override" for x in a):
                        inside,j=group(tokens,end)
                        if inside or owner["run"]:owner["issues"].add("active-or-duplicate-run")
                        owner["run"]=True;pos=j;continue
                    elif term=="{" and v in (["void","main","(","String","[","]","args",")"],["void","main","(","String","...", "args",")"]) and {"public","static"}<=mods and not a and owner["type"].count(".")==0:
                        inside,j=group(tokens,end);body=vals(inside);name=owner["type"]
                        call=["new","CommandLine","(","new",name,"(",")",")",".","execute","(","args",")"]
                        if body not in (call+[";"],["System",".","exit","("]+call+[")",";"]) or owner["main"] or "CommandLine" not in bindings:owner["issues"].add("dynamic-main")
                        else:owner["main"]=True
                        pos=j;continue
                    else:owner["issues"].add("unsupported-member")
                if term=="{":_,pos=group(tokens,end)
                else:pos=end+1
                if pos<=start:raise ValueError("no progress")
        walk(tokens[i:])
    except (ValueError,RecursionError,IndexError):
        issues.add("unsupported-java-syntax")
        package=None
    if not complete:issues.add("incomplete-java-lexical-syntax")
    return rows,package,issues


def display(row):
    return {k:sorted(v) if k=="issues" else v for k,v in row.items()}


def build_catalog(rows,binary,source,issues):
    if issues or not rows or any(r["issues"] or r["command"] and not r["run"] or not r["command"] and (r["run"] or r["main"]) for r in rows):raise ValueError("nonclosed Java source")
    by={r["type"]:r for r in rows};roots=[r for r in rows if r["main"]]
    if len(by)!=len(rows) or len(roots)!=1 or not roots[0]["command"] or roots[0]["name"]!=binary or roots[0]["aliases"] or Path(source["file"]).stem!=roots[0]["type"]:raise ValueError("ambiguous CLI root")
    out={};used=set()
    def resolve(row,t):
        return by.get(row["type"]+"."+t) or by.get(t) or by.get(row["type"].split(".")[0]+"."+t)
    def local_options(row,active):
        if row["type"] in active or len(active)>8:raise ValueError("mixin cycle")
        used.add(row["type"]);local={}
        for o in row["options"]:
            if o["issues"]:raise ValueError("dynamic option")
            for f in o["options"]:
                k=f["flag"]
                if k in local:raise ValueError("duplicate flag")
                local[k]=f
        for t in row["mixins"]:
            target=resolve(row,t)
            if not target or target["command"]:raise ValueError("unresolved mixin")
            mix=local_options(target,active|{row["type"]})
            if set(mix)&set(local):raise ValueError("duplicate mixin flag")
            local.update(mix)
        return local
    def visit(row,prefix,inherited,active):
        if row["type"] in active or len(prefix)>8 or len(out)>=MAX_TOTAL_SCOPES:raise ValueError("graph limit")
        local=local_options(row,set())
        if set(local)&set(inherited):raise ValueError("ambiguous inherited flag")
        effective=inherited|local
        auto={k:[v,False] for k,v in [("-h","--help"),("--help","--help"),("-V","--version"),("--version","--version")]} if row["standard_help"] else {}
        if set(auto)&set(effective):raise ValueError("implicit help collision")
        name=" ".join(prefix)
        if name in out:raise ValueError("duplicate prefix")
        out[name]={"options":{k:[v["canonical"],v["takes_value"]] for k,v in effective.items()}|auto,"global":sorted(k for k,v in effective.items() if v["global"]),"is_parent":bool(row["subcommands"]),"source":source}
        passed={k:v for k,v in effective.items() if v["global"]}
        for t in row["subcommands"]:
            target=resolve(row,t)
            if not target or not target["command"]:raise ValueError("unresolved subcommand")
            for alias in [target["name"],*target["aliases"]]:
                if not safe_name(alias):raise ValueError("invalid subcommand")
                visit(target,prefix+(alias,),passed,active|{row["type"]})
    visit(roots[0],(binary,),{},set())
    if used!=set(by) or sum(len(c["options"]) for c in out.values())>MAX_TOTAL_OPTIONS:raise ValueError("unreachable or excessive registrations")
    return out


def manifest(root):
    sources=[];issues=set();version=None;binary=None;closed=False
    pom=root/"pom.xml"
    if pom.exists() or pom.is_symlink():
        try:
            text,digest=read_local(root,pom,MAX_MANIFEST_BYTES);sources.append({"file":"pom.xml","sha256":digest,"bytes":len(text.encode())})
            if re.search(r"<!\s*(DOCTYPE|ENTITY)",text,re.I):raise ValueError("DTD")
            tree=ET.fromstring(text)
            for elem in tree.iter():elem.tag=elem.tag.split("}")[-1]
            props=tree.find("properties");properties={p.tag:(p.text or "").strip() for p in props} if props is not None else {}
            deps=tree.findall("./dependencies/dependency")
            matches=[d for d in deps if d.findtext("groupId")=="info.picocli" and d.findtext("artifactId")=="picocli"]
            if len(matches)==1:
                raw=(matches[0].findtext("version") or "").strip()
                m=re.fullmatch(r"\$\{([A-Za-z0-9_.-]+)\}",raw)
                resolved=properties.get(m[1]) if m else raw
                if re.fullmatch(r"\d+\.\d+\.\d+",resolved or ""):version=resolved
            binary=tree.findtext("artifactId")
            if not safe_name(binary):binary=None
            allowed={"modelVersion","groupId","artifactId","version","packaging","properties","dependencies","name","description","url","licenses","developers"}
            closed=tree.tag=="project" and not set(x.tag for x in tree)-allowed and len(deps)==1 and len(matches)==1 and not set(x.tag for x in matches[0])-{"groupId","artifactId","version"} and tree.findtext("packaging","jar")=="jar" and binary is not None
            if not closed:issues.add("nonclosed-maven-metadata")
        except (OSError,ValueError,ET.ParseError,RuntimeError,RecursionError):issues.add("unreadable-maven-metadata")
    gradle_names={"build.gradle","build.gradle.kts"}
    if safe_name(root.name):gradle_names.add(root.name+".gradle")
    gradles=[root/n for n in sorted(gradle_names) if (root/n).exists() or (root/n).is_symlink()]
    properties={}
    gradle_properties=root/"gradle.properties"
    if gradles and (gradle_properties.exists() or gradle_properties.is_symlink()):
        try:
            raw,digest=read_local(root,gradle_properties,MAX_MANIFEST_BYTES)
            sources.append({"file":"gradle.properties","sha256":digest,"bytes":len(raw.encode())})
            for line in raw.splitlines():
                m=re.fullmatch(r"\s*([A-Za-z_][A-Za-z0-9_.-]*)\s*=\s*(\d+\.\d+\.\d+)\s*",line)
                if m:
                    if m[1] in properties:properties[m[1]]=None
                    else:properties[m[1]]=m[2]
        except (OSError,ValueError,RuntimeError):issues.add("unreadable-gradle-properties")
    for path in gradles:
        try:
            raw,digest=read_local(root,path,MAX_MANIFEST_BYTES);sources.append({"file":path.name,"sha256":digest,"bytes":len(raw.encode())})
            versions=set(re.findall(r"""(?m)^\s*(?:implementation|api|compileOnly)\s*\(?\s*["']info\.picocli:picocli:(\d+\.\d+\.\d+)["']\s*\)?\s*;?\s*$""",raw))
            for match in re.finditer(r"""(?m)^\s*(?:implementation|api|compileOnly)\s*\(?\s*["']info\.picocli:picocli:\$(?:\{([A-Za-z_][A-Za-z0-9_.-]*)\}|([A-Za-z_][A-Za-z0-9_]*))["']\s*\)?\s*;?\s*$""",raw):
                resolved=properties.get(match[1] or match[2])
                if resolved:versions.add(resolved)
            if len(versions)==1 and version is None:version=next(iter(versions))
            elif versions and version not in versions:issues.add("conflicting-dependency-versions")
            issues.add("gradle-build-not-static");closed=False
        except (OSError,ValueError,RuntimeError):issues.add("unreadable-gradle-metadata")
    if version not in VERIFIED:issues.add("unverified-picocli-version");closed=False
    if not sources:issues.add("no-java-build-metadata")
    if any((root/n).exists() or (root/n).is_symlink() for n in (".mvn","settings.gradle","settings.gradle.kts","buildSrc")):issues.add("build-overrides");closed=False
    return sources,issues,version,binary,closed


def analyze(root):
    root=Path(root)
    if root.is_symlink():raise ValueError("symlink root")
    root=root.resolve(strict=True)
    sources,issues,version,binary,closed=manifest(root)
    rows=[];units=[];files=[];total=0;seen=0;todo=[(root/"src/main/java",0)]
    while todo:
        d,depth=todo.pop()
        if d.is_symlink():issues.add("source-symlink");continue
        if not d.is_dir():continue
        try:
            for p in sorted(d.iterdir()):
                seen+=1
                if seen>5000 or len(files)>=128:issues.add("source-scan-limit");todo=[];break
                if p.is_symlink():issues.add("source-symlink");continue
                if p.is_file() and p.suffix==".java":files.append(p)
                elif p.is_dir() and depth<16:todo.append((p,depth+1))
        except OSError:issues.add("unreadable-source-directory")
    for p in sorted(files):
        try:
            raw,digest=read_local(root,p,MAX_SOURCE_BYTES);size=len(raw.encode());total+=size
            if total>MAX_TOTAL_SOURCE_BYTES:issues.add("source-scan-limit");break
            if "picocli" not in raw:continue
            src={"file":p.relative_to(root).as_posix(),"sha256":digest,"bytes":size};sources.append(src)
            found,package,reasons=scan(raw,src["file"])
            valid=[r for r in found if r["command"] or r["options"]]
            rows.extend(valid);units.append((found,package,reasons,src))
        except (OSError,ValueError,RuntimeError,RecursionError):issues.add("unreadable-java-source")
    count=sum(len(o["options"]) for r in rows for o in r["options"])
    if count>MAX_TOTAL_OPTIONS or len(rows)>MAX_TOTAL_SCOPES:issues.add("registration-limit");rows=[];count=0
    catalog={}
    if closed and not issues and len(files)==1 and len(units)==1:
        found,package,reasons,src=units[0]
        try:catalog=build_catalog(found,binary,src,reasons)
        except ValueError:issues.add("nonclosed-annotation-graph")
    report={"schema":REPORT_SCHEMA,"definition":DEFINITION,"picocli_version":version,"issues":sorted(issues),"sources":sources,"declarations":[display(r) for r in rows],"exportable_prefixes":sorted(catalog),"summary":{"files":len(units),"declarations":len(rows),"option_spellings":count,"exportable_prefixes":len(catalog)}}
    return report,{"schema":CATALOG_SCHEMA,"picocli_version":version,"sources":sources,"commands":catalog}


def load_verified(path,document):
    _,expected=analyze(path.parent)
    if not expected["commands"] or expected!=document:raise ValueError("Java source catalog stale, tampered, or empty")
    return _materialize_verified_export(expected)


def _materialize_verified_export(expected):
    """Internal: only call on a fresh trusted analyzer result or verified replay."""
    result=RoutedCatalog()
    for name,row in expected["commands"].items():
        key=tuple(name.split());flags=FlagSpecs({k:tuple(v) for k,v in row["options"].items()})
        flags.allows_abbrev=False;flags.source_parent=row["is_parent"];result[key]=flags
    for name,row in expected["commands"].items():
        key=tuple(name.split())
        for i in range(1,len(key)):
            p=key[:i]
            if p not in result:continue
            inherited=set(expected["commands"][" ".join(p)]["global"])
            moved={k:v for k,v in result[p].items() if k in inherited and k in result[key] and result[key][k]==v}
            dropped={k:v for k,v in result[p].items() if k not in inherited}
            if moved:result.routes.setdefault(key,{})[i]=moved
            if dropped:result.drop_routes.setdefault(key,{})[i]=dropped
    return result

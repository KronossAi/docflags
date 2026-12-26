"""Static System.CommandLine C# registrations. Never run target code or MSBuild."""
import re
import json
from pathlib import Path
import xml.etree.ElementTree as ET

from docflags_clap import vals, group, split
from docflags_discovery import safe_name
from docflags_help import FlagSpecs
from docflags_routes import RoutedCatalog
from docflags_source_catalog import read_local, valid_flag, MAX_MANIFEST_BYTES, MAX_SOURCE_BYTES, MAX_TOTAL_SOURCE_BYTES, MAX_TOTAL_OPTIONS, MAX_TOTAL_SCOPES

REPORT_SCHEMA="docflags-dotnet-source-discovery/v1"
CATALOG_SCHEMA="docflags-dotnet-source-catalog/v1"
DEFINITION="Literal System.CommandLine registrations; only a closed top-level C# parser with a verified dependency is exportable. No C#, .NET application or MSBuild project is executed."
VERIFIED={
 "2.0.16":"2rw2iXI+1KyoRJjALWu3pbZbhIzK3IcxKY0eHTBq3M3JlbFWAnQpdvrZSvIvIwk7CvXqqeA4NTxNKlVVwrdmuA==",
 "3.0.1":"AizqUEPgPR0iTxT2tFkaw8+h/jmWhzxtOT1EOetmD0Mjfv+pO+4lP1soOiZYXMrgIBCLqToThSsBHgFVw2eYiA==",
}
SCALARS={"string","int","long","short","byte","uint","ulong","ushort","double","float","decimal","char","String","Int32","Int64","Double","Single"}
IDENT=re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,80}\Z")
TOKEN=re.compile(r"(?P<space>\s+|\ufeff)|(?P<id>[A-Za-z_][A-Za-z0-9_]*)|(?P<number>[0-9]+(?:\.[0-9]+)?)|(?P<punct>=>|::|\?\?|\?\.|[^\s])")


def string_end(source,i,level=0):
    if level>12:raise ValueError("string nesting")
    start=i;interpolated=False;verbatim=False
    while i<len(source) and source[i] in "$@":
        interpolated|=source[i]=="$";verbatim|=source[i]=="@";i+=1
    if i>=len(source) or source[i] not in '"\'':raise ValueError("string prefix")
    q=source[i]
    if q=='"':
        n=0
        while i+n<len(source) and source[i+n]=='"':n+=1
        if n>=3:
            if interpolated:raise ValueError("ambiguous interpolated raw string")
            end=source.find('"'*n,i+n)
            if end<0:raise ValueError("raw string")
            return end+n,"opaque" if interpolated else "raw"
    i+=1
    while i<len(source):
        c=source[i]
        if c=="\\" and not verbatim:i+=2;continue
        if c==q:
            if verbatim and source[i:i+2]==q*2:i+=2;continue
            return i+1,"opaque" if interpolated else "string" if q=='"' else "char"
        if interpolated and c=="{":
            if source[i:i+2]=="{{":i+=2;continue
            i+=1;depth=1
            while i<len(source) and depth:
                if source[i] in '"\'' or re.match(r'[$@]+"',source[i:i+8]):
                    i,_=string_end(source,i,level+1);continue
                if source.startswith("//",i):
                    j=source.find("\n",i);i=len(source) if j<0 else j;continue
                if source.startswith("/*",i):
                    j=source.find("*/",i+2)
                    if j<0:raise ValueError("comment")
                    i=j+2;continue
                if source[i]=="{":depth+=1
                elif source[i]=="}":depth-=1
                i+=1
            if depth:raise ValueError("interpolation")
            continue
        i+=1
    raise ValueError("unterminated string")


def lex(source):
    tokens=[];i=0;line=1
    while i<len(source) and len(tokens)<60000:
        if source.startswith("//",i):
            j=source.find("\n",i);i=len(source) if j<0 else j;continue
        if source.startswith("/*",i):
            j=source.find("*/",i+2)
            if j<0:return tokens,False
            line+=source[i:j+2].count("\n");i=j+2;continue
        if source[i] in '"\'' or re.match(r'[$@]+"',source[i:i+8]):
            try:end,kind=string_end(source,i)
            except ValueError:return tokens,False
            raw=source[i:end];tokens.append((raw,line,kind));line+=raw.count("\n");i=end;continue
        m=TOKEN.match(source,i)
        if not m:return tokens,False
        raw=m.group()
        if m.lastgroup!="space":tokens.append((raw,line,m.lastgroup))
        line+=raw.count("\n");i=m.end()
    return tokens,i==len(source)


def literal(tokens):
    if len(tokens)==1 and tokens[0][2]=="string":
        raw=tokens[0][0]
        if raw.startswith('@"') and '""' not in raw[2:-1]:return raw[2:-1]
        if raw.startswith('"') and "\\" not in raw:return raw[1:-1]
    return None


def boolval(tokens):
    return True if vals(tokens)==["true"] else False if vals(tokens)==["false"] else None


def strings(tokens):
    v=literal(tokens)
    if v is not None:return [v]
    if vals(tokens[:4])==["new","[","]","{"]:tokens=tokens[3:]
    if vals(tokens[:1]) in (["{"],["["]):
        try:
            a,end=group(tokens,0)
            if end!=len(tokens):return None
            result=[literal(p) for p in split(a)]
            return result if all(x is not None for x in result) else None
        except ValueError:return None
    return None


def fields(tokens):
    result={};issues=set()
    for part in split(tokens):
        v=vals(part)
        if len(v)<3 or not IDENT.fullmatch(v[0]) or v[1]!="=" or v[0] in result:issues.add("unsupported-initializer");continue
        result[v[0]]=part[2:]
    return result,issues


def read_type(tokens,i):
    v=vals(tokens[i:i+5])
    if len(v)>=5 and v[:4]==["System",".","CommandLine","."]:i+=4
    if i>=len(tokens):return None
    name=tokens[i][0]
    if name not in {"Option","Command","RootCommand"}:return None
    j=i+1;typ=[]
    if name=="Option":
        if vals(tokens[j:j+1])!=["<"]:return None
        j+=1;start=j;depth=1
        while j<len(tokens):
            if tokens[j][0]=="<":depth+=1
            if tokens[j][0]==">":
                depth-=1
                if not depth:break
            j+=1
        if depth:return None
        typ=vals(tokens[start:j]);j+=1
    return name,typ,j


def arity(typ,p):
    base=typ[:-1] if typ and typ[-1]=="?" else typ
    booltype=base in (["bool"],["Boolean"],["System",".","Boolean"])
    known=booltype or len(base)==1 and base[0] in SCALARS
    if not known:return None
    if "Arity" not in p:return not booltype
    v=vals(p["Arity"])
    if v in (["ArgumentArity",".","ExactlyOne"],["new","ArgumentArity","(","1",",","1",")"]):return True
    if booltype and v in (["ArgumentArity",".","Zero"],["ArgumentArity",".","ZeroOrOne"],["new","ArgumentArity","(","0",",","1",")"]):return False
    return None


def make(kind,typ,args,p,issues,path,line,binary):
    out={"kind":kind,"file":path,"line":line,"issues":set(issues),"aliases":[],"options":[],"children":[],"action":False}
    if kind=="Option":
        names=[]
        if not args or literal(args[0]) is None:out["issues"].add("legacy-or-dynamic-option-constructor")
        for a in args:
            v=strings(a)
            if v is None:out["issues"].add("dynamic-option-name");continue
            names.extend(v)
        if "Aliases" in p:
            a=strings(p["Aliases"])
            if a is None:out["issues"].add("dynamic-option-alias")
            else:names.extend(a)
        flags=[f for f in names if valid_flag(f)]
        if len(flags)!=len(names) or not flags or len(set(flags))!=len(flags):out["issues"].add("invalid-option-spelling")
        takes=arity(typ,p)
        if takes is None:out["issues"].add("unverified-option-arity")
        recursive=boolval(p["Recursive"]) if "Recursive" in p else False
        if recursive is None:out["issues"].add("dynamic-option-scope")
        if set(p)-{"Aliases","Arity","Recursive","Description","Required","Hidden"}:out["issues"].add("unsupported-option-settings")
        for k in ("Required","Hidden"):
            if k in p and boolval(p[k]) is None:out["issues"].add("dynamic-bool")
        out.update({"flags":flags,"canonical":next((f for f in flags if f.startswith("--")),flags[0] if flags else None),"takes_value":takes,"global":recursive})
    else:
        name=binary if kind=="RootCommand" else literal(args[0]) if args else None
        if not safe_name(name):out["issues"].add("dynamic-command-name");name=None
        if kind=="RootCommand" and (len(args)>1 or args and literal(args[0]) is None) or kind=="Command" and (len(args) not in {1,2} or len(args)==2 and literal(args[1]) is None):out["issues"].add("dynamic-command-constructor")
        if "Aliases" in p:
            a=strings(p["Aliases"])
            if a is None or any(not safe_name(x) for x in a):out["issues"].add("dynamic-command-alias")
            else:out["aliases"]=a
        if set(p)-{"Aliases","Description","Hidden","TreatUnmatchedTokensAsErrors"}:out["issues"].add("unsupported-command-settings")
        if "TreatUnmatchedTokensAsErrors" in p and boolval(p["TreatUnmatchedTokensAsErrors"]) is not True:out["issues"].add("non-strict-command")
        if "Hidden" in p and boolval(p["Hidden"]) is None:out["issues"].add("dynamic-hidden")
        out["name"]=name
    if "Description" in p and literal(p["Description"]) is None:out["issues"].add("dynamic-description")
    return out


def expression(tokens,i,expected,path,binary):
    if vals(tokens[i:i+1])!=["new"]:raise ValueError("constructor")
    t=read_type(tokens,i+1)
    if t:
        kind,typ,j=t
        if expected and (kind,typ)!=expected:raise ValueError("type mismatch")
    elif expected and vals(tokens[i+1:i+2])==["("]:
        kind,typ=expected;j=i+1
    else:raise ValueError("unknown constructor")
    body,end=group(tokens,j);args=split(body);props={};issues=set()
    if vals(tokens[end:end+1])==["{"]:
        body,end=group(tokens,end);props,issues=fields(body)
    return make(kind,typ,args,props,issues,path,tokens[i][1],binary),end


def evidence(source,path,binary):
    tokens,complete=lex(source)
    if not any(vals(tokens[i:i+5])==["using","System",".","CommandLine",";"] for i in range(len(tokens))):return None
    rows=[];names=set()
    for i,t in enumerate(tokens):
        try:
            if t[0]=="new" and read_type(tokens,i+1):
                row,end=expression(tokens,i,None,path,binary)
            else:
                typ=read_type(tokens,i)
                if not typ:continue
                kind,g,j=typ
                # Target-typed field or local declaration: Option<T> id = new(...)
                if j+3>=len(tokens) or tokens[j][2]!="id" or vals(tokens[j+1:j+4])!=["=","new","("]:continue
                row,end=expression(tokens,j+2,(kind,g),path,binary)
            if row["kind"]=="Option":
                rows.append({"kind":"Option","file":path,"line":row["line"],"issues":sorted(row["issues"]),"options":[{"flag":f,"canonical":row["canonical"],"takes_value":row["takes_value"],"global":row["global"],"file":path,"line":row["line"]} for f in row["flags"]]})
            else:rows.append({"kind":row["kind"],"file":path,"line":row["line"],"name":row["name"],"aliases":row["aliases"],"issues":sorted(row["issues"])})
        except (ValueError,RecursionError,IndexError):continue
        if len(rows)>=512:break
    return {"file":path,"declarations":rows,"issues":[] if complete else ["incomplete-lexical-source"]} if rows else None


def closed(source,path,binary):
    tokens,complete=lex(source)
    if not complete:raise ValueError("incomplete source")
    env={};objects=[];i=0;imported=False;root=None;parsed=False
    def create(part,expected=None):
        row,end=expression(part,0,expected,path,binary)
        if end!=len(part) or row["issues"]:raise ValueError("dynamic constructor")
        objects.append(row)
        if len(objects)>MAX_TOTAL_SCOPES*4:raise ValueError("object limit")
        return row
    def register(receiver,target,kind):
        if receiver["kind"] not in {"RootCommand","Command"} or target["kind"]!=kind or target is receiver or target.get("parent"):raise ValueError("ambiguous registration")
        target["parent"]=True;receiver["options" if kind=="Option" else "children"].append(target)
    while i<len(tokens):
        j=i
        while j<len(tokens) and tokens[j][0]!=";":
            if tokens[j][0] in {"(","[","{"}:_,j=group(tokens,j)
            else:j+=1
        if j>=len(tokens):raise ValueError("unterminated statement")
        part=tokens[i:j];v=vals(part);i=j+1
        if not v:continue
        if parsed:raise ValueError("post-parse statement")
        if v[0]=="using":
            if objects or v not in (["using","System",".","CommandLine"],["using","System",".","CommandLine",".","Parsing"],["using","System"]):raise ValueError("unsupported using")
            if v==["using","System",".","CommandLine"]:imported=True
            continue
        if not imported:raise ValueError("unverified System.CommandLine binding")
        if v[0]=="return":
            if len(v)!=11 or v[1] not in env or v[2:]!=[".","Parse","(","args",")",".","Invoke","(",")"] or env[v[1]]["kind"]!="RootCommand":raise ValueError("unsupported parse")
            root=env[v[1]];parsed=True;continue
        if len(v)==10 and v[0] in env and v[1:]==[".","Parse","(","args",")",".","Invoke","(",")"]:
            root=env[v[0]];parsed=True;continue
        if v[0] in env and len(v)>3 and v[1]==".":
            row=env[v[0]]
            if v[2:5] in (["Options",".","Add"],["Subcommands",".","Add"],["Aliases",".","Add"]):
                body,end=group(part,5)
                if end!=len(part):raise ValueError("dynamic add")
                if v[2]=="Aliases":
                    val=literal(body)
                    if row["kind"]=="Option":
                        if not valid_flag(val):raise ValueError("invalid alias")
                        row["flags"].append(val)
                    elif safe_name(val):row["aliases"].append(val)
                    else:raise ValueError("invalid command alias")
                else:
                    if len(body)==1 and body[0][0] in env:target=env[body[0][0]]
                    else:target=create(body)
                    register(row,target,"Option" if v[2]=="Options" else "Command")
                continue
            if v[2]=="SetAction" and row["kind"] in {"RootCommand","Command"}:
                body,end=group(part,3);vv=vals(body)
                if end!=len(part) or row["action"] or not (len(vv)==3 and IDENT.fullmatch(vv[0]) and vv[1:]==["=>","0"] or len(vv)==4 and IDENT.fullmatch(vv[0]) and vv[1:]==["=>","{","}"]):
                    raise ValueError("dynamic handler")
                row["action"]=True;continue
            raise ValueError("unsupported mutation")
        if v[0]=="var":typ=None;k=1
        else:
            t=read_type(part,0)
            if not t:raise ValueError("unsupported statement")
            kind,generic,k=t;typ=(kind,generic)
        if k+2>=len(v) or not IDENT.fullmatch(v[k]) or v[k] in env or v[k+1]!="=":raise ValueError("ambiguous variable")
        env[v[k]]=create(part[k+2:],typ)
    if not parsed or not root or root["kind"]!="RootCommand":raise ValueError("no terminal parse")
    if len([r for r in objects if r["kind"]=="RootCommand"])!=1:raise ValueError("multiple roots")
    seen=set()
    out={}
    def visit(row,prefix,inherited,active):
        if id(row) in active or len(prefix)>8 or len(out)>=MAX_TOTAL_SCOPES or not row["action"]:raise ValueError("invalid command graph")
        seen.add(id(row));local={}
        for option in row["options"]:
            seen.add(id(option))
            if len(set(option["flags"]))!=len(option["flags"]):raise ValueError("duplicate spelling")
            for f in option["flags"]:
                if f in local or f in inherited:raise ValueError("ambiguous flag")
                local[f]={"value":[option["canonical"],option["takes_value"]],"global":option["global"]}
        effective=inherited|local
        auto={"-h":["--help",False],"-?":["--help",False],"--help":["--help",False]}
        if row["kind"]=="RootCommand":auto["--version"]=["--version",False]
        if set(auto)&set(effective):raise ValueError("built-in collision")
        key=" ".join(prefix)
        if key in out:raise ValueError("duplicate prefix")
        out[key]={"options":{k:v["value"] for k,v in effective.items()}|auto,"global":sorted(k for k,v in effective.items() if v["global"]),"is_parent":bool(row["children"])}
        passed={k:v for k,v in effective.items() if v["global"]}
        for child in row["children"]:
            for name in [child["name"],*child["aliases"]]:
                if not safe_name(name):raise ValueError("invalid child")
                visit(child,prefix+(name,),passed,active|{id(row)})
    if root["aliases"] or root["name"]!=binary:raise ValueError("root mismatch")
    visit(root,(binary,),{},set())
    if seen!={id(x) for x in objects} or sum(len(c["options"]) for c in out.values())>MAX_TOTAL_OPTIONS:raise ValueError("unreachable or excessive objects")
    return out


def manifest(root):
    sources=[];issues=set();version=None;binary=None;project=None;closed_manifest=False
    try:
        projects=sorted(p for p in root.iterdir() if p.suffix==".csproj")
        if len(projects)!=1:raise ValueError("ambiguous csproj")
        project=projects[0];raw,digest=read_local(root,project,MAX_MANIFEST_BYTES)
        sources.append({"file":project.name,"sha256":digest,"bytes":len(raw.encode())})
        if re.search(r"<!\s*(DOCTYPE|ENTITY)",raw,re.I):raise ValueError("DTD")
        tree=ET.fromstring(raw)
        for e in tree.iter():e.tag=e.tag.split("}")[-1]
        props={};duplicate=False
        for g in tree.findall("PropertyGroup"):
            if g.attrib:duplicate=True
            for p in g:
                if p.tag in props or p.attrib:duplicate=True
                props[p.tag]=(p.text or "").strip()
        binary=props.get("ToolCommandName") or props.get("AssemblyName") or project.stem
        if not safe_name(binary):binary=None
        refs=tree.findall("./ItemGroup/PackageReference")
        matches=[p for p in refs if p.get("Include")=="System.CommandLine"]
        if len(matches)==1:
            raw=matches[0].get("Version") or matches[0].findtext("Version") or ""
            m=re.fullmatch(r"\$\(([A-Za-z_][A-Za-z0-9_.-]*)\)",raw)
            raw=props.get(m[1],"") if m else raw
            if re.fullmatch(r"\[\d+\.\d+\.\d+\]",raw):raw=raw[1:-1]
            if re.fullmatch(r"\d+\.\d+\.\d+",raw):version=raw
        allowed={"OutputType","TargetFramework","AssemblyName","ToolCommandName","ImplicitUsings","Nullable","LangVersion","RootNamespace","SystemCommandLineVersion","PackageId","Version"}
        closed_manifest=(tree.tag=="Project" and tree.attrib=={"Sdk":"Microsoft.NET.Sdk"} and not duplicate and not set(props)-allowed and props.get("OutputType")=="Exe"
            and props.get("TargetFramework") in ({"net10.0"} if version=="3.0.1" else {"net8.0","net9.0","net10.0"})
            and binary is not None and len(refs)==1 and len(matches)==1 and not set(matches[0].attrib)-{"Include","Version"}
            and all(x.tag in {"PropertyGroup","ItemGroup"} and not x.attrib for x in tree)
            and all(x.tag=="PackageReference" for g in tree.findall("ItemGroup") for x in g)
            and not set(x.tag for x in matches[0])-{"Version"})
        if not closed_manifest:issues.add("nonclosed-msbuild-metadata")
        forbidden=("Directory.Build.props","Directory.Build.targets","Directory.Packages.props","NuGet.Config","nuget.config","global.json")
        if any((root/p).exists() or (root/p).is_symlink() for p in forbidden):issues.add("build-overrides")
        lock_path=root/"packages.lock.json"
        if lock_path.exists() or lock_path.is_symlink():
            try:
                raw,digest=read_local(root,lock_path,MAX_MANIFEST_BYTES);sources.append({"file":"packages.lock.json","sha256":digest,"bytes":len(raw.encode())})
                lock=json.loads(raw);target=lock["dependencies"][props["TargetFramework"]]["System.CommandLine"]
                if target.get("type")!="Direct" or target.get("resolved")!=version or target.get("contentHash")!=VERIFIED.get(version):raise ValueError("lock mismatch")
            except (OSError,ValueError,TypeError,KeyError,AttributeError):issues.add("unverified-nuget-lock")
    except (OSError,ValueError,RuntimeError,ET.ParseError,RecursionError):issues.add("unreadable-csproj")
    if version not in VERIFIED:issues.add("unverified-system-commandline-version")
    return sources,issues,version,binary,closed_manifest


def analyze(root):
    root=Path(root)
    if root.is_symlink():raise ValueError("symlink root")
    root=root.resolve(strict=True)
    sources,issues,version,binary,eligible=manifest(root)
    todo=[(root,0)];files=[];seen=0;total=0;rows=[];units={}
    while todo:
        d,depth=todo.pop()
        if d.is_symlink():issues.add("source-symlink");continue
        if not d.is_dir():continue
        try:
            for p in sorted(d.iterdir()):
                seen+=1
                if seen>5000 or len(files)>=128:issues.add("source-scan-limit");todo=[];break
                if p.is_symlink():
                    if p.suffix==".cs":issues.add("source-symlink")
                    continue
                if p.is_file() and p.suffix==".cs":files.append(p)
                elif p.is_dir() and depth<8 and p.name not in {"bin","obj","test","tests","Test","Tests","node_modules"} and not p.name.startswith("."):todo.append((p,depth+1))
        except OSError:issues.add("unreadable-source-directory")
    for p in sorted(files):
        try:
            raw,digest=read_local(root,p,MAX_SOURCE_BYTES);size=len(raw.encode());total+=size
            if total>MAX_TOTAL_SOURCE_BYTES:issues.add("source-limit");break
            if "System.CommandLine" not in raw:continue
            src={"file":p.relative_to(root).as_posix(),"sha256":digest,"bytes":size};sources.append(src)
            units[p]=(raw,src)
            row=evidence(raw,src["file"],binary)
            if row:rows.append(row)
        except (OSError,ValueError,RuntimeError,RecursionError):issues.add("unreadable-csharp-source")
    all_rows=[d for r in rows for d in r["declarations"]]
    option_count=sum(len(r.get("options",[])) for r in all_rows)
    if len(all_rows)>MAX_TOTAL_OPTIONS or option_count>MAX_TOTAL_OPTIONS:issues.add("evidence-limit");rows=[];all_rows=[];option_count=0
    catalog={}
    if eligible and not issues and len(files)==1 and len(units)==1:
        raw,src=next(iter(units.values()))
        try:
            catalog=closed(raw,src["file"],binary)
            for row in catalog.values():row["source"]=src
        except (ValueError,IndexError,RecursionError):issues.add("nonclosed-csharp-graph")
    report={"schema":REPORT_SCHEMA,"definition":DEFINITION,"system_commandline_version":version,"issues":sorted(issues),"sources":sources,"files":rows,"binary":binary,"exportable_prefixes":sorted(catalog),"summary":{"files":len(rows),"command_constructors":sum(r["kind"]!="Option" for r in all_rows),"option_constructors":sum(r["kind"]=="Option" for r in all_rows),"option_spellings":option_count,"exportable_prefixes":len(catalog)}}
    return report,{"schema":CATALOG_SCHEMA,"system_commandline_version":version,"sources":sources,"commands":catalog}


def load_verified(path,document):
    _,expected=analyze(path.parent)
    if not expected["commands"] or expected!=document:raise ValueError(".NET source catalog stale, tampered, or empty")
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

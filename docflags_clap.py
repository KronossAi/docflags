"""Non-executing Rust Clap derive discovery and conservative catalog export."""
from pathlib import Path
import re

from docflags_discovery import safe_name
from docflags_help import FlagSpecs
from docflags_routes import RoutedCatalog
from docflags_source_catalog import read_local, valid_flag, MAX_MANIFEST_BYTES, MAX_SOURCE_BYTES, MAX_TOTAL_SOURCE_BYTES, MAX_TOTAL_OPTIONS, MAX_TOTAL_SCOPES

REPORT_SCHEMA = "docflags-rust-source-discovery/v1"
CATALOG_SCHEMA = "docflags-rust-source-catalog/v1"
DEFINITION = "Literal Clap derive registrations are positive source evidence. Only closed single-file derive or builder parsers with verified dependency versions can reject undocumented option spellings. No Cargo build, Rust macro or repository code is executed."
VERIFIED = {"4.6.7": "aa8876b300ab35ba921adea3dfd70157a46249b33f95c9084ae5709785478946"}
SCALAR = {"String", "bool", "u8", "u16", "u32", "u64", "usize", "i8", "i16", "i32", "i64", "isize", "f32", "f64"}
DERIVES = {"Parser", "Args", "Subcommand"}
TOKEN = re.compile(r'''(?P<space>\s+)|(?P<raw>(?:br|r)(?P<hash>\#*)")|(?P<string>(?:b|c)?"(?:\\[\s\S]|[^"\\])*")|(?P<char>(?:b)?'(?:\\[^\n]|[^'\\\n])')|(?P<id>[A-Za-z_][A-Za-z0-9_]*)|(?P<number>[0-9][0-9A-Za-z_]*)|(?P<punct>::|->|=>|[^\s])''')
MAX_TOKENS=60000
MAX_FILES=96


def lex(source):
    result=[];i=0;line=1
    while i<len(source) and len(result)<MAX_TOKENS:
        if source.startswith("//",i):
            end=source.find("\n",i)
            i=len(source) if end<0 else end
            continue
        if source.startswith("/*",i):
            start=i;i+=2;depth=1
            while i<len(source) and depth:
                if source.startswith("/*",i):depth+=1;i+=2
                elif source.startswith("*/",i):depth-=1;i+=2
                else:i+=1
                if depth>64:return result,False
            if depth:return result,False
            line+=source[start:i].count("\n");continue
        m=TOKEN.match(source,i)
        if not m:return result,False
        raw=m.group();kind=m.lastgroup;end=m.end()
        if kind=="raw":
            if len(m["hash"])>32:return result,False
            closer='"'+m["hash"];close=source.find(closer,end)
            if close<0:return result,False
            end=close+len(closer);raw=source[i:end]
        if kind!="space":result.append((raw,line,kind))
        line+=raw.count("\n");i=end
    return result,i==len(source)


def vals(tokens):
    return [t[0] for t in tokens]


def literal(tokens,kind="string"):
    if len(tokens)==1 and tokens[0][2]==kind:
        raw=tokens[0][0]
        if raw[0] in ('"',"'") and "\\" not in raw:return raw[1:-1]
    return None


def group(tokens,start):
    pairs={"(":")","[":"]","{":"}"}
    if start>=len(tokens) or tokens[start][0] not in pairs:raise ValueError("group")
    stack=[pairs[tokens[start][0]]]
    for i in range(start+1,len(tokens)):
        t=tokens[i]
        if t[2]!="punct":continue
        if t[0] in pairs:
            stack.append(pairs[t[0]])
            if len(stack)>64:raise ValueError("depth")
        elif t[0] in pairs.values():
            if stack.pop()!=t[0]:raise ValueError("unbalanced")
            if not stack:return tokens[start+1:i],i+1
    raise ValueError("unterminated")


def split(tokens,angles=False):
    items=[];part=[];i=0;depth=0
    while i<len(tokens):
        t=tokens[i]
        if t[2]=="punct" and t[0] in {"(","[","{"}:
            _,j=group(tokens,i);part.extend(tokens[i:j]);i=j;continue
        if angles and t[0]=="<":depth+=1
        if angles and t[0]==">":depth-=1
        if t[0]=="," and depth==0:
            if part:items.append(part)
            else:raise ValueError("empty item")
            part=[]
        else:part.append(t)
        i+=1
    if depth:raise ValueError("generic type")
    if part:items.append(part)
    return items


def attrs(tokens,i=0):
    out=[]
    while vals(tokens[i:i+2])==["#","["]:
        inside,i=group(tokens,i+1)
        if not inside:raise ValueError("empty attribute")
        key=inside[0][0];args=[]
        if vals(inside[1:2])==["("]:
            body,end=group(inside,1)
            if end!=len(inside):raise ValueError("attribute")
            args=split(body)
        elif key!="doc" and len(inside)>1:args=[inside[1:]]
        out.append((key,args))
    return out,i


def visibility(tokens,i):
    if i<len(tokens) and tokens[i][0]=="pub":
        i+=1
        if i<len(tokens) and tokens[i][0]=="(":_,i=group(tokens,i)
    return i


def properties(attributes,kind,issues):
    found={}
    for attr,args in attributes:
        if attr in {"doc","allow"}:continue
        if attr!=kind:
            issues.add("conditional-or-unsupported-attribute");continue
        for arg in args:
            key=arg[0][0]
            v=arg[1:]
            if not v:val=[]
            elif v[0][0]=="=":val=v[1:]
            else:val=v
            if key in found:issues.add("duplicate-attribute-property")
            found[key]=val
    return found


def inferred(name):
    if not re.fullmatch(r"[a-z][a-z0-9]*(?:_[a-z0-9]+)*",name):return None
    return name.replace("_","-")


def variant_name(name):
    if not re.fullmatch(r"[A-Z][a-z0-9]+(?:[A-Z][a-z0-9]+)*",name):return None
    return re.sub(r"(?<!^)([A-Z])",r"-\1",name).lower()


def flag_arity(typ,props):
    if "num_args" in props and vals(props["num_args"])!=["1"]:return None
    if "action" in props:
        action=vals(props["action"])
        if action in (["ArgAction","::","SetTrue"],["ArgAction","::","SetFalse"]):
            return False if typ==["bool"] and "num_args" not in props else None
        if action==["ArgAction","::","Count"]:
            return False if typ==["u8"] and "num_args" not in props else None
        if action==["ArgAction","::","Set"]:
            return True if len(typ)==1 and typ[0] in SCALAR or len(typ)==4 and typ[0]=="Option" and typ[1]=="<" and typ[3]==">" and typ[2] in SCALAR else None
        if action==["ArgAction","::","Append"]:
            return True if len(typ)==4 and typ[0]=="Vec" and typ[1]=="<" and typ[3]==">" and typ[2] in SCALAR else None
        return None
    if typ==["bool"]:return False if "num_args" not in props else None
    if len(typ)==1 and typ[0] in SCALAR:return True
    if len(typ)==4 and typ[0] in {"Option","Vec"} and typ[1]=="<" and typ[3]==">" and typ[2] in SCALAR-{"bool"}:return True
    return None


def aliases(value):
    if not value:return None
    if len(value)==1:
        v=literal(value)
        return [v] if v is not None else None
    if value[0][0] in {"[","("}:
        try:
            inside,end=group(value,0)
            if end!=len(value):return None
            items=[literal(x) for x in split(inside)]
            return items if all(x is not None for x in items) else None
        except ValueError:return None
    return None


def field(part,path):
    a,i=attrs(part);i=visibility(part,i);issues=set()
    if i+2>=len(part) or part[i][2]!="id" or part[i+1][0]!=":":raise ValueError("field")
    name=part[i][0];typ=vals(part[i+2:]);line=part[i][1]
    command=any(k=="command" for k,_ in a)
    props=properties(a,"command" if command else "arg",issues)
    row={"name":name,"line":line,"file":path,"type":typ,"options":[],"issues":issues,"subcommand":None,"flatten":None}
    if command:
        if set(props)=={"subcommand"} and props["subcommand"]==[] and len(typ)==1:row["subcommand"]=typ[0]
        elif set(props)=={"flatten"} and props["flatten"]==[] and len(typ)==1:row["flatten"]=typ[0]
        else:issues.add("dynamic-command-field")
        return row
    flags=[];canonical=None;global_flag=vals(props.get("global",[]))==["true"]
    for key,prefix,kind in (("short","-","char"),("long","--","string")):
        if key not in props:continue
        default=inferred(name)
        if not props[key]:v=default[0] if default and key=="short" else default
        else:v=literal(props[key],kind)
        f=prefix+v if v else None
        if not valid_flag(f):issues.add("dynamic-or-invalid-flag");continue
        flags.append(f);canonical=f
    if flags:
        for key in ("alias","aliases","visible_alias","visible_aliases"):
            if key in props:
                values=aliases(props[key])
                if not values:issues.add("dynamic-alias");continue
                for v in values:
                    f="--"+v
                    if valid_flag(f):flags.append(f)
                    else:issues.add("invalid-alias")
        for key in ("short_alias","visible_short_alias"):
            if key in props:
                v=literal(props[key],"char");f="-"+v if v else None
                if valid_flag(f):flags.append(f)
                else:issues.add("invalid-short-alias")
    takes=flag_arity(typ,props)
    if flags and takes is None:issues.add("unsupported-option-arity")
    allowed={"long","short","alias","aliases","visible_alias","visible_aliases","short_alias","visible_short_alias","global","action","num_args","help","long_help","value_name","hide","required"}
    if set(props)-allowed:issues.add("dynamic-or-unsupported-arg-settings")
    for k in ("global","hide","required"):
        if k in props and vals(props[k]) not in (["true"],["false"]):issues.add("dynamic-bool-setting")
    for k in ("help","long_help","value_name"):
        if k in props and literal(props[k]) is None:issues.add("dynamic-help-setting")
    if not flags:
        # Simple scalar positional fields are supported. Variadic or optional
        # positional arity may affect command routing and is evidence only.
        if props or len(typ)!=1 or typ[0] not in SCALAR-{"bool"}:issues.add("unsupported-positional")
    if len(set(flags))!=len(flags):issues.add("duplicate-flags")
    row["options"]=[{"flag":f,"canonical":canonical,"takes_value":takes,"global":global_flag,"file":path,"line":line} for f in sorted(set(flags))]
    return row


def command_props(attributes,issues):
    filtered=[(k,v) for k,v in attributes if k!="derive"]
    props=properties(filtered,"command",issues)
    allowed={"name","version","about","long_about","alias","aliases","visible_alias","visible_aliases"}
    if set(props)-allowed:issues.add("unsupported-command-settings")
    for k in ("name","about","long_about"):
        if k in props and literal(props[k]) is None:issues.add("dynamic-command-metadata")
    if "version" in props and props["version"] and literal(props["version"]) is None:issues.add("dynamic-version")
    names=[]
    for k in ("alias","aliases","visible_alias","visible_aliases"):
        if k in props:
            a=aliases(props[k])
            if not a or not all(safe_name(x) for x in a):issues.add("dynamic-command-alias")
            else:names.extend(a)
    name=literal(props.get("name",[]))
    if name is not None and not safe_name(name):
        issues.add("invalid-command-name");name=None
    return name,("version" in props),names


def declaration(kind,name,attributes,body,path,line):
    issues=set();derive=[];qualified=False
    for key,parts in attributes:
        if key=="derive":
            for p in parts:
                v=vals(p)
                if len(v)==1:derive.extend(v)
                elif len(v)==3 and v[:2]==["clap","::"]:derive.append(v[-1]);qualified=True
                else:issues.add("unsupported-derive")
    roles=set(derive)&DERIVES
    if len(roles)!=1:return None
    if set(derive)-DERIVES-{"Debug","Clone","Copy","Default","PartialEq","Eq"}:issues.add("custom-derive")
    role=next(iter(roles))
    if (kind=="enum")!=(role=="Subcommand"):issues.add("unsupported-derive-shape")
    explicit,version,alias_list=command_props(attributes,issues)
    row={"type":name,"qualified_clap":qualified,"kind":role,"file":path,"line":line,"name":explicit,"version":version,"aliases":alias_list,"fields":[],"variants":[],"issues":issues}
    for part in split(body,angles=True):
        if kind=="struct":
            try:row["fields"].append(field(part,path))
            except ValueError:issues.add("unsupported-field")
        else:
            try:
                a,i=attrs(part);v=part[i][0];i+=1
                vi=set();explicit,version,alias_list=command_props(a,vi)
                command=explicit or variant_name(v)
                if not safe_name(command):vi.add("invalid-variant-name");command=None
                variant={"name":command,"aliases":alias_list,"version":version,"fields":[],"target":None,"issues":vi,"line":part[i-1][1]}
                if i<len(part):
                    inside,end=group(part,i)
                    if end!=len(part):raise ValueError("variant")
                    if part[i][0]=="(" and len(inside)==1 and inside[0][2]=="id":variant["target"]=inside[0][0]
                    elif part[i][0]=="{":
                        for f in split(inside,angles=True):variant["fields"].append(field(f,path))
                    else:raise ValueError("variant shape")
                row["variants"].append(variant)
            except (ValueError,IndexError):issues.add("unsupported-variant")
    return row


def scan(source,path):
    tokens,complete=lex(source);rows=[];issues=set();i=0;main=None;imported=False;import_names=set()
    while i<len(tokens):
        start=i
        try:
            a,i=attrs(tokens,i);i=visibility(tokens,i)
            if i>=len(tokens):break
            key=tokens[i][0]
            if key=="use":
                j=i+1
                while j<len(tokens) and tokens[j][0]!=";":
                    if tokens[j][0]=="{":_,j=group(tokens,j)
                    else:j+=1
                if j>=len(tokens):raise ValueError("use")
                v=vals(tokens[i+1:j])
                if v[:2]==["clap","::"]:
                    imported=True
                    if len(v)==3 and v[-1] in DERIVES|{"ArgAction"}:
                        if v[-1] in import_names:issues.add("duplicate-import")
                        import_names.add(v[-1])
                    elif len(v)>=5 and v[2]=="{" and v[-1]=="}":
                        names=v[3:-1];names=names[:-1] if names and names[-1]=="," else names
                        listed=names[::2]
                        if names[1::2]!=[","]*(len(listed)-1) or len(names)%2==0 or any(x not in DERIVES|{"ArgAction"} for x in listed) or len(set(listed))!=len(listed) or set(listed)&import_names:
                            issues.add("nonliteral-clap-import")
                        import_names.update(listed)
                    else:issues.add("nonliteral-clap-import")
                else:issues.add("other-import")
                if a:issues.add("conditional-import")
                i=j+1;continue
            if key in {"struct","enum"} and i+2<len(tokens) and tokens[i+2][0]=="{":
                body,j=group(tokens,i+2)
                row=declaration(key,tokens[i+1][0],a,body,path,tokens[i][1])
                if row is not None:rows.append(row)
                else:issues.add("other-type")
                i=j;continue
            if key=="fn" and i+4<len(tokens) and vals(tokens[i+1:i+5])==["main","(",")","{"]:
                body,j=group(tokens,i+4);v=vals(body)
                if main is not None:issues.add("duplicate-main")
                if len(v)==6 and v[1:]==["::","parse","(",")",";"]:main=v[0]
                elif len(v)==9 and v[0]=="let" and v[2]=="=" and v[4:]==["::","parse","(",")",";"]:main=v[3]
                else:issues.add("dynamic-main")
                if a:issues.add("conditional-main")
                i=j;continue
            issues.add("unsupported-top-level-item")
            # Skip an entire unknown top-level item, not its contents.
            j=i
            while j<len(tokens) and tokens[j][0] not in {";","{"}:
                if tokens[j][0] in {"(","["}:_,j=group(tokens,j)
                else:j+=1
            if j<len(tokens) and tokens[j][0]=="{":_,j=group(tokens,j)
            elif j<len(tokens):j+=1
            i=j
        except (ValueError,IndexError,RecursionError):
            issues.add("unresolved-rust-syntax");break
        if i<=start:break
        if len(rows)>MAX_TOTAL_SCOPES:issues.add("declaration-limit");break
    if not complete:issues.add("unsupported-rust-lexical-syntax")
    if not imported and not any(r["qualified_clap"] for r in rows):return [],None,{"no-clap-import"}
    if not imported or not all(r["kind"] in import_names or r["qualified_clap"] for r in rows) or ("ArgAction" in vals(tokens) and "ArgAction" not in import_names):issues.add("unconfirmed-derive-binding")
    if not main:issues.add("no-closed-entrypoint")
    return rows,main,issues


def display(row):
    return {k: (sorted(v) if k=="issues" else [display(x) for x in v] if k in {"fields","variants"} else v) for k,v in row.items() if k!="type" or isinstance(v,str)}


def build_catalog(rows,main,binary,source):
    lookup={r["type"]:r for r in rows}
    if len(lookup)!=len(rows) or main not in lookup or lookup[main]["kind"]!="Parser" or sum(r["kind"]=="Parser" for r in rows)!=1:
        raise ValueError("ambiguous root")
    commands={};used=set()
    def fields(items,active):
        options={};sub=None;positional=False
        for f in items:
            if f["issues"]:raise ValueError("incomplete field")
            if f["flatten"]:
                target=f["flatten"]
                if target in active or len(active)>8 or target not in lookup or lookup[target]["kind"]!="Args":raise ValueError("flatten target")
                r=lookup[target];used.add(target)
                if r["issues"] or r["name"] or r["version"] or r["aliases"]:raise ValueError("custom flattened args")
                inherited,child,child_positional=fields(r["fields"],active|{target})
                positional|=child_positional
                if child or set(options)&set(inherited):raise ValueError("ambiguous flatten")
                options.update(inherited)
            elif f["subcommand"]:
                if sub is not None:raise ValueError("multiple subcommands")
                sub=f["subcommand"]
            else:
                if not f["options"]:positional=True
                for o in f["options"]:
                    if o["flag"] in options:raise ValueError("duplicate flag")
                    options[o["flag"]]=o
        return options,sub,positional
    def visit(items,prefix,version,inherited,active):
        if len(commands)>=MAX_TOTAL_SCOPES or len(prefix)>8:raise ValueError("graph limit")
        local,sub,positional=fields(items,active)
        if sub and positional:raise ValueError("positional parent")
        if set(inherited)&set(local):raise ValueError("shadowed global")
        effective=inherited|local
        auto={"-h":["--help",False],"--help":["--help",False]}
        if version:auto.update({"-V":["--version",False],"--version":["--version",False]})
        if set(auto)&set(effective):raise ValueError("implicit flag collision")
        name=" ".join(prefix)
        if name in commands:raise ValueError("duplicate command")
        commands[name]={"options":{k:[v["canonical"],v["takes_value"]] for k,v in effective.items()}|auto,"global":sorted(k for k,v in effective.items() if v["global"]),"is_parent":sub is not None,"source":source}
        if sub:
            if sub in active or sub not in lookup or lookup[sub]["kind"]!="Subcommand":raise ValueError("unknown subcommand")
            r=lookup[sub];used.add(sub)
            if r["issues"] or r["version"] or r["name"] or r["aliases"]:raise ValueError("unsupported enum")
            for variant in r["variants"]:
                if variant["issues"]:raise ValueError("unsupported variant")
                f=variant["fields"];target=variant["target"]
                if target:
                    if target in active or target not in lookup or lookup[target]["kind"]!="Args":raise ValueError("unknown variant args")
                    a=lookup[target];used.add(target)
                    if a["issues"] or a["name"] or a["version"] or a["aliases"]:raise ValueError("custom variant args")
                    f=a["fields"]
                for alias in [variant["name"],*variant["aliases"]]:
                    if not safe_name(alias) or alias=="help":raise ValueError("implicit help")
                    visit(f,prefix+(alias,),variant["version"],{k:v for k,v in effective.items() if v["global"]},active|{sub}|({target} if target else set()))
    r=lookup[main];used.add(main)
    if r["issues"] or r["aliases"] or r["name"] not in (None,binary):raise ValueError("custom root")
    visit(r["fields"],(binary,),r["version"],{}, {main})
    if used!=set(lookup) or sum(len(c["options"]) for c in commands.values())>MAX_TOTAL_OPTIONS:raise ValueError("unreachable declarations or limit")
    return commands


def analyze(root):
    root=Path(root)
    if root.is_symlink():raise ValueError("symlink root")
    root=root.resolve(strict=True)
    sources=[];rows=[];file_evidence=[];issues=set();catalog={};version=None;bins={};units={};total=0;builder_units=[];derive_enabled=False;builder_count=0;cargo={}
    def read(path,limit):
        data,digest=read_local(root,path,limit)
        s={"file":path.relative_to(root).as_posix(),"sha256":digest,"bytes":len(data.encode())}
        return data,s
    from docflags_clap_builder import evidence as builder_evidence, export as builder_export
    from docflags_clap_graph import export_graph
    try:
        try:import tomllib
        except ModuleNotFoundError:raise ValueError("TOML reader unavailable")
        raw,src=read(root/"Cargo.toml",MAX_MANIFEST_BYTES);sources.append(src)
        doc=tomllib.loads(raw);package=doc.get("package",{});deps=doc.get("dependencies",{})
        if not isinstance(package,dict) or not isinstance(deps,dict):raise ValueError("manifest")
        name=package.get("name");clap=deps.get("clap",{})
        if isinstance(clap,str):clap={"version":clap}
        if not isinstance(clap,dict):clap={}
        declared=clap.get("version")
        features=clap.get("features",[])
        derive_enabled=isinstance(features,list) and "derive" in features
        cargo={"name":name if safe_name(name) else None,"version":package.get("version") if isinstance(package.get("version"),str) else None,"cargo_macros":isinstance(features,list) and "cargo" in features}
        if isinstance(declared,str) and declared.startswith("=") and declared[1:] in VERIFIED:version=declared[1:]
        if not isinstance(declared,str):issues.add("no-declared-clap")
        lock_path=root/"Cargo.lock"
        if lock_path.exists() or lock_path.is_symlink():
            try:
                raw,src=read(lock_path,MAX_MANIFEST_BYTES);sources.append(src)
                lock=tomllib.loads(raw);entries=lock["package"]
                if not isinstance(entries,list):raise ValueError("lock")
                pinned={}
                for n in ("clap","clap_builder","clap_derive"):
                    selected=[p for p in entries if p.get("name")==n]
                    if not selected and n=="clap_derive" and not derive_enabled:continue
                    if len(selected)!=1:raise ValueError("ambiguous dependency")
                    pinned[n]=selected[0]
                exact=pinned["clap"]["version"]
                hashes={"clap":VERIFIED.get(exact),"clap_builder":"ec0797fb7aeb1406c84efac526901f7ec3ead2124f946b494e72879d4b54704d","clap_derive":"f9c751b79415d4e559e3d1fcf128e09e720eb673a06d26cf6f392d37d75b66e0"}
                if exact not in VERIFIED or any(p.get("version")!=exact or p.get("source")!="registry+https://github.com/rust-lang/crates.io-index" or p.get("checksum")!=hashes[n] for n,p in pinned.items()):raise ValueError("unverified crates")
                if not compatible(declared,exact):raise ValueError("lock version mismatch")
                roots=[p for p in entries if p.get("name")==name and "source" not in p]
                if len(roots)!=1 or "clap" not in roots[0].get("dependencies",[]):raise ValueError("unverified direct dependency")
                version=exact
            except (OSError,ValueError,TypeError,KeyError,AttributeError,RecursionError):issues.add("unverified-cargo-lock")
        # Closed manifest: no feature-selected source, build scripts, alternate
        # registry, other dependencies, workspaces or source overrides.
        if set(doc)&{"workspace","target","patch","replace","build-dependencies","dev-dependencies","features","lib"} or set(deps)!={"clap"} or set(clap)-{"version","features"} or not isinstance(features,list) or any(x not in ("derive","cargo") for x in features) or len(features)!=len(set(features)) or any(k in package for k in ("build","autolib")):
            issues.add("nonclosed-cargo-metadata")
        forbidden=("build.rs","src/lib.rs",".cargo/config",".cargo/config.toml","rust-toolchain","rust-toolchain.toml")
        if any((root/p).exists() or (root/p).is_symlink() for p in forbidden):issues.add("build-or-toolchain-overrides")
        declared_bins=doc.get("bin",[])
        if not isinstance(declared_bins,list) or len(declared_bins)>32:raise ValueError("bin manifest")
        for b in declared_bins:
            if not isinstance(b,dict) or set(b)-{"name","path"} or not safe_name(b.get("name")) or not isinstance(b.get("path"),str):
                issues.add("unsupported-bin");continue
            p=Path(b["path"]);n=b["name"]
            if p.is_absolute() or ".." in p.parts or len(p.parts)>8 or p.suffix!=".rs" or "\\" in b["path"] or n in bins:
                issues.add("ambiguous-bin");continue
            bins[n]=p
        if not bins and package.get("autobins",True) is not False and safe_name(name) and (root/"src/main.rs").is_file():bins[name]=Path("src/main.rs")
        if (root/"src/bin").exists() or (root/"src/bin").is_symlink():issues.add("implicit-additional-bins")
        if not bins:issues.add("no-known-binary")
    except (OSError,ValueError,RuntimeError,RecursionError,AttributeError,TypeError):
        issues.add("unreadable-or-unsupported-cargo-manifest")
    # Positive evidence from bounded source directories, including module files
    # without promoting their registrations into a closed executable graph.
    files=set(root/p for p in bins.values())
    todo=[(root/"src",0)];seen=0
    while todo:
        d,depth=todo.pop()
        if d.is_symlink():issues.add("source-symlink");continue
        if not d.is_dir():continue
        try:
            for p in sorted(d.iterdir()):
                seen+=1
                if seen>5000 or len(files)>=MAX_FILES:issues.add("source-scan-limit");todo=[];break
                if p.is_symlink():issues.add("source-symlink");continue
                if p.is_file() and p.suffix==".rs":files.add(p)
                elif p.is_dir() and depth<3 and not p.name.startswith("."):todo.append((p,depth+1))
        except OSError:issues.add("unreadable-source-directory")
    for p in sorted(files):
        try:
            raw,src=read(p,MAX_SOURCE_BYTES);total+=src["bytes"]
            if total>MAX_TOTAL_SOURCE_BYTES:raise ValueError("source limit")
            if "clap" not in raw:continue
            found,main,reasons=scan(raw,src["file"])
            built=builder_evidence(raw,src["file"],cargo)
            if built["commands"] or built["arguments"]:
                builder_count+=sum(len(a["options"]) for a in built["arguments"])
                if builder_count>MAX_TOTAL_OPTIONS or sum(len(b["commands"])+len(b["arguments"]) for b in builder_units)+len(built["commands"])+len(built["arguments"])>MAX_TOTAL_OPTIONS:
                    issues.add("builder-evidence-limit")
                else:builder_units.append(built)
            sources.append(src)
            if sum(len(r["fields"])+sum(len(v["fields"]) for v in r["variants"]) for r in found)>MAX_TOTAL_OPTIONS or len(rows)+len(found)>MAX_TOTAL_SCOPES:raise ValueError("registration limit")
            rows.extend(found);units[p]=(found,main,reasons,src,raw)
            file_evidence.append({"file":src["file"],"issues":sorted(reasons),"closed_main_candidate":not reasons,"declarations":len(found)})
        except (OSError,ValueError,RuntimeError,RecursionError):issues.add("unreadable-or-excess-rust-source")
    if version not in VERIFIED:issues.add("unverified-clap-version")
    if not issues:
        for name,path in sorted(bins.items()):
            unit=units.get(root/path)
            try:
                candidate={};built={}
                if unit is not None:
                    found,main,reasons,src,raw=unit
                    candidate=build_catalog(found,main,name,src) if not reasons and derive_enabled and found else {}
                    built=builder_export(raw,name,src,cargo)
                if candidate and built:raise ValueError("ambiguous framework")
                entry=candidate or built
                if not entry:
                    entry,dependencies=export_graph(root,root/path,name,cargo)
                    for dep in dependencies:
                        if dep not in sources:sources.append(dep)
                if set(entry)&set(catalog):raise ValueError("duplicate prefix")
                catalog.update(entry)
            except ValueError:issues.add("unsupported-or-ambiguous-rust-graph")
    if len(catalog)>MAX_TOTAL_SCOPES or sum(len(c["options"]) for c in catalog.values())>MAX_TOTAL_OPTIONS:issues.add("catalog-limit")
    count=sum(sum(len(f["options"]) for f in r["fields"])+sum(sum(len(f["options"]) for f in v["fields"]) for v in r["variants"]) for r in rows)
    if count>MAX_TOTAL_OPTIONS:issues.add("evidence-limit");rows=[];count=0
    if issues:catalog={}
    report={"schema":REPORT_SCHEMA,"definition":DEFINITION,"clap_version":version,"issues":sorted(issues),"sources":sources,"file_evidence":file_evidence,
            "binaries":sorted(bins),"declarations":[display(r) for r in rows],"builder_discovery":{"files":builder_units,"summary":{"command_constructors":sum(len(b["commands"]) for b in builder_units),"argument_constructors":sum(len(b["arguments"]) for b in builder_units),"option_spellings":sum(len(a["options"]) for b in builder_units for a in b["arguments"]) }},"exportable_prefixes":sorted(catalog),
            "summary":{"files":len(units),"declarations":len(rows),"option_spellings":count,"exportable_prefixes":len(catalog)}}
    return report,{"schema":CATALOG_SCHEMA,"clap_version":version,"sources":sources,"commands":catalog}


def compatible(requirement,version):
    if not isinstance(requirement,str):return False
    m=re.fullmatch(r"(=|\^|~)?(\d+)\.(\d+)\.(\d+)",requirement)
    if not m:return False
    operator,*nums=m.groups();lower=tuple(map(int,nums));actual=tuple(map(int,version.split(".")))
    if operator=="=":return actual==lower
    if operator=="~":return actual[:2]==lower[:2] and actual>=lower
    return lower[0]>0 and actual[0]==lower[0] and actual>=lower


def load_verified(path,document):
    _,expected=analyze(path.parent)
    if not expected["commands"] or expected!=document:raise ValueError("Rust source catalog stale, tampered, or empty")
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

"""Static Cobra factory graph. Evidence and strict interpretation are separate.

No Go process is started. Only literal straight-line constructors, with no
arguments or bounded literal scalar arguments, in closed local packages can
produce a catalog. Other factory links are evidence.
"""
from pathlib import PurePosixPath
import re
from docflags_cobra import (COBRA, IDENT, lex, pairs, pieces, string, command_fields,
                            flag_declaration, strict_catalog, valid_flag,
                            MAX_TOTAL_SCOPES, MAX_TOTAL_OPTIONS)

MAX_FUNCTIONS=1024
MAX_DEPTH=8
MAX_CALLS=512
MAX_PARAMETERS=8
PARAM_TYPES={"string","bool"}
# Predeclared identifiers and Go keywords may not be rebound by our subset.
RESERVED_PARAMS=set("break default func interface select case defer go map struct chan else goto package switch const fallthrough if range type continue for import return var nil true false append cap clear close complex copy delete imag len make max min new panic print println real recover any bool byte comparable complex64 complex128 error float32 float64 int int8 int16 int32 int64 rune string uint uint8 uint16 uint32 uint64 uintptr".split())


def parameter_bindings(tokens,ends,start,end,imports):
    """Only individually typed string/bool parameters, no grouping or variadics."""
    result=[]
    for a,b in pieces(tokens,ends,start,end):
        if b-a!=2:return None
        name,kind=tokens[a:b]
        if not IDENT.fullmatch(name) or name in RESERVED_PARAMS or name in imports or name=="_" or kind not in PARAM_TYPES or any(n==name for n,_ in result):return None
        result.append((name,kind))
        if len(result)>MAX_PARAMETERS:return None
    return tuple(result)


def literal_arguments(f,start,call,bindings):
    """Extract exact scalar token arguments (including forwarded parameters)."""
    u=f["unit"];t=u["tokens"];ends=u["ends"]
    opening=start+1 if t[start+1]=="(" else start+3
    result=[]
    for a,b in pieces(t,ends,opening+1,call[3]-1):
        if b-a!=1:raise ValueError("dynamic factory argument")
        token=bindings.get(t[a],t[a])
        if string(token) is None and token not in {"true","false"}:raise ValueError("unresolved factory argument")
        result.append(token)
        if len(result)>MAX_PARAMETERS:raise ValueError("factory parameter limit")
    return tuple(result)


def parse_unit(text,source,module):
    tokens,lines=lex(text);ends=pairs(tokens)
    if len(tokens)<2 or tokens[0]!="package" or not IDENT.fullmatch(tokens[1]):return None
    directory=str(PurePosixPath(source["file"]).parent)
    unit={"file":source["file"],"source":source,"directory":directory,
          "package":tokens[1],"tokens":tokens,"lines":lines,"ends":ends,
          "imports":{},"implicit_imports":set(),"cobra":set(),"functions":[],"issues":set()}
    if re.search(r"(?m)^\s*//\s*(?:go:|\+build)",text) or PurePosixPath(source["file"]).stem.rsplit("_",1)[-1] in {"aix","android","darwin","dragonfly","freebsd","hurd","illumos","ios","js","linux","netbsd","openbsd","plan9","solaris","wasip1","windows","zos","386","amd64","arm","arm64","loong64","mips","mipsle","mips64","mips64le","ppc64","ppc64le","riscv64","s390x","wasm"}:
        # Build-constrained filenames cannot certify a portable catalog.
        unit["issues"].add("possible-build-selection")
    i=2
    while i<len(tokens) and tokens[i] in ("import",";"):
        if tokens[i]==";":i+=1;continue
        i+=1
        if i>=len(tokens):break
        end=ends.get(i) if tokens[i]=="(" else None
        if end is not None:i+=1
        while i<len(tokens) and (end is None or i<end):
            if tokens[i]==";":i+=1;continue
            alias=None
            if string(tokens[i]) is None:alias=tokens[i];i+=1
            if i>=len(tokens):unit["issues"].add("invalid-import");break
            path=string(tokens[i]);i+=1
            if path is None:unit["issues"].add("invalid-import");break
            name=alias or path.rsplit("/",1)[-1]
            if not IDENT.fullmatch(name) or name=="_" or name in unit["imports"]:
                unit["issues"].add("ambiguous-import")
            elif path==COBRA:
                unit["imports"][name]=path;unit["cobra"].add(name)
            elif module and path.startswith(module+"/"):
                rel=path[len(module)+1:]
                if all(IDENT.fullmatch(part.replace("-","_")) and part not in {".",".."} for part in rel.split("/")):
                    unit["imports"][name]=rel
                    if alias is None:unit["implicit_imports"].add(name)
                else:unit["issues"].add("unsupported-local-import")
            else:unit["issues"].add("external-import")
            if end is None:break
        if end is not None:i=end+1
    # Recognize top-level named functions. Skip every balanced unknown object
    # rather than interpreting a declaration nested inside arbitrary code.
    while i<len(tokens):
        if tokens[i]==";":i+=1;continue
        if tokens[i]=="func" and i+2<len(tokens) and IDENT.fullmatch(tokens[i+1]) and tokens[i+2]=="(":
            name=tokens[i+1];param_end=ends[i+2];j=param_end+1
            while j<len(tokens) and tokens[j] not in ("{",";"):
                j=ends[j]+1 if j in ends else j+1
            if j<len(tokens) and tokens[j]=="{" and j in ends:
                result=tokens[param_end+1:j]
                constructor=len(result)==4 and result[0]=="*" and result[1] in unit["cobra"] and result[2:]==[".","Command"]
                error_result=len(result)==8 and result[0:2]==["(","*"] and result[2] in unit["cobra"] and result[3:]==[".","Command",",","error",")"]
                func={"name":name,"line":lines[i],"unit":unit,"start":j+1,"end":ends[j],
                      "zero_args":param_end==i+3,"parameters":parameter_bindings(tokens,ends,i+3,param_end,unit["imports"]),"constructor":constructor,"error_result":error_result,"void":not result}
                unit["functions"].append(func)
                if name=="init" or name in unit["imports"]:unit["issues"].add("unverified-package-initialization")
                i=ends[j]+1;continue
        unit["issues"].add("unrecognized-package-declaration")
        i=ends[i]+1 if i in ends else i+1
    return unit


def command_expr(f,i,bindings=None):
    u=f["unit"];t=u["tokens"];ends=u["ends"]
    if i+4>=f["end"] or t[i]!="&" or t[i+1] not in u["cobra"] or t[i+2:i+5]!=[".","Command","{"]:return None
    end=ends[i+4]
    name,aliases,fields,issues=command_fields(t,ends,i+5,end,bindings)
    row={"variable":"","name":name,"aliases":aliases,"file":u["file"],"source":u["source"],"line":u["lines"][i],
         "options":{},"persistent":{},"fields":fields,"issues":issues,"children":[]}
    return row,end+1


def call_expr(f,i):
    """Recognize a literal function call, not its argument expressions."""
    u=f["unit"];t=u["tokens"];ends=u["ends"];end=f["end"]
    if i>=end or not IDENT.fullmatch(t[i]):return None
    if i+1<end and t[i+1]=="(":
        close=ends[i+1]
        return (u["directory"],t[i],i+2==close,close+1)
    if i+3<end and t[i+1]=="." and IDENT.fullmatch(t[i+2]) and t[i+3]=="(" and t[i] in u["imports"] and u["imports"][t[i]]!=COBRA:
        close=ends[i+3]
        return (u["imports"][t[i]],t[i+2],i+4==close,close+1)
    return None


def record_flag(f,row,kind,method,start,end,line,bindings=None):
    u=f["unit"];t=u["tokens"];ends=u["ends"]
    names,takes,complete=flag_declaration(t,ends,start,end,method,bindings)
    if not names or not all(valid_flag(n) for n in names):
        row["issues"].add("dynamic-or-unsupported-flag-registration");return
    if not complete or kind=="LocalFlags":row["issues"].add("unsupported-flag-registration")
    bucket=row["persistent"] if kind=="PersistentFlags" else row["options"]
    for name in names:
        if name in bucket:row["issues"].add("duplicate-flag");continue
        bucket[name]={"flag":name,"canonical":names[0],"takes_value":takes,"line":line,"kind":"cobra-persistent" if bucket is row["persistent"] else "cobra-local"}


def flag_expr(f,i,row,bindings=None):
    u=f["unit"];t=u["tokens"];ends=u["ends"]
    if i+7>=f["end"] or t[i+1]!="." or t[i+2] not in {"Flags","PersistentFlags","LocalFlags"} or t[i+3:i+6]!=["(",")","."] or t[i+7]!="(":return None
    end=ends[i+7]
    record_flag(f,row,t[i+2],t[i+6],i+8,end,u["lines"][i],bindings)
    return end+1


def flagset_expr(f,i,env):
    t=f["unit"]["tokens"]
    if i+4>=f["end"] or t[i] not in env or t[i+1]!="." or t[i+2] not in {"Flags","PersistentFlags","LocalFlags"} or t[i+3:i+5]!=["(",")"]:return None
    return env[t[i]],t[i+2],i+5


def flagset_registration(f,i,flagset,bindings=None):
    u=f["unit"];t=u["tokens"];ends=u["ends"]
    if i+3>=f["end"] or t[i+1]!="." or t[i+3]!="(":return None
    row,kind=flagset;end=ends[i+3]
    record_flag(f,row,kind,t[i+2],i+4,end,u["lines"][i],bindings)
    return end+1


def function_evidence(f):
    """Resolve direct returned commands and factory call references within each function."""
    u=f["unit"];t=u["tokens"];ends=u["ends"]
    found={};assigned={};flagsets={};returns=[];references=[];i=f["start"]
    # Look only at the function body's top-level statements. Nested conditions
    # and callbacks cannot be treated as unconditional registrations.
    while i<f["end"]:
        if i+1<f["end"] and t[i+1]=="=":
            # Positive evidence must not attribute later registrations to an
            # object whose local binding has been reassigned.
            if t[i] in flagsets:flagsets[t[i]].append(None)
            if t[i] in assigned:assigned[t[i]].append(None)
            if t[i] in found:found[t[i]].append(None)
        if t[i]=="return":
            expr=command_expr(f,i+1)
            if expr:
                returns.append(expr[0]);i=expr[1];continue
            if i+1<f["end"] and t[i+1] in found and len(found[t[i+1]])==1 and found[t[i+1]][0] is not None:returns.extend(found[t[i+1]])
        if i+2<f["end"] and IDENT.fullmatch(t[i]) and t[i+1]==":=":
            expr=command_expr(f,i+2)
            if expr:
                found.setdefault(t[i],[]).append(expr[0]);i=expr[1];continue
            flagset=flagset_expr(f,i+2,{k:v[0] for k,v in found.items() if len(v)==1})
            if flagset:
                row,kind,at=flagset;flagsets.setdefault(t[i],[]).append((row,kind));i=at;continue
            call=call_expr(f,i+2)
            if call:assigned.setdefault(t[i],[]).append(call[:3]);i=call[3];continue
        if t[i] in flagsets and len(flagsets[t[i]])==1:
            at=flagset_registration(f,i,flagsets[t[i]][0])
            if at is not None:i=at;continue
        if i+3<f["end"] and t[i] in found and len(found[t[i]])==1:
            row=found[t[i]][0];flag=flag_expr(f,i,row)
            if flag is not None:i=flag;continue
            if t[i+1:i+4]==[".","AddCommand","("]:
                end=ends[i+3]
                for x,y in pieces(t,ends,i+4,end):
                    call=call_expr(f,x)
                    if call and call[3]==y:references.append((row,call[:3],u["lines"][i]))
                    elif y-x==1 and len(assigned.get(t[x],[]))==1:references.append((row,assigned[t[x]][0],u["lines"][i]))
                i=end+1;continue
        i=ends[i]+1 if i in ends else i+1
    if len(returns)!=1:return None,[]
    return returns[0],[(ref,line) for parent,ref,line in references if parent is returns[0]]


def analyze_factories(units,module,allow_export):
    parsed=[];index={};packages={};evidence=[];connections=[];catalog={};issues=set()
    for raw,source in units:
        try:u=parse_unit(raw,source,module)
        except (ValueError,RecursionError):issues.add("unsupported-factory-source");continue
        if u is None:issues.add("unsupported-factory-source");continue
        parsed.append(u);packages.setdefault(u["directory"],[]).append(u)
        for f in u["functions"]:
            if len(index)>=MAX_FUNCTIONS:issues.add("factory-function-limit");break
            index.setdefault((u["directory"],f["name"]),[]).append(f)
    factory_index={}
    for key,functions in sorted(index.items()):
        if len(functions)!=1:continue
        f=functions[0]
        if not (f["constructor"] or f["error_result"]):continue
        row,refs=function_evidence(f)
        if row is None or not row["name"]:continue
        if len(evidence)>=MAX_TOTAL_SCOPES or sum(x["option_spellings"] for x in evidence)+len(row["options"])+len(row["persistent"])>MAX_TOTAL_OPTIONS:
            issues.add("factory-evidence-limit");break
        result={"function":f["name"],"file":f["unit"]["file"],"line":f["line"],"command":row["name"],
                "aliases":row["aliases"],"zero_arguments":f["zero_args"],"returns_error":f["error_result"],"option_spellings":len(row["options"])+len(row["persistent"]),
                "options":sorted(list(row["options"].values())+list(row["persistent"].values()),key=lambda x:x["flag"]),
                "issues":sorted(row["issues"]|f["unit"]["issues"]|({"factory-arguments-unresolved"} if not f["zero_args"] else set())|({"factory-error-result"} if f["error_result"] else set()))}
        evidence.append(result);factory_index[key]=(result,refs)
    for result,refs in factory_index.values():
        for (directory,name,zero),line in refs:
            match=factory_index.get((directory,name))
            if match:
                target=match[0]
                connections.append({"parent":result["command"],"child":target["command"],"file":result["file"],"line":line,
                                    "child_file":target["file"],"factory":name,"zero_arguments":zero})
    def closed_package(directory,seen,active):
        if directory in seen:return True
        if directory in active or len(active)>=MAX_DEPTH or directory not in packages:return False
        group=packages[directory]
        if len({u["package"] for u in group})!=1 or any(u["issues"] for u in group):return False
        names=[f["name"] for u in group for f in u["functions"]]
        if len(names)!=len(set(names)):return False
        for u in group:
            for alias,path in u["imports"].items():
                if path!=COBRA and (not closed_package(path,seen,active|{directory}) or packages[path][0]["package"]=="main" or alias in u["implicit_imports"] and alias!=packages[path][0]["package"]):
                    return False
        seen.add(directory);return True
    def resolve(call,bound):
        directory,name,zero,end=call
        found=index.get((directory,name),[])
        if len(found)!=1 or name in bound:raise ValueError("unresolved factory invocation")
        return found[0]
    def interpret(main):
        objects=[];edges=[];calls=0
        def invoke(f,active,mode,arguments=()):
            nonlocal calls
            key=(f["unit"]["directory"],f["name"])
            calls+=1
            params=f["parameters"]
            if calls>MAX_CALLS or key in active or len(active)>=MAX_DEPTH or params is None or len(params)!=len(arguments) or (mode=="constructor" and not f["constructor"]) or (mode=="runner" and not f["void"]):raise ValueError("unsupported factory invocation")
            bindings={}
            for (name,kind),token in zip(params,arguments):
                if kind=="string" and string(token) is None or kind=="bool" and token not in {"true","false"}:raise ValueError("factory argument type mismatch")
                bindings[name]=token
            u=f["unit"];t=u["tokens"];ends=u["ends"];env={};flagsets={};i=f["start"]
            active=active|{key}
            def make(row):
                if len(objects)>=MAX_TOTAL_SCOPES or not row["name"] or row["issues"]:raise ValueError("unsupported constructor")
                row["variable"]=f"factory_{len(objects)}";objects.append(row);return row
            def value(j,end=None):
                expr=command_expr(f,j,bindings)
                if expr:
                    row,at=expr
                    if end is not None and at!=end:raise ValueError("extra constructor expression")
                    return make(row),at
                call=call_expr(f,j)
                if call:
                    if end is not None and call[3]!=end:raise ValueError("extra factory expression")
                    return invoke(resolve(call,env|flagsets|bindings),active,"constructor",literal_arguments(f,j,call,bindings)),call[3]
                if j<f["end"] and t[j] in env and (end is None or j+1==end):return env[t[j]],j+1
                raise ValueError("unknown command value")
            def terminal(at):
                while at<f["end"] and t[at]==";":at+=1
                return at==f["end"]
            while i<f["end"]:
                if t[i]==";":i+=1;continue
                if i+2<f["end"] and IDENT.fullmatch(t[i]) and t[i+1]==":=":
                    name=t[i]
                    if name in env or name in flagsets or name in u["imports"] or name in bindings:raise ValueError("shadowed command variable")
                    flagset=flagset_expr(f,i+2,env)
                    if flagset:
                        row,kind,i=flagset
                        if kind=="LocalFlags":raise ValueError("unverified local flagset")
                        flagsets[name]=(row,kind);continue
                    row,i=value(i+2);env[name]=row;continue
                if mode=="constructor" and t[i]=="return":
                    row,at=value(i+1)
                    if terminal(at):return row
                    raise ValueError("nonterminal constructor return")
                if t[i] in flagsets:
                    at=flagset_registration(f,i,flagsets[t[i]],bindings)
                    if at is not None:
                        if flagsets[t[i]][0]["issues"]:raise ValueError("unsupported flag")
                        i=at;continue
                if i+3<f["end"] and t[i] in env:
                    row=env[t[i]]
                    flag=flag_expr(f,i,row,bindings)
                    if flag is not None:
                        if row["issues"]:raise ValueError("unsupported flag")
                        i=flag;continue
                    if t[i+1:i+4]==[".","AddCommand","("]:
                        end=ends[i+3];args=pieces(t,ends,i+4,end)
                        if not args:raise ValueError("empty AddCommand")
                        for x,y in args:
                            child,_=value(x,y);row["children"].append(child);edges.append((row,child,u["lines"][i]))
                        i=end+1;continue
                if mode=="runner":
                    if t[i:i+2]==["_","="]:i+=2
                    if t[i] in env and t[i+1:i+5]==[".","Execute","(",")"] and terminal(i+5):return env[t[i]]
                    call=call_expr(f,i)
                    if call and terminal(call[3]):return invoke(resolve(call,env|flagsets|bindings),active,"runner",literal_arguments(f,i,call,bindings))
                    if call and t[call[3]:call[3]+4]==[".","Execute","(",")"] and terminal(call[3]+4):
                        return invoke(resolve(call,env|flagsets|bindings),active,"constructor",literal_arguments(f,i,call,bindings))
                raise ValueError("unrecognized factory statement")
            raise ValueError("missing terminal constructor result")
        if not main["zero_args"]:raise ValueError("invalid Go main signature")
        root=invoke(main,set(),"runner")
        return strict_catalog({"eligible":True,"issues":set(),"root":root,"declarations":objects,"links":edges},main["unit"]["source"])
    if allow_export and not issues:
        for directory,group in sorted(packages.items()):
            if group[0]["package"]!="main" or not closed_package(directory,set(),set()):continue
            main=index.get((directory,"main"),[])
            if len(main)!=1:continue
            # Keep the existing single-file direct path authoritative.
            if len(group)==1 and len(index.get((directory,"main"),[]))==1 and not any(f["constructor"] for u in group for f in u["functions"]) and all(path==COBRA for u in group for path in u["imports"].values()):continue
            binary=module.rsplit("/",1)[-1] if directory=="." else PurePosixPath(directory).name
            if directory=="." and re.fullmatch(r"v[2-9][0-9]*",binary):binary=module.split("/")[-2]
            try:entry=interpret(main[0])
            except (ValueError,IndexError,RecursionError):continue
            if binary not in entry:continue
            if set(entry)&set(catalog) or len(catalog)+len(entry)>MAX_TOTAL_SCOPES:
                issues.add("ambiguous-factory-catalog");catalog={};break
            catalog.update(entry)
    return {"factories":evidence,"links":connections,"issues":sorted(issues),
            "summary":{"factories":len(evidence),"links":len(connections),"option_spellings":sum(x["option_spellings"] for x in evidence),"exportable_prefixes":len(catalog)}},catalog

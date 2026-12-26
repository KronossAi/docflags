"""Conservative Rust module resolver for closed local Clap builder factories."""
from pathlib import Path

from docflags_clap import lex, vals, group, split, attrs
from docflags_clap_builder import TYPES, IDENT, Evaluator, build_catalog, MAX_DEPTH
from docflags_source_catalog import read_local, MAX_SOURCE_BYTES, MAX_TOTAL_SOURCE_BYTES

MAX_MODULES=24
MAX_FUNCTIONS=64


def visibility(tokens,i):
    if vals(tokens[i:i+1])!=["pub"]:return False,i
    i+=1
    if vals(tokens[i:i+1])==["("]:
        inside,i=group(tokens,i)
        if vals(inside)!=["crate"]:raise ValueError("unsupported visibility")
    return True,i


def parse_path(v):
    if not v or len(v)%2==0 or v[1::2]!=["::"]*(len(v)//2) or not all(IDENT.fullmatch(x) for x in v[::2]):
        raise ValueError("unsupported local path")
    return tuple(v[::2])


def parse_module(source,path):
    tokens,complete=lex(source)
    if not complete:raise ValueError("incomplete module")
    bindings={};functions={};public_functions=set();modules={};aliases={};i=0
    def add_binding(name,target,local=False):
        if not IDENT.fullmatch(name) or name in bindings or name in functions or name in modules or name in aliases:raise ValueError("ambiguous binding")
        if local:aliases[name]=target
        else:bindings[name]=target
    while i<len(tokens):
        a,i=attrs(tokens,i);public,i=visibility(tokens,i)
        if any(k not in {"doc","allow"} for k,_ in a) or i>=len(tokens):raise ValueError("conditional or unsupported attributes")
        t=tokens[i][0]
        if t=="mod":
            if i+2>=len(tokens) or tokens[i+2][0]!=";" or not IDENT.fullmatch(tokens[i+1][0]):raise ValueError("non-file module")
            n=tokens[i+1][0]
            if n in modules or n in aliases or n in functions or n in bindings:raise ValueError("duplicate module")
            modules[n]=public;i+=3;continue
        if t=="use":
            j=i+1
            while j<len(tokens) and tokens[j][0]!=";":
                if tokens[j][0]=="{":_,j=group(tokens,j)
                else:j+=1
            if j>=len(tokens):raise ValueError("unterminated use")
            v=vals(tokens[i+1:j])
            # Expand a single local group or a single Clap named import.
            if "{" in v:
                pos=v.index("{");inside,end=group(tokens,i+1+pos)
                if end!=j or pos<2 or v[pos-1]!="::":raise ValueError("import group")
                prefix=v[:pos-1]
                parts=[prefix+["::"]+vals(p) for p in split(inside)]
            else:parts=[v]
            for part in parts:
                alias=None
                if len(part)>=3 and part[-2]=="as":
                    alias=part[-1];part=part[:-2]
                resolved=parse_path(part)
                if resolved[0]=="clap":
                    if len(resolved)!=2 or resolved[1] not in TYPES:raise ValueError("unsupported Clap import")
                    add_binding(alias or resolved[-1],resolved[-1])
                else:
                    if public or resolved[0] not in {"crate","self","super"} or len(resolved)<2:raise ValueError("unsupported local import")
                    add_binding(alias or resolved[-1],resolved,True)
            i=j+1;continue
        if t!="fn" or i+4>=len(tokens):raise ValueError("unsupported module item")
        n=tokens[i+1][0]
        if not IDENT.fullmatch(n) or n in functions or n in bindings or n in aliases or n in modules:raise ValueError("duplicate function")
        if vals(tokens[i+2:i+4])!=["(",")"]:raise ValueError("parameterized function")
        j=i+4;ret=None
        if vals(tokens[j:j+1])==["->"]:
            if vals(tokens[j+1:j+3])==["clap","::"]:
                if j+3>=len(tokens):raise ValueError("type")
                ret=tokens[j+3][0];j+=4
            elif j+1<len(tokens):
                ret=bindings.get(tokens[j+1][0]);j+=2
            if ret not in {"Arg","Command"}:raise ValueError("unsupported return")
        if n=="main" and ret is not None or n!="main" and ret is None:raise ValueError("function shape")
        if vals(tokens[j:j+1])!=["{"]:raise ValueError("missing function body")
        body,end=group(tokens,j);functions[n]=(body,ret)
        if public:public_functions.add(n)
        i=end
    return {"bindings":bindings,"functions":functions,"public_functions":public_functions,"modules":modules,"aliases":aliases,"file":path}


def resolve_graph(root,entry):
    """Follow only Rust's two ordinary file-module layouts; disallow symlinks."""
    units={};sources=[];seen=set();total=0
    pending=[((),entry,entry.parent)]
    while pending:
        module,path,base=pending.pop()
        if len(units)>=MAX_MODULES or len(module)>=MAX_DEPTH or path in seen:raise ValueError("module graph limit")
        seen.add(path)
        source,digest=read_local(root,path,MAX_SOURCE_BYTES);size=len(source.encode());total+=size
        if total>MAX_TOTAL_SOURCE_BYTES:raise ValueError("module source limit")
        relative=path.relative_to(root).as_posix()
        unit=parse_module(source,relative)
        if module and "main" in unit["functions"]:raise ValueError("unsupported nested main")
        units[module]=unit;sources.append({"file":relative,"sha256":digest,"bytes":size})
        if sum(len(u["functions"]) for u in units.values())>MAX_FUNCTIONS:raise ValueError("function count")
        for child in sorted(unit["modules"],reverse=True):
            candidates=[base/(child+".rs"),base/child/"mod.rs"]
            present=[p for p in candidates if p.exists() or p.is_symlink()]
            if len(present)!=1:raise ValueError("ambiguous or missing module")
            pending.append((module+(child,),present[0],base/child))
    if "main" not in units.get((),{}).get("functions",{}):raise ValueError("no main")
    return units,sorted(sources,key=lambda x:x["file"])


class GraphEvaluator(Evaluator):
    def __init__(self,units,cargo):
        self.units=units;self.module=()
        first=units[()]
        super().__init__(first["bindings"],first["functions"],first["file"],cargo)
        for mod,u in units.items():
            for path in u["aliases"].values():self.resolve_path(mod,path)

    def function_key(self,name):
        return self.module,name

    def reserved(self,name):
        u=self.units[self.module]
        return super().reserved(name) or name in u["modules"] or name in u["aliases"] or name in {"crate","self","super"}

    def resolve_path(self,caller,path):
        if not path:raise ValueError("empty path")
        if path[0]=="crate":target=();parts=path[1:]
        elif path[0]=="self":target=caller;parts=path[1:]
        elif path[0]=="super":
            target=caller;parts=path
            while parts and parts[0]=="super":
                if not target:raise ValueError("outside crate")
                target=target[:-1];parts=parts[1:]
        else:
            target=caller;parts=path
        if not parts:raise ValueError("missing function")
        target=target+parts[:-1];name=parts[-1]
        if target not in self.units or name not in self.units[target]["functions"] or name=="main":raise ValueError("unresolved factory path")
        for i in range(len(target)):
            parent=target[:i]
            if not self.units[parent]["modules"].get(target[i]) and caller[:i]!=parent:raise ValueError("private module")
        if name not in self.units[target]["public_functions"] and caller[:len(target)]!=target:raise ValueError("private function")
        return target,name

    def resolve_call(self,tokens):
        v=vals(tokens);j=0
        while j<len(v) and v[j]!="(":
            if j>=MAX_DEPTH*2:raise ValueError("call path depth")
            j+=1
        if v[j:j+2]!=["(",")"]:return None
        path=parse_path(v[:j])
        u=self.units[self.module]
        if len(path)==1 and path[0] in u["aliases"]:path=u["aliases"][path[0]]
        target=self.resolve_path(self.module,path)
        return target,j+2

    def call_factory(self,target,stack):
        module,name=target
        previous=(self.module,self.bindings,self.functions,self.path)
        u=self.units[module]
        self.module=module;self.bindings=u["bindings"];self.functions=u["functions"];self.path=u["file"]
        try:return self.function(name,stack)
        finally:self.module,self.bindings,self.functions,self.path=previous


def export_graph(root,entry,binary,cargo):
    try:
        units,sources=resolve_graph(root,entry)
        if len(units)<2:return {},[]
        evaluator=GraphEvaluator(units,cargo)
        command=evaluator.function("main")
        if evaluator.used!={(module,name) for module,u in units.items() for name in u["functions"]}:raise ValueError("unreachable factory")
        root_source=next(s for s in sources if s["file"]==entry.relative_to(root).as_posix())
        catalog=build_catalog(command,binary,root_source,{s["file"]:s for s in sources})
        for row in catalog.values():row["source_dependencies"]=sources
        return catalog,sources
    except (OSError,ValueError,RuntimeError,RecursionError,IndexError,KeyError):return {},[]

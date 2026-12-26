"""Static Clap builder expressions and a bounded closed local factory graph.

Evidence is deliberately separate from authoritative audit catalogs. The
parser never invokes Cargo, Rust, procedural macros, or repository functions.
"""
import re

from docflags_clap import lex, vals, group, split, literal, attrs, visibility
from docflags_discovery import safe_name
from docflags_source_catalog import valid_flag, MAX_TOTAL_OPTIONS, MAX_TOTAL_SCOPES

TYPES={"Command","Arg","ArgAction","arg","command","crate_name","crate_version"}
MAX_CALLS=128
MAX_DEPTH=10
MAX_CONSTRUCTORS=512
IDENT=re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,79}\Z")


def imports(tokens):
    """Resolve explicit Clap names, not an arbitrary receiver called Command."""
    bindings={};invalid=set();i=0
    while i<len(tokens):
        if tokens[i][0]!="use":i+=1;continue
        j=i+1
        try:
            while j<len(tokens) and tokens[j][0]!=";":
                if tokens[j][0]=="{":_,j=group(tokens,j)
                else:j+=1
        except ValueError:break
        v=vals(tokens[i+1:j])
        if v[:2]==["clap","::"]:
            parts=[]
            if len(v)>3 and v[2]=="{" and v[-1]=="}":
                try:parts=[vals(x) for x in split(tokens[i+4:j-1])]
                except ValueError:parts=[]
            else:parts=[v[2:]]
            for part in parts:
                if not part or part[0] not in TYPES:continue
                if len(part)==1:alias=part[0]
                elif len(part)==3 and part[1]=="as" and IDENT.fullmatch(part[2]):alias=part[2]
                else:continue
                if alias in bindings:invalid.add(alias)
                bindings[alias]=part[0]
        elif v:
            # An unrelated explicit import may shadow a Clap receiver.
            for name in TYPES:
                if v[-1]==name:invalid.add(name)
        i=j+1
    return {k:v for k,v in bindings.items() if k not in invalid}


def constructor(tokens,i,bindings):
    if i>=len(tokens):return None
    if i>0 and tokens[i-1][0] in {"::","."}:return None
    p=vals(tokens[i:i+5])
    if len(p)>=5 and p[0]=="clap" and p[1]=="::" and p[2] in {"Arg","Command"} and p[3:5]==["::","new"]:
        return p[2],i+5
    p=vals(tokens[i:i+3])
    if len(p)==3 and bindings.get(p[0]) in {"Arg","Command"} and p[1:]==["::","new"]:
        return bindings[p[0]],i+3
    return None


def macro_call(tokens,i,bindings):
    if i>=len(tokens) or i>0 and tokens[i-1][0] in {"::","."}:return None
    v=vals(tokens[i:i+4])
    if len(v)==4 and v[:2]==["clap","::"] and v[2] in {"arg","command","crate_name","crate_version"} and v[3]=="!":return v[2],i+4
    if len(v)>=2 and bindings.get(v[0]) in {"arg","command","crate_name","crate_version"} and v[1]=="!":return bindings[v[0]],i+2
    return None


def cargo_value(tokens,bindings,cargo,kind):
    direct=literal(tokens)
    if direct is not None:return direct
    call=macro_call(tokens,0,bindings)
    if not cargo or not cargo.get("cargo_macros") or not call or call[0]!=kind:return None
    try:
        body,end=group(tokens,call[1])
        if body or end!=len(tokens):return None
    except ValueError:return None
    return cargo.get("name" if kind=="crate_name" else "version")


def macro_arg(body,path,line):
    """Literal token munching for Clap 4.6.7 arg!; no macro expansion."""
    i=0;identifier=None;short=None;long=None;value=None;optional=False;repeat=False;issues=set()
    def word(t,kind="string"):
        return t[0] if t[2]=="id" else literal([t],kind)
    if len(body)>=2 and body[1][0]==":":
        identifier=word(body[0]);i=2
    if vals(body[i:i+1])==["-"] and vals(body[i:i+2])!=["-","-"]:
        if i+1>=len(body):raise ValueError("short flag")
        v=word(body[i+1],"char");short="-"+v if v else None;i+=2
        if not valid_flag(short):raise ValueError("invalid short")
    if vals(body[i:i+2])==["-","-"]:
        if i+2>=len(body):raise ValueError("long flag")
        v=word(body[i+2]);long="--"+v if v else None;i+=3
        if not valid_flag(long):raise ValueError("invalid long")
        identifier=identifier or v
    if vals(body[i:i+1]) in (["<"],["["]):
        optional=body[i][0]=="["
        if i+2>=len(body) or body[i+2][0]!=("]" if optional else ">"):raise ValueError("value notation")
        value=word(body[i+1]);i+=3
        if not safe_name(value):raise ValueError("invalid value name")
        identifier=identifier or value
    if vals(body[i:i+3])==[".",".","."]:repeat=True;i+=3
    if i<len(body) and len(body)==i+1 and body[i][2] in {"string","raw"}:i+=1
    if i!=len(body) or not (short or long or value):raise ValueError("unsupported arg macro")
    row=new_arg(identifier,path,line);row["short"]=short;row["long"]=long
    row["action"]=("Append" if repeat else "Set") if value else ("Count" if repeat else "SetTrue")
    if value and ((optional and (short or long)) or repeat and not (short or long)):
        row["num_args"]="unknown";row["issues"].add("optional-or-variadic-arity")
    if not identifier:row["issues"].add("missing-macro-id")
    return row


def macro_command(body,path,line,bindings,cargo):
    name=cargo_value(body,bindings,cargo,"crate_name") if body else (cargo or {}).get("name")
    row=new_command(name,path,line)
    if not cargo or not cargo.get("cargo_macros") or not cargo.get("version") or not safe_name(name):
        row["issues"].add("unverified-cargo-macro")
    else:row["version"]=True
    return row


def array(body):
    if vals(body[:1])!=["["]:return None
    inside,end=group(body,0)
    return split(inside) if end==len(body) else None


def new_arg(identifier,path,line):
    return {"kind":"Arg","id":identifier if safe_name(identifier) else None,"file":path,"line":line,"short":None,"long":None,"aliases":[],"action":"Set","num_args":None,"global":False,"issues":set(),"seen":set()}


def new_command(name,path,line):
    return {"kind":"Command","name":name if safe_name(name) else None,"file":path,"line":line,"aliases":[],"version":False,"disable_help":False,"disable_version":False,"disable_help_subcommand":False,"args":[],"children":[],"issues":set(),"seen":set()}


def bool_value(body):
    if vals(body)==["true"]:return True
    if vals(body)==["false"]:return False
    return None


def flag_value(body,short=False):
    val=literal(body,"char" if short else "string")
    flag=("-" if short else "--")+val if val else None
    return flag if valid_flag(flag) else None


def action_value(body,bindings):
    v=vals(body)
    if len(v)==3 and bindings.get(v[0])=="ArgAction" and v[1]=="::":return v[2]
    if len(v)==5 and v[:4]==["clap","::","ArgAction","::"]:return v[4]
    return None


def apply_arg(row,method,body,bindings):
    issues=row["issues"]
    if method in {"short","long","action","num_args","global"} and method in row["seen"]:
        issues.add("repeated-builder-setting")
    row["seen"].add(method)
    if method in {"short","long"}:
        flag=flag_value(body,method=="short")
        if flag:row[method]=flag
        else:issues.add("dynamic-or-invalid-flag")
    elif method in {"alias","visible_alias","short_alias","visible_short_alias","aliases","visible_aliases","short_aliases","visible_short_aliases"}:
        short="short_alias" in method
        try:parts=array(body) if method.endswith("aliases") else [body]
        except ValueError:parts=None
        if not parts:issues.add("dynamic-alias");return
        for part in parts:
            flag=flag_value(part,short)
            if flag:row["aliases"].append(flag)
            else:issues.add("dynamic-alias")
    elif method=="action":
        action=action_value(body,bindings)
        if action in {"Set","Append","SetTrue","SetFalse","Count"}:row["action"]=action
        else:row["action"]=None;issues.add("unsupported-action")
    elif method=="num_args":
        digits=vals(body)
        if digits in (["0"],["1"]):row["num_args"]=int(digits[0])
        else:row["num_args"]="unknown";issues.add("optional-or-variadic-arity")
    elif method in {"global","required","hide","hide_default_value","hide_possible_values"}:
        val=bool_value(body)
        if val is None:issues.add("dynamic-bool-setting")
        elif method=="global":row["global"]=val
    elif method in {"help","long_help","value_name","default_value"}:
        # Descriptions and defaults are never returned in reports.
        if len(body)!=1 or body[0][2] not in {"string","raw"}:issues.add("dynamic-arg-metadata")
    else:
        issues.add("unsupported-arg-method")


def arg_options(row):
    flags=[f for f in (row["short"],row["long"]) if f]
    if len(flags)==0 and row["aliases"]:row["issues"].add("alias-without-primary")
    canonical=row["long"] or row["short"]
    flags+=row["aliases"]
    if len(flags)!=len(set(flags)):row["issues"].add("duplicate-flag")
    arity=None
    if row["action"] in {"Set","Append"} and row["num_args"] in (None,1):arity=True
    if row["action"] in {"SetTrue","SetFalse","Count"} and row["num_args"] in (None,0):arity=False
    if arity is None:row["issues"].add("uncertain-option-arity")
    return [{"flag":f,"canonical":canonical,"takes_value":arity,"global":row["global"],"file":row["file"],"line":row["line"]} for f in sorted(set(flags))]


def apply_command(row,method,body,bindings=None,cargo=None):
    issues=row["issues"]
    if method in {"version","long_version","disable_help_flag","disable_version_flag","disable_help_subcommand"} and method in row["seen"]:issues.add("repeated-command-setting")
    row["seen"].add(method)
    if method in {"about","long_about","author","version","long_version"}:
        if method in {"version","long_version"} and cargo_value(body,bindings or {},cargo,"crate_version") is not None:row["version"]=True
        elif len(body)!=1 or body[0][2] not in {"string","raw"}:issues.add("dynamic-command-metadata")
        elif method in {"version","long_version"}:row["version"]=True
    elif method in {"alias","visible_alias","aliases","visible_aliases"}:
        try:parts=array(body) if method.endswith("aliases") else [body]
        except ValueError:parts=None
        if not parts:issues.add("dynamic-command-alias");return
        for part in parts:
            val=literal(part)
            if safe_name(val):row["aliases"].append(val)
            else:issues.add("dynamic-command-alias")
    elif method in {"subcommand_required","arg_required_else_help","disable_help_subcommand","disable_help_flag","disable_version_flag"}:
        val=bool_value(body)
        if val is None:issues.add("dynamic-command-condition")
        elif method.startswith("disable_"):
            row[{"disable_help_subcommand":"disable_help_subcommand","disable_help_flag":"disable_help","disable_version_flag":"disable_version"}[method]]=val
    else:issues.add("unsupported-command-method")


def method_chain(tokens,start):
    """Yield each complete outer method call while ignoring nested expressions."""
    i=start
    while vals(tokens[i:i+1])==["."]:
        if i+2>=len(tokens) or tokens[i+1][2]!="id" or tokens[i+2][0]!="(":break
        body,j=group(tokens,i+2)
        yield tokens[i+1][0],body,j
        i=j


def evidence(source,path,cargo=None):
    tokens,complete=lex(source);bindings=imports(tokens);args=[];commands=[];issues=set()
    for i,t in enumerate(tokens):
        if len(args)+len(commands)>=MAX_CONSTRUCTORS:issues.add("builder-constructor-limit");break
        start=constructor(tokens,i,bindings)
        macro=macro_call(tokens,i,bindings)
        if not start and (not macro or macro[0] not in {"arg","command"}):continue
        kind,j=start or macro
        try:
            body,end=group(tokens,j)
            identifier=cargo_value(body,bindings,cargo,"crate_name") if kind=="Command" else literal(body)
            if kind in {"Command","command"}:
                row=macro_command(body,path,t[1],bindings,cargo) if kind=="command" else new_command(identifier,path,t[1])
                for method,body,end in method_chain(tokens,end):
                    if method not in {"arg","args","subcommand","subcommands","get_matches"}:apply_command(row,method,body,bindings,cargo)
                commands.append({"name":row["name"],"file":path,"line":row["line"],"aliases":row["aliases"],"issues":sorted(row["issues"]|({"dynamic-command-name"} if row["name"] is None else set()))})
            else:
                row=macro_arg(body,path,t[1]) if kind=="arg" else new_arg(identifier,path,t[1])
                for method,body,end in method_chain(tokens,end):apply_arg(row,method,body,bindings)
                options=arg_options(row)
                args.append({"id":row["id"],"file":path,"line":row["line"],"options":options,"issues":sorted(row["issues"]|({"dynamic-arg-id"} if row["id"] is None else set()))})
        except (ValueError,RecursionError):issues.add("incomplete-builder-expression")
    if not complete:issues.add("unsupported-rust-lexical-syntax")
    return {"file":path,"commands":commands,"arguments":args,"issues":sorted(issues)}


def unit(source,path):
    """Parse only named imports and zero-argument local functions."""
    tokens,complete=lex(source)
    if not complete:raise ValueError("incomplete source")
    bindings={};functions={};i=0
    while i<len(tokens):
        a,i=attrs(tokens,i);i=visibility(tokens,i)
        if any(k not in {"doc","allow"} for k,_ in a) or i>=len(tokens):raise ValueError("dynamic attributes")
        if tokens[i][0]=="use":
            j=i+1
            while j<len(tokens) and tokens[j][0]!=";":
                if tokens[j][0]=="{":_,j=group(tokens,j)
                else:j+=1
            if j>=len(tokens) or vals(tokens[i+1:i+3])!=["clap","::"]:raise ValueError("unsupported import")
            if vals(tokens[i+3:i+4])==["{"]:
                inside,end=group(tokens,i+3)
                if end!=j:raise ValueError("import")
                parts=split(inside)
            else:parts=[tokens[i+3:j]]
            for part in parts:
                v=vals(part)
                if not v or v[0] not in TYPES or len(v) not in {1,3} or len(v)==3 and v[1]!="as":raise ValueError("import binding")
                name=v[-1]
                if not IDENT.fullmatch(name) or name in bindings or name in functions:raise ValueError("duplicate import")
                bindings[name]=v[0]
            i=j+1;continue
        if vals(tokens[i:i+1])!=["fn"] or i+4>=len(tokens):raise ValueError("unknown top-level item")
        name=tokens[i+1][0]
        if not IDENT.fullmatch(name) or name in functions or name in bindings:raise ValueError("duplicate function")
        if vals(tokens[i+2:i+4])!=["(",")"]:raise ValueError("parameterized function")
        j=i+4;ret=None
        if vals(tokens[j:j+1])==["->"]:
            if vals(tokens[j+1:j+3])==["clap","::"]:
                ret=tokens[j+3][0];j+=4
            elif j+1<len(tokens):
                ret=bindings.get(tokens[j+1][0]);j+=2
            if ret not in {"Arg","Command"}:raise ValueError("unknown return type")
        if name=="main" and ret is not None or name!="main" and ret is None:raise ValueError("function shape")
        if vals(tokens[j:j+1])!=["{"]:raise ValueError("function body")
        body,end=group(tokens,j)
        functions[name]=(body,ret);i=end
        if len(functions)>64:raise ValueError("function count")
    if "main" not in functions:raise ValueError("no main")
    return bindings,functions


class Evaluator:
    def __init__(self,bindings,functions,path,cargo=None):
        self.bindings=bindings;self.functions=functions;self.path=path;self.cargo=cargo
        self.used=set();self.calls=0

    def expression(self,tokens,env,stack,allow_parse=False,depth=0):
        self.calls+=1
        if not tokens or self.calls>MAX_CALLS or depth>MAX_DEPTH:raise ValueError("expression limits")
        start=constructor(tokens,0,self.bindings)
        macro=macro_call(tokens,0,self.bindings)
        if macro and macro[0] in {"arg","command"}:
            body,i=group(tokens,macro[1])
            row=macro_arg(body,self.path,tokens[0][1]) if macro[0]=="arg" else macro_command(body,self.path,tokens[0][1],self.bindings,self.cargo)
        elif start:
            kind,j=start;body,i=group(tokens,j);identifier=cargo_value(body,self.bindings,self.cargo,"crate_name") if kind=="Command" else literal(body)
            if not safe_name(identifier):raise ValueError("dynamic constructor")
            row=new_arg(identifier,self.path,tokens[0][1]) if kind=="Arg" else new_command(identifier,self.path,tokens[0][1])
        elif tokens[0][0] in env:
            name=tokens[0][0]
            row=env.pop(name);i=1  # ownership: builder calls consume their receiver
        else:
            call=self.resolve_call(tokens)
            if call is None:raise ValueError("unresolved expression")
            target,i=call;row=self.call_factory(target,stack)
        if row.get("parsed"):raise ValueError("post-parse expression")
        for method,body,j in method_chain(tokens,i):
            if row["kind"]=="Arg":
                apply_arg(row,method,body,self.bindings)
            elif method in {"arg","args","subcommand","subcommands"}:
                parts=array(body) if method in {"args","subcommands"} else [body]
                if parts is None:raise ValueError("dynamic registration")
                expected="Arg" if method in {"arg","args"} else "Command"
                target=row["args"] if expected=="Arg" else row["children"]
                for part in parts:
                    obj=self.expression(part,env,stack,depth=depth+1)
                    if obj["kind"]!=expected or obj.get("parsed"):raise ValueError("registration type")
                    target.append(obj)
                    if len(target)>MAX_CONSTRUCTORS:raise ValueError("registration count")
            elif method=="get_matches":
                if not allow_parse or body or j!=len(tokens):raise ValueError("unsupported parse")
                row["parsed"]=True
            else:apply_command(row,method,body,self.bindings,self.cargo)
            i=j
        if i!=len(tokens) or row["issues"]:raise ValueError("dynamic builder operation")
        return row

    def resolve_call(self,tokens):
        if len(tokens)>=3 and vals(tokens[1:3])==["(",")"] and tokens[0][0] in self.functions and tokens[0][0]!="main":
            return tokens[0][0],3
        return None

    def call_factory(self,target,stack):
        return self.function(target,stack)

    def function_key(self,name):
        return name

    def reserved(self,name):
        return name in self.bindings or name in self.functions

    def function(self,name,stack=()):
        key=self.function_key(name)
        if key in stack or len(stack)>=MAX_DEPTH or name not in self.functions:raise ValueError("factory graph")
        self.used.add(key)
        body,ret=self.functions[name];env={};mutable=set();defined=set();result=None;i=0
        while i<len(body):
            j=i
            while j<len(body) and body[j][0]!=";":
                if body[j][0] in {"(","[","{"}:_,j=group(body,j)
                else:j+=1
            part=body[i:j];terminated=j<len(body);i=j+1
            if not part:continue
            v=vals(part)
            if result is not None:raise ValueError("statements after terminal")
            if v[0]=="let":
                k=1;mut=v[k:k+1]==["mut"];k+=int(mut)
                if k+2>=len(v) or not IDENT.fullmatch(v[k]) or v[k+1]!="=" or not terminated or v[k] in defined or self.reserved(v[k]):raise ValueError("let binding")
                var=v[k];defined.add(var)
                if mut:mutable.add(var)
                obj=self.expression(part[k+2:],env,stack+(key,),allow_parse=name=="main")
                if obj.get("parsed"):
                    result=obj
                else:env[var]=obj
            elif len(v)>2 and v[1]=="=":
                var=v[0]
                if var not in env or var not in mutable or not terminated:raise ValueError("mutation")
                obj=self.expression(part[2:],env,stack+(key,))
                if var in env:raise ValueError("overwriting live builder")
                env[var]=obj
            elif v[0]=="return":
                result=self.expression(part[1:],env,stack+(key,))
            else:
                obj=self.expression(part,env,stack+(key,),allow_parse=name=="main")
                if terminated and not obj.get("parsed"):raise ValueError("discarded value")
                result=obj
        if env or result is None:raise ValueError("unconsumed state")
        if name=="main":
            if result["kind"]!="Command" or not result.get("parsed"):raise ValueError("no terminal parse")
        elif result["kind"]!=ret or result.get("parsed"):raise ValueError("factory return type")
        return result


def build_catalog(root,binary,source,source_map=None):
    commands={}
    def visit(row,prefix,inherited,global_ids,disabled_help=False,disabled_version=False):
        if len(prefix)>8 or len(commands)>=MAX_TOTAL_SCOPES or row["issues"]:raise ValueError("command graph")
        flags={};ids=set();positionals=False
        for arg in row["args"]:
            options=arg_options(arg)
            ident=arg["id"]
            if not ident or ident in ids or ident in global_ids or arg["issues"] or ident in {"help","version"}:raise ValueError("ambiguous argument")
            ids.add(ident)
            if not options:
                positionals=True
                if arg["global"] or arg["action"]!="Set" or arg["num_args"] not in (None,1):raise ValueError("unsupported positional")
            for o in options:
                f=o["flag"]
                if f in flags or f in inherited:raise ValueError("shadowed flag")
                flags[f]=o
        if positionals and row["children"]:raise ValueError("positional parent")
        effective=inherited|flags;auto={}
        if disabled_help and "disable_help_flag" in row["seen"] and not row["disable_help"] or disabled_version and "disable_version_flag" in row["seen"] and not row["disable_version"]:raise ValueError("conflicting inherited settings")
        disabled_help=disabled_help or row["disable_help"]
        disabled_version=disabled_version or row["disable_version"]
        if not disabled_help:auto.update({"-h":["--help",False],"--help":["--help",False]})
        if row["version"] and not disabled_version:auto.update({"-V":["--version",False],"--version":["--version",False]})
        if set(auto)&set(effective):raise ValueError("implicit flag collision")
        name=" ".join(prefix)
        if name in commands:raise ValueError("duplicate prefix")
        commands[name]={"options":{k:[v["canonical"],v["takes_value"]] for k,v in effective.items()}|auto,"global":sorted(k for k,v in effective.items() if v["global"]),"is_parent":bool(row["children"]),"source":source}
        if source_map is not None:
            commands[name]["source"]=source_map[row["file"]]
            commands[name]["option_sources"]={k:{"file":v["file"],"line":v["line"]} for k,v in effective.items()}
        passed={k:v for k,v in effective.items() if v["global"]}
        next_ids=global_ids|{a["id"] for a in row["args"] if a["global"]}
        for child in row["children"]:
            for alias in [child["name"],*child["aliases"]]:
                if not safe_name(alias) or alias=="help":raise ValueError("implicit help")
                visit(child,prefix+(alias,),passed,next_ids,disabled_help,disabled_version)
    if root["name"]!=binary or root["aliases"]:raise ValueError("binary mismatch")
    visit(root,(binary,),{},set())
    if sum(len(r["options"]) for r in commands.values())>MAX_TOTAL_OPTIONS:raise ValueError("option limit")
    return commands


def export(source,binary,metadata,cargo=None):
    try:
        bindings,functions=unit(source,metadata["file"])
        evaluator=Evaluator(bindings,functions,metadata["file"],cargo)
        root=evaluator.function("main")
        if evaluator.used!=set(functions):raise ValueError("unreachable factory")
        return build_catalog(root,binary,metadata)
    except (ValueError,IndexError,RecursionError):return {}

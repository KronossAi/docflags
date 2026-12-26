"""Resolve a deliberately closed subset of local argparse factory calls.

The graph is interpreted as AST data, never imported or executed. Recognized
registrations are flattened into the existing argparse extractor. Unknown
setup may yield positive evidence only, not a catalog.
"""
import ast
import copy
from pathlib import Path
from docflags_source_catalog import (MISSING, literal, imports, framework_name,
                                      extract_argparse, kwargs, MAX_NODES)

MAX_CALLS=128
MAX_DEPTH=8
MAX_MODULES=32
MAX_FACTORY_PARAMETERS=8
SCALAR_TYPES={"str","int","float","bool"}
RESERVED_MODULE_NAMES={"__name__","__package__","__path__","__builtins__","__loader__","__spec__","__file__","__cached__"}
ARGPARSE_NAMES={"argparse.ArgumentParser","argparse.BooleanOptionalAction","argparse.HelpFormatter",
                "argparse.RawDescriptionHelpFormatter","argparse.RawTextHelpFormatter",
                "argparse.ArgumentDefaultsHelpFormatter","argparse.MetavarTypeHelpFormatter"}
CREATORS={"add_subparsers":"subparsers","add_argument_group":"group",
          "add_mutually_exclusive_group":"group","add_parser":"parser"}
RECEIVER_METHODS={"add_argument","set_defaults",*CREATORS}


def dotted(value):
    parts=value.split(".")
    node=ast.Name(id=parts[0],ctx=ast.Load())
    for part in parts[1:]:node=ast.Attribute(value=node,attr=part,ctx=ast.Load())
    return node


def safe_literal(node,depth=0):
    if depth>8:return False
    if isinstance(node,ast.Constant):return isinstance(node.value,(str,int,float,bool,type(None),type(Ellipsis)))
    if isinstance(node,(ast.List,ast.Tuple,ast.Set)):return len(node.elts)<=128 and all(safe_literal(x,depth+1) for x in node.elts)
    if isinstance(node,ast.Dict):return len(node.keys)<=128 and all(k is not None and safe_literal(k,depth+1) for k in node.keys) and all(safe_literal(v,depth+1) for v in node.values)
    if isinstance(node,ast.UnaryOp) and isinstance(node.op,(ast.USub,ast.UAdd)):
        return isinstance(node.operand,ast.Constant) and type(node.operand.value) in (int,float)
    return False


def relative_module(module,source,stmt):
    if not stmt.level:return stmt.module
    parts=module.split(".") if Path(source["file"]).name=="__init__.py" else module.split(".")[:-1]
    if stmt.level>len(parts):return None
    parts=parts[:len(parts)-stmt.level+1]
    return ".".join(parts+((stmt.module or "").split(".") if stmt.module else []))


def extract_factory(root,module,tree,source,function,command,load):
    """Return a factory-derived scope result or None for the ordinary path."""
    units={};dependencies={};package_roots={};issues=set();body=[];counter=0;calls=0;used_factory=False;parsed=False
    def track_package_root(name,src):
        parts=name.split(".");base=Path(*parts)
        expected=(base/"__init__.py").as_posix() if Path(src["file"]).name=="__init__.py" else base.with_suffix(".py").as_posix()
        actual=src["file"]
        location="root" if actual==expected else "src" if actual=="src/"+expected else None
        if location is None:issues.add("unresolved-factory-package-root");return
        package_roots.setdefault(parts[0],set()).add(location)
        if len(package_roots[parts[0]])>1:issues.add("ambiguous-factory-package-root")
    def add_dependency(src):
        dependencies[src["file"]]=src
        if len(dependencies)>MAX_MODULES:raise ValueError("factory module limit")
    def unit_for(name,loaded=None):
        if name in units:return units[name]
        if len(units)>=MAX_MODULES:raise ValueError("factory module limit")
        tr,src=loaded or load(name);add_dependency(src);track_package_root(name,src)
        unit={"name":name,"tree":tr,"source":src,"aliases":imports(tr.body,"argparse"),
              "functions":{},"external":{},"resolved":set(),"issues":set(),"bound":set()}
        units[name]=unit
        # Importing a package can execute its initializers. Prove an inert
        # closed path, recording every initializer that actually exists.
        parts=name.split(".")
        for i in range(1,len(parts)):
            parent=".".join(parts[:i]);path=Path(*parts[:i])
            candidates=[root/path/"__init__.py",root/"src"/path/"__init__.py"]
            if any(p.exists() or p.is_symlink() for p in candidates):
                try:
                    pt,ps=load(parent);add_dependency(ps);track_package_root(parent,ps)
                    if Path(ps["file"]).name!="__init__.py" or any(not (
                        isinstance(s,ast.Pass) or isinstance(s,ast.Expr) and isinstance(s.value,ast.Constant) and isinstance(s.value.value,str) or
                        isinstance(s,ast.Assign) and all(isinstance(t,ast.Name) and t.id not in RESERVED_MODULE_NAMES for t in s.targets) and safe_literal(s.value)
                    ) for s in pt.body):unit["issues"].add("active-package-initializer")
                except (OSError,ValueError,RuntimeError,SyntaxError):unit["issues"].add("unresolved-package-initializer")
        bindings={}
        for stmt in tr.body:
            if isinstance(stmt,ast.FunctionDef):
                if stmt.name in bindings or stmt.name in RESERVED_MODULE_NAMES or stmt.name in SCALAR_TYPES:unit["issues"].add("shadowed-factory-name")
                bindings[stmt.name]="function"
                unit["functions"].setdefault(stmt.name,[]).append(stmt)
                unit["bound"].add(stmt.name)
                params=stmt.args
                defaults=[*params.defaults,*(x for x in params.kw_defaults if x is not None)]
                if stmt.decorator_list or any(not safe_literal(v) for v in defaults):
                    unit["issues"].add("active-function-definition")
                for a in [*params.posonlyargs,*params.args,*params.kwonlyargs,*([params.vararg] if params.vararg else []),*([params.kwarg] if params.kwarg else [])]:
                    if a.annotation is not None and not safe_annotation(a.annotation,unit):unit["issues"].add("unsupported-function-annotation")
                if stmt.returns is not None and not safe_annotation(stmt.returns,unit):unit["issues"].add("unsupported-function-annotation")
            elif isinstance(stmt,(ast.Import,ast.ImportFrom)):
                for item in stmt.names:
                    if isinstance(stmt,ast.Import):
                        key=item.asname or item.name.split(".")[0]
                        origin=item.name
                        if item.name=="argparse":kind="framework"
                        elif "." not in item.name or item.asname:kind="module";unit["external"][key]=(origin,None)
                        else:kind="unknown";unit["external"][key]=(None,None)
                    else:
                        key=item.asname or item.name;origin=relative_module(name,src,stmt)
                        if origin=="argparse" and stmt.level==0 and item.name!="*":kind="framework"
                        elif origin=="__future__" and item.name=="annotations" and not item.asname:continue
                        else:kind="imported";unit["external"][key]=(origin,item.name)
                    if key in bindings or key=="*" or key in SCALAR_TYPES or key in RESERVED_MODULE_NAMES:unit["issues"].add("shadowed-factory-import")
                    bindings[key]=kind;unit["bound"].add(key)
            elif isinstance(stmt,ast.Expr) and isinstance(stmt.value,ast.Constant) and isinstance(stmt.value.value,str) or isinstance(stmt,ast.Pass):
                continue
            elif isinstance(stmt,ast.Assign) and all(isinstance(t,ast.Name) and t.id not in RESERVED_MODULE_NAMES for t in stmt.targets) and safe_literal(stmt.value):
                for t in stmt.targets:
                    if t.id in bindings or t.id in SCALAR_TYPES:unit["issues"].add("shadowed-factory-name")
                    bindings[t.id]="literal";unit["bound"].add(t.id)
            elif isinstance(stmt,ast.If) and isinstance(stmt.test,ast.Compare) and isinstance(stmt.test.left,ast.Name) and stmt.test.left.id=="__name__" and len(stmt.test.ops)==1 and isinstance(stmt.test.ops[0],ast.Eq) and len(stmt.test.comparators)==1 and literal(stmt.test.comparators[0])=="__main__" and not stmt.orelse:
                # The direct-script guard is inert for a console-script import.
                continue
            else:
                unit["issues"].add("unverified-module-setup")
        return unit
    def safe_annotation(node,unit):
        if isinstance(node,ast.Constant) and (node.value is None or isinstance(node.value,str)):return True
        if isinstance(node,ast.Name) and node.id in SCALAR_TYPES and node.id not in unit["bound"]:return True
        return framework_name(node,unit["aliases"]) in ARGPARSE_NAMES
    def new_name():
        nonlocal counter
        counter+=1
        if counter>MAX_NODES:raise ValueError("factory operation limit")
        return "_df_object_"+str(counter)
    def ref(name):return ast.Name(id=name,ctx=ast.Load())
    def normal_value(node,unit,method,key,constants):
        if isinstance(node,ast.Name) and node.id in constants:
            return copy.deepcopy(constants[node.id])
        if safe_literal(node):return copy.deepcopy(node)
        actual=framework_name(node,unit["aliases"])
        if actual in ARGPARSE_NAMES:return dotted(actual)
        if isinstance(node,ast.Name) and node.id in SCALAR_TYPES and node.id not in unit["bound"]:return ref(node.id)
        if method=="set_defaults" and isinstance(node,ast.Name) and len(unit["functions"].get(node.id,[]))==1:return ref("_df_handler")
        issues.add("factory-dynamic-argument-setting")
        return copy.deepcopy(node)
    def normalized(call,unit,method,constants,receiver=None):
        func=dotted("argparse.ArgumentParser") if receiver is None else ast.Attribute(value=ref(receiver[0]),attr=method,ctx=ast.Load())
        args=[normal_value(x,unit,method,None,constants) for x in call.args]
        keys=[ast.keyword(arg=k.arg,value=normal_value(k.value,unit,method,k.arg,constants)) for k in call.keywords]
        original=ast.copy_location(ast.Call(func=func,args=args,keywords=keys),call)
        original._docflags_source=unit["source"]
        return original
    def emit(call,dest=None):
        if len(body)>=MAX_NODES:raise ValueError("factory operation limit")
        stmt=ast.Assign(targets=[ast.Name(id=dest,ctx=ast.Store())],value=call) if dest else ast.Expr(value=call)
        body.append(ast.copy_location(stmt,call))
    def resolve(fn,unit,env,locals_bound):
        # Resolve only declared local functions or explicit local module imports.
        if isinstance(fn,ast.Name):
            if fn.id in env or fn.id in locals_bound:return None
            if len(unit["functions"].get(fn.id,[]))==1:return unit,unit["functions"][fn.id][0]
            ext=unit["external"].get(fn.id)
            if not ext or not ext[0] or not ext[1] or ext[1]=="*":return None
            try:u=unit_for(ext[0])
            except (OSError,ValueError,RuntimeError,SyntaxError):return None
            if len(u["functions"].get(ext[1],[]))==1:
                unit["resolved"].add(fn.id);return u,u["functions"][ext[1]][0]
        if isinstance(fn,ast.Attribute) and isinstance(fn.value,ast.Name) and fn.value.id not in env and fn.value.id not in locals_bound:
            ext=unit["external"].get(fn.value.id)
            if not ext or not ext[0]:return None
            name=ext[0]+("."+ext[1] if ext[1] else "")
            try:u=unit_for(name)
            except (OSError,ValueError,RuntimeError,SyntaxError):return None
            if len(u["functions"].get(fn.attr,[]))==1:
                unit["resolved"].add(fn.value.id);return u,u["functions"][fn.attr][0]
        return None

    def interpret(unit,f,arguments,entry=False,active=(),parse_allowed=False):
        nonlocal calls,used_factory,parsed
        key=(unit["name"],f.name)
        calls+=1
        if calls>MAX_CALLS or len(active)>=MAX_DEPTH or key in active:
            issues.add("factory-cycle-or-call-limit");return None
        active=active+(key,);params=f.args
        local_imports=imports(f.body,"argparse")
        if local_imports:
            unit=unit|{"aliases":unit["aliases"]|local_imports}
            current={};started=False
            for stmt in f.body:
                values=imports([stmt],"argparse")
                if values:
                    if started:issues.add("late-factory-parser-import")
                    for alias,origin in values.items():
                        if alias in SCALAR_TYPES or alias in current and current[alias]!=origin:issues.add("shadowed-factory-parser-import")
                        current[alias]=origin
                elif not (isinstance(stmt,ast.Expr) and isinstance(stmt.value,ast.Constant) and isinstance(stmt.value.value,str) or isinstance(stmt,ast.Pass)):
                    started=True
        if f.decorator_list or params.posonlyargs or params.vararg or params.kwarg or params.kwonlyargs:
            issues.add("unsupported-factory-signature");return None
        names=[a.arg for a in params.args]
        if not entry and (params.defaults or len(names)!=len(arguments) or len(names)>MAX_FACTORY_PARAMETERS):
            issues.add("unsupported-factory-signature");return None
        if entry and (len(names)>1 or names and (len(params.defaults)!=1 or literal(params.defaults[0]) is not None)):
            issues.add("unsupported-entrypoint-signature")
        # Parser objects and immutable literal values occupy separate bindings.
        # Never pass AST nodes that represent arbitrary executed expressions.
        env={name:arg for name,arg in zip(names,arguments) if isinstance(arg,tuple)}
        constants={name:arg for name,arg in zip(names,arguments) if isinstance(arg,ast.AST)}
        locals_bound={x.id for x in ast.walk(f) if isinstance(x,ast.Name) and isinstance(x.ctx,(ast.Store,ast.Del))}
        locals_bound.update(names)
        for child in ast.walk(f):
            if isinstance(child,(ast.Import,ast.ImportFrom)):
                for item in child.names:
                    alias=item.asname or item.name.split(".")[0]
                    if isinstance(child,ast.Import) and item.name=="argparse" or isinstance(child,ast.ImportFrom) and child.level==0 and child.module=="argparse" and item.name!="*":
                        continue
                    locals_bound.add(alias)
        if set(unit["aliases"])&locals_bound or SCALAR_TYPES&locals_bound:
            issues.add("shadowed-factory-parser-import");return None
        local_parsed=False
        def value(call):
            nonlocal used_factory,parsed,local_parsed
            if isinstance(call,ast.Name):return env.get(call.id)
            if not isinstance(call,ast.Call):return None
            if framework_name(call.func,unit["aliases"])=="argparse.ArgumentParser":
                dest=new_name();emit(normalized(call,unit,"ArgumentParser",constants),dest);return dest,"parser"
            if isinstance(call.func,ast.Attribute):
                receiver=value(call.func.value)
                if receiver:
                    method=call.func.attr
                    if method in CREATORS:
                        dest=new_name();emit(normalized(call,unit,method,constants,receiver),dest);return dest,CREATORS[method]
                    if method in RECEIVER_METHODS:
                        emit(normalized(call,unit,method,constants,receiver))
                        return "registration",None
                    if method=="parse_args":
                        if not (entry or parse_allowed) or parsed or local_parsed:issues.add("factory-parses-before-entrypoint");return None
                        if call.keywords or len(call.args)>1:
                            issues.add("unsupported-factory-parse-arguments")
                        elif call.args:
                            arg=call.args[0]
                            # Only the unmodified entrypoint argv or literal None
                            # can be interpreted as the input invocation. A helper
                            # with a fixed string cannot substitute a real argv.
                            original_argv=(entry and isinstance(arg,ast.Name) and arg.id in names and arg.id not in constants and arg.id not in env and not any(isinstance(n,ast.Name) and n.id==arg.id and isinstance(n.ctx,(ast.Store,ast.Del)) for n in ast.walk(f)))
                            none_value=(literal(arg) is None or isinstance(arg,ast.Name) and arg.id in constants and literal(constants[arg.id]) is None)
                            if not (original_argv or none_value):issues.add("unsupported-factory-parse-arguments")
                        parse=ast.copy_location(ast.Call(func=ast.Attribute(value=ref(receiver[0]),attr="parse_args",ctx=ast.Load()),args=[],keywords=[]),call)
                        emit(parse,new_name());parsed=True;local_parsed=True;return "parsed",None
                    issues.add("unsupported-factory-parser-call");return None
            target=resolve(call.func,unit,env,locals_bound)
            if target:
                used_factory=True
                # Literal positional arguments can parameterize a closed helper
                # (for example a shared option spelling). Do not evaluate names,
                # expressions, keyword expansion or user-defined constructors.
                positional=[]
                for x in call.args:
                    if isinstance(x,ast.Name) and x.id in env:positional.append(env[x.id])
                    elif isinstance(x,ast.Name) and x.id in constants:positional.append(constants[x.id])
                    elif isinstance(x,ast.Constant) and safe_literal(x):positional.append(x)
                    else:positional.append(None)
                if call.keywords or len(positional)>MAX_FACTORY_PARAMETERS or any(x is None for x in positional):
                    issues.add("dynamic-factory-arguments")
                    return None
                result=interpret(*target,positional,active=active,parse_allowed=entry and any(isinstance(x,tuple) for x in positional))
                if result and result[0]=="parsed":local_parsed=True
                return result
            return None
        for index,stmt in enumerate(f.body):
            if local_parsed:
                if any(isinstance(x,ast.Name) and x.id in env for x in ast.walk(stmt)):issues.add("factory-parser-used-after-parse")
                continue
            if isinstance(stmt,ast.Return):
                ret=value(stmt.value)
                if index!=len(f.body)-1:issues.add("nonterminal-factory-return")
                if entry:
                    if not local_parsed:issues.add("no-entrypoint-parse")
                    return None
                if ret and ret[1] is not None:return ret
                if local_parsed:return "parsed",None
                if stmt.value is not None:issues.add("unsupported-factory-return")
                return None
            if isinstance(stmt,ast.Expr) and isinstance(stmt.value,ast.Constant) or isinstance(stmt,ast.Pass):continue
            if isinstance(stmt,ast.Import) and all(x.name=="argparse" for x in stmt.names) or isinstance(stmt,ast.ImportFrom) and stmt.level==0 and stmt.module=="argparse" and all(x.name!="*" for x in stmt.names):
                continue
            if isinstance(stmt,ast.Expr):
                ret=value(stmt.value)
                if ret is None:
                    # A resolved helper can deliberately return None.
                    target=resolve(stmt.value.func,unit,env,locals_bound) if isinstance(stmt.value,ast.Call) else None
                    if target is None:issues.add("unrecognized-factory-statement")
                elif ret[1] is not None:
                    call=stmt.value
                    attached=(ret[1]=="parser" and isinstance(call,ast.Call) and isinstance(call.func,ast.Attribute) and call.func.attr=="add_parser" and isinstance(call.func.value,ast.Name) and env.get(call.func.value.id,(None,None))[1]=="subparsers")
                    if not attached:issues.add("discarded-parser-object")
                continue
            if isinstance(stmt,ast.Assign) and len(stmt.targets)==1 and isinstance(stmt.targets[0],ast.Name):
                dest=stmt.targets[0].id;expression=stmt.value
            elif isinstance(stmt,ast.AnnAssign) and isinstance(stmt.target,ast.Name):
                dest=stmt.target.id;expression=stmt.value
                if not safe_annotation(stmt.annotation,unit):issues.add("unsupported-local-annotation")
            else:
                issues.add("nonlinear-factory-setup");continue
            if dest in env:
                issues.add("reassigned-parser-object");continue
            if dest in constants:
                issues.add("reassigned-factory-literal");continue
            if isinstance(expression,ast.Constant) and safe_literal(expression):
                constants[dest]=expression;continue
            if safe_literal(expression):continue
            obj=value(expression)
            if obj and obj[1] is not None:env[dest]=obj
            elif obj and obj[0]=="parsed":continue
            else:issues.add("unrecognized-factory-assignment")
        if entry and not local_parsed:issues.add("no-entrypoint-parse")
        return ("parsed",None) if local_parsed and not entry else None

    # Prove the same closed environment for ordinary direct parsers and
    # local factory graphs. Callers may retain a separate positive-evidence
    # result, but neither path can silently bypass this proof.
    top=unit_for(module,(tree,source))
    # A source workspace may shadow the stdlib module on its import path.
    # Do not assume a literal import refers to the stdlib in that case.
    if any(p.exists() or p.is_symlink() for base in (root,root/"src")
           for p in (base/"argparse.py",base/"argparse"/"__init__.py")):
        issues.add("local-argparse-shadow")
    interpret(top,function,[],entry=True)
    for u in units.values():
        issues.update(u["issues"])
        if set(u["external"])-u["resolved"]:issues.add("unverified-factory-import")
    if not body:return None
    if not parsed:issues.add("no-entrypoint-parse")
    synthetic=ast.parse("import argparse\ndef _df_main():\n    pass\n")
    synthetic.body[1].body=body
    scopes,other,eligible=extract_argparse(synthetic,synthetic.body[1],command)
    issues.update(other)
    if not scopes:return None
    return scopes,issues,eligible and not issues,sorted(dependencies.values(),key=lambda x:x["file"]),used_factory

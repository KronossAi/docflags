"""Static Python CLI registration discovery, with a deliberately narrow audit export.

Never import a project module, evaluate AST expressions, execute a CLI, or
infer options from documentation. Literal registrations are positive evidence;
only restricted argparse, Click and Typer registrations are eligible for catalog export.
"""
import argparse
import ast
import configparser
import hashlib
import json
from pathlib import Path
import re
import sys

from docflags_discovery import safe_name, OPAQUE_NAME
from docflags_io import read_text, workspace_path
from docflags_help import FlagSpecs
from docflags_routes import RoutedCatalog

REPORT_SCHEMA = "docflags-python-source-discovery/v1"
CATALOG_SCHEMA = "docflags-python-source-catalog/v1"
DEFINITION = ("Literal source registrations are not runtime validation. Only fully understood "
              "straight-line argparse and closed literal Click/Typer registrations are eligible for audit "
              "export; incomplete declarations are evidence only. No project code or CLI is executed.")
MAX_SOURCE_BYTES = 512 * 1024
MAX_MANIFEST_BYTES = 256 * 1024
MAX_ENTRIES = 64
MAX_NODES = 40000
MAX_SCOPES = 256
MAX_OPTIONS = 512
MAX_TOTAL_SOURCE_BYTES = 4 * 1024 * 1024
MAX_TOTAL_OPTIONS = 4096
MAX_TOTAL_SCOPES = 512
TARGET = re.compile(r"([A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*){0,7}):([A-Za-z_][A-Za-z0-9_]{0,79})\Z")
FLAG = re.compile(r"--[A-Za-z0-9][A-Za-z0-9_-]{0,63}|-[A-Za-z0-9]\Z")
NO_VALUE = {"store_true","store_false","store_const","append_const","count","help","version"}
ONE_VALUE = {"store","append","extend"}
CHOICE_LITERAL = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}\Z")
MISSING = object()


def literal(node, default=MISSING):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, (ast.List, ast.Tuple)) and all(isinstance(x,ast.Constant) for x in node.elts):
        return [x.value for x in node.elts]
    return default


def name_of(node, aliases):
    if isinstance(node,ast.Name):
        return aliases.get(node.id,node.id)
    if isinstance(node,ast.Attribute):
        base=name_of(node.value,aliases)
        if base:
            return base+"."+node.attr
    return None


def framework_name(node, aliases):
    if isinstance(node,ast.Name):
        return aliases.get(node.id)
    if isinstance(node,ast.Attribute):
        base=framework_name(node.value,aliases)
        return base+"."+node.attr if base else None
    return None


def imports(body, framework):
    aliases={}
    for stmt in body:
        if isinstance(stmt,ast.Import):
            for item in stmt.names:
                if item.name==framework:
                    aliases[item.asname or framework]=framework
        elif isinstance(stmt,ast.ImportFrom) and stmt.level==0 and stmt.module==framework:
            for item in stmt.names:
                if item.name!="*":
                    aliases[item.asname or item.name]=framework+"."+item.name
    return aliases


def valid_flag(value):
    return isinstance(value,str) and bool(FLAG.fullmatch(value)) and not OPAQUE_NAME.fullmatch(value.lstrip("-"))


def read_local(root, path, limit):
    if not path.is_relative_to(root) or any(p.is_symlink() for p in (path,*path.parents) if p!=root and p.is_relative_to(root)):
        raise ValueError("outside root or symlink")
    real=workspace_path(root,path,file=True)
    text=read_text(real,limit)
    return text,hashlib.sha256(text.encode("utf-8")).hexdigest()


def entrypoints(root):
    targets={};sources=[];issues=[]
    for file in ("pyproject.toml","setup.cfg"):
        path=root/file
        if not path.exists() and not path.is_symlink():
            continue
        try:
            text,digest=read_local(root,path,MAX_MANIFEST_BYTES)
            if file.endswith(".toml"):
                try:import tomllib
                except ImportError:
                    issues.append("toml-reader-unavailable")
                    continue
                project=tomllib.loads(text).get("project",{})
                rows=project.get("scripts",{}) if isinstance(project,dict) else {}
                if not isinstance(rows,dict):
                    raise ValueError("invalid scripts")
                rows=list(rows.items())
            else:
                parser=configparser.ConfigParser(interpolation=None,strict=True)
                parser.optionxform=str
                parser.read_string(text)
                rows=[]
                for line in parser.get("options.entry_points","console_scripts",fallback="").splitlines():
                    key,sep,value=line.partition("=")
                    if sep:rows.append((key.strip(),value.strip()))
            sources.append({"file":file,"sha256":digest})
            for name,target in rows:
                if not safe_name(name):
                    continue
                if len(targets)>=MAX_ENTRIES and name not in targets:
                    raise ValueError("too many entrypoints")
                targets.setdefault(name,set()).add(target if isinstance(target,str) and TARGET.fullmatch(target) else None)
        except (ValueError,OSError,RuntimeError,configparser.Error,RecursionError):
            issues.append("invalid-or-unreadable-manifest")
    return targets,sources,issues


def locate(root,module):
    parts=module.split(".")
    paths=[]
    for base in (root,root/"src"):
        for p in (base.joinpath(*parts).with_suffix(".py"),base.joinpath(*parts,"__init__.py")):
            if p.exists() or p.is_symlink():
                paths.append(p)
    if len(paths)!=1:
        raise ValueError("missing or ambiguous module")
    path=paths[0]
    text,sha=read_local(root,path,MAX_SOURCE_BYTES)
    tree=ast.parse(text,filename="<project source>")
    if sum(1 for _ in ast.walk(tree))>MAX_NODES:
        raise ValueError("AST node limit")
    return tree,{"file":path.relative_to(root).as_posix(),"sha256":sha,"bytes":len(text.encode("utf-8"))}


def kwargs(call):
    if any(k.arg is None for k in call.keywords):
        return None
    return {k.arg:k.value for k in call.keywords}


def default_bool(values,key,default):
    value=literal(values[key]) if key in values else default
    if type(value) is not bool:
        raise ValueError("dynamic parser setting")
    return value


def new_scope(prefix, line, parent=None, aliases=(), help_flag=True, abbrev=True):
    return {"prefix":tuple(prefix),"line":line,"parent":parent,"aliases":tuple(aliases),
            "allow_abbrev":abbrev,"options":{},"children":[],"positional":False,"issues":set(),
            "help_flag":help_flag}


def add_options(scope,names,takes,line,kind):
    if not names or not all(valid_flag(n) for n in names) or len(set(names))!=len(names):
        scope["issues"].add("unsupported-option-spelling")
        return
    if len(scope["options"])+len(names)>MAX_OPTIONS:
        scope["issues"].add("option-limit")
        return
    canonical=next((x for x in names if x.startswith("--")),names[0])
    for name in names:
        if name in scope["options"]:
            scope["issues"].add("duplicate-option")
            continue
        scope["options"][name]={"flag":name,"canonical":canonical,"takes_value":takes,"line":line,"kind":kind}


def attest_required(scope,names,kw):
    if literal(kw.get("required")) is True:
        canonical=next((x for x in names if x.startswith("--")),names[0])
        scope.setdefault("required_options",[]).append({"flag":canonical,"aliases":sorted(set(names))})


def integer_choice_values(node):
    if not isinstance(node,(ast.List,ast.Tuple)) or not 0<len(node.elts)<=64:return None
    result=[]
    for value in node.elts:
        sign=1
        if isinstance(value,ast.UnaryOp) and isinstance(value.op,(ast.USub,ast.UAdd)):
            sign=-1 if isinstance(value.op,ast.USub) else 1
            value=value.operand
        if not isinstance(value,ast.Constant) or type(value.value) is not int or abs(value.value)>2**53-1:return None
        result.append(sign*value.value)
    return sorted(set(result))


def argparse_option(scope,call,aliases):
    kw=kwargs(call)
    vals=[literal(x) for x in call.args]
    if not vals or any(not isinstance(x,str) for x in vals) or kw is None:
        scope["issues"].add("dynamic-option-registration");return
    if not vals[0].startswith("-"):
        scope["positional"]=True
        # REMAINDER, custom action or an ambiguous positional shape cannot
        # safely support unknown-option findings.
        nargs=literal(kw.get("nargs")) if "nargs" in kw else None
        if nargs not in (None,1,"?","*","+") or "action" in kw:
            scope["issues"].add("unsupported-positional")
        return
    if any(not valid_flag(x) for x in vals):
        scope["issues"].add("unsupported-option-spelling");return
    action=literal(kw["action"]) if "action" in kw else "store"
    if "action" in kw and framework_name(kw["action"],aliases)=="argparse.BooleanOptionalAction":
        action="BooleanOptionalAction"
    nargs=literal(kw.get("nargs")) if "nargs" in kw else None
    if action=="BooleanOptionalAction":
        if nargs is not None or any(x.startswith("--no-") for x in vals):
            scope["issues"].add("unsupported-option-arity")
            add_options(scope,vals,None,call.lineno,"argparse");return
        add_options(scope,vals,False,call.lineno,"argparse")
        # These are distinct negative spellings, not aliases of positive
        # switches; preserve suggestion polarity.
        negatives=[]
        for value in vals:
            if value.startswith("--"):
                negative="--no-"+value[2:]
                negatives.append(negative)
                add_options(scope,[negative],False,call.lineno,"argparse")
        attest_required(scope,vals+negatives,kw)
        return
    takes=False if isinstance(action,str) and action in NO_VALUE and nargs is None else True if isinstance(action,str) and action in ONE_VALUE and (nargs is None or type(nargs) is int and nargs==1) else None
    if takes is None:scope["issues"].add("unsupported-option-arity")
    # Callback types do not change declared arity but may be dynamic; do not
    # export an unknown type as a fully understood scope.
    if "type" in kw and name_of(kw["type"],aliases) not in {"str","int","float","bool"}:
        scope["issues"].add("custom-option-type")
    add_options(scope,vals,takes,call.lineno,"argparse")
    if action in ("help","version"):
        scope.setdefault("early_options",set()).update(vals)
    elif takes is not None:attest_required(scope,vals,kw)
    # Closed source proves the built-in type and one-value action. Only
    # bounded ASCII inputs and exact finite integer choices are checked;
    # custom/complex types and floating-point choice equality are not inferred.
    value_type=name_of(kw["type"],aliases) if "type" in kw else "str"
    if takes is True and action in ("store","append") and value_type in ("int","float"):
        numeric_choices=integer_choice_values(kw.get("choices")) if value_type=="int" else None
        for name in vals:
            if name in scope["options"]:
                scope.setdefault("numeric_types",{})[name]=value_type
                if numeric_choices is not None:scope.setdefault("integer_choices",{})[name]=numeric_choices
                elif "choices" in kw:scope.setdefault("unverified_numeric_choices",set()).add(name)
    # A bounded, literal, string-valued set is independently attested.
    choices=literal(kw.get("choices"))
    if (takes is True and action in ("store","append") and
        ("type" not in kw or name_of(kw["type"],aliases)=="str") and
        isinstance(choices,list) and 0<len(choices)<=64 and
        all(type(x) is str and CHOICE_LITERAL.fullmatch(x) and not OPAQUE_NAME.fullmatch(x) for x in choices)):
        for name in vals:
            if name in scope["options"]:
                scope.setdefault("literal_choices",{})[name]=sorted(set(choices))


def extract_argparse(tree, function, command):
    aliases=imports(tree.body,"argparse")|imports(function.body,"argparse")
    if not aliases:return [],{"no-supported-argparse-import"},False
    nodes=list(ast.walk(function))
    bound={x.id for x in nodes if isinstance(x,ast.Name) and isinstance(x.ctx,(ast.Store,ast.Del))}
    bound.update(x.arg for x in nodes if isinstance(x,ast.arg))
    for stmt in tree.body:
        if isinstance(stmt,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):bound.add(stmt.name)
        elif isinstance(stmt,(ast.Assign,ast.AnnAssign,ast.AugAssign)):
            for child in ast.walk(stmt):
                if isinstance(child,ast.Name) and isinstance(child.ctx,(ast.Store,ast.Del)):bound.add(child.id)
    for stmt in [*tree.body,*function.body]:
        if isinstance(stmt,ast.Import):
            for item in stmt.names:
                alias_name=item.asname or item.name.split(".")[0]
                if alias_name in aliases and item.name!="argparse":bound.add(alias_name)
        elif isinstance(stmt,ast.ImportFrom):
            for item in stmt.names:
                alias_name=item.asname or item.name
                if alias_name in aliases and (stmt.module!="argparse" or stmt.level!=0):bound.add(alias_name)
        if isinstance(stmt,(ast.Assign,ast.AnnAssign,ast.AugAssign,ast.Delete)):
            for child in ast.walk(stmt):
                if isinstance(child,ast.Attribute) and isinstance(child.ctx,(ast.Store,ast.Del)) and framework_name(child,aliases):
                    bound.update(aliases)
    for stmt in tree.body:
        if isinstance(stmt,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef,ast.Import,ast.ImportFrom)):
            continue
        for child in ast.walk(stmt):
            if isinstance(child,ast.Name) and isinstance(child.ctx,(ast.Store,ast.Del)):
                bound.add(child.id)
            elif isinstance(child,ast.Attribute) and isinstance(child.ctx,(ast.Store,ast.Del)) and framework_name(child,aliases):
                bound.update(aliases)
    if set(aliases)&bound:
        return [],{"shadowed-parser-import"},False
    scopes=[];variables={};mutex_groups={};issues=set();parsed=False;root_scope=None
    for stmt in function.body:
        dest=None;call=None
        if isinstance(stmt,ast.Assign) and len(stmt.targets)==1 and isinstance(stmt.targets[0],ast.Name):
            dest=stmt.targets[0].id;call=stmt.value
        elif isinstance(stmt,ast.AnnAssign) and isinstance(stmt.target,ast.Name):
            dest=stmt.target.id;call=stmt.value
        elif isinstance(stmt,ast.Expr):call=stmt.value
        if parsed:
            if any(isinstance(x,ast.Name) and x.id in variables for x in ast.walk(stmt)):
                issues.add("parser-used-after-parse")
            continue
        if isinstance(call,ast.Call):
            kw=kwargs(call)
            if dest and framework_name(call.func,aliases)=="argparse.ArgumentParser":
                if root_scope is not None or dest in variables:
                    issues.add("multiple-root-parsers");continue
                try:
                    if kw is None:raise ValueError("dynamic kwargs")
                    help_flag=default_bool(kw,"add_help",True);abbrev=default_bool(kw,"allow_abbrev",True)
                except ValueError:
                    help_flag=False;abbrev=False;issues.add("dynamic-parser-settings")
                if kw is not None and "prefix_chars" in kw and literal(kw["prefix_chars"])!="-":
                    help_flag=False
                scope=new_scope((command,),call.lineno,help_flag=help_flag,abbrev=abbrev)
                if hasattr(call,"_docflags_source"):scope["source"]=call._docflags_source
                if call.args or kw is None or set(kw)-{"prog","usage","description","epilog","formatter_class","add_help","allow_abbrev","exit_on_error"}:
                    scope["issues"].add("unsupported-parser-settings")
                scopes.append(scope);root_scope=scope;variables[dest]=("parser",scope)
                continue
            if isinstance(call.func,ast.Attribute) and isinstance(call.func.value,ast.Name):
                receiver=variables.get(call.func.value.id)
                method=call.func.attr
                if receiver:
                    kind,scope=receiver
                    if kw is None:
                        scope["issues"].add("dynamic-parser-registration");continue
                    if method=="add_argument" and kind in {"parser","group"} and dest is None:
                        previous=set(scope["options"]);argparse_option(scope,call,aliases)
                        member_group=mutex_groups.get(call.func.value.id)
                        if member_group is not None:
                            names=[literal(x) for x in call.args]
                            action=literal(kw.get("action"))
                            # Only default-free built-in switches have stable
                            # seen-action semantics across supported Argparse
                            # versions. A single unproved member disables the group.
                            if (action in ("store_true","store_false") and names and all(valid_flag(n) for n in names)
                                    and set(names)==set(scope["options"])-previous
                                    and not set(kw)-{"action","help","dest","required"}
                                    and ("required" not in kw or literal(kw["required"]) is False)):
                                canonical=next((x for x in names if x.startswith("--")),names[0])
                                member_group["actions"].append({"flag":canonical,"aliases":sorted(set(names))})
                            else:member_group["supported"]=False
                        if hasattr(call,"_docflags_source"):
                            for option in set(scope["options"])-previous:scope["options"][option]["source"]=call._docflags_source
                        continue
                    if method in {"add_argument_group","add_mutually_exclusive_group"} and kind=="parser" and dest and dest not in variables:
                        accepted={"title","description"} if method=="add_argument_group" else {"required"}
                        if set(kw)-accepted or (method=="add_mutually_exclusive_group" and call.args):
                            scope["issues"].add("unsupported-group-settings")
                        if method=="add_mutually_exclusive_group":
                            required=literal(kw["required"]) if "required" in kw else False
                            group={"required":required is True,"supported":type(required) is bool,"actions":[]}
                            mutex_groups[dest]=group;scope.setdefault("mutex_candidates",[]).append(group)
                        variables[dest]=("group",scope);continue
                    if method=="set_defaults" and kind=="parser" and dest is None and not call.args and all(isinstance(v,(ast.Name,ast.Constant)) for v in kw.values()):
                        scope["defaults_mutated"]=True
                        continue
                    if method=="add_subparsers" and kind=="parser" and dest and dest not in variables:
                        if any(k=="subparsers" and s is scope for k,s in variables.values()) or call.args or set(kw)-{"dest","required","title","description","help","metavar"}:
                            scope["issues"].add("unsupported-subparser-settings")
                        if literal(kw.get("required")) is True:
                            scope["required_subcommand"]=True
                        variables[dest]=("subparsers",scope);continue
                    if method=="add_parser" and kind=="subparsers" and (dest is None or dest not in variables):
                        val=literal(call.args[0]) if len(call.args)==1 else None
                        alias=literal(kw.get("aliases"),[]) if "aliases" in kw else []
                        if not safe_name(val) or not isinstance(alias,list) or not all(safe_name(x) for x in alias) or len({val,*alias})!=1+len(alias) or len(scopes)>=MAX_SCOPES:
                            scope["issues"].add("dynamic-or-invalid-subcommand");continue
                        if set(kw)-{"aliases","help","description","epilog","usage","prog","formatter_class","add_help","allow_abbrev","exit_on_error"}:
                            scope["issues"].add("unsupported-subparser-settings")
                        try:
                            help_flag=default_bool(kw,"add_help",True);abbrev=default_bool(kw,"allow_abbrev",True)
                        except ValueError:
                            help_flag=False;abbrev=False;scope["issues"].add("dynamic-parser-settings")
                        if "prefix_chars" in kw and literal(kw["prefix_chars"])!="-":
                            help_flag=False
                        if any(set([val,*alias])&set([child["prefix"][-1],*child["aliases"]]) for child in scope["children"]):
                            scope["issues"].add("duplicate-subcommand");continue
                        child=new_scope(scope["prefix"]+(val,),call.lineno,scope,alias,help_flag,abbrev)
                        if hasattr(call,"_docflags_source"):child["source"]=call._docflags_source
                        scope["children"].append(child);scopes.append(child)
                        if dest is not None:variables[dest]=("parser",child)
                        continue
                    if method=="parse_args" and kind=="parser" and scope is root_scope:
                        if len(call.args)>1 or kw or (call.args and not (isinstance(call.args[0],ast.Name) or literal(call.args[0]) is None)):
                            issues.add("unsupported-parse-arguments")
                        parsed=True;continue
                    scope["issues"].add("unsupported-parser-call")
                    continue
        if isinstance(stmt,(ast.Import,ast.ImportFrom)) or isinstance(stmt,ast.Expr) and isinstance(stmt.value,ast.Constant):
            continue
        if dest and dest not in variables and isinstance(call,(ast.Constant,ast.List,ast.Tuple)) and literal(call) is not MISSING:
            continue
        # Unknown setup can mutate or escape a parser; retain direct positive
        # evidence, but do not claim full registration coverage.
        issues.add("nonlinear-or-unrecognized-setup")
    if not parsed:issues.add("no-direct-parse-args")
    for scope in scopes:
        if not scope.get("defaults_mutated"):
            groups=[{"required":g["required"],"actions":g["actions"]} for g in scope.get("mutex_candidates",())
                    if g["supported"] and g["actions"] and (g["required"] or len(g["actions"])>1)]
            if groups:scope["exclusive_groups"]=groups
        if scope["help_flag"]:
            add_options(scope,["-h","--help"],False,scope["line"],"argparse-default-help")
            scope.setdefault("early_options",set()).update(("-h","--help"))
        if scope["children"] and scope["positional"]:
            scope["issues"].add("positional-before-subcommand")
    if function.decorator_list:issues.add("decorated-entrypoint")
    eligible=bool(scopes) and parsed and not issues and not function.decorator_list and not any(s["issues"] for s in scopes)
    return scopes,issues,eligible


def export_click(tree, function, command):
    """Recognize a closed set of literal, same-module Click registrations.

    Unlike evidence-only discovery, this path is deliberately fail-closed.
    A group callback runs before parsing its child, so only inert group
    callbacks qualify. Never execute the module to resolve a registration.
    """
    aliases=imports(tree.body,"click")
    if not aliases:
        return None
    funcs={}
    for stmt in tree.body:
        if isinstance(stmt,ast.Import):
            if any(item.name!="click" for item in stmt.names):return None
        elif isinstance(stmt,ast.ImportFrom):
            if stmt.level or stmt.module not in ("click","__future__"):return None
            if any(item.name=="*" for item in stmt.names):return None
            if stmt.module=="__future__" and any(item.name!="annotations" or item.asname for item in stmt.names):return None
        elif isinstance(stmt,ast.FunctionDef):
            if stmt.name in funcs or stmt.name in aliases:return None
            funcs[stmt.name]=stmt
        elif isinstance(stmt,ast.If):
            # The conventional direct-script guard is inert on import.
            test=stmt.test
            if not (isinstance(test,ast.Compare) and isinstance(test.left,ast.Name) and test.left.id=="__name__" and len(test.ops)==1 and isinstance(test.ops[0],ast.Eq) and len(test.comparators)==1 and literal(test.comparators[0])=="__main__" and not stmt.orelse and len(stmt.body)==1):
                return None
            body=stmt.body[0]
            if not (isinstance(body,ast.Expr) and isinstance(body.value,ast.Call) and isinstance(body.value.func,ast.Name) and body.value.func.id==function.name and not body.value.args and not body.value.keywords):return None
        elif not (isinstance(stmt,ast.Expr) and isinstance(stmt.value,ast.Constant) and isinstance(stmt.value.value,str)):
            return None
    # Reject conflicting alias bindings, including module/member imports.
    bindings={}
    for stmt in tree.body:
        if isinstance(stmt,(ast.Import,ast.ImportFrom)):
            for item in stmt.names:
                key=item.asname or item.name
                value=(getattr(stmt,"module",None),item.name)
                if key in bindings and bindings[key]!=value:return None
                bindings[key]=value
    scopes=[];groups={};registered=set()
    scalar_types={"str","int","float","bool"}
    def simple_type(node):
        return isinstance(node,ast.Name) and node.id in scalar_types and node.id not in aliases and node.id not in funcs

    def simple_click_type(node):
        if simple_type(node) or framework_name(node,aliases) in {"click.STRING","click.INT","click.FLOAT","click.BOOL","click.UUID"}:
            return True
        if not isinstance(node,ast.Call):return False
        kind=framework_name(node.func,aliases)
        opts=kwargs(node)
        if opts is None:return False
        if kind=="click.Choice":
            if len(node.args)!=1 or set(opts)-{"case_sensitive"}:return False
            choices=literal(node.args[0])
            return isinstance(choices,list) and bool(choices) and all(isinstance(x,str) for x in choices) and ("case_sensitive" not in opts or type(literal(opts["case_sensitive"])) is bool)
        if kind in {"click.IntRange","click.FloatRange"}:
            if len(node.args)>2 or set(opts)-{"min","max","min_open","max_open","clamp"}:return False
            if (node.args and "min" in opts) or (len(node.args)==2 and "max" in opts):return False
            bounds=[*node.args,*(opts[k] for k in ("min","max") if k in opts)]
            return all(literal(v) is None or type(literal(v)) in (int,float) for v in bounds) and all(type(literal(opts[k])) is bool for k in ("min_open","max_open","clamp") if k in opts)
        if kind=="click.Path":
            return not node.args and not set(opts)-{"exists","file_okay","dir_okay","writable","readable","resolve_path","allow_dash","executable"} and all(type(literal(v)) is bool for v in opts.values())
        return False

    def decorator_parts(decorator):
        if isinstance(decorator,ast.Call):
            return decorator.func,decorator.args,kwargs(decorator)
        return decorator,[],{}

    def command_kind(node):
        resolved=framework_name(node,aliases)
        if resolved in ("click.command","click.group"):
            return resolved.rsplit(".",1)[1],None
        if isinstance(node,ast.Attribute) and isinstance(node.value,ast.Name) and node.attr in ("command","group"):
            if node.value.id in groups:return node.attr,groups[node.value.id]
        return None,None

    for f in funcs.values():
        # No untracked registrations or decorated helpers can modify the
        # command tree. Plain helper bodies are not evaluated.
        # Even undecorated helpers can run code in default expressions.
        # Reject them rather than allow a hidden import-time mutation.
        params=f.args
        if params.defaults or any(x is not None for x in params.kw_defaults) or params.vararg or params.kwarg:return None
        if any(x.annotation is not None and not simple_type(x.annotation) for x in [*params.posonlyargs,*params.args,*params.kwonlyargs]):return None
        if f.returns is not None and not (simple_type(f.returns) or literal(f.returns) is None):return None
        if not f.decorator_list:continue
        head,args,kw=decorator_parts(f.decorator_list[0])
        kind,parent=command_kind(head)
        if kind is None or kw is None or len(args)>1:return None
        if parent is None and f is not function:return None
        if parent is not None and f is function:return None
        if set(kw)-{"name","help","short_help","epilog","hidden","deprecated","add_help_option","context_settings","no_args_is_help"}:return None
        if args and "name" in kw:return None
        declared=literal(args[0]) if args else literal(kw["name"]) if "name" in kw else f.name.lower().replace("_","-")
        # Click versions differ in whether implicit suffixes are stripped.
        if parent is not None and not args and "name" not in kw and declared.endswith(("-command","-cmd","-group","-grp")):return None
        if not safe_name(declared):return None
        if any(not isinstance(literal(v), (str,bool,type(None))) for k,v in kw.items() if k not in {"context_settings","name"}):return None
        for key in ("hidden","add_help_option","no_args_is_help"):
            if key in kw and type(literal(kw[key])) is not bool:return None
        names=parent["click_help_names"] if parent else ["--help"]
        if "context_settings" in kw:
            context=kw["context_settings"]
            if not isinstance(context,ast.Dict) or len(context.keys)!=1 or literal(context.keys[0])!="help_option_names":return None
            names=literal(context.values[0])
            if not isinstance(names,list) or len(names)>8 or len(set(str(x) for x in names))!=len(names) or not all(valid_flag(n) for n in names):return None
        if len(scopes)>=MAX_SCOPES:return None
        prefix=(command,) if parent is None else parent["prefix"]+(declared,)
        if any(s["prefix"]==prefix for s in scopes):return None
        scope=new_scope(prefix,f.lineno,parent,help_flag=False,abbrev=False)
        scope["click_help_names"]=names
        for d in f.decorator_list[1:]:
            fn,vals,opts=decorator_parts(d)
            method=framework_name(fn,aliases)
            if opts is None or method not in {"click.option","click.argument","click.help_option","click.version_option"}:return None
            raw=[literal(x) for x in vals]
            if not all(isinstance(x,str) for x in raw):return None
            if method in {"click.help_option","click.version_option"}:
                if set(opts)-({"help"} if method=="click.help_option" else {"version","prog_name","message","help"}) or not all(isinstance(literal(v),str) for v in opts.values()):return None
                # A nonliteral version provider is deliberately unsupported.
                if method=="click.version_option" and "version" not in opts:return None
                add_options(scope,raw or ["--help" if method=="click.help_option" else "--version"],False,d.lineno,"click")
                continue
            if method=="click.argument":
                if kind=="group" or len(raw)!=1 or not safe_name(raw[0]) or set(opts)-{"type","required","nargs"}:return None
                if "type" in opts and not simple_click_type(opts["type"]):return None
                if "required" in opts and type(literal(opts["required"])) is not bool:return None
                if "nargs" in opts and (type(literal(opts["nargs"])) is not int or literal(opts["nargs"])!=1):return None
                scope["positional"]=True
                continue
            if not raw or set(opts)-{"type","is_flag","count","flag_value","nargs","multiple","default","required","help","show_default","hidden","metavar","show_choices"}:return None
            for key in ("is_flag","count","multiple","required","hidden","show_choices"):
                if key in opts and type(literal(opts[key])) is not bool:return None
            if "type" in opts and not simple_click_type(opts["type"]):return None
            if "nargs" in opts and (type(literal(opts["nargs"])) is not int or literal(opts["nargs"])!=1):return None
            if any(not isinstance(literal(v),(str,int,float,bool,type(None))) for k,v in opts.items() if k!="type"):return None
            flags=[x for x in raw if x.startswith("-")]
            destinations=[x for x in raw if not x.startswith("-")]
            if not flags or len(destinations)>1 or any(not x.isidentifier() for x in destinations):return None
            pair=[x for x in flags if "/" in x]
            is_flag=literal(opts["is_flag"]) if "is_flag" in opts else None
            count=literal(opts["count"]) if "count" in opts else False
            if count and (is_flag is True or pair or "flag_value" in opts or "type" in opts or literal(opts.get("multiple")) is True):return None
            if pair:
                if len(flags)!=1 or len(pair[0].split("/"))!=2 or is_flag is False or "flag_value" in opts or "type" in opts:return None
                for flag in pair[0].split("/"):add_options(scope,[flag],False,d.lineno,"click")
            else:
                if "flag_value" in opts and is_flag is False:return None
                takes=not (is_flag is True or count or "flag_value" in opts)
                add_options(scope,flags,takes,d.lineno,"click")
        if default_bool(kw,"add_help_option",True):
            # Click suppresses the automatic help names already declared by
            # explicit options; do not overwrite their actual arity.
            available=[n for n in names if n not in scope["options"]]
            if available:add_options(scope,available,False,f.lineno,"click-default-help")
        if kind=="group":
            if any(not (isinstance(stmt,ast.Pass) or isinstance(stmt,ast.Expr) and isinstance(stmt.value,ast.Constant) and isinstance(stmt.value.value,str) or isinstance(stmt,ast.Return) and (stmt.value is None or literal(stmt.value) is None)) for stmt in f.body):return None
            groups[f.name]=scope
        if scope["issues"]:return None
        if parent:parent["children"].append(scope)
        scopes.append(scope);registered.add(f.name)
    if not scopes or function.name not in registered or scopes[0]["prefix"]!=(command,):return None
    if any(not s["children"] for s in groups.values()):return None
    return scopes


def extract_click(tree, function, command):
    aliases=imports(tree.body,"click")
    if not aliases:return [],set()
    funcs={x.name:x for x in tree.body if isinstance(x,ast.FunctionDef)}
    def is_command(f):
        return any(framework_name(d.func if isinstance(d,ast.Call) else d,aliases) in {"click.command","click.group"} for d in f.decorator_list)
    wrapper=False
    if not is_command(function):
        last=function.body[-1] if function.body else None
        if isinstance(last,ast.Expr) and isinstance(last.value,ast.Call) and isinstance(last.value.func,ast.Name) and not last.value.args and not last.value.keywords:
            target=funcs.get(last.value.func.id)
            if target and is_command(target):
                function=target;wrapper=True
    if not is_command(function):return [],set()
    scope=new_scope((command,),function.lineno,help_flag=False,abbrev=False)
    issues={"click-evidence-only"}
    if wrapper:issues.add("wrapper-unverified")
    for decorator in function.decorator_list:
        if not isinstance(decorator,ast.Call):continue
        kind=framework_name(decorator.func,aliases);kw=kwargs(decorator)
        if kw is None:
            scope["issues"].add("dynamic-click-decorator");continue
        if kind in {"click.command","click.group"}:
            if kind=="click.group":scope["issues"].add("click-group-registration-unresolved")
            # Only literal context help declarations are positive evidence.
            if isinstance(kw.get("context_settings"),ast.Dict):
                for key,val in zip(kw["context_settings"].keys,kw["context_settings"].values):
                    if literal(key)=="help_option_names":
                        names=literal(val)
                        if isinstance(names,list):add_options(scope,names,False,decorator.lineno,"click-help")
            continue
        if kind in {"click.version_option","click.help_option"}:
            vals=[literal(x) for x in decorator.args]
            if not vals:vals=["--version" if kind=="click.version_option" else "--help"]
            add_options(scope,vals,False,decorator.lineno,"click");continue
        if kind!="click.option":continue
        names=[]
        for node in decorator.args:
            val=literal(node)
            if not isinstance(val,str):
                scope["issues"].add("dynamic-click-declaration");names=[];break
            if val.startswith("-"):names.extend(val.split("/"))
        if not names:continue
        nargs=literal(kw["nargs"]) if "nargs" in kw else 1
        flag=literal(kw["is_flag"]) if "is_flag" in kw else None
        count=literal(kw["count"]) if "count" in kw else False
        takes=None
        if nargs==1 and (flag is True or count is True or any("/" in literal(n) for n in decorator.args if isinstance(literal(n),str)) and flag is not False or ("flag_value" in kw and flag is not False)):
            takes=False
        elif nargs==1 and flag in (None,False) and count is False:
            type_node=kw.get("type")
            typename=framework_name(type_node.func,aliases) if isinstance(type_node,ast.Call) else name_of(type_node,aliases)
            if type_node is None or typename in {"str","int","float","bool","click.Choice","click.Path","click.File","click.IntRange","click.FloatRange"}:
                takes=True
        if takes is None:scope["issues"].add("unsupported-option-arity")
        add_options(scope,names,takes,decorator.lineno,"click")
    return [scope],issues


def extract_typer(tree, target, command):
    """Statically inspect literal Typer apps without importing project code.

    Single commands flatten to the executable; a callback, mounted app, or
    multiple commands makes a group. Completion arity depends on the Typer
    version/environment, so only explicit completion-disabled roots qualify.
    """
    aliases=imports(tree.body,"typer")
    if not aliases:return None
    typing_aliases=imports(tree.body,"typing")|imports(tree.body,"typing_extensions")
    path_aliases=imports(tree.body,"pathlib")
    all_aliases=aliases|typing_aliases|path_aliases
    funcs={};apps={};issues=set();mounts=[]
    def is_call(node,name):
        return isinstance(node,ast.Call) and framework_name(node.func,aliases)==name
    def scalar(node):
        if node is None:return "str"
        if isinstance(node,ast.Name) and node.id in {"str","int","float","bool"} and node.id not in all_aliases and node.id not in funcs and node.id not in apps:return node.id
        if framework_name(node,path_aliases)=="pathlib.Path":return "path"
        if isinstance(node,ast.Subscript) and framework_name(node.value,typing_aliases) in {"typing.Optional","typing_extensions.Optional"}:
            return scalar(node.slice)
        if isinstance(node,ast.BinOp) and isinstance(node.op,ast.BitOr):
            if literal(node.right) is None:return scalar(node.left)
            if literal(node.left) is None:return scalar(node.right)
        return None
    def list_element(node):
        if isinstance(node,ast.Subscript):
            if (isinstance(node.value,ast.Name) and node.value.id=="list" and "list" not in all_aliases and "list" not in funcs and "list" not in apps) or framework_name(node.value,typing_aliases) in {"typing.List","typing_extensions.List"}:
                element=scalar(node.slice)
                return element if element in {"str","int","float","path"} else None
            if framework_name(node.value,typing_aliases) in {"typing.Optional","typing_extensions.Optional"}:return list_element(node.slice)
        if isinstance(node,ast.BinOp) and isinstance(node.op,ast.BitOr):
            if literal(node.right) is None:return list_element(node.left)
            if literal(node.left) is None:return list_element(node.right)
        return None
    def context_names(value,default):
        if value is None:return default
        if not isinstance(value,ast.Dict) or len(value.keys)!=1 or literal(value.keys[0])!="help_option_names":raise ValueError("dynamic Typer context")
        names=literal(value.values[0])
        if not isinstance(names,list) or len(names)>8 or len(set(str(x) for x in names))!=len(names) or not all(valid_flag(n) for n in names):raise ValueError("invalid help names")
        return names
    def check_settings(kw,allowed):
        return kw is not None and not set(kw)-allowed and all(isinstance(literal(v),(str,bool,type(None))) for k,v in kw.items() if k!="context_settings")
    app_settings={"name","help","short_help","epilog","hidden","deprecated","add_help_option","context_settings","no_args_is_help","add_completion","pretty_exceptions_enable","pretty_exceptions_show_locals","pretty_exceptions_short","rich_markup_mode"}
    decorator_settings=app_settings-{"add_completion","pretty_exceptions_enable","pretty_exceptions_show_locals","pretty_exceptions_short","rich_markup_mode"}
    def inert_body(f):
        return all(isinstance(s,ast.Pass) or isinstance(s,ast.Expr) and isinstance(s.value,ast.Constant) and isinstance(s.value.value,str) or isinstance(s,ast.Return) and (s.value is None or literal(s.value) is None) for s in f.body)
    def single_call(f):
        body=[s for s in f.body if not (isinstance(s,ast.Expr) and isinstance(s.value,ast.Constant) and isinstance(s.value.value,str))]
        if len(body)!=1 or f.decorator_list or f.args.args or f.args.posonlyargs or f.args.kwonlyargs or f.args.vararg or f.args.kwarg:return None
        call=body[0].value if isinstance(body[0],(ast.Expr,ast.Return)) else None
        return call if isinstance(call,ast.Call) else None

    # Collect declarations, never evaluate assignments or registrations.
    bindings={}
    for stmt in tree.body:
        if isinstance(stmt,(ast.Import,ast.ImportFrom)):
            for item in stmt.names:
                mod=item.name if isinstance(stmt,ast.Import) else stmt.module
                if mod not in {"typer","typing","typing_extensions","pathlib","__future__"} or getattr(stmt,"level",0) or item.name=="*":
                    issues.add("unverified-import")
                name=item.asname or item.name.split(".")[0]
                value=(getattr(stmt,"module",None),item.name if getattr(stmt,"module",None) or item.asname else item.name.split(".")[0])
                if name in bindings and bindings[name]!=value:issues.add("shadowed-typer-import")
                bindings[name]=value
        elif isinstance(stmt,ast.FunctionDef):
            if stmt.name in funcs or stmt.name in all_aliases or stmt.name in apps:issues.add("shadowed-typer-name")
            funcs[stmt.name]=stmt
        elif isinstance(stmt,ast.Assign) and len(stmt.targets)==1 and isinstance(stmt.targets[0],ast.Name) and is_call(stmt.value,"typer.Typer"):
            key=stmt.targets[0].id
            if key in apps or key in funcs or key in all_aliases:issues.add("shadowed-typer-name")
            kw=kwargs(stmt.value)
            if stmt.value.args or not check_settings(kw,app_settings):issues.add("dynamic-typer-settings")
            apps[key]={"call":stmt.value,"kw":kw or {},"commands":[],"callback":None,"mounts":[]}
        elif isinstance(stmt,ast.Expr) and isinstance(stmt.value,ast.Call) and isinstance(stmt.value.func,ast.Attribute) and stmt.value.func.attr=="add_typer" and isinstance(stmt.value.func.value,ast.Name):
            mounts.append(stmt.value)
        elif isinstance(stmt,ast.Expr) and isinstance(stmt.value,ast.Constant) and isinstance(stmt.value.value,str):
            continue
        elif isinstance(stmt,ast.If) and isinstance(stmt.test,ast.Compare) and isinstance(stmt.test.left,ast.Name) and stmt.test.left.id=="__name__" and len(stmt.test.ops)==1 and isinstance(stmt.test.ops[0],ast.Eq) and len(stmt.test.comparators)==1 and literal(stmt.test.comparators[0])=="__main__" and not stmt.orelse and len(stmt.body)==1:
            body=stmt.body[0];call=body.value if isinstance(body,ast.Expr) else None
            if not isinstance(call,ast.Call) or not isinstance(call.func,ast.Name) or call.func.id not in {target,*apps.keys()} or call.args or call.keywords:issues.add("dynamic-script-guard")
        else:issues.add("unrecognized-typer-module-setup")
    # Resolve exact root app or a direct entrypoint wrapper.
    root=target if target in apps else None
    single=None
    if root is None and target in funcs:
        call=single_call(funcs[target])
        if call is not None and not call.args and not call.keywords and isinstance(call.func,ast.Name) and call.func.id in apps:
            root=call.func.id
        elif is_call(call,"typer.run") and len(call.args)==1 and isinstance(call.args[0],ast.Name) and not call.keywords:
            single=funcs.get(call.args[0].id)
    if root is None and single is None:return None
    for f in funcs.values():
        if not f.decorator_list:
            # Arbitrary defaults or annotations of other functions can be
            # evaluated while importing the module. Do not certify them.
            if f is not single and (any(literal(v) is MISSING for v in f.args.defaults) or any(v is not None and literal(v) is MISSING for v in f.args.kw_defaults) or any(a.annotation is not None and scalar(a.annotation) is None for a in [*f.args.args,*f.args.posonlyargs,*f.args.kwonlyargs]) or f.returns is not None and scalar(f.returns) is None and literal(f.returns) is not None):
                issues.add("unverified-helper-signature")
            continue
        if len(f.decorator_list)!=1:
            issues.add("dynamic-typer-decorator");continue
        d=f.decorator_list[0]
        if not isinstance(d,ast.Call) or not isinstance(d.func,ast.Attribute) or not isinstance(d.func.value,ast.Name) or d.func.value.id not in apps or d.func.attr not in ("command","callback"):
            issues.add("dynamic-typer-decorator");continue
        kw=kwargs(d)
        if not check_settings(kw,decorator_settings) or len(d.args)>1 or (d.args and kw and "name" in kw):
            issues.add("dynamic-typer-decorator")
        kw=kw or {}
        name=literal(d.args[0]) if len(d.args)==1 else literal(kw["name"]) if "name" in kw else f.name.lower().replace("_","-")
        if not safe_name(name):
            issues.add("invalid-typer-command-name");continue
        app=apps[d.func.value.id]
        rec=(name,f,kw)
        if d.func.attr=="callback":
            if app["callback"] is not None:issues.add("duplicate-typer-callback")
            app["callback"]=rec
        else:app["commands"].append(rec)
    for call in mounts:
        kw=kwargs(call)
        parent=call.func.value.id
        if parent not in apps or len(call.args)!=1 or not isinstance(call.args[0],ast.Name) or call.args[0].id not in apps or not check_settings(kw,{"name"}):
            issues.add("dynamic-typer-mount");continue
        name=literal(kw.get("name"))
        if not safe_name(name):
            issues.add("dynamic-typer-mount-name");continue
        apps[parent]["mounts"].append((name,call.args[0].id))
    scopes=[];reached=set()

    def options(scope,f,group=False):
        if f is None:return
        if f.returns is not None and scalar(f.returns) is None and literal(f.returns) is not None:scope["issues"].add("unsupported-typer-return-annotation")
        if f.args.posonlyargs or f.args.vararg or f.args.kwarg:scope["issues"].add("unsupported-typer-signature")
        args=f.args.args; defaults=[None]*(len(args)-len(f.args.defaults))+list(f.args.defaults)
        for arg,default in zip([*args,*f.args.kwonlyargs],[*defaults,*f.args.kw_defaults]):
            annotation=arg.annotation;meta=None;annotated=False;kind=None
            if isinstance(annotation,ast.Subscript) and framework_name(annotation.value,typing_aliases) in {"typing.Annotated","typing_extensions.Annotated"}:
                if isinstance(annotation.slice,ast.Tuple) and len(annotation.slice.elts)==2:
                    annotation,meta=annotation.slice.elts;annotated=True
                else:
                    scope["issues"].add("unsupported-typer-annotation");continue
            if meta is not None and (is_call(default,"typer.Option") or is_call(default,"typer.Argument")):
                scope["issues"].add("conflicting-typer-parameter");continue
            if meta is None and (is_call(default,"typer.Option") or is_call(default,"typer.Argument")):
                meta=default
            if meta is not None:
                if is_call(meta,"typer.Option"):kind="option"
                elif is_call(meta,"typer.Argument"):kind="argument"
                else:scope["issues"].add("unsupported-typer-annotation");continue
            else:kind="argument" if default is None or literal(default) is Ellipsis else "option"
            if framework_name(annotation,aliases)=="typer.Context":
                if default is not None or meta is not None:scope["issues"].add("unsupported-typer-context-parameter")
                # Context is injected by Typer, not parsed from argv.
                continue
            repeated=list_element(annotation)
            type_name=repeated or scalar(annotation)
            if type_name is None:
                scope["issues"].add("unsupported-typer-parameter-type")
            kw=kwargs(meta) if meta else {}
            raw=list(meta.args) if meta else []
            if meta and not annotated:
                if raw:
                    initial=literal(raw.pop(0))
                    if initial is MISSING or not isinstance(initial,(str,int,float,bool,type(None),type(Ellipsis))) and not (repeated and isinstance(initial,list) and all(isinstance(v,(str,int,float)) for v in initial)):scope["issues"].add("dynamic-typer-default")
                elif kw is None or "default" not in kw:
                    scope["issues"].add("dynamic-typer-default")
            elif default is not None and literal(default) is MISSING:
                scope["issues"].add("dynamic-typer-default")
            allowed={"help","show_default","hidden","metavar","show_choices","show_envvar","rich_help_panel","min","max","clamp","exists","file_okay","dir_okay","writable","readable","resolve_path","allow_dash","count","default"}
            if kw is None or set(kw)-allowed or any(not isinstance(literal(v),(str,int,float,bool,type(None),type(Ellipsis))) for v in (kw or {}).values()):
                scope["issues"].add("dynamic-typer-parameter-settings")
            kw=kw or {}
            if annotated and "default" in kw:scope["issues"].add("unsupported-annotated-default")
            if kind=="argument":
                if group or raw or "count" in kw or repeated:scope["issues"].add("unsupported-typer-positional")
                scope["positional"]=True
                continue
            count=literal(kw["count"]) if "count" in kw else False
            if type(count) is not bool or count and (type_name!="int" or repeated):scope["issues"].add("unsupported-typer-count")
            if arg.annotation is None:scope["issues"].add("untyped-typer-option")
            flags=[literal(x) for x in raw]
            if not flags:
                flag="--"+arg.arg.lower().replace("_","-")
                flags=[flag+"/--no-"+flag[2:]] if type_name=="bool" else [flag]
            if not all(isinstance(x,str) for x in flags):
                scope["issues"].add("dynamic-typer-option-spelling");continue
            line=meta.lineno if meta else arg.lineno
            takes=None if type_name is None else not (type_name=="bool" or count is True)
            pair=[x for x in flags if "/" in x]
            if pair:
                if len(flags)!=1 or len(pair[0].split("/"))!=2 or type_name!="bool":
                    scope["issues"].add("unsupported-typer-switch-pair");continue
                for flag in pair[0].split("/"):add_options(scope,[flag],False,line,"typer")
            else:add_options(scope,flags,takes,line,"typer")
    def make_scope(prefix, f, parent, settings, inherited_help, group=False):
        line=f.lineno if f else apps[root]["call"].lineno
        scope=new_scope(prefix,line,parent,help_flag=False,abbrev=False)
        try:
            names=context_names(settings.get("context_settings"),inherited_help)
            enabled=default_bool(settings,"add_help_option",True)
        except ValueError:
            names=[];enabled=False;scope["issues"].add("dynamic-typer-context")
        options(scope,f,group)
        if enabled:
            names=[n for n in names if n not in scope["options"]]
            if names:add_options(scope,names,False,line,"typer-default-help")
        # Child contexts inherit the actual configured list, not the
        # filtered set of noncolliding default help options.
        try:scope["typer_help_names"]=context_names(settings.get("context_settings"),inherited_help)
        except ValueError:scope["typer_help_names"]=[]
        if f and group and not inert_body(f):scope["issues"].add("active-typer-group-callback")
        scopes.append(scope)
        if parent:parent["children"].append(scope)
        return scope
    def visit(appname,prefix,parent=None,active=()):
        if appname in active or appname in reached or len(scopes)>=MAX_SCOPES or len(active)>=8:
            issues.add("ambiguous-or-cyclic-typer-mount");return
        reached.add(appname);app=apps[appname];kw=app["kw"]
        callback=app["callback"];commands=app["commands"];children=app["mounts"]
        if not commands and not children:issues.add("empty-typer-app")
        group=bool(parent or callback or children or len(commands)>1)
        inherited=parent["typer_help_names"] if parent else ["--help"]
        if not group and len(commands)==1:
            _,f,settings=commands[0]
            # Typer flattens the sole command, forwarding only the app's
            # context settings when the command has none of its own.
            inherited_settings={"context_settings":kw["context_settings"]} if "context_settings" in kw else {}
            scope=make_scope(prefix,f,parent,inherited_settings|settings,inherited)
        else:
            f=callback[1] if callback else None
            scope=make_scope(prefix,f,parent,kw|(callback[2] if callback else {}),inherited,True)
            names=set()
            for name,func,settings in commands:
                if name in names or len(scopes)>=MAX_SCOPES:issues.add("duplicate-or-excess-typer-command");continue
                names.add(name);make_scope(prefix+(name,),func,scope,settings,scope["typer_help_names"])
            for name,child in children:
                if name in names:issues.add("duplicate-typer-mount");continue
                names.add(name);visit(child,prefix+(name,),scope,active+(appname,))
        if parent is None:
            completion=literal(kw["add_completion"]) if "add_completion" in kw else True
            if completion is not False:
                # The flags are declared by Typer, but shell detection may
                # change their argument arity. Never invent a complete scope.
                issues.add("typer-completion-arity-unresolved")
                if completion is True:
                    for flag in ("--install-completion","--show-completion"):add_options(scope,[flag],None,scope["line"],"typer-completion")
    if single is not None:
        if single.decorator_list:issues.add("decorated-typer-run-target")
        make_scope((command,),single,None,{},["--help"])
    elif root is not None:visit(root,(command,))
    # Unattached registered apps may be unused, but are not part of this root.
    if root is not None and set(apps)-reached:issues.add("unresolved-typer-app")
    return scopes,issues,bool(scopes) and not issues and not any(s["issues"] for s in scopes)


def display_scope(scope):
    return {"command":" ".join(scope["prefix"]),"aliases":list(scope["aliases"]),"line":scope["line"],
            "allow_abbrev":scope["allow_abbrev"],"is_parent":bool(scope["children"]),
            "options":[scope["options"][k] for k in sorted(scope["options"])],
            "issues":sorted(scope["issues"])}|({"source":scope["source"]} if "source" in scope else {})


def framework_environment(root,module,source,framework,load_module):
    """Prove inert local import ancestors for non-Argparse Python exports."""
    from docflags_argparse_factory import safe_literal, RESERVED_MODULE_NAMES
    problems=set();dependencies={source["file"]:source}
    frameworks={framework} if framework=="click" else {"click","typer"}
    for name in frameworks:
        if any(p.exists() or p.is_symlink() for base in (root,root/"src")
               for p in (base/(name+".py"),base/name/"__init__.py")):
            problems.add("local-framework-shadow")
    parts=module.split(".")
    expected=Path(*parts)
    expected=(expected/"__init__.py") if Path(source["file"]).name=="__init__.py" else expected.with_suffix(".py")
    if source["file"]==expected.as_posix():base=root
    elif source["file"]==("src/"+expected.as_posix()):base=root/"src"
    else:return {"unresolved-package-layout"},[]
    for i in range(1,len(parts)):
        parent=Path(*parts[:i]);expected_init=base/parent/"__init__.py"
        candidates=[p for p in (root/parent/"__init__.py",root/"src"/parent/"__init__.py") if p.exists() or p.is_symlink()]
        if not candidates:continue
        if candidates!=[expected_init]:problems.add("ambiguous-package-initializer");continue
        try:
            tree,src=load_module(".".join(parts[:i]));dependencies[src["file"]]=src
            if src["file"]!=expected_init.relative_to(root).as_posix() or any(not (
                isinstance(stmt,ast.Pass) or isinstance(stmt,ast.Expr) and isinstance(stmt.value,ast.Constant) and isinstance(stmt.value.value,str) or
                isinstance(stmt,ast.Assign) and all(isinstance(t,ast.Name) and t.id not in RESERVED_MODULE_NAMES for t in stmt.targets) and safe_literal(stmt.value)
            ) for stmt in tree.body):problems.add("active-package-initializer")
        except (OSError,ValueError,RuntimeError,SyntaxError,RecursionError):problems.add("unresolved-package-initializer")
    return problems,sorted(dependencies.values(),key=lambda x:x["file"])


def analyze(root):
    root=Path(root)
    if root.is_symlink():raise ValueError("symlink root")
    root=root.resolve(strict=True)
    if not root.is_dir():raise ValueError("root must be a directory")
    targets,sources,manifest_issues=entrypoints(root)
    reports=[];catalog={};modules={};total_bytes=0;total_options=0;total_scopes=0
    def load_module(name):
        nonlocal total_bytes
        if name not in modules:
            if len(modules)>=MAX_ENTRIES:raise ValueError("combined module limit")
            tree,source=locate(root,name)
            if total_bytes+source["bytes"]>MAX_TOTAL_SOURCE_BYTES:
                manifest_issues.append("source-discovery-limit")
                raise ValueError("combined source limit")
            total_bytes+=source["bytes"];modules[name]=(tree,source)
        return modules[name]
    for command,choices in sorted(targets.items()):
        row={"entrypoint":command,"framework":None,"status":"unresolved","source":None,"issues":[],"scopes":[]}
        if len(choices)!=1 or None in choices:
            row["issues"]=["unsupported-or-conflicting-entrypoint"];reports.append(row);continue
        target=TARGET.fullmatch(next(iter(choices)))
        try:
            module=target[1]
            tree,source=load_module(module);row["source"]=source
            typer_result=extract_typer(tree,target[2],command)
            if typer_result is not None:
                scopes,issues,eligible=typer_result;row["framework"]="typer"
            else:
                matches=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name==target[2]]
                if len(matches)!=1:raise ValueError("missing or ambiguous entry function")
                function=matches[0]
                from docflags_argparse_factory import extract_factory
                factory_result=extract_factory(root,module,tree,source,function,command,load_module)
                if factory_result is not None and factory_result[-1]:
                    scopes,issues,eligible,dependencies,_=factory_result
                    row["source_dependencies"]=dependencies;row["construction"]="local-factory-graph"
                else:
                    scopes,issues,eligible=extract_argparse(tree,function,command)
                    # A directly declared parser used to bypass package
                    # initialization and import closure checks. Accept a
                    # straight-line proof (including a terminal return) or
                    # retain only the original direct positive evidence.
                    if factory_result is not None:
                        proved,proof_issues,proof_eligible,dependencies,_=factory_result
                        def signature(rows):
                            return [(s["prefix"],s["aliases"],s["allow_abbrev"],
                                {flag:(opt["canonical"],opt["takes_value"]) for flag,opt in s["options"].items()},s.get("early_options",set())) for s in rows]
                        if proof_eligible and (not eligible or signature(scopes)==signature(proved)):
                            scopes,issues,eligible=proved,proof_issues,True
                            row["source_dependencies"]=dependencies;row["construction"]="closed-direct-parser"
                        elif scopes:
                            eligible=False;issues.update(proof_issues);issues.add("unverified-direct-parser-environment")
                    elif eligible:
                        eligible=False;issues.add("unverified-direct-parser-environment")
                if scopes:
                    row["framework"]="argparse"
                else:
                    complete=export_click(tree,function,command)
                    if complete:
                        scopes=complete;row["framework"]="click";issues=set();eligible=True
                    else:
                        scopes,click_issues=extract_click(tree,function,command)
                        if scopes:
                            row["framework"]="click";issues=click_issues;eligible=False
            if eligible and row["framework"] in {"click","typer"}:
                environment_issues,dependencies=framework_environment(root,module,source,row["framework"],load_module)
                if environment_issues:eligible=False;issues.update(environment_issues)
                else:row["source_dependencies"]=dependencies
            option_count=sum(len(s["options"]) for s in scopes)
            if total_options+option_count>MAX_TOTAL_OPTIONS or total_scopes+len(scopes)>MAX_TOTAL_SCOPES:
                manifest_issues.append("source-discovery-limit")
                raise ValueError("combined registration limit")
            total_options+=option_count;total_scopes+=len(scopes)
            row["scopes"]=[display_scope(x) for x in scopes]
            row["issues"]=sorted(issues)
            row["status"]="exportable-static-subset" if eligible else "partial-evidence" if scopes else "unsupported-parser"
            if eligible:
                # Duplicate literal alias paths with the same verified scope;
                # preserve parent-owned options instead of inheriting them.
                todo=[(scopes[0],(command,))]
                entry={}
                has_contracts=(row["framework"]=="argparse" and any(
                    scope.get("literal_choices") or scope.get("numeric_types") or scope.get("required_options") or scope.get("exclusive_groups") or
                    (scope.get("required_subcommand") and scope["children"]) for scope in scopes))
                while todo:
                    scope,key=todo.pop()
                    if len(entry)>=MAX_SCOPES:raise ValueError("alias expansion limit")
                    entry[" ".join(key)]={"allow_abbrev":scope["allow_abbrev"],
                        "is_parent":bool(scope["children"]),
                        "options":{x["flag"]:[x["canonical"],x["takes_value"]] for x in sorted(scope["options"].values(),key=lambda x:x["flag"])},
                        "source":scope.get("source",source)}
                    if has_contracts:
                        entry[" ".join(key)]["argparse_contract"]={
                            "literal_choices":dict(sorted(scope.get("literal_choices",{}).items())),
                            "early_options":sorted(scope.get("early_options",set())),
                        }
                        if scope.get("required_subcommand") and scope["children"]:
                            entry[" ".join(key)]["argparse_contract"]["required_subcommand"]=True
                        if scope.get("required_options"):
                            entry[" ".join(key)]["argparse_contract"]["required_options"]=sorted(scope["required_options"],key=lambda x:x["flag"])
                        if scope.get("exclusive_groups"):
                            entry[" ".join(key)]["argparse_contract"]["exclusive_groups"]=scope["exclusive_groups"]
                        for field in ("numeric_types","integer_choices"):
                            if scope.get(field):entry[" ".join(key)]["argparse_contract"][field]=dict(sorted(scope[field].items()))
                        if scope.get("unverified_numeric_choices"):
                            entry[" ".join(key)]["argparse_contract"]["unverified_numeric_choices"]=sorted(scope["unverified_numeric_choices"])
                    if "source_dependencies" in row:entry[" ".join(key)]["source_dependencies"]=row["source_dependencies"]
                    for child in scope["children"]:
                        for part in [child["prefix"][-1],*child["aliases"]]:
                            todo.append((child,key+(part,)))
                if len(catalog)+len(entry)>MAX_TOTAL_SCOPES or sum(len(x["options"]) for x in catalog.values())+sum(len(x["options"]) for x in entry.values())>MAX_TOTAL_OPTIONS:
                    manifest_issues.append("source-discovery-limit")
                    raise ValueError("combined export limit")
                catalog.update(entry)
        except (OSError,ValueError,RuntimeError,SyntaxError,RecursionError):
            row["status"]="unresolved";row["issues"]=["source-unreadable-ambiguous-or-unsupported"]
        reports.append(row)
    report={"schema":REPORT_SCHEMA,"definition":DEFINITION,"manifest_sources":sources,
            "manifest_issues":sorted(set(manifest_issues)),"entrypoints":reports,
            "exportable_prefixes":sorted(catalog),"summary":{"entrypoints":len(reports),
             "scopes":sum(len(r["scopes"]) for r in reports),
             "option_spellings":sum(len(s["options"]) for r in reports for s in r["scopes"]),
             "exportable_prefixes":len(catalog)}}
    # If manifest enumeration was incomplete, do not claim a reproducible
    # full export; retain positive evidence in the report only.
    if manifest_issues:catalog={};report["exportable_prefixes"]=[];report["summary"]["exportable_prefixes"]=0
    return report,{"schema":CATALOG_SCHEMA,"manifest_sources":sources,"commands":catalog}


def load_verified(catalog_file,document):
    """Re-extract from fixed workspace-relative entrypoints; reject stale edits."""
    if document.get("schema")!=CATALOG_SCHEMA or set(document)!={"schema","manifest_sources","commands"}:
        raise ValueError("invalid source catalog schema")
    _,expected=analyze(catalog_file.parent)
    if document!=expected or not expected["commands"]:
        raise ValueError("source catalog stale, tampered, or empty; regenerate and review it")
    return _materialize_verified_export(expected)


def _materialize_verified_export(expected):
    """Internal: only call on a fresh trusted analyzer result or verified replay."""
    result=RoutedCatalog()
    for name,row in expected["commands"].items():
        key=tuple(name.split())
        flags=FlagSpecs({k:tuple(v) for k,v in row["options"].items()})
        flags.allows_abbrev=row["allow_abbrev"]
        flags.source_parent=row["is_parent"]
        if "argparse_contract" in row:flags.argparse_contract=row["argparse_contract"]
        result[key]=flags
    for key in result:
        for i in range(1,len(key)):
            if key[:i] in result:
                result.drop_routes.setdefault(key,{})[i]=dict(result[key[:i]])
    return result


def main(argv):
    parser=argparse.ArgumentParser(prog="docflags source-catalog",description="Discover literal Python, Go, JavaScript, Rust, Java or .NET CLI registrations without executing project code.")
    parser.add_argument("--root",type=Path,default=Path("."))
    parser.add_argument("--format",choices=("json","catalog"),default="json")
    parser.add_argument("--language",choices=("python","go","javascript","rust","java","yargs","dotnet"),default=None,help="select Python, Go, JavaScript, Rust, Java or .NET (auto-select by manifest)")
    args=parser.parse_args(argv)
    language=args.language or ("go" if (args.root/"go.mod").is_file() and not any((args.root/f).is_file() for f in ("pyproject.toml","setup.cfg")) else "python")
    if args.language is None and language=="python" and (args.root/"package.json").is_file() and not any((args.root/f).is_file() for f in ("pyproject.toml","setup.cfg")):
        language="javascript"
    if args.language is None and language=="python" and (args.root/"Cargo.toml").is_file() and not any((args.root/f).is_file() for f in ("pyproject.toml","setup.cfg")):
        language="rust"
    if args.language is None and language=="python" and any((args.root/f).is_file() for f in ("pom.xml","build.gradle","build.gradle.kts")) and not any((args.root/f).is_file() for f in ("pyproject.toml","setup.cfg")):
        language="java"
    if args.language is None and language=="python" and any(args.root.glob("*.csproj")) and not any((args.root/f).is_file() for f in ("pyproject.toml","setup.cfg")):
        language="dotnet"
    if language=="javascript":
        from docflags_yargs import has_yargs
        if has_yargs(args.root,prefer=True):language="yargs"
    try:
        if language=="dotnet":
            from docflags_dotnet import analyze as analyze_dotnet
            report,catalog=analyze_dotnet(args.root)
        elif language=="yargs":
            from docflags_yargs import analyze as analyze_yargs
            report,catalog=analyze_yargs(args.root)
        elif language=="java":
            from docflags_picocli import analyze as analyze_java
            report,catalog=analyze_java(args.root)
        elif language=="rust":
            from docflags_clap import analyze as analyze_rust
            report,catalog=analyze_rust(args.root)
        elif language=="javascript":
            from docflags_commander import analyze as analyze_js
            report,catalog=analyze_js(args.root)
        elif language=="go":
            from docflags_cobra import analyze as analyze_go
            report,catalog=analyze_go(args.root)
        else:report,catalog=analyze(args.root)
    except (OSError,ValueError,RuntimeError):
        print("docflags source-catalog: invalid root",file=sys.stderr);return 2
    if args.format=="catalog" and not catalog["commands"]:
        print("docflags source-catalog: no exportable static parser; inspect JSON evidence",file=sys.stderr);return 2
    print(json.dumps(catalog if args.format=="catalog" else report,indent=2,sort_keys=True))
    return 0


def standalone_argparse(root, script, *, direct=False):
    """Freshly prove an explicitly invoked Python script's local Argparse CLI.

    This reuses the same closed AST factory proof as console-entrypoint
    discovery. A packaging manifest is not required. Imports from other local
    modules are not assumed to resolve like installed packages; only same-file
    registrations and inert package initialization are accepted here.
    """
    if not isinstance(script,str) or not re.fullmatch(r'\./(?:[A-Za-z][A-Za-z0-9._-]{0,63}/){0,3}[A-Za-z][A-Za-z0-9._-]{0,63}\.py',script):return None
    root=Path(root);path=root/script[2:]
    try:
        text,digest=read_local(root,path,MAX_SOURCE_BYTES)
        if direct and text.split('\n',1)[0] not in {'#!/usr/bin/env python3','#!/usr/bin/python3','#!/usr/bin/env python','#!/usr/bin/python'}:return None
        tree=ast.parse(text,filename='<standalone project script>')
        if sum(1 for _ in ast.walk(tree))>MAX_NODES:return None
        if any(p.exists() or p.is_symlink() for directory in (path.parent,root,root/'src') for p in (directory/'argparse.py',directory/'argparse'/'__init__.py')):return None
        source={'file':path.relative_to(root).as_posix(),'sha256':digest,'bytes':len(text.encode())}
        parts=Path(source['file']).with_suffix('').parts
        if not all(re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*',part) for part in parts[:-1]) or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_-]*',parts[-1]):return None
        module='.'.join(parts)
        def main_guard(stmt):
            return (isinstance(stmt,ast.If) and isinstance(stmt.test,ast.Compare) and isinstance(stmt.test.left,ast.Name)
                    and stmt.test.left.id=='__name__' and len(stmt.test.ops)==1 and isinstance(stmt.test.ops[0],ast.Eq)
                    and len(stmt.test.comparators)==1 and literal(stmt.test.comparators[0])=='__main__' and not stmt.orelse)
        guards=[stmt for stmt in tree.body if main_guard(stmt)]
        if guards:
            if len(guards)!=1 or guards[0] is not tree.body[-1] or len(guards[0].body)!=1:return None
            stmt=guards[0].body[0]
            call=stmt.value if isinstance(stmt,ast.Expr) else stmt.exc if isinstance(stmt,ast.Raise) and stmt.cause is None else None
            if isinstance(call,ast.Call) and isinstance(call.func,ast.Name) and call.func.id=='SystemExit' and len(call.args)==1 and not call.keywords:
                call=call.args[0]
            if not isinstance(call,ast.Call) or not isinstance(call.func,ast.Name) or call.args or call.keywords:return None
            functions=[s for s in tree.body if isinstance(s,ast.FunctionDef) and s.name==call.func.id]
            if len(functions)!=1:return None
            function=functions[0]
        else:
            # Inline scripts are handled through an equivalent AST-only
            # synthetic entrypoint. Leading standard-library parser imports
            # are kept in their original order; no arbitrary top-level setup
            # is moved past the parser construction or executed.
            preamble=[];body=[];started=False
            for stmt in tree.body:
                allowed_import=(isinstance(stmt,ast.Import) and all(x.name=='argparse' for x in stmt.names) or isinstance(stmt,ast.ImportFrom) and stmt.level==0 and stmt.module=='argparse' and all(x.name!='*' for x in stmt.names))
                docstring=isinstance(stmt,ast.Expr) and isinstance(stmt.value,ast.Constant) and isinstance(stmt.value.value,str)
                if not started and (allowed_import or docstring):preamble.append(stmt);continue
                started=True;body.append(stmt)
            if not body or any(isinstance(s,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)) for s in body):return None
            names={n.id for n in ast.walk(tree) if isinstance(n,ast.Name)}
            entry='_docflags_standalone_entry'
            if entry in names:return None
            function=ast.parse('def '+entry+'():\n    pass\n').body[0];function.body=body
            tree=ast.Module(body=[*preamble,function],type_ignores=[])
        args=function.args
        if function.decorator_list or args.posonlyargs or args.args or args.kwonlyargs or args.vararg or args.kwarg or args.defaults or args.kw_defaults:return None
        # Direct script import resolution is not package import resolution.
        # Only inert ancestor initialization may be queried by the shared
        # proof engine; never resolve sibling factories through guessed paths.
        ancestors={'.'.join(module.split('.')[:i]) for i in range(1,len(module.split('.')))}
        def load(name):
            if name not in ancestors:raise ValueError('standalone external module unresolved')
            return locate(root,name)
        from docflags_argparse_factory import extract_factory
        proof=extract_factory(root,module,tree,source,function,'standalone-python',load)
        if proof is None:return None
        scopes,issues,eligible,dependencies,_=proof
        if not eligible or issues or not scopes:return None
        # Keep the existing tested catalog shape, including choices, type and
        # required/subcommand contracts. The internal root is a fixed token;
        # the caller renders the actual script invocation without argument data.
        commands={};todo=[(scopes[0],('standalone-python',))]
        while todo:
            scope,key=todo.pop()
            if len(commands)>=MAX_SCOPES:return None
            row={'allow_abbrev':scope['allow_abbrev'],'is_parent':bool(scope['children']),
                 'options':{x['flag']:[x['canonical'],x['takes_value']] for x in sorted(scope['options'].values(),key=lambda x:x['flag'])},
                 'source':scope.get('source',source),'source_dependencies':dependencies}
            contract={'literal_choices':dict(sorted(scope.get('literal_choices',{}).items())), 'early_options':sorted(scope.get('early_options',set()))}
            if scope.get('required_subcommand') and scope['children']:contract['required_subcommand']=True
            if scope.get('required_options'):contract['required_options']=sorted(scope['required_options'],key=lambda x:x['flag'])
            if scope.get('exclusive_groups'):contract['exclusive_groups']=scope['exclusive_groups']
            for field in ('numeric_types','integer_choices'):
                if scope.get(field):contract[field]=dict(sorted(scope[field].items()))
            if scope.get('unverified_numeric_choices'):contract['unverified_numeric_choices']=sorted(scope['unverified_numeric_choices'])
            row['argparse_contract']=contract;commands[' '.join(key)]=row
            for child in scope['children']:
                for part in [child['prefix'][-1],*child['aliases']]:todo.append((child,(*key,part)))
        if sum(len(r['options']) for r in commands.values())>MAX_TOTAL_OPTIONS:return None
        return {'schema':CATALOG_SCHEMA,'manifest_sources':[],'commands':commands}
    except (OSError,ValueError,RuntimeError,SyntaxError,RecursionError):return None

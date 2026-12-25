"""Static Python CLI registration discovery, with a deliberately narrow audit export.

Never import a project module, evaluate AST expressions, execute a CLI, or
infer options from documentation. Literal registrations are positive evidence;
only a restricted, straight-line argparse setup is eligible for catalog export.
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
              "straight-line argparse declarations are eligible for audit export; incomplete "
              "and Click declarations are evidence only. No project code or CLI is executed.")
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
        for value in vals:
            if value.startswith("--"):
                add_options(scope,["--no-"+value[2:]],False,call.lineno,"argparse")
        return
    takes=False if isinstance(action,str) and action in NO_VALUE and nargs is None else True if isinstance(action,str) and action in ONE_VALUE and (nargs is None or type(nargs) is int and nargs==1) else None
    if takes is None:scope["issues"].add("unsupported-option-arity")
    # Callback types do not change declared arity but may be dynamic; do not
    # export an unknown type as a fully understood scope.
    if "type" in kw and name_of(kw["type"],aliases) not in {"str","int","float","bool"}:
        scope["issues"].add("custom-option-type")
    add_options(scope,vals,takes,call.lineno,"argparse")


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
    scopes=[];variables={};issues=set();parsed=False;root_scope=None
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
                        argparse_option(scope,call,aliases);continue
                    if method in {"add_argument_group","add_mutually_exclusive_group"} and kind=="parser" and dest and dest not in variables:
                        accepted={"title","description"} if method=="add_argument_group" else {"required"}
                        if set(kw)-accepted or (method=="add_mutually_exclusive_group" and call.args):
                            scope["issues"].add("unsupported-group-settings")
                        variables[dest]=("group",scope);continue
                    if method=="set_defaults" and kind=="parser" and dest is None and not call.args and all(isinstance(v,(ast.Name,ast.Constant)) for v in kw.values()):
                        continue
                    if method=="add_subparsers" and kind=="parser" and dest and dest not in variables:
                        if any(k=="subparsers" and s is scope for k,s in variables.values()) or call.args or set(kw)-{"dest","required","title","description","help","metavar"}:
                            scope["issues"].add("unsupported-subparser-settings")
                        variables[dest]=("subparsers",scope);continue
                    if method=="add_parser" and kind=="subparsers" and dest and dest not in variables:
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
                        scope["children"].append(child);scopes.append(child);variables[dest]=("parser",child);continue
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
        if scope["help_flag"]:
            add_options(scope,["-h","--help"],False,scope["line"],"argparse-default-help")
        if scope["children"] and scope["positional"]:
            scope["issues"].add("positional-before-subcommand")
    if function.decorator_list:issues.add("decorated-entrypoint")
    eligible=bool(scopes) and parsed and not issues and not function.decorator_list and not any(s["issues"] for s in scopes)
    return scopes,issues,eligible


def extract_click(tree, function, command):
    aliases=imports(tree.body,"click")
    if not aliases:return [],set()
    funcs={x.name:x for x in tree.body if isinstance(x,ast.FunctionDef)}
    def is_command(f):
        return any(isinstance(d,ast.Call) and framework_name(d.func,aliases) in {"click.command","click.group"} for d in f.decorator_list)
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
        if nargs==1 and (flag is True or count is True or ("flag_value" in kw and flag is not False)):
            takes=False
        elif nargs==1 and flag in (None,False) and count is False:
            type_node=kw.get("type")
            typename=framework_name(type_node.func,aliases) if isinstance(type_node,ast.Call) else name_of(type_node,aliases)
            if type_node is None or typename in {"str","int","float","bool","click.Choice","click.Path","click.File","click.IntRange","click.FloatRange"}:
                takes=True
        if takes is None:scope["issues"].add("unsupported-option-arity")
        add_options(scope,names,takes,decorator.lineno,"click")
    return [scope],issues


def display_scope(scope):
    return {"command":" ".join(scope["prefix"]),"aliases":list(scope["aliases"]),"line":scope["line"],
            "allow_abbrev":scope["allow_abbrev"],"is_parent":bool(scope["children"]),
            "options":[scope["options"][k] for k in sorted(scope["options"])],
            "issues":sorted(scope["issues"])}


def analyze(root):
    root=Path(root)
    if root.is_symlink():raise ValueError("symlink root")
    root=root.resolve(strict=True)
    if not root.is_dir():raise ValueError("root must be a directory")
    targets,sources,manifest_issues=entrypoints(root)
    reports=[];catalog={};modules={};total_bytes=0;total_options=0;total_scopes=0
    for command,choices in sorted(targets.items()):
        row={"entrypoint":command,"framework":None,"status":"unresolved","source":None,"issues":[],"scopes":[]}
        if len(choices)!=1 or None in choices:
            row["issues"]=["unsupported-or-conflicting-entrypoint"];reports.append(row);continue
        target=TARGET.fullmatch(next(iter(choices)))
        try:
            module=target[1]
            if module not in modules:
                tree,source=locate(root,module)
                if total_bytes+source["bytes"]>MAX_TOTAL_SOURCE_BYTES:
                    manifest_issues.append("source-discovery-limit")
                    raise ValueError("combined source limit")
                total_bytes+=source["bytes"];modules[module]=(tree,source)
            tree,source=modules[module];row["source"]=source
            matches=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name==target[2]]
            if len(matches)!=1:raise ValueError("missing or ambiguous entry function")
            function=matches[0]
            scopes,issues,eligible=extract_argparse(tree,function,command)
            if scopes:
                row["framework"]="argparse"
            else:
                scopes,click_issues=extract_click(tree,function,command)
                if scopes:
                    row["framework"]="click";issues=click_issues;eligible=False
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
                while todo:
                    scope,key=todo.pop()
                    if len(entry)>=MAX_SCOPES:raise ValueError("alias expansion limit")
                    entry[" ".join(key)]={"allow_abbrev":scope["allow_abbrev"],
                        "is_parent":bool(scope["children"]),
                        "options":{x["flag"]:[x["canonical"],x["takes_value"]] for x in sorted(scope["options"].values(),key=lambda x:x["flag"])},
                        "source":source}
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
    result=RoutedCatalog()
    for name,row in expected["commands"].items():
        key=tuple(name.split())
        flags=FlagSpecs({k:tuple(v) for k,v in row["options"].items()})
        flags.allows_abbrev=row["allow_abbrev"]
        flags.source_parent=row["is_parent"]
        result[key]=flags
    for key in result:
        for i in range(1,len(key)):
            if key[:i] in result:
                result.drop_routes.setdefault(key,{})[i]=dict(result[key[:i]])
    return result


def main(argv):
    parser=argparse.ArgumentParser(prog="docflags source-catalog",description=DEFINITION)
    parser.add_argument("--root",type=Path,default=Path("."))
    parser.add_argument("--format",choices=("json","catalog"),default="json")
    args=parser.parse_args(argv)
    try:report,catalog=analyze(args.root)
    except (OSError,ValueError,RuntimeError):
        print("docflags source-catalog: invalid root",file=sys.stderr);return 2
    if args.format=="catalog" and not catalog["commands"]:
        print("docflags source-catalog: no exportable static parser; inspect JSON evidence",file=sys.stderr);return 2
    print(json.dumps(catalog if args.format=="catalog" else report,indent=2,sort_keys=True))
    return 0

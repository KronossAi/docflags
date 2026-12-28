"""Read-only discovery of documented executables and project CLI declarations.

The inventory is not a validity check: never execute examples, import project
Python modules, run package scripts, invoke help, or infer arbitrary arguments
as subcommands. Exact catalog versions are suggested from literal metadata.
"""
import argparse
from collections import Counter, defaultdict
from fnmatch import fnmatchcase
import json
import os
from pathlib import Path
import re
import sys

from docflags_documents import FORMAT_EXTENSIONS, format_for_path
from docflags_io import read_text, safe_path_text, workspace_path
from docflags_onboarding import IGNORED, MARKDOWN, merge_presets
from docflags_presets import PRESETS, load_preset
from docflags_project_tasks import JUSTFILES, MAKEFILES, PACKAGE_FILES, TASKFILES
from docflags_suggest import decode_json, scan as suggest

SCHEMA = "docflags-command-discovery/v1"
DEFINITION = ("Observed names are literal executable candidates in supported documentation blocks. "
              "Declared project scripts and entrypoints are metadata, not proof they are installed or executable. "
              "Catalog matches identify a known prefix, not command or flag validity. "
              "With source extraction exact exported command scopes resolve automatically and a closed required Argparse subparser can reject an unregistered child without exposing incoming values. Other unknown words stay unresolved. "
              "No project code, examples, help commands, installations or network requests run.")
MAX_FILES = 1000
MAX_ENTRIES = 30000
MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_TOTAL_BYTES = 64 * 1024 * 1024
MAX_RECORDS = 100000
MAX_ROWS = 1000
MAX_DECLARATIONS = 256
MAX_STANDALONE_SCRIPTS = 64
MAX_STANDALONE_SOURCE_BYTES = 4*1024*1024
MAX_STANDALONE_SCOPES = 512
MAX_STANDALONE_OPTIONS = 8192
MAX_SAMPLES = 3
MAX_PROJECTS = 16
MAX_PROJECT_REPORT_BYTES = 16 * 1024 * 1024
PROJECT_MARKERS = frozenset((
    *PACKAGE_FILES, "pyproject.toml", "setup.cfg", "Cargo.toml", "go.mod",
    "pom.xml", "build.gradle", "build.gradle.kts", ".docflags.json",
    *MAKEFILES, *JUSTFILES, *TASKFILES))
MARKER_VARIANTS = {key: tuple(sorted(n for n in PROJECT_MARKERS if n.casefold()==key))
                   for key in {n.casefold() for n in PROJECT_MARKERS}}
PROJECT_IGNORED = IGNORED | {"vendor", "target", "obj", "bin", "testdata"}
NAME = re.compile(r"[A-Za-z][A-Za-z0-9._-]{0,63}\Z")
# Reject common credential-like literal executable tokens and long opaque
# hexadecimal identifiers; never include command arguments or script bodies.
OPAQUE_NAME = re.compile(r"(?:[a-fA-F0-9]{24,}|(?:sk|ghp|gho|ghu|ghs|ghr|xox[baprs])[-_].+|AKIA[A-Z0-9]{16})\Z")
SCRIPT = re.compile(r"[A-Za-z][A-Za-z0-9._:-]{0,63}\Z")
RUNNERS = {"npm", "pnpm", "yarn"}
MANIFESTS = ("package.json", "pyproject.toml", "Cargo.toml", "setup.cfg")


def safe_name(name, *, script=False):
    return isinstance(name,str) and bool((SCRIPT if script else NAME).fullmatch(name)) and not OPAQUE_NAME.fullmatch(name)


def _manifest(root, name):
    path=root/name
    if path.is_symlink():
        raise ValueError("symbolic link")
    if not path.exists():
        return None
    return read_text(workspace_path(root,path,file=True), 256*1024)


def project_declarations(root):
    """Report only validated names and fixed declaration kinds, never targets."""
    declarations=set()
    sources=[]
    def add(name,kind,file,script=False):
        if safe_name(name,script=script):
            if len(declarations)>=MAX_DECLARATIONS and (name,kind,file) not in declarations:
                raise ValueError("declaration limit")
            declarations.add((name,kind,file))
    for file in MANIFESTS:
        # A malformed or excessive manifest must not leak a partial inventory.
        previous=declarations.copy()
        try:
            text=_manifest(root,file)
            if text is None:
                continue
            if file=="package.json":
                value=decode_json(text)
                scripts=value.get("scripts")
                if isinstance(scripts,dict):
                    for name,body in scripts.items():
                        if isinstance(body,str):add(name,"package-script",file,True)
                bins=value.get("bin")
                if isinstance(bins,dict):
                    for name,target in bins.items():
                        if isinstance(target,str) and target: add(name,"project-cli",file)
                elif isinstance(bins,str) and bins:
                    name=value.get("name")
                    if isinstance(name,str):add(name.rsplit("/",1)[-1],"project-cli",file)
            elif file=="setup.cfg":
                import configparser
                parser=configparser.ConfigParser(interpolation=None,strict=True)
                parser.optionxform=str
                parser.read_string(text)
                entries=parser.get("options.entry_points","console_scripts",fallback="")
                for line in entries.splitlines():
                    name,sep,target=line.partition("=")
                    if sep and target.strip():add(name.strip(),"project-cli",file)
            else:
                try:
                    import tomllib
                except ImportError:
                    # Python 3.10 is still supported; avoid installing/importing
                    # anything from the repository to parse TOML.
                    sources.append({"file":file,"status":"toml-reader-unavailable"})
                    continue
                value=tomllib.loads(text)
                if file=="pyproject.toml":
                    project=value.get("project")
                    if isinstance(project,dict) and isinstance(project.get("scripts"),dict):
                        for name,target in project["scripts"].items():
                            if isinstance(target,str) and target:add(name,"project-cli",file)
                else:
                    bins=value.get("bin")
                    if isinstance(bins,list):
                        for entry in bins:
                            if isinstance(entry,dict):add(entry.get("name"),"project-cli",file)
                    package=value.get("package")
                    main=root/"src"/"main.rs"
                    if (isinstance(package,dict) and package.get("autobins",True) is True
                            and not (root/"src").is_symlink() and not main.is_symlink() and main.is_file()):
                        workspace_path(root,main,file=True)
                        add(package.get("name"),"project-cli",file)
            sources.append({"file":file,"status":"read","declarations":len(declarations-previous)})
        except (ValueError,OSError,RuntimeError,TypeError,KeyError,RecursionError):
            declarations=previous
            sources.append({"file":file,"status":"skipped-invalid-or-unreadable"})
        except Exception as exc:
            # configparser errors are not ValueError subclasses. Suppress only
            # that parser's expected error family, never disclose source values.
            import configparser
            if not isinstance(exc,configparser.Error):
                raise
            declarations=previous
            sources.append({"file":file,"status":"skipped-invalid-or-unreadable"})
    return [{"name":n,"kind":k,"file":f} for n,k,f in sorted(declarations)],sources


def select_presets(version_report, explicit):
    """Use only exact declared/configured versions, never newest-by-default."""
    if explicit:
        return list(dict.fromkeys(explicit)),[]
    groups=defaultdict(set)
    for name in version_report["suggested_presets"]+version_report["configured_presets"]:
        groups[name.rsplit("-",1)[0]].add(name)
    blocked={row["family"] for row in version_report["tools"]
             if row["status"]=="conflicting-versions" or row.get("configured_version_mismatch")}
    selected=[]
    for family,names in sorted(groups.items()):
        if family in blocked or len(names)!=1:
            blocked.add(family)
            continue
        selected.append(next(iter(names)))
    return selected,sorted(blocked)


def catalog_index():
    """Index literal prefixes, not option arities from unselected versions."""
    prefixes=defaultdict(set)
    lengths=defaultdict(set)
    roots=defaultdict(set)
    for preset,doc in PRESETS.items():
        for command in doc["commands"]:
            key=tuple(command.split())
            prefixes[key].add(preset)
            lengths[key[0]].add(len(key))
            roots[key[0]].add(preset)
    return prefixes,{root:sorted(ns,reverse=True) for root,ns in lengths.items()},roots


def local_file(root, token):
    """Recognize only bounded explicit ./ paths that exist inside the root."""
    if not isinstance(token,str) or not token.startswith("./"):
        return False
    parts=token[2:].split("/")
    if not 1<=len(parts)<=4 or not all(safe_name(x) for x in parts):
        return False
    candidate=root
    try:
        for part in parts:
            candidate=candidate/part
            if candidate.is_symlink():return False
        return candidate.is_file() and workspace_path(root,candidate,file=True).is_relative_to(root)
    except (OSError,ValueError,RuntimeError):
        return False


def excluded(relative, basename, exclusions):
    return any(fnmatchcase(relative,x) or ("/" not in x and fnmatchcase(basename,x)) for x in exclusions)


def documents(root, exclusions, counts, *, execution_files=False,
              repository_root=None, boundaries=frozenset(), budget=None):
    """Bound traversal; only explicit CI workflow directories may be hidden."""
    extensions=MARKDOWN|set().union(*(FORMAT_EXTENSIONS[k] for k in ('rst','asciidoc')))
    stack=[root]
    while stack:
        folder=stack.pop()
        try:
            with os.scandir(folder) as iterator:
                entries=[]
                for entry in iterator:
                    counts["visited_entries"]+=1
                    if counts["visited_entries"]+(budget or {}).get("visited_entries",0)>MAX_ENTRIES:
                        counts["traversal_limit"]=1
                        return
                    entries.append(entry)
            for entry in sorted(entries,key=lambda e:e.name,reverse=True):
                path=Path(entry.path)
                relative=path.relative_to(root).as_posix()
                if path in boundaries or excluded(path.relative_to(repository_root or root).as_posix(),entry.name,exclusions):
                    continue
                if repository_root is not None and entry.name in PROJECT_IGNORED:
                    continue
                try:
                    if entry.is_symlink():
                        counts["skipped_symlinks"]+=1
                        continue
                    if entry.is_dir(follow_symlinks=False):
                        if execution_files and relative in {'.github','.github/workflows'}:
                            stack.append(path)
                        elif not relative.startswith('.github/') and entry.name not in IGNORED and not entry.name.startswith("."):
                            stack.append(path)
                    elif entry.is_file(follow_symlinks=False) and not entry.name.startswith("."):
                        kind=format_for_path(path)
                        ordinary=path.suffix.casefold() in extensions and not relative.startswith('.github/')
                        execution=execution_files and ((kind=='dockerfile' and not relative.startswith('.github/')) or (kind=='github-workflow' and path.parent==root/'.github'/'workflows'))
                        if ordinary or execution:
                            safe_path_text(relative)
                            yield path
                except (OSError,ValueError):
                    counts["skipped_unreadable"]+=1
        except OSError:
            counts["skipped_unreadable"]+=1


def yargs_observation_entries(report):
    """Use explicit bin-to-file identity, never a basename or class-name guess."""
    entries=[]
    for unit in report.get("files",[]):
        names=set(unit.get("literal_bin_targets",[]))
        names.update(link.get("command") for link in unit.get("literal_bin_imports",[]))
        if len(names)!=1:continue
        name=next(iter(names))
        if not safe_name(name) or name not in report.get("binaries",[]):continue
        roots=[row for row in unit.get("scopes",[]) if row.get("name")==name]
        if len(roots)!=1:continue
        entry={"command":name,"source":unit.get("source"),"scopes":[]}
        todo=[((name,),roots[0])];overflow=False
        while todo:
            prefix,scope=todo.pop()
            if len(prefix)>32 or len(entry["scopes"])>=MAX_DECLARATIONS:
                overflow=True;break
            options=[]
            for opt in scope.get("options",[]):
                for flag in opt.get("literal_flags",[]):
                    # Even a literal Yargs option can have optional or dynamic
                    # arity; do not skip a token as its value without proof.
                    options.append({"flag":flag,"file":opt.get("file"),"line":opt.get("line"),
                        "takes_value":None if opt.get("issues") else opt.get("takes_value"),
                        "optional_value":"optional-value-arity" in opt.get("issues",[])})
            entry["scopes"].append({"prefix":prefix,"aliases":scope.get("aliases",[]),"options":options})
            for child in scope.get("children",[]):
                if safe_name(child.get("name")):todo.append((prefix+(child["name"],),child))
        if overflow:continue
        entries.append(entry)
    return entries


class SourceObservations:
    """Correlate explicit source registrations with leading documentation tokens.

    This is deliberately separate from lint: a partial registration cannot prove
    a flag is accepted at runtime, and missing evidence never proves invalidity.
    Only safe names already observed in a parser source report are emitted.
    """
    DEFINITION=("Literal leading option spellings observed in a matching static source scope. "
                "Not validation, completeness, installed version or proof of runtime acceptance. "
                "Unknown, dynamic, positional and uncertain-arity boundaries stop observation; "
                "unmatched incoming token text and values are never retained.")

    def __init__(self,reports):
        self.scopes={};self.ambiguous=set();self.rows={};self.counts=Counter();self.stops=Counter()
        for family,report in reports:
            exportable=set(report.get("exportable_prefixes",()))
            for entry in (yargs_observation_entries(report) if family=="yargs" else report.get("entrypoints",[])):
                name=entry.get("entrypoint") if family=="python" else entry.get("command")
                if not safe_name(name):continue
                if family=="python" and entry.get("status") not in {"partial-evidence","exportable-static-subset"}:continue
                framework=entry.get("framework") if family=="python" else family
                if framework not in {"argparse","click","typer","commander","yargs"}:continue
                for scope in entry.get("scopes",[]):
                    raw=scope.get("command") if family=="python" else scope.get("prefix")
                    prefix=tuple(raw.split()) if isinstance(raw,str) else tuple(raw or ())
                    if not prefix or prefix[0]!=name or len(prefix)>32 or not all(safe_name(x) for x in prefix):continue
                    options={};ambiguous_options=set()
                    for opt in scope.get("options",[]):
                        flag=opt.get("flag")
                        # The reported observation is an explicit declaration,
                        # not an inferred default/implicit option.
                        if not isinstance(flag,str) or not re.fullmatch(r"--[A-Za-z0-9][A-Za-z0-9_-]{0,63}|-[A-Za-z0-9]",flag) or OPAQUE_NAME.fullmatch(flag.lstrip("-")):continue
                        if "default-help" in opt.get("kind","") or opt.get("implicit") is True:continue
                        source=(opt.get("source") or scope.get("source") or entry.get("source") or {})
                        file=opt.get("file") or source.get("file")
                        line=opt.get("line")
                        if not isinstance(file,str) or not file or type(line) is not int or line<1:continue
                        # File and line were already bounded and verified by the
                        # source extractor. Do not copy descriptions or values.
                        if flag in options:ambiguous_options.add(flag);continue
                        options[flag]={"file":file,"line":line,"takes_value":opt.get("takes_value"),"optional_value":opt.get("optional_value") is True}
                    for flag in ambiguous_options:options.pop(flag,None)
                    aliases=scope.get("aliases",[])
                    variants=[prefix]
                    if len(prefix)>1 and isinstance(aliases,list):
                        variants.extend((*prefix[:-1],alias) for alias in aliases if safe_name(alias))
                    for key in variants:
                        if key in self.scopes:
                            self.ambiguous.add(key);continue
                        self.scopes[key]=(prefix,framework,options,"exportable-static-subset" if " ".join(prefix) in exportable else "partial-evidence")
        # A conflicting root also makes uniquely named descendants ambiguous:
        # the invocation cannot establish which entrypoint actually owns them.
        for key in list(self.scopes):
            if any(key[:n] in self.ambiguous for n in range(1,len(key)+1)):self.scopes.pop(key)
        self.lengths={}
        for key in self.scopes:
            self.lengths.setdefault(key[0],set()).add(len(key))
        self.lengths={name:sorted(lengths,reverse=True) for name,lengths in self.lengths.items()}
        self.ambiguous_lengths={}
        for key in self.ambiguous:self.ambiguous_lengths.setdefault(key[0],set()).add(len(key))

    def consume(self,words,location,selected_roots):
        from docflags_shell import OPAQUE
        if not words:return
        exe=str(words[0]);lengths=self.lengths.get(exe,())
        if not lengths:return
        # A preset may have routed/reordered these tokens. This evidence pass
        # never relies on that transformed stream for a local project.
        if exe in selected_roots:
            self.stops["selected-catalog-routing"]+=1;return
        key=next((tuple(words[:n]) for n in lengths if n<=len(words) and tuple(words[:n]) in self.scopes),None)
        if key is None:return
        prefix,family,options,state=self.scopes[key]
        # An ambiguous longer scope cannot safely fall back to a parent.
        if any(n>len(key) and n<=len(words) and tuple(words[:n]) in self.ambiguous for n in self.ambiguous_lengths.get(exe,())):
            self.stops["ambiguous-source-scope"]+=1;return
        self.counts["matched_source_prefix_records"]+=1
        i=len(key);seen=False
        while i<len(words):
            token=str(words[i])
            if token=="--":self.stops["end-of-options"]+=1;break
            if OPAQUE in token:self.stops["dynamic-token"]+=1;break
            if not token.startswith("-") or token=="-":self.stops["positional-boundary"]+=1;break
            flag,separator,_=token.partition("=") if token.startswith("--") else (token,"","")
            opt=options.get(flag)
            if not opt:self.stops["unmatched-leading-token"]+=1;break
            seen=True;self.counts["observed_option_occurrences"]+=1
            row_key=(prefix,family,flag,opt["file"],opt["line"])
            if row_key not in self.rows:
                if len(self.rows)<MAX_ROWS:
                    self.rows[row_key]={"command":" ".join(prefix),"framework":family,"flag":flag,"source_scope_status":state,
                        "source":{"file":opt["file"],"line":opt["line"]},"occurrences":0,"locations":[]}
                else:self.counts["unlisted_observations"]+=1
            if row_key in self.rows:
                row=self.rows[row_key];row["occurrences"]+=1
                if len(row["locations"])<MAX_SAMPLES and location not in row["locations"]:row["locations"].append(location)
            if type(opt["takes_value"]) is not bool or opt["optional_value"]:
                self.stops["uncertain-value-arity"]+=1;break
            if separator:
                if not opt["takes_value"]:self.stops["uncertain-attached-value"]+=1;break
                i+=1;continue
            if opt["takes_value"]:
                if i+1>=len(words) or str(words[i+1]).startswith("-") or OPAQUE in str(words[i+1]):
                    self.stops["uncertain-value-boundary"]+=1;break
                i+=2
            else:i+=1
        if seen:self.counts["records_with_observation"]+=1

    def report(self):
        return {"schema":"docflags-source-observations/v1","definition":self.DEFINITION,"completeness":"evidence-only",
                "indexed_source_scopes":len(self.scopes),"ambiguous_source_scopes":len(self.ambiguous),
                "truncated":bool(self.counts.get("unlisted_observations")),
                "summary":dict(sorted(self.counts.items())),"stop_reasons":dict(sorted(self.stops.items())),
                "observations":sorted(self.rows.values(),key=lambda x:(-x["occurrences"],x["command"],x["framework"],x["flag"],x["source"]["file"],x["source"]["line"]))}


def discover(root, *, presets=(), exclusions=(), include_source=False, interpret=False,
             repository_root=None, boundaries=frozenset(), budget=None, help_catalog=None, auto_help=True):
    if interpret:include_source=True
    from docflags import command_records, compile_scan
    root=Path(root)
    if root.is_symlink():
        raise ValueError("root must not be a symlink")
    root=root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("root must be a directory")
    if len(presets)>32 or len(exclusions)>128:
        raise ValueError("too many selections")
    version_report=suggest(root)
    planner=None
    if interpret:
        from docflags_resolution_plan import ResolutionPlanner,snapshot
        planner=ResolutionPlanner(version_report)
    selected,blocked=select_presets(version_report,presets)
    specs=merge_presets(selected,load_preset)
    plan=compile_scan(specs,"structured")
    supplied_specs,supplied_provenance=help_catalog or ({},{})
    help_specs,help_provenance=dict(supplied_specs),dict(supplied_provenance)
    help_roots={key[0] for key in help_specs}
    if help_roots & plan.lengths.keys():
        raise ValueError("help catalog overlaps a selected executable")
    reference_report=None
    if interpret and auto_help:
        from docflags_help_discovery import discover_help
        found,provenance,reference_report=discover_help(root,exclusions=exclusions,
            repository_root=repository_root,boundaries=boundaries,blocked_roots=help_roots|plan.lengths.keys(),
            authority_specs={**specs,**supplied_specs},authority_owners={**specs.owners,**{key:"operator-supplied-help" for key in supplied_specs}})
        help_specs.update(found);help_provenance.update(provenance);help_roots.update(key[0] for key in found)
    def help_status(key):
        kind=help_provenance[key]["kind"]
        return {"repository-help-reference":"repository-help-prefix",
                "repository-completion-reference":"repository-completion-prefix",
                "repository-cross-reference":"repository-cross-reference-prefix"}.get(kind,"supplied-help-prefix")
    def help_prefix(words):
        if not words or words[0] not in help_roots:return None
        return next((tuple(words[:n]) for n in range(min(len(words),16),0,-1)
                     if tuple(words[:n]) in help_specs),None)
    prefixes,lengths,roots=catalog_index()
    target_selector=None
    if interpret:
        from docflags_target_resolution import DetectorTargets
        from docflags_version_targets import Targets,MAX_DIRECTIVES
        target_selector=DetectorTargets(prefixes,lengths,roots,presets,version_report,root)
    selected_set=set(selected)
    local_files={}
    local_contracts={}
    local_definitions={}
    python_contracts={}
    native_contracts={}
    go_targets={}
    declarations,sources=project_declarations(root)
    local={x["name"] for x in declarations if x["kind"]=="project-cli"}
    scripts={x["name"] for x in declarations if x["kind"]=="package-script"}
    counts=Counter()
    standalone_bytes=standalone_scopes=standalone_options=0
    def python_export(path,direct):
        nonlocal standalone_bytes,standalone_scopes,standalone_options
        identity=(path,direct)
        if identity in python_contracts:return python_contracts[identity]
        if len(python_contracts)+len(native_contracts)>=MAX_STANDALONE_SCRIPTS:
            counts['standalone_source_limit']=1;return None
        try:size=(root/path[2:]).stat().st_size
        except OSError:return None
        if standalone_bytes+size>MAX_STANDALONE_SOURCE_BYTES:
            counts['standalone_source_limit']=1;return None
        standalone_bytes+=size
        from docflags_source_catalog import standalone_argparse
        export=standalone_argparse(root,path,direct=direct)
        if export:
            scopes=len(export['commands']);options=sum(len(row['options']) for row in export['commands'].values())
            if standalone_scopes+scopes>MAX_STANDALONE_SCOPES or standalone_options+options>MAX_STANDALONE_OPTIONS:
                counts['standalone_source_limit']=1;export=None
            else:standalone_scopes+=scopes;standalone_options+=options
        python_contracts[identity]=export
        return export
    def native_export(path,kind,direct=False):
        nonlocal standalone_bytes,standalone_scopes,standalone_options
        identity=(path,kind,direct)
        if identity in native_contracts:return native_contracts[identity]
        if len(python_contracts)+len(native_contracts)>=MAX_STANDALONE_SCRIPTS:
            counts['standalone_source_limit']=1;return None
        try:size=(root/path[2:]).stat().st_size
        except OSError:return None
        if standalone_bytes+size>MAX_STANDALONE_SOURCE_BYTES:
            counts['standalone_source_limit']=1;return None
        standalone_bytes+=size
        if kind=="node":
            from docflags_node_parseargs import node_parseargs
            contract=node_parseargs(root,path,direct=direct)
        elif kind=="go":
            from docflags_go_flag import go_flag_contract
            contract=go_flag_contract(root,path)
        else:raise ValueError("unrecognized native parser")
        if contract:
            options=len(contract['options'])
            if standalone_scopes+1>MAX_STANDALONE_SCOPES or standalone_options+options>MAX_STANDALONE_OPTIONS:
                counts['standalone_source_limit']=1;contract=None
            else:standalone_scopes+=1;standalone_options+=options
        native_contracts[identity]=contract
        return contract
    rows={}
    status_counts=Counter()
    ignored=Counter()
    source_reports={};observer=None;resolver=None;exports=[];interpreter=None;project_tasks=None;node_bins={}
    if include_source:
        from docflags_source_catalog import analyze
        from docflags_command_detection import SourceCommandResolver,builtin_command_resolution,KIND_ROOTS,AZURE_BUILTIN_CHILDREN
        def extract(family,field,analyze_source):
            report,catalog=analyze_source(root);source_reports[field]=report;exports.append((family,report,catalog))
        extract("python","source_discovery",analyze)
        if (root/"package.json").exists() or (root/"package.json").is_symlink():
            from docflags_commander import analyze as analyze_js
            extract("commander","javascript_source_discovery",analyze_js)
            from docflags_yargs import has_yargs,analyze as analyze_yargs
            if has_yargs(root):extract("yargs","yargs_source_discovery",analyze_yargs)
        observer=SourceObservations([(family,report) for family,report,_ in exports])
        if (root/"go.mod").exists() or (root/"go.mod").is_symlink():
            from docflags_cobra import analyze as analyze_go
            extract("cobra","go_source_discovery",analyze_go)
        if (root/"Cargo.toml").exists() or (root/"Cargo.toml").is_symlink():
            from docflags_clap import analyze as analyze_rust
            extract("clap","rust_source_discovery",analyze_rust)
        if any((root/f).exists() or (root/f).is_symlink() for f in ("pom.xml","build.gradle","build.gradle.kts")) or (root/"src/main/java").is_dir():
            from docflags_picocli import analyze as analyze_java
            extract("picocli","java_source_discovery",analyze_java)
        if any(root.glob("*.csproj")):
            from docflags_dotnet import analyze as analyze_dotnet
            extract("dotnet","dotnet_source_discovery",analyze_dotnet)
        resolver=SourceCommandResolver(exports,plan.lengths,observer.ambiguous)
        if interpret:
            from docflags_command_interpretation import CommandInterpreter
            interpreter=CommandInterpreter(specs,plan,exports,resolver)
            if reference_report:
                from docflags_help_discovery import compare_reference_scope
                comparisons=[]
                for key,reference in found.items():
                    if key[0] in resolver.selected or key[0] not in resolver.by_root:continue
                    family,source_rows=resolver.by_root[key[0]]
                    if key in source_rows and family in interpreter.sources:
                        source_specs,_=interpreter.sources[family]
                        if key in source_specs:
                            comparisons.append(compare_reference_scope(key,reference,provenance[key],
                                source_specs[key],"static-project-source:"+family))
                reference_report["local_source_comparisons"]=comparisons
            from docflags_project_tasks import ProjectTasks
            project_tasks=ProjectTasks(root,safe_name)
            from docflags_node_parseargs import node_bin_targets
            node_bins=node_bin_targets(root,declarations)
    def used(name):
        return counts[name]+(budget or {}).get(name,0)
    for path in documents(root,exclusions,counts,execution_files=interpret,
                          repository_root=repository_root,boundaries=boundaries,budget=budget):
        if used("documents_read")>=MAX_FILES:
            counts["file_limit"]=1
            break
        try:
            real=workspace_path(root,path,file=True)
            size=real.stat().st_size
            if size>MAX_FILE_BYTES:
                counts["skipped_oversized"]+=1
                continue
            if used("bytes_read")+size>MAX_TOTAL_BYTES:
                counts["byte_limit"]=1
                break
            text=read_text(real,MAX_FILE_BYTES)
            if path.is_symlink():
                counts["skipped_symlinks"]+=1
                continue
            actual=len(text.encode("utf-8"))
            if used("bytes_read")+actual>MAX_TOTAL_BYTES:
                counts["byte_limit"]=1
                break
            counts["bytes_read"]+=actual
            counts["documents_read"]+=1
            relative=real.relative_to(root).as_posix()
            document_kind=format_for_path(real)
            # Docker/workflow execution directories and environments can differ
            # from the checked-out root. Keep exact selected catalog checks,
            # but do not bind relative scripts or repo-defined commands there.
            source_context=document_kind not in {'dockerfile','github-workflow'}
            counts['format:'+document_kind]+=1
            if document_kind=='github-workflow':
                import importlib.util
                if importlib.util.find_spec('yaml') is None:
                    if used('records')>=MAX_RECORDS:
                        counts['record_limit']=1
                        break
                    counts['records']+=1
                    ignored['workflow-parser-unavailable']+=1
                    if planner:planner.ignored('workflow-parser-unavailable',{"file":relative,"line":1})
                    continue
            from docflags_documents import terminal_output_candidates
            output_candidates=(terminal_output_candidates(text) if include_source and document_kind=='markdown' else {})
            doc_targets=Targets(relative) if target_selector else None
            # A local dependency path only has a project-root interpretation
            # in root-level documents without a prior unknown/cwd-changing step.
            local_scope=source_context and "/" not in relative
            for record in command_records(text,specs,shell_mode="structured",
                    document_format=document_kind,scan_plan=plan,prompted_fences=True,with_diagnostics=True,with_prefix_evidence=include_source,
                    target_events=doc_targets.record if doc_targets else None,fence_events=doc_targets.fence_event if doc_targets else None,
                    with_route_context=bool(doc_targets),detector_mode=interpret):
                line,words,key,reason=record[:4]
                opaque=not words and include_source and bool(record[4])
                if opaque:words=record[4]
                if used("records")>=MAX_RECORDS:
                    counts["record_limit"]=1
                    break
                counts["records"]+=1
                if line in output_candidates and key is None and reason != "abandoned-continuation":
                    # Even a strong presentation shape must not hide an
                    # executable known from any catalog or project source.
                    executable=str(words[0]) if words else ''
                    if not (executable in roots or executable in help_roots or executable in local or executable.startswith('./')
                            or (resolver is not None and executable in resolver.known_roots)):
                        ignored[output_candidates[line]]+=1
                        if planner:planner.ignored(output_candidates[line],{"file":relative,"line":line})
                        continue
                if not words:
                    local_scope=False
                    ignored[reason or "nonliteral-executable"]+=1
                    if planner:planner.ignored(reason or "nonliteral-executable",{"file":relative,"line":line})
                    continue
                # Explicit documentation targets and exact pinned package
                # invocations route through their own isolated catalog plan.
                # A non-resolvable declaration must never fall back silently.
                if doc_targets:
                    if opaque or str(words[0]) in {"cd","pushd","popd","chdir","source",".","eval","exec","command","builtin",
                                                 "export","unset","set","setenv","alias","unalias","hash","rehash"}:
                        local_scope=False
                    resolved_target=target_selector.resolve(words,doc_targets,record[5],line,opaque,local_scope)
                    if resolved_target is not None:
                        name,status,available=resolved_target["name"],resolved_target["status"],resolved_target["catalogs"]
                        location={"file":relative,"line":line}
                        before=snapshot(interpreter.counts)
                        interpreter.consume_document_target(resolved_target,line,location)
                        planner.record(name,status,location,available,before,interpreter.counts,opaque)
                        status_counts[status]+=1
                        target=resolved_target["target"]
                        source=target.get("source") or {}
                        group=(name,status,tuple(available),source.get("file"),source.get("line"),source.get("kind"),tuple(target["versions"]))
                        if group not in rows:
                            if len(rows)>=MAX_ROWS:
                                counts["unlisted_records"]+=1;continue
                            rows[group]={"name":name,"status":status,"catalogs":available,"occurrences":0,"locations":[],"version_target":target}
                        row=rows[group];row["occurrences"]+=1
                        if len(row["locations"])<MAX_SAMPLES and location not in row["locations"]:row["locations"].append(location)
                        if status=="document-target-capacity-limit":counts["target_catalog_limit"]=1
                        continue
                exe=str(words[0])
                special=(exe=="." and key==(".",)) or (include_source and (exe=="." or exe in {"<ambiguous-prompt>","<relative-template>"}))
                if observer and source_context and not opaque:observer.consume(words,{"file":relative,"line":line},plan.lengths)
                if not safe_name(exe) and not special:
                    if source_context and exe.startswith("./") and len(exe)<=260 and len(local_files)<MAX_ROWS:
                        if exe not in local_files:local_files[exe]=local_file(root,exe)
                    relative_candidate=exe.startswith("./") and 1<=len(exe[2:].split("/"))<=4 and all(safe_name(x) for x in exe[2:].split("/"))
                    if not local_files.get(exe,False) and not (include_source and relative_candidate):
                        ignored[reason or "nonliteral-executable"]+=1
                        if planner:planner.ignored(reason or "nonliteral-executable",{"file":relative,"line":line})
                        continue
                local_contract=None;local_definition=None;python_resolution=None;explicit_python=False
                script_path=exe;script_invocation=exe;script_words=words;explicit_shell=None;explicit_node=False;node_bin=None;explicit_go=False
                if interpreter is not None and source_context and not opaque and exe in {'python','python3'} and len(words)>=2:
                    token=str(words[1]);candidate=token if token.startswith('./') else './'+token
                    if len(candidate)<=260 and len(local_files)<MAX_ROWS and not token.startswith(('-', '/')) and candidate.endswith('.py'):
                        if candidate not in local_files:local_files[candidate]=local_file(root,candidate)
                        if local_files.get(candidate,False):
                            script_path=candidate;script_invocation=exe+' '+candidate;explicit_python=True
                            export=python_export(candidate,False)
                            if export:python_resolution=interpreter.standalone_python_resolution(export,words[2:],script_invocation)
                if interpreter is not None and source_context and not opaque and exe.startswith('./') and exe.endswith('.py') and local_files.get(exe,False):
                    export=python_export(exe,True)
                    if export:
                        explicit_python=True
                        python_resolution=interpreter.standalone_python_resolution(export,words[1:],exe)
                if interpreter is not None and source_context and not opaque and exe=='node' and len(words)>=2:
                    token=str(words[1]);candidate=token if token.startswith('./') else './'+token
                    if len(candidate)<=260 and len(local_files)<MAX_ROWS and not token.startswith(('-', '/')) and candidate.endswith(('.mjs','.cjs','.js')):
                        if candidate not in local_files:local_files[candidate]=local_file(root,candidate)
                        if local_files.get(candidate,False):
                            script_path=candidate;script_invocation='node '+candidate
                            script_words=[candidate,*words[2:]];explicit_node=True
                if interpreter is not None and source_context and not opaque and exe in node_bins and exe not in roots and exe not in resolver.by_root and exe not in resolver.ambiguous and exe not in RUNNERS|{'node','bash','sh','python','python3','go'}:
                    candidate=node_bins[exe]['path']
                    if len(local_files)<MAX_ROWS:
                        if candidate not in local_files:local_files[candidate]=local_file(root,candidate)
                        if local_files.get(candidate,False):script_path=candidate;node_bin=node_bins[exe]
                if interpreter is not None and source_context and not opaque and exe=='go' and len(words)>=3 and words[1]=='run':
                    from docflags_go_flag import go_source_target
                    target_identity=(str(words[2]),bool(len(words)>3 and str(words[3]).endswith(".go")))
                    if target_identity not in go_targets:
                        if len(go_targets)>=MAX_ROWS:
                            counts['standalone_source_limit']=1
                        else:go_targets[target_identity]=go_source_target(root,str(words[2]),words[3:])
                    selected_source=go_targets.get(target_identity)
                    if selected_source is not None and len(local_files)<MAX_ROWS:
                        candidate,invocation=selected_source
                        if candidate not in local_files:local_files[candidate]=local_file(root,candidate)
                        if local_files.get(candidate,False):
                            script_path=candidate;script_invocation=invocation
                            script_words=[candidate,*words[3:]];explicit_go=True
                if interpreter is not None and source_context and not opaque and exe in {'bash','sh'} and len(words)>=2:
                    token=str(words[1]);candidate=token if token.startswith('./') else './'+token
                    if len(candidate)<=260 and len(local_files)<MAX_ROWS and not token.startswith(('-', '/')):
                        if candidate not in local_files:local_files[candidate]=local_file(root,candidate)
                        if local_files.get(candidate,False):
                            script_path=candidate;script_invocation=exe+' '+candidate
                            script_words=[candidate,*words[2:]];explicit_shell=exe
                if interpreter is not None and source_context and not opaque and local_files.get(script_path,False):
                    cache_key=(script_path,"go" if explicit_go else "node" if explicit_node else "node-bin" if node_bin else explicit_shell)
                    if not explicit_python and cache_key not in local_contracts and len(local_contracts)<MAX_DECLARATIONS:
                        if explicit_go:
                            local_contracts[cache_key]=native_export(script_path,"go")
                        elif explicit_node or node_bin or (explicit_shell is None and script_path.endswith(('.mjs','.cjs','.js'))):
                            local_contracts[cache_key]=native_export(script_path,"node",not explicit_node)
                            # Extensions alone are not interpreters. A directly
                            # invoked file with a shell shebang may be named .js.
                            if local_contracts[cache_key] is None and not explicit_node and not node_bin:
                                from docflags_local_scripts import local_script_contract
                                local_contracts[cache_key]=local_script_contract(root,script_path)
                        else:
                            from docflags_local_scripts import local_script_contract
                            local_contracts[cache_key]=local_script_contract(root,script_path,explicit_shell)
                    local_contract=local_contracts.get(cache_key)
                    if node_bin and local_contract:
                        local_contract={**local_contract,"manifest":node_bin["manifest"]}
                    if local_contract is None and script_path not in local_definitions and len(local_definitions)<MAX_DECLARATIONS:
                        from docflags_local_scripts import describe_local_file
                        local_definitions[script_path]=describe_local_file(root,script_path)
                    local_definition=local_definitions.get(script_path)
                task=project_tasks.resolve(words) if project_tasks is not None and source_context and not opaque else None
                missing_task=project_tasks.missing(words) if project_tasks is not None and source_context and not opaque and task is None else None
                # Only expose a script argument if it exactly matches a
                # manifest-declared name in an explicit runner invocation.
                if special and exe=="." and key is None:name=".";status="shell-builtin-candidate";available=[]
                elif special and exe=="<relative-template>":name="./<template-command>";status="template-executable-unresolved";available=[]
                elif special and exe=="<ambiguous-prompt>":
                    candidate=words[1:];root_name=candidate[0];match=next((tuple(candidate[:n]) for n in lengths.get(root_name,()) if n<=len(candidate) and tuple(candidate[:n]) in prefixes),None)
                    name=" ".join(match) if match else root_name if safe_name(root_name) else "<command>";status="ambiguous-prompt-candidate";available=sorted(prefixes[match]) if match else []
                elif opaque:
                    match=next((tuple(words[:n]) for n in lengths.get(exe,()) if n<=len(words) and tuple(words[:n]) in prefixes),None);source_match=resolver.positive_prefix(words) if resolver and source_context else None
                    supplied_match=help_prefix(words) if not source_match and not (source_context and (exe in local or (resolver and exe in resolver.known_roots))) else None
                    if supplied_match:name=" ".join(supplied_match);status=help_status(supplied_match);available=[]
                    elif match:name=" ".join(match);status="opaque-arguments-known-prefix";available=sorted(prefixes[match])
                    elif source_match:name=" ".join(source_match);status="opaque-arguments-known-prefix";available=[]
                    else:name=exe if safe_name(exe) else "./<relative-command>";status="opaque-arguments-unresolved";available=[]
                elif exe.startswith("./") and (not source_context or not local_files.get(exe,False)):name="./<relative-command>";status="project-relative-command-unresolved";available=[]
                elif python_resolution is not None:
                    name=python_resolution['name'];status=python_resolution['status'];available=[]
                elif explicit_python and local_definition is not None:
                    name=script_invocation;status="project-local-file";available=[]
                elif (explicit_shell or explicit_node or node_bin or explicit_go) and local_contract is not None:
                    name=script_invocation;status="project-local-script-resolved";available=[]
                elif (explicit_shell or explicit_node or explicit_go) and local_definition is not None:
                    name=script_invocation;status="project-local-file";available=[]
                elif task is not None:
                    name=task["command"];status="project-task-declared";available=[]
                elif missing_task is not None:
                    name=missing_task["runner"];status="project-script-unresolved" if missing_task["family"]=="package-script" else "project-task-unresolved";available=[]
                elif source_context and exe in RUNNERS and len(words)>=3 and words[1] in {"run","run-script"} and words[2] in scripts:
                    name=f"{exe} {words[1]} {words[2]}"
                    status="project-script"
                    available=[]
                elif source_context and resolver is not None and exe in RUNNERS and len(words)>=3 and words[1] in {"run","run-script"} and safe_name(words[2],script=True) and any(x['file']=='package.json' and x['status']=='read' for x in sources):
                    name=f"{exe} {words[1]}";status="project-script-unresolved";available=[]
                elif resolver is not None and key is None and exe not in resolver.known_roots and (resolution:=builtin_command_resolution(words,selected_set)) is not None:
                    name,status=resolution;available=["azure-cli-2.94.1" if status=="catalog-subcommand-absent-built-in" else "kind-0.33.0"]
                elif source_context and interpreter is not None and (routed_resolution:=interpreter.resolve_routed(words)) is not None:
                    name,status=routed_resolution;available=[]
                elif source_context and resolver is not None and (resolved:=resolver.resolve(words)) is not None:
                    name,status=resolved;available=[]
                elif source_context and exe in local:
                    name=exe;status="project-cli"
                    available=[]
                elif local_contract is not None:
                    name=exe;status="project-local-script-resolved";available=[]
                elif source_context and local_files.get(exe,False):
                    name=exe;status="project-local-file"
                    available=[]
                elif (help_key:=help_prefix(words)) is not None:
                    name=" ".join(help_key);status=help_status(help_key);available=[]
                elif exe in help_roots:
                    name=exe;status="reference-scope-unresolved";available=[]
                elif key is not None:
                    name=" ".join(key);status="selected-catalog-prefix"
                    available=[specs.owners[key]]
                else:
                    # Exact known literal prefixes are safe to expose. A
                    # singleton root is not proof of a nested command.
                    match=next((tuple(words[:n]) for n in lengths.get(exe,())
                                if n<=len(words) and tuple(words[:n]) in prefixes),None)
                    if match and len(match)>1:
                        name=" ".join(match)
                        available=sorted(prefixes[match])
                        status=("known-prefix-other-catalog" if roots[exe]&selected_set and not prefixes[match]&selected_set
                                else "known-prefix-version-unresolved")
                    elif exe in lengths:
                        name=exe
                        available=sorted(roots[exe])
                        status="uncovered-in-selected-catalog" if roots[exe]&selected_set else "known-executable-unmatched"
                    else:
                        name=exe;status="uncovered-executable"
                        available=[]
                if interpreter is not None:
                    before=snapshot(interpreter.counts)
                    if python_resolution is not None:
                        interpreter.consume_standalone_python(python_resolution,line,{"file":relative,"line":line})
                    elif status=="project-task-declared":
                        interpreter.consume_project_task(task,words,line,{"file":relative,"line":line},project_tasks)
                    elif status=="project-local-script-resolved":
                        interpreter.consume_local_script(script_invocation,local_contract,script_words,line,{"file":relative,"line":line})
                    elif status=="project-local-file" and local_definition is not None:
                        interpreter.consume_local_file(script_invocation,local_definition)
                    elif status in {"supplied-help-prefix","repository-help-prefix","repository-completion-prefix","repository-cross-reference-prefix"}:
                        target=tuple(name.split())
                        interpreter.consume_supplied_help(target,help_specs,help_provenance,words,{"file":relative,"line":line},opaque)
                    else:interpreter.consume(name,status,words,key,line,{"file":relative,"line":line},opaque)
                    planner.record(name,status,{"file":relative,"line":line},available,before,interpreter.counts,opaque)
                status_counts[status]+=1
                group=(name,status,tuple(available))
                if group not in rows:
                    if len(rows)>=MAX_ROWS:
                        counts["unlisted_records"]+=1
                        continue
                    rows[group]={"name":name,"status":status,"catalogs":available,"occurrences":0,"locations":[]}
                    if status in {"source-subcommand-rejected","source-subcommand-missing"}:
                        from docflags_command_detection import MAX_CHILDREN
                        children=python_resolution['children'] if python_resolution is not None else resolver.expected_children(name)
                        rows[group]["expected_subcommands"]=children[:MAX_CHILDREN]
                        rows[group]["expected_subcommands_truncated"]=len(children)>MAX_CHILDREN
                    elif status=="catalog-subcommand-rejected":rows[group]["expected_subcommands"]=sorted(x for x in KIND_ROOTS if not x.startswith('_'))
                    elif status=="catalog-subcommand-absent-built-in":
                        rows[group]["expected_subcommands"]=list(AZURE_BUILTIN_CHILDREN[name])[:32]
                        rows[group]["expected_subcommands_truncated"]=len(AZURE_BUILTIN_CHILDREN[name])>32
                        rows[group]["scope_note"]="Absent from verified built-in group; external extensions are not evaluated."
                    elif missing_task is not None:rows[group]["project_task_evidence"]=missing_task
                row=rows[group];row["occurrences"]+=1
                location={"file":relative,"line":line}
                if len(row["locations"])<MAX_SAMPLES and location not in row["locations"]:
                    row["locations"].append(location)
            if doc_targets:
                counts["target_declarations"]+=doc_targets.count
                counts["target_malformed_directives"]+=doc_targets.malformed
                if doc_targets.count>MAX_DIRECTIVES:counts["target_directive_limit"]=1
            if counts["record_limit"]:
                break
        except (OSError,ValueError,RuntimeError):
            counts["skipped_unreadable"]+=1
    partial=any(counts[x] for x in ("traversal_limit","file_limit","byte_limit","record_limit","unlisted_records",
                                   "skipped_unreadable","skipped_oversized","standalone_source_limit","target_catalog_limit","target_directive_limit","target_malformed_directives"))
    partial = partial or any(row["status"]!="read" for row in sources+version_report["sources"])
    if project_tasks is not None:partial = partial or any(row["status"]!="read" for row in project_tasks.sources)
    report={"schema":SCHEMA,"definition":DEFINITION,"partial":partial,
            "selected_presets":selected,"blocked_families":blocked,"version_suggestions":version_report,
            "project_declarations":declarations,"manifest_sources":sources,
            "summary":dict(sorted(counts.items())),"status_counts":dict(sorted(status_counts.items())),
            "ignored_reasons":dict(sorted(ignored.items())),
            "commands":sorted(rows.values(),key=lambda x:(-x["occurrences"],x["name"],x["status"]))}
    if supplied_specs:
        report["supplied_help_catalog"]={"commands":len(supplied_specs),"option_spellings":sum(map(len,supplied_specs.values())),
                                         "validation":"positive-evidence-only"}
    if reference_report and (reference_report["summary"].get("candidate_files") or reference_report["partial"]):
        report["repository_help_discovery"]=reference_report
        if reference_report["partial"]:report["partial"]=True
    if include_source:
        report.update(source_reports)
        report["source_observations"]=observer.report()
    if interpreter is not None:
        report["interpretation"]=interpreter.report()
        report["project_task_sources"]=project_tasks.sources
        report["project_task_inventory"]=project_tasks.inventory()
        report["resolution_plan"]=planner.report(report)
    if budget is not None:
        budget.update({name:counts[name] for name in ("visited_entries","documents_read","bytes_read","records")})
    return report


def _project_marker(path, names):
    """Verify case aliases in the actual directory without following links."""
    name=path.name
    if name in PROJECT_MARKERS or name.endswith(".csproj"):return True
    variants=MARKER_VARIANTS.get(name.casefold(),())
    if name.casefold().endswith(".csproj"):
        variants=(name[:-7]+".csproj",)
    for candidate in variants:
        if candidate in names:continue
        try:
            target=(path.parent/candidate).lstat()
        except FileNotFoundError:
            continue
        if not os.path.samestat(path.lstat(),target):
            raise ValueError("ambiguous project marker")
        return True
    return False


def project_roots(root, exclusions):
    """Enumerate manifest boundaries before resolving any scoped commands."""
    roots={root:[]}
    stack=[root]
    visited=0
    stops=set()
    while stack:
        folder=stack.pop()
        try:
            with os.scandir(folder) as iterator:
                entries=[]
                for entry in iterator:
                    visited+=1
                    if visited>MAX_ENTRIES:
                        return roots,{"traversal-limit"}
                    entries.append(entry)
            markers=[]
            names={entry.name for entry in entries}
            for entry in sorted(entries,key=lambda e:e.name,reverse=True):
                path=Path(entry.path)
                relative=path.relative_to(root).as_posix()
                try:
                    safe_path_text(relative)
                    marker=_project_marker(path,names)
                    if marker and (entry.is_file(follow_symlinks=False) or entry.is_symlink()):
                        markers.append(entry.name)
                    elif entry.is_dir(follow_symlinks=False) and not excluded(relative,entry.name,exclusions) and not entry.name.startswith(".") and entry.name not in PROJECT_IGNORED:
                        stack.append(path)
                except (OSError,ValueError):
                    stops.add("unreadable-entry")
            if markers:
                roots[folder]=sorted(markers)
                if len(roots)>MAX_PROJECTS:
                    return roots,{"project-limit"}
        except OSError:
            stops.add("unreadable-directory")
    return roots,stops


def detection_exit(report):
    details=report['interpretation']
    if details['summary'].get('findings',0):return 1
    counts=report['status_counts']
    if any(counts.get(name,0) for name in ('source-subcommand-rejected','source-subcommand-missing','catalog-subcommand-rejected')):return 1
    safe_end={"scanned-to-parser-end","explicit-end-of-options","early-exit-option","early-parser-exit"}
    if any(name.startswith("parser:") and name.split(":",1)[1] not in safe_end for name in details['summary']):return 2
    if details['truncated'] or any(details['summary'].get(k,0) for k in ('argument-routing-unresolved','definition-unresolved','arguments-opaque','project-task-argument-unresolved')):return 2
    resolved={'source-command-resolved','selected-catalog-prefix','catalog-command-resolved','project-task-declared','project-local-script-resolved','document-version-resolved','literal-invocation-version-resolved','locked-local-invocation-resolved','locked-manager-invocation-resolved'}
    if report['partial'] or report['ignored_reasons'] or not counts or any(name not in resolved for name in counts):return 2
    return 0


def discover_projects(root, *, presets=(), exclusions=(), include_source=True, interpret=True, help_catalog=None, auto_help=True):
    """Explicit local-project context: each document uses its nearest manifest directory.

    Reports retain project-relative provenance and never combine identically
    named command definitions or conflicting version selections across projects.
    """
    root=Path(root)
    if root.is_symlink():raise ValueError("root must not be a symlink")
    root=root.resolve(strict=True)
    if not root.is_dir() or len(exclusions)>128 or len(presets)>32:raise ValueError("invalid root or selection")
    roots,stops=project_roots(root,exclusions)
    result={"schema":"docflags-project-discovery/v1",
            "context_assumption":"Documents are evaluated from the nearest marked project directory, not an inferred shell working directory. Relative evidence paths are relative to project_root.",
            "projects":[],"partial":bool(stops),"stop_reasons":sorted(stops),
            "summary":{},"status_counts":{},"exit_code":2 if stops else 0}
    # If traversal did not finish, unknown additional boundaries could lead
    # to checking a child's documents using its parent's command contracts.
    if stops:
        result["summary"]["identified_projects"]=len(roots)
        if interpret:
            result["resolution_plan_input_blockers"]=[{"reason":"project-boundaries-unresolved",
                "required_evidence":["complete-project-inventory"],"next_step":"Narrow the scan or resolve unreadable project directories before selecting a working directory.",
                "stop_reasons":sorted(stops)}]
        return result
    budget=Counter();status=Counter();encoded_bytes=0;exit_codes=[];has_records=False
    for folder,markers in sorted(roots.items(),key=lambda item:item[0].relative_to(root).as_posix()):
        if any(budget[k]>=limit for k,limit in (("visited_entries",MAX_ENTRIES),("documents_read",MAX_FILES),("bytes_read",MAX_TOTAL_BYTES),("records",MAX_RECORDS))):
            result["stop_reasons"].append("aggregate-input-limit");result["partial"]=True;break
        boundaries=frozenset(p for p in roots if p!=folder and p.is_relative_to(folder))
        report=discover(folder,presets=presets,exclusions=exclusions,include_source=include_source,
                        interpret=interpret,repository_root=root,boundaries=boundaries,budget=budget,help_catalog=help_catalog,auto_help=auto_help)
        row={"project_root":folder.relative_to(root).as_posix(),"markers":markers,"report":report}
        encoded_bytes+=len(json.dumps(row,ensure_ascii=True,separators=(',',':')).encode())
        if encoded_bytes>MAX_PROJECT_REPORT_BYTES:
            result["stop_reasons"].append("aggregate-report-limit");result["partial"]=True;break
        result["projects"].append(row)
        status.update(report["status_counts"])
        if report["partial"]:result["partial"]=True
        if interpret and (report["summary"].get("records",0) or report["partial"]):
            has_records |= bool(report["summary"].get("records",0))
            exit_codes.append(detection_exit(report))
    result["summary"]={**dict(budget),"identified_projects":len(roots),"scanned_projects":len(result["projects"])}
    result["status_counts"]=dict(sorted(status.items()))
    if interpret:
        diagnostics=Counter()
        for project in result["projects"]:
            diagnostics.update(project["report"]["resolution_plan"]["summary"])
        result["resolution_plan_summary"]=dict(sorted(diagnostics.items()))
        if result["stop_reasons"]:
            result["resolution_plan_input_blockers"]=[{"reason":"aggregate-project-input-incomplete",
                "required_evidence":["complete-bounded-project-scan"],"next_step":"Scan fewer projects or narrow the document inputs.",
                "stop_reasons":result["stop_reasons"]}]
    if 1 in exit_codes:result["exit_code"]=1
    elif result["partial"] or 2 in exit_codes or not has_records:result["exit_code"]=2
    return result


def main(argv, *, detect=False):
    parser=argparse.ArgumentParser(prog="docflags detect-commands" if detect else "docflags discover",description=DEFINITION)
    parser.add_argument("--root",type=Path,default=Path("."))
    parser.add_argument("--preset",action="append",choices=sorted(PRESETS),default=[])
    parser.add_argument("--no-auto-help",action="store_true",help="disable automatic local help, manual and completion discovery")
    parser.add_argument("--help-catalog",type=Path,help="explicit hash-pinned help manifest inside root; positive evidence only, never executed")
    parser.add_argument("--exclude",action="append",default=[],metavar="GLOB")
    parser.add_argument("--all-projects",action="store_true",help="discover separate project roots and assume each document runs from its nearest marked project directory")
    parser.add_argument("--source-options",action="store_true",help="also extract static Python, Go, JavaScript, Rust, Java and .NET CLI declarations")
    parser.add_argument("--interpret",action="store_true",help="also define resolved commands and check their arguments against verified schemas")
    parser.add_argument("--format",choices=("text","json"),default="text")
    args=parser.parse_args(argv)
    try:
        scan=discover_projects if args.all_projects else discover
        help_catalog=None
        if args.help_catalog:
            from docflags_catalog import detector_help_catalog
            help_catalog=detector_help_catalog(args.root,args.help_catalog)
        report=scan(args.root,presets=args.preset,exclusions=args.exclude,include_source=detect or args.source_options,interpret=detect or args.interpret,help_catalog=help_catalog,auto_help=not args.no_auto_help)
    except (OSError,ValueError,RuntimeError):
        print("docflags discover: invalid root, supplied help manifest or overlapping catalog selection",file=sys.stderr)
        return 2
    if args.all_projects:
        if args.format=="json":print(json.dumps(report,indent=2))
        else:
            print(report["context_assumption"])
            for project in report["projects"]:
                scoped=project["report"]
                print(f"Project: {project['project_root']} ({', '.join(project['markers']) or 'repository root'})")
                for row in scoped["commands"]:
                    print(f"  {row['occurrences']:>5}  {row['name']}  [{row['status']}]")
                for finding in scoped.get("interpretation",{}).get("findings",[]):
                    print(f"  {finding['file']}:{finding['line']} {finding['command']} {finding['flag']} [{finding['kind']}]")
                for observation in [x for field in ("supplied_help_observations","repository_help_observations","repository_completion_observations","repository_cross_reference_observations") for x in scoped.get("interpretation",{}).get(field,[])]:
                    print(f"  {observation['file']}:{observation['line']} {observation['command']} {observation['flag']} [{observation['status']}; reference evidence only]")
                if "resolution_plan" in scoped:
                    for group in scoped["resolution_plan"]["groups"][:20]:
                        print(f"  Missing evidence ({group['occurrences']}): {group['command'] or 'unresolved input'} [{group['reason']}] {group['next_step']}")
                    for blocker in scoped["resolution_plan"]["input_blockers"]:print(f"  Input blocker [{blocker['reason']}]: {blocker['next_step']}")
                    if len(scoped["resolution_plan"]["groups"])>20 or scoped["resolution_plan"]["truncated"]:print("  More missing evidence groups or truncation in JSON output.")
                if scoped["partial"]:print("  Partial inventory.")
            print(f"Scanned projects: {len(report['projects'])}; records: {report['summary'].get('records',0)}")
            for blocker in report.get("resolution_plan_input_blockers",[]):print(f"Input blocker [{blocker['reason']}]: {blocker['next_step']}")
            if report["partial"]:print("Partial inventory: inspect skipped inputs and limits in JSON output.")
        return report["exit_code"] if detect else 0
    if args.format=="json":
        print(json.dumps(report,indent=2))
    else:
        print(DEFINITION)
        print("Selected catalogs: "+(", ".join(report["selected_presets"]) or "none"))
        if "repository_help_discovery" in report:print(f"Repository help: {report['repository_help_discovery']['recognized_scopes']} command scopes (positive evidence only)")
        if "supplied_help_catalog" in report:print(f"Supplied help: {report['supplied_help_catalog']['commands']} command scopes (positive evidence only)")
        for row in report["commands"]:
            print(f"{row['occurrences']:>5}  {row['name']}  [{row['status']}]"
                  + (" — "+", ".join(row["catalogs"]) if row["catalogs"] else ""))
            if detect and row.get("expected_subcommands"):print("       Expected: "+", ".join(row["expected_subcommands"])+(" (truncated)" if row.get("expected_subcommands_truncated") else ""))
            if detect and row.get("project_task_evidence"):print("       Not in root task inventory; known tasks: "+", ".join(row["project_task_evidence"]["known_tasks"]))
            if detect and row["status"] not in {"source-command-resolved","selected-catalog-prefix","catalog-command-resolved"}:
                print("       Locations: "+", ".join(f"{loc['file']}:{loc['line']}" for loc in row["locations"]))
        print("Project declarations:")
        for row in report["project_declarations"]:
            print(f"  {row['name']} [{row['kind']}, {row['file']}]")
        print(f"Documents read: {report['summary'].get('documents_read',0)}; records: {report['summary'].get('records',0)}")
        if "source_observations" in report:
            observed=report["source_observations"]["summary"]
            print(f"Source evidence only: {observed.get('observed_option_occurrences',0)} leading option occurrences; {observed.get('records_with_observation',0)} records. Not runtime validation.")
        if "source_discovery" in report:
            ss=report["source_discovery"]["summary"]
            print(f"Static Python source: {ss['entrypoints']} entrypoints, {ss['option_spellings']} literal spellings, {ss['exportable_prefixes']} exportable prefixes.")
        if "go_source_discovery" in report:
            ss=report["go_source_discovery"]["summary"]
            print(f"Static Go source: {ss['commands']} declarations, {ss['option_spellings']} literal spellings, {ss['exportable_prefixes']} exportable prefixes.")
            factories=report["go_source_discovery"].get("factory_discovery",{}).get("summary")
            if factories:
                print(f"Cobra factory evidence: {factories['factories']} functions, {factories['links']} links, {factories['option_spellings']} literal spellings.")
        if "javascript_source_discovery" in report:
            ss=report["javascript_source_discovery"]["summary"]
            print(f"Static JavaScript source: {ss['entrypoints']} entrypoints, {ss['option_spellings']} literal spellings, {ss['exportable_prefixes']} exportable prefixes.")
        if "rust_source_discovery" in report:
            ss=report["rust_source_discovery"]["summary"]
            print(f"Static Rust source: {ss['declarations']} declarations, {ss['option_spellings']} literal spellings, {ss['exportable_prefixes']} exportable prefixes.")
            builder=report["rust_source_discovery"].get("builder_discovery",{}).get("summary")
            if builder:
                print(f"Clap Builder evidence: {builder['command_constructors']} command constructors, {builder['argument_constructors']} argument constructors, {builder['option_spellings']} literal spellings.")
        if "java_source_discovery" in report:
            ss=report["java_source_discovery"]["summary"]
            print(f"Static Java source: {ss['declarations']} declarations, {ss['option_spellings']} literal spellings, {ss['exportable_prefixes']} exportable prefixes.")
        if "yargs_source_discovery" in report:
            ss=report["yargs_source_discovery"]["summary"]
            print(f"Static Yargs source: {ss['scopes']} scopes, {ss['option_spellings']} literal spellings, {ss['exportable_prefixes']} exportable prefixes.")
        if "dotnet_source_discovery" in report:
            ss=report["dotnet_source_discovery"]["summary"]
            print(f"Static .NET source: {ss['command_constructors']} commands, {ss['option_spellings']} literal spellings, {ss['exportable_prefixes']} exportable prefixes.")
        if report["partial"]:
            print("Partial inventory: inspect skipped inputs and limits in JSON output.")
    if detect or args.interpret:
        details=report['interpretation']
        if args.format!='json':
            print("Definitions: "+str(len(details['definitions']))+"; argument checks attempted: "+str(details['summary'].get('argument-check-attempted',0)))
            for observation in [x for field in ("supplied_help_observations","repository_help_observations","repository_completion_observations","repository_cross_reference_observations") for x in details.get(field,[])]:
                print(f"  {observation['file']}:{observation['line']} {observation['command']} {observation['flag']} [{observation['status']}; reference evidence only]")
            for f in details['findings']:
                print(f"  {f['file']}:{f['line']} {f['command']} {f['flag']} [{f['kind']}]")
            missing=report["resolution_plan"]
            for group in missing["groups"][:20]:
                print(f"Missing evidence ({group['occurrences']}): {group['command'] or 'unresolved input'} [{group['reason']}] {group['next_step']}")
            for blocker in missing["input_blockers"]:print(f"Input blocker [{blocker['reason']}]: {blocker['next_step']}")
            if len(missing["groups"])>20 or missing["truncated"]:print("More missing evidence groups or truncation in JSON output.")
        if detect:return detection_exit(report)
    return 0

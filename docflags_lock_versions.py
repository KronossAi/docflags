"""Conservative, static lockfile evidence for known CLI packages.

A direct locked dependency is not necessarily the executable in a user's PATH.
Do not promote lockfile evidence to a selected catalog or follow registry URLs.
"""
import re

NPM_BIN = {"npm":"npm", "pnpm":"pnpm"}
# Independently observed registry package bin metadata for catalogled versions.
# Other versions still supply lock context, not a local executable binding.
NPM_LOCAL_BINS = {
    ("npm","12.2.3"):"bin/npm-cli.js",
    ("pnpm","11.25.0"):"bin/pnpm.mjs",
    ("pnpm","12.30.1"):"pnpm",
}
PYPI_CLI = {"pip", "uv", "ansible-core", "awscli", "azure-cli"}
NUMBER = r"(?:0|[1-9][0-9]{0,5})"
NPM_VERSION = re.compile(rf"{NUMBER}\.{NUMBER}\.{NUMBER}\Z")
PY_VERSION = re.compile(rf"{NUMBER}\.{NUMBER}(?:\.{NUMBER})?\Z")
PY_TERM = re.compile(rf"(==|>=|<=|>|<|~=|!=)({NUMBER}\.{NUMBER}(?:\.{NUMBER})?)\Z")
PY_NAME = re.compile(r"([A-Za-z0-9][A-Za-z0-9_.-]*)(.*)\Z")


def numeric(value):
    return tuple(int(x) for x in value.split("."))


def compare(op, actual, bound):
    return {"==":actual==bound, "!=":actual!=bound, ">":actual>bound,
            "<":actual<bound, ">=":actual>=bound, "<=":actual<=bound}[op]


def npm_matches(spec, version):
    """Only simple exact, caret and tilde stable semver requests."""
    if not isinstance(spec,str) or not NPM_VERSION.fullmatch(version):
        return False
    prefix=spec[:1] if spec[:1] in ("^","~") else ""
    target=spec[1:] if prefix else spec
    if not NPM_VERSION.fullmatch(target):
        return False
    actual=numeric(version);lo=numeric(target)
    if not prefix:return actual==lo
    if prefix=="~":hi=(lo[0],lo[1]+1,0)
    elif lo[0]:hi=(lo[0]+1,0,0)
    elif lo[1]:hi=(0,lo[1]+1,0)
    else:hi=(0,0,lo[2]+1)
    return lo<=actual<hi


def canonical_name(value):
    return re.sub(r"[-_.]+","-",value).lower() if isinstance(value,str) else None


def py_terms(spec):
    """Bounded PEP 440 subset; reject wildcards, URLs, markers and extras."""
    if not isinstance(spec,str) or len(spec)>160:return None
    if not spec.strip():return ()
    parts=[x.strip() for x in spec.split(",")]
    if len(parts)>8:return None
    parsed=[]
    for part in parts:
        match=PY_TERM.fullmatch(part)
        if not match:return None
        parsed.append((match[1],match[2]))
    return tuple(sorted(parsed))


def py_matches(terms, version):
    if terms is None or not PY_VERSION.fullmatch(version):return False
    def pad(v):return (*numeric(v), *((0,)*(3-len(numeric(v)))))
    actual=pad(version)
    for op,bound in terms:
        lo=pad(bound)
        if op=="~=":
            hi=(lo[0]+1,0,0) if len(numeric(bound))==2 else (lo[0],lo[1]+1,0)
            if not lo<=actual<hi:return False
        elif not compare(op,actual,lo):return False
    return True


def npm_local_bin_is_unique(packages, family, binary):
    """Prove a single expected root node_modules bin claimant in the lock."""
    claims=[]
    for path,entry in packages.items():
        if not re.fullmatch(r"node_modules/(?:@[^/]+/)?[^/]+",path):continue
        if not isinstance(entry,dict) or entry.get("link"):return False
        bins=entry.get("bin",{})
        if isinstance(bins,str):
            # A string-form bin can derive its name from an aliased package.
            # Without the explicit mapping the root shim is not unique proof.
            return False
        elif isinstance(bins,dict):
            if binary in bins:claims.append(path)
        else:return False
    return claims==["node_modules/"+family]


def npm_evidence(lock, manifest, file):
    from docflags_suggest import evidence
    if type(lock.get("lockfileVersion")) is not int or lock["lockfileVersion"] not in (2,3):
        raise ValueError("unsupported npm lock schema")
    packages=lock.get("packages")
    if not isinstance(packages,dict) or not isinstance(packages.get(""),dict):
        raise ValueError("missing root package")
    root=packages[""]
    if not manifest:return []
    for key in ("name","version"):
        if key in manifest and root.get(key)!=manifest[key]:return []
    if manifest.get("workspaces") or manifest.get("overrides"):return []
    result=[]
    for family,binary in NPM_BIN.items():
        # A development dependency is useful context, but never a global CLI proof.
        choices=[]
        for field in ("dependencies","devDependencies","optionalDependencies","peerDependencies"):
            dependencies=manifest.get(field,{})
            if not isinstance(dependencies,dict):return []
            if family in dependencies:choices.append((field,dependencies[family]))
        if len(choices)!=1 or choices[0][0] not in ("dependencies","devDependencies"):continue
        field,spec=choices[0]
        locked=root.get(field,{})
        if not isinstance(locked,dict) or locked.get(family)!=spec:continue
        entry=packages.get("node_modules/"+family)
        if not isinstance(entry,dict) or entry.get("name",family)!=family:continue
        if any(entry.get(k) for k in ("link","inBundle","optional","peer","os","cpu")):continue
        version=entry.get("version")
        if not isinstance(version,str) or not npm_matches(spec,version):continue
        # Reject aliases, file paths, git links, mirrors and substituted artifacts.
        expected=f"https://registry.npmjs.org/{family}/-/{family}-{version}.tgz"
        bins=entry.get("bin")
        if (entry.get("resolved")!=expected or not isinstance(bins,dict)
                or not isinstance(bins.get(binary),str) or not bins[binary]
                or not isinstance(entry.get("integrity"),str)
                or not re.fullmatch(r"sha(?:256|384|512)-[A-Za-z0-9+/=]{32,100}",entry["integrity"])):
            continue
        row=evidence(family,version,file,"root."+field,"lockfile-candidate")
        pm=manifest.get("packageManager")
        dev=manifest.get("devEngines",{})
        dev_manager=dev.get("packageManager") if isinstance(dev,dict) else None
        manager_compatible=(pm is None or isinstance(pm,str) and pm.startswith("npm@"))
        manager_compatible=manager_compatible and (dev_manager is None or isinstance(dev_manager,dict) and dev_manager.get("name")=="npm")
        if (manager_compatible and NPM_LOCAL_BINS.get((family,version))==bins[binary]
                and npm_local_bin_is_unique(packages,family,binary)):
            row["local_executable"]="node_modules/.bin/"+binary
        result.append(row)
    return result


def uv_evidence(lock, manifest, file):
    from docflags_suggest import evidence
    if type(lock.get("version")) is not int or lock["version"]!=1:
        raise ValueError("unsupported uv lock schema")
    if "revision" in lock and (type(lock["revision"]) is not int or lock["revision"] not in (1,2,3,4,5)):
        raise ValueError("unsupported uv lock revision")
    packages=lock.get("package")
    if not isinstance(packages,list) or not all(isinstance(p,dict) for p in packages):
        raise ValueError("invalid package list")
    if not manifest:return []
    project=manifest.get("project")
    if not isinstance(project,dict) or not isinstance(project.get("name"),str) or not isinstance(project.get("version"),str):
        return []
    if project.get("dynamic"):return []
    if "requires-python" in project:
        required=py_terms(project["requires-python"])
        if required is None or required!=py_terms(lock.get("requires-python")):return []
    tools=manifest.get("tool",{})
    uv=tools.get("uv",{}) if isinstance(tools,dict) else {}
    if not isinstance(uv,dict) or any(k in uv for k in ("sources","override-dependencies","constraint-dependencies","workspace","conflicts","index")):return []
    if lock.get("conflicts") or lock.get("manifest"):return []
    name=canonical_name(project["name"])
    roots=[p for p in packages if p.get("source") in ({"editable":"."},{"virtual":"."})]
    if len(roots)!=1 or canonical_name(roots[0].get("name"))!=name or roots[0].get("version")!=project["version"]:return []
    root=roots[0]
    deps=project.get("dependencies",[])
    if not isinstance(deps,list) or not all(isinstance(x,str) for x in deps):return []
    metadata=root.get("metadata",{})
    requires=metadata.get("requires-dist",[]) if isinstance(metadata,dict) else []
    links=root.get("dependencies",[])
    if not all(isinstance(x,list) and all(isinstance(y,dict) for y in x) for x in (requires,links)):return []
    declared={}
    for dep in deps:
        m=PY_NAME.fullmatch(dep.strip())
        if not m:continue
        family=canonical_name(m[1])
        if family in PYPI_CLI:declared.setdefault(family,[]).append(py_terms(m[2]))
    result=[]
    for family,terms in sorted(declared.items()):
        if len(terms)!=1 or terms[0] is None:continue
        req=[x for x in requires if canonical_name(x.get("name"))==family]
        link=[x for x in links if canonical_name(x.get("name"))==family]
        if len(req)!=1 or len(link)!=1:continue
        if set(req[0])-{"name","specifier"} or py_terms(req[0].get("specifier",""))!=terms[0]:continue
        if set(link[0])-{"name","version","source"}:continue
        candidates=[p for p in packages if canonical_name(p.get("name"))==family]
        if len(candidates)!=1:continue
        p=candidates[0];version=p.get("version")
        canonical={"registry":"https://pypi.org/simple"}
        if p.get("source")!=canonical or p.get("resolution-markers") or not isinstance(version,str):continue
        if link[0].get("version",version)!=version or link[0].get("source",canonical)!=canonical:continue
        if not py_matches(terms[0],version):continue
        row=evidence(family,version,file,"root.dependencies","lockfile-candidate")
        # A virtual project with exactly one locked dependency cannot have
        # another declared package supplying the same console executable.
        # This is expected project environment evidence, not PATH attestation.
        known={"uv":{"0.13.15","0.14.0"},"pip":{"25.3","26.3","26.3.1"}}
        if (row["version"] in known.get(family,set()) and root.get("source")=={"virtual":"."}
                and len(packages)==2 and len(deps)==1 and len(links)==1 and len(requires)==1
                and not project.get("optional-dependencies")
                and not manifest.get("dependency-groups") and not root.get("dev-dependencies")
                and not any(k in uv for k in ("dev-dependencies","default-groups","no-sync","managed","package"))):
            row.update(local_wrapper="uv-run-locked",wrapper_executable=family)
        if row["version"]:result.append(row)
    return result


# pnpm 9 and modern Yarn lockfiles are data-only YAML. PyYAML is optional,
# as it is for workflow analysis. BaseLoader retains scalar spellings.
JS_LOCK_PACKAGES={"npm":("npm","npm"),"pnpm":("pnpm","pnpm"),"@yarnpkg/cli-dist":("yarn","yarn")}
YAML_EVENTS=160000
YAML_DEPTH=32
SRI=re.compile(r"sha(?:256|384|512)-[A-Za-z0-9+/=]{32,100}\Z")
YARN_CHECKSUM=re.compile(r"[A-Za-z0-9]{1,16}/[0-9a-f]{64,128}\Z")


def yaml_documents(text, max_docs):
    try:
        import yaml
    except ImportError:
        raise RuntimeError("optional YAML reader unavailable") from None
    depth=docs=0
    try:
        for i,event in enumerate(yaml.parse(text,Loader=yaml.BaseLoader)):
            if (i>=YAML_EVENTS or isinstance(event,yaml.events.AliasEvent)
                    or getattr(event,"anchor",None) is not None or getattr(event,"tag",None) is not None):
                raise ValueError("ambiguous or excessive YAML")
            if isinstance(event,yaml.events.DocumentStartEvent):
                docs+=1
                if docs>max_docs or event.version or event.tags:raise ValueError("unsupported YAML documents")
            if isinstance(event,(yaml.events.MappingStartEvent,yaml.events.SequenceStartEvent)):
                depth+=1
                if depth>YAML_DEPTH:raise ValueError("YAML depth limit")
            elif isinstance(event,(yaml.events.MappingEndEvent,yaml.events.SequenceEndEvent)):
                depth-=1
            elif isinstance(event,yaml.events.ScalarEvent) and len(event.value)>65536:
                raise ValueError("YAML scalar limit")
        def visit(node):
            if isinstance(node,yaml.nodes.MappingNode):
                result={}
                for k,v in node.value:
                    if not isinstance(k,yaml.nodes.ScalarNode) or k.value=="<<" or k.value in result:
                        raise ValueError("ambiguous YAML mapping")
                    result[k.value]=visit(v)
                return result
            if isinstance(node,yaml.nodes.SequenceNode):return [visit(x) for x in node.value]
            if isinstance(node,yaml.nodes.ScalarNode):return node.value
            raise ValueError("invalid YAML node")
        result=[visit(x) for x in yaml.compose_all(text,Loader=yaml.BaseLoader)]
    except yaml.YAMLError:
        raise ValueError("invalid YAML") from None
    if not result or not all(isinstance(x,dict) for x in result):raise ValueError("invalid lockfile document")
    return result


def direct_js(manifest, package):
    choices=[]
    for field in ("dependencies","devDependencies","optionalDependencies","peerDependencies"):
        deps=manifest.get(field,{})
        if not isinstance(deps,dict):return None
        if package in deps:choices.append((field,deps[package]))
    if len(choices)!=1 or choices[0][0] not in ("dependencies","devDependencies"):return None
    return choices[0]


def pnpm_entry(doc, package, request):
    if not isinstance(request,dict) or set(request)!={"specifier","version"}:return None
    version=request.get("version")
    if not isinstance(version,str) or not npm_matches(request.get("specifier"),version):return None
    packages=doc.get("packages",{});snapshots=doc.get("snapshots",{})
    if not isinstance(packages,dict) or not isinstance(snapshots,dict):return None
    key=f"{package}@{version}"
    entry=packages.get(key);snapshot=snapshots.get(key)
    if not isinstance(entry,dict) or not isinstance(snapshot,dict):return None
    if entry.get("hasBin")!="true" or any(k in entry for k in ("os","cpu","libc","peerDependencies")):return None
    if snapshot.get("optional")=="true":return None
    resolution=entry.get("resolution")
    # Default registry resolutions have an integrity field without a tarball URL.
    # An overriding URL, git/dir source or substituted revision is not equivalent
    # to the published catalog. Do not fetch or authenticate the integrity value.
    if not isinstance(resolution,dict) or set(resolution)!={"integrity"}:return None
    integrity=resolution.get("integrity")
    return version if isinstance(integrity,str) and SRI.fullmatch(integrity) else None


def pnpm_root(doc):
    importers=doc.get("importers",{})
    if not isinstance(importers,dict) or not isinstance(importers.get("."),dict):
        raise ValueError("missing root importer")
    return importers["."]


def pnpm_direct_bin_unique(doc,root,manifest,package):
    """The root importer must agree on every direct package and bin claimant.

    pnpm lock entries record hasBin, not individual bin names. Abstain if
    another direct package exposes any bin, or has an unresolved identity.
    """
    if set(doc.get("importers",{}))!={"."} or manifest.get("peerDependencies"):return False
    packages=doc.get("packages",{})
    if not isinstance(packages,dict):return False
    observed=set()
    for field in ("dependencies","devDependencies","optionalDependencies"):
        expected=manifest.get(field,{})
        resolved=root.get(field,{})
        if not isinstance(expected,dict) or not isinstance(resolved,dict) or set(expected)!=set(resolved):return False
        for name,value in resolved.items():
            if name in observed or not isinstance(value,dict) or value.get("specifier")!=expected[name]:return False
            observed.add(name)
            version=value.get("version")
            if not isinstance(version,str) or not NPM_VERSION.fullmatch(version):return False
            target=packages.get(name+"@"+version)
            if not isinstance(target,dict):return False
            if name!=package and target.get("hasBin","false")!="false":return False
    return package in observed


def pnpm_evidence(text, manifest, file):
    from docflags_suggest import evidence,manager_version
    docs=yaml_documents(text,2)
    if any(d.get("lockfileVersion")!="9.0" for d in docs):raise ValueError("unsupported pnpm lock schema")
    project=docs[-1];root=pnpm_root(project)
    if "packageManagerDependencies" in root or "configDependencies" in root:
        raise ValueError("expected project dependency document")
    if not manifest:return []
    if manifest.get("overrides") or manifest.get("pnpm") or manifest.get("resolutions"):return []
    if any(project.get(k) for k in ("overrides","patchedDependencies")):return []
    result=[]
    for package,(family,_) in JS_LOCK_PACKAGES.items():
        direct=direct_js(manifest,package)
        if not direct:continue
        field,spec=direct
        deps=root.get(field,{})
        if not isinstance(deps,dict):continue
        categories=("dependencies","devDependencies","optionalDependencies","peerDependencies")
        if any(other!=field and isinstance(root.get(other),dict) and package in root[other]
               for other in categories):continue
        request=deps.get(package)
        if not isinstance(request,dict) or request.get("specifier")!=spec:continue
        version=pnpm_entry(project,package,request)
        if version:
            row=evidence(family,version,file,"root."+field,"lockfile-candidate")
            if ((package,version) in NPM_LOCAL_BINS and pnpm_direct_bin_unique(project,root,manifest,package)
                    and (len(docs)==1 or not pnpm_root(docs[0]).get("configDependencies"))):
                row.update(local_wrapper="pnpm-exec",wrapper_executable=family)
            result.append(row)
    if len(docs)==2:
        boot=docs[0];boot_root=pnpm_root(boot)
        if set(boot_root)-{"configDependencies","packageManagerDependencies"}:
            raise ValueError("invalid bootstrap importer")
        # A boot graph may describe pnpm itself, separately from a local
        # pnpm dependency. Only matching literal manager declarations count.
        managers=boot_root.get("packageManagerDependencies",{})
        if not isinstance(managers,dict):raise ValueError("invalid bootstrap manager")
        specs=[]
        pm=manifest.get("packageManager")
        if pm is not None:
            if not isinstance(pm,str) or not pm.startswith("pnpm@"):return result
            specs.append(manager_version(pm[5:]))
        dev=manifest.get("devEngines",{})
        if isinstance(dev,dict) and "packageManager" in dev:
            manager=dev["packageManager"]
            if not isinstance(manager,dict) or manager.get("name")!="pnpm":return result
            specs.append(manager_version(manager.get("version")))
        request=managers.get("pnpm")
        if specs and all(isinstance(x,str) and x==specs[0] for x in specs) and isinstance(request,dict) and request.get("specifier")==specs[0]:
            version=pnpm_entry(boot,"pnpm",request)
            if version:result.append(evidence("pnpm",version,file,"boot.packageManagerDependencies","lockfile-manager-candidate"))
    return result


def yarn_evidence(text,manifest,file):
    from docflags_suggest import evidence
    if "# yarn lockfile v1" in text.splitlines()[:8]:
        return classic_yarn_evidence(text,manifest,file)
    lock=yaml_documents(text,1)[0]
    meta=lock.get("__metadata")
    if not isinstance(meta,dict) or meta.get("version") not in {"8","10"}:
        raise ValueError("unsupported modern Yarn lock schema")
    if not manifest or manifest.get("resolutions") or manifest.get("workspaces"):return []
    name=manifest.get("name")
    if not isinstance(name,str) or not name:return []
    rootkey=name+"@workspace:."
    root=lock.get(rootkey)
    if not isinstance(root,dict) or root.get("resolution")!=rootkey or root.get("linkType")!="soft":return []
    deps=root.get("dependencies",{})
    if not isinstance(deps,dict):return []
    result=[]
    for package,(family,binary) in JS_LOCK_PACKAGES.items():
        direct=direct_js(manifest,package)
        if not direct:continue
        field,spec=direct
        if not isinstance(spec,str):continue
        spec=spec[4:] if spec.startswith("npm:") else spec
        if deps.get(package)!="npm:"+spec:continue
        descriptor=package+"@npm:"+spec
        entries=[v for k,v in lock.items() if descriptor in k.split(", ")]
        if len(entries)!=1 or not isinstance(entries[0],dict):continue
        entry=entries[0];version=entry.get("version")
        if not isinstance(version,str) or not npm_matches(spec,version):continue
        if (entry.get("resolution")!=package+"@npm:"+version or entry.get("languageName")!="node"
                or entry.get("linkType")!="hard" or any(k in entry for k in ("conditions","peerDependencies"))):continue
        bins=entry.get("bin");checksum=entry.get("checksum")
        if not isinstance(bins,dict) or not isinstance(bins.get(binary),str) or not bins[binary]:continue
        if not isinstance(checksum,str) or not YARN_CHECKSUM.fullmatch(checksum):continue
        result.append(evidence(family,version,file,"root."+field,"lockfile-candidate"))
    return result


def classic_yarn_entries(text):
    """Read generated Yarn v1 lock syntax without a YAML or shell evaluator."""
    import shlex
    if "# yarn lockfile v1" not in text.splitlines()[:8]:
        raise ValueError("unrecognized Yarn Classic header")
    entries={};current=None
    for i,raw in enumerate(text.splitlines()):
        if i>=100000 or len(raw)>65536:raise ValueError("classic lock limit")
        if not raw.strip() or raw.lstrip().startswith("#"):continue
        if raw.startswith("\t"):raise ValueError("invalid indentation")
        if not raw.startswith(" "):
            if not raw.endswith(":"):raise ValueError("invalid classic descriptor")
            lexer=shlex.shlex(raw[:-1],posix=True,punctuation_chars=",")
            lexer.whitespace_split=True;lexer.commenters=""
            group=list(lexer)
            if not group or len(group)>255 or len(group)%2!=1 or any(x!="," for x in group[1::2]):
                raise ValueError("invalid descriptor group")
            current={}
            for descriptor in group[::2]:
                if not descriptor or descriptor in entries:raise ValueError("duplicate descriptor")
                entries[descriptor]=current
            continue
        if current is None:raise ValueError("unattached classic field")
        indent=len(raw)-len(raw.lstrip(" "))
        if indent==2:
            line=raw[2:]
            if line.endswith(":"):
                field=line[:-1]
                if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*",field) or field in current:raise ValueError("duplicate field")
                current[field]=None
            else:
                tokens=shlex.split(line,comments=False,posix=True)
                if len(tokens)!=2 or tokens[0] in current:raise ValueError("ambiguous classic field")
                current[tokens[0]]=tokens[1]
        elif indent<4 or indent%2:
            raise ValueError("invalid classic indentation")
        # Nested dependency tables do not establish direct project dependency
        # identity. Only exact top-level descriptor metadata is consumed.
    return entries


def classic_yarn_evidence(text,manifest,file):
    from docflags_suggest import evidence
    entries=classic_yarn_entries(text)
    if not manifest or manifest.get("resolutions") or manifest.get("workspaces"):return []
    result=[]
    for package,(family,_) in JS_LOCK_PACKAGES.items():
        direct=direct_js(manifest,package)
        if not direct:continue
        field,spec=direct
        if not isinstance(spec,str):continue
        entry=entries.get(package+"@"+spec)
        if not isinstance(entry,dict):continue
        version=entry.get("version")
        if not isinstance(version,str) or not npm_matches(spec,version):continue
        tarball=package.rsplit("/",1)[-1]+"-"+version+".tgz"
        resolved=entry.get("resolved")
        if not isinstance(resolved,str):continue
        url,sep,digest=resolved.partition("#")
        expected={f"https://{host}/{package}/-/{tarball}" for host in ("registry.npmjs.org","registry.yarnpkg.com")}
        if url not in expected or sep and not re.fullmatch(r"[0-9a-f]{40}",digest):continue
        integrity=entry.get("integrity")
        if not isinstance(integrity,str) or not SRI.fullmatch(integrity):continue
        result.append(evidence(family,version,file,"manifest."+field,"lockfile-candidate"))
    return result

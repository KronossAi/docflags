"""Conservative, static lockfile evidence for known CLI packages.

A direct locked dependency is not necessarily the executable in a user's PATH.
Do not promote lockfile evidence to a selected catalog or follow registry URLs.
"""
import re

NPM_BIN = {"npm":"npm", "pnpm":"pnpm"}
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
        result.append(evidence(family,version,file,"root."+field,"lockfile-candidate"))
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
        if row["version"]:result.append(row)
    return result

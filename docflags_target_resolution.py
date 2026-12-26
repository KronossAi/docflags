"""Resolve explicit documented versions without merging incompatible catalogs."""
from docflags_version_targets import resolve_record_target, family_of, PINNED_PACKAGE_PRESETS
from docflags_suggest import EXACT_PRESETS
from docflags_onboarding import merge_presets
from docflags_presets import load_preset

MAX_TARGET_CATALOGS = 8
MAX_TARGET_COMMANDS = 16000
MAX_TARGET_OPTIONS = 500000


class DetectorTargets:
    def __init__(self,prefixes,lengths,roots,explicit_presets,version_report=None,root=None):
        self.prefixes,self.lengths,self.roots=prefixes,lengths,roots
        self.explicit={family_of(p):p for p in explicit_presets}
        self.cache={};self.commands=0;self.options=0
        self.version_report=version_report or {}
        self.lock_groups={row["family"]:row for row in self.version_report.get("tools",[])}
        self.lock_sources={row["file"]:row["status"] for row in self.version_report.get("sources",[])}
        def present(name):
            p=root/name if root is not None else None
            return p is not None and (p.exists() or p.is_symlink())
        # Do not interpret arbitrary package manager settings, hooks or workspace
        # config. Their presence makes the simple expected-path binding opaque.
        self.pnpm_external_config=any(present(x) for x in (".npmrc","pnpm-workspace.yaml",".pnpmfile.cjs",".pnpmfile.js",".pnpmfile.mjs","pnpmfile.cjs"))
        self.uv_external_config=present("uv.toml")

    def prepare(self,preset):
        from docflags import compile_scan
        if preset in self.cache:return self.cache[preset]
        if len(self.cache)>=MAX_TARGET_CATALOGS:return None
        specs=merge_presets([preset],load_preset)
        command_count=len(specs);option_count=sum(map(len,specs.values()))
        if self.commands+command_count>MAX_TARGET_COMMANDS or self.options+option_count>MAX_TARGET_OPTIONS:
            return None
        self.commands+=command_count;self.options+=option_count
        self.cache[preset]=(specs,compile_scan(specs,"structured"))
        return self.cache[preset]

    def local_target(self,raw,targets,context,line,local_scope):
        if not raw:return None
        token=str(raw[0])
        path=token[2:] if token.startswith("./") else token
        if path not in {"node_modules/.bin/npm","node_modules/.bin/pnpm"}:return None
        family=path.rsplit("/",1)[-1]
        downstream=[family,*raw[1:]]
        row=self.lock_groups.get(family,{})
        versions=row.get("locked_versions",[])
        bindings=[x for x in row.get("evidence",[]) if x.get("local_executable")==path]
        files=sorted({x["file"] for x in bindings})
        source={"kind":"locked-local-invocation","file":targets.file,"line":line,
                "lockfiles":files,"executable":path,"scope":"expected-project-root-shim",
                "runtime_verified":False}
        state={"status":"unresolved-local-lock-target","versions":versions,"preset":None,"source":source}
        # Do not use global manager versions as if they were local dependencies.
        # Any competing lockfile or unreadable npm lock makes the shim ambiguous.
        npm_locks={f for f in ("package-lock.json","npm-shrinkwrap.json") if f in self.lock_sources}
        other_locks={f for f in ("pnpm-lock.yaml","yarn.lock") if f in self.lock_sources}
        if (len(versions)>1 or len({x["version"] for x in bindings})>1
                or other_locks or any(self.lock_sources[f]!="read" for f in npm_locks)):
            state["status"]="conflicting-local-lock-target"
        elif (not local_scope or not context.get("literal_local_lock_path") or
              context.get("language") not in {"bash","sh","shell","zsh","console","shell-session",""}):
            state["status"]="unsupported-local-lock-context"
        elif bindings and len(versions)==1 and npm_locks==set(files):
            version=versions[0]
            preset=PINNED_PACKAGE_PRESETS.get((family,version))
            if preset:state.update(status="exact-local-lock-target",preset=preset)
            elif version in EXACT_PRESETS[family]:state["status"]="unverified-package-binary"
            else:state["status"]="target-catalog-unavailable"
        declared=targets.state(family)
        if declared["status"]!="no-document-target":
            state["document_source"]=declared["source"]
            if (state["status"]!="exact-local-lock-target" or declared["versions"]!=versions
                    or declared["status"]!="exact-document-target"):
                state["status"]="conflicting-local-lock-target";state["preset"]=None
        return [family],state,downstream

    def managed_target(self,raw,targets,context,line,local_scope):
        if len(raw)<3:return None
        manager=None;index=0;exact_sync=False
        if tuple(raw[:2])==("pnpm","exec"):
            manager="pnpm-exec";index=2
        elif tuple(raw[:2])==("uv","run"):
            manager="uv-run-locked";index=2;flags=[]
            while index<len(raw) and raw[index] in {"--locked","--exact"} and len(flags)<2:
                flags.append(raw[index]);index+=1
            if "--locked" not in flags or len(set(flags))!=len(flags):return None
            exact_sync="--exact" in flags
        else:return None
        if index<len(raw) and raw[index]=="--":index+=1
        if index>=len(raw):return None
        family=str(raw[index]);allowed={"npm","pnpm"} if manager=="pnpm-exec" else {"uv","pip"}
        if family not in allowed:return None
        downstream=[family,*raw[index+1:]]
        row=self.lock_groups.get(family,{})
        versions=row.get("locked_versions",[])
        bindings=[x for x in row.get("evidence",[]) if x.get("local_wrapper")==manager and x.get("wrapper_executable")==family]
        files=sorted({x["file"] for x in bindings})
        source={"kind":"locked-manager-invocation","file":targets.file,"line":line,"lockfiles":files,
                "manager":manager,"executable":family,"scope":"expected-project-managed-environment","runtime_verified":False}
        if manager=="uv-run-locked":source["exact_sync"]=exact_sync
        state={"status":"unresolved-managed-lock-target","versions":versions,"preset":None,"source":source}
        permitted=(local_scope and context.get("literal_locked_wrapper")
                   and context.get("language") in {"bash","sh","shell","zsh","console","shell-session",""})
        conflict=len(versions)>1 or len({x["version"] for x in bindings})>1
        wrapper_verified=True
        if manager=="pnpm-exec":
            manager_row=self.lock_groups.get("pnpm",{})
            manager_preset=manager_row.get("suggested_preset")
            if not manager_preset and manager_row.get("status")=="lockfile-manager-resolved-candidate" and len(manager_row.get("locked_manager_presets",[]))==1:
                manager_preset=manager_row["locked_manager_presets"][0]
            manager_declared=any(x.get("file")=="package.json" and x.get("field") in {"packageManager","devEngines.packageManager"}
                                 for x in manager_row.get("evidence",[]))
            wrapper_verified=manager_declared and manager_preset in {"pnpm-11.25.0","pnpm-12.30.1"} and not manager_row.get("lockfile_manager_version_mismatch")
            if wrapper_verified:source["manager_preset"]=manager_preset
            if self.explicit.get("pnpm") and self.explicit["pnpm"]!=manager_preset:conflict=True
            permitted=permitted and not self.pnpm_external_config
            conflict=conflict or any(f in self.lock_sources for f in ("package-lock.json","npm-shrinkwrap.json","yarn.lock"))
            # A local pnpm may self-switch to the packageManager version; do
            # not assume a differing inner pnpm release is the one executed.
            if family=="pnpm" and versions and manager_preset!="pnpm-"+versions[0]:conflict=True
            wrapper_verified=wrapper_verified and self.lock_sources.get("pnpm-lock.yaml")=="read"
        else:
            permitted=permitted and not self.uv_external_config
            wrapper_verified=self.lock_sources.get("uv.lock")=="read"
        if conflict:state["status"]="conflicting-managed-lock-target"
        elif not permitted:state["status"]="unsupported-managed-lock-context"
        elif wrapper_verified and bindings and len(versions)==1:
            version=versions[0]
            preset=(PINNED_PACKAGE_PRESETS.get((family,version)) if manager=="pnpm-exec"
                    else EXACT_PRESETS.get(family,{}).get(version))
            if preset:state.update(status="exact-managed-lock-target",preset=preset)
            else:state["status"]="target-catalog-unavailable"
        declared=targets.state(family)
        if declared["status"]!="no-document-target":
            state["document_source"]=declared["source"]
            if (state["status"]!="exact-managed-lock-target" or declared["versions"]!=versions
                    or declared["status"]!="exact-document-target"):
                state["status"]="conflicting-managed-lock-target";state["preset"]=None
        return [family],state,downstream

    def resolve(self,words,targets,context,line,opaque=False,local_scope=False):
        from docflags import route_for_language,ContractWords,SHELL
        from docflags_discovery import safe_name
        raw=context.get("words") or words
        local=self.local_target(raw,targets,context,line,local_scope)
        if local is None:local=self.managed_target(raw,targets,context,line,local_scope)
        families,target,downstream=local if local is not None else resolve_record_target(raw,targets,self.prefixes,self.lengths,self.roots,line)
        if not families or target is None:return None
        # A family ambiguity without any declared target remains the ordinary
        # detector's responsibility. A declaration must never silently fall
        # back to a different global or source-derived version.
        state=target["status"]
        if state=="no-document-target":return None
        if state=="ambiguous-command-family":
            active=[targets.state(family) for family in families if targets.state(family)["status"]!="no-document-target"]
            if not active:return None
            if len(active)==1:
                target=active[0];state=target["status"]
            else:
                target={**target,"source":{"kind":"ambiguous-document-target","file":targets.file,"line":line}}
        preset=target.get("preset")
        root=str(downstream[0]) if downstream else ""
        if not safe_name(root):return None
        prefix=next((tuple(downstream[:n]) for n in self.lengths.get(root,()) if n<=len(downstream)
                     and tuple(downstream[:n]) in self.prefixes),None)
        name=" ".join(prefix) if prefix else root
        candidate=sorted(self.prefixes.get(prefix or (root,),self.roots.get(root,())))[:16]
        result={"name":name,"status":"document-target-unresolved","catalogs":[preset] if preset else candidate,
                "target":target,"scope":None,"words":None}
        if state in {"conflicting-document-targets","conflicting-invocation-target","ambiguous-command-family","conflicting-local-lock-target","conflicting-managed-lock-target"}:
            result["status"]="document-target-conflict";return result
        if state in {"target-catalog-unavailable","unverified-package-binary"}:
            result["status"]="document-target-unavailable";return result
        if state in {"unsupported-local-lock-context","unsupported-managed-lock-context"}:
            result["status"]="document-target-unsupported-context";return result
        if not preset or state not in {"exact-document-target","exact-invocation-target","exact-local-lock-target","exact-managed-lock-target"}:return result
        explicit=self.explicit.get(family_of(preset))
        if explicit and explicit!=preset:
            result["status"]="document-target-conflict";result["target"]={**target,"explicit_preset":explicit}
            return result
        if opaque or context.get("recovered_for_plan") or "language" not in context:
            result["status"]="document-target-unsupported-context";return result
        prepared=self.prepare(preset)
        if prepared is None:
            result["status"]="document-target-capacity-limit";return result
        specs,plan=prepared
        routed,key=route_for_language(downstream,plan,context["language"],structured=True)
        if key is None:
            result["status"]="document-target-catalog-unmatched";return result
        if context["language"] in SHELL and hasattr(specs.get(key),"enum_contract"):
            routed=ContractWords(routed,downstream)
        result.update(name=" ".join(key),status={"exact-document-target":"document-version-resolved","exact-invocation-target":"literal-invocation-version-resolved",
                              "exact-local-lock-target":"locked-local-invocation-resolved","exact-managed-lock-target":"locked-manager-invocation-resolved"}[state],
                      scope=(specs,plan,key,preset,None),words=routed)
        return result

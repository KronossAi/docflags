"""Resolve explicit documented versions without merging incompatible catalogs."""
from docflags_version_targets import resolve_record_target, family_of
from docflags_onboarding import merge_presets
from docflags_presets import load_preset

MAX_TARGET_CATALOGS = 8
MAX_TARGET_COMMANDS = 16000
MAX_TARGET_OPTIONS = 500000


class DetectorTargets:
    def __init__(self,prefixes,lengths,roots,explicit_presets):
        self.prefixes,self.lengths,self.roots=prefixes,lengths,roots
        self.explicit={family_of(p):p for p in explicit_presets}
        self.cache={};self.commands=0;self.options=0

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

    def resolve(self,words,targets,context,line,opaque=False):
        from docflags import route_for_language,ContractWords,SHELL
        from docflags_discovery import safe_name
        raw=context.get("words") or words
        families,target,downstream=resolve_record_target(raw,targets,self.prefixes,self.lengths,self.roots,line)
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
        if state in {"conflicting-document-targets","conflicting-invocation-target","ambiguous-command-family"}:
            result["status"]="document-target-conflict";return result
        if state in {"target-catalog-unavailable","unverified-package-binary"}:
            result["status"]="document-target-unavailable";return result
        if not preset or state not in {"exact-document-target","exact-invocation-target"}:return result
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
        result.update(name=" ".join(key),status="document-version-resolved" if state=="exact-document-target" else "literal-invocation-version-resolved",
                      scope=(specs,plan,key,preset,None),words=routed)
        return result

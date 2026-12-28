"""Bounded guidance about missing evidence, not execution instructions."""
from collections import Counter

MAX_GROUPS = 256
MAX_LOCATIONS = 3
MAX_CATALOGS = 16
SAFE_END = {"scanned-to-parser-end", "explicit-end-of-options", "early-exit-option", "early-parser-exit"}
RESOLVED = {"source-command-resolved", "selected-catalog-prefix", "catalog-command-resolved",
            "project-task-declared", "project-local-script-resolved","document-version-resolved","literal-invocation-version-resolved","locked-local-invocation-resolved","locked-manager-invocation-resolved"}
REJECTED = {"source-subcommand-rejected","source-subcommand-missing","catalog-subcommand-rejected"}
WATCH = {"findings","command-rejected","argument-routing-unresolved","definition-unresolved",
         "arguments-opaque","project-task-argument-unresolved",
         "repository-cross-reference:conflicting-observations",
         *{prefix+":spelling-not-observed" for prefix in ("repository-cross-reference","repository-help","repository-completion","supplied-help")}}

# Proof requirements are stable IDs and intentionally do not contain runnable
# commands, raw source snippets, or option argument values.
ACTIONS = {
    "unknown-executable": (["executable-identity","exact-tool-version","reviewed-cli-definition"],
        "Identify the executable and exact version; provide its reviewed CLI declaration or captured official help. Do not execute an unknown command."),
    "version-unverified": (["exact-tool-version","matching-catalog"],
        "Establish the exact version for this invocation, then select only its matching catalog."),
    "version-conflict": (["project-version-scope","exact-tool-version"],
        "Resolve conflicting or mismatched version declarations and identify the intended project scope before choosing a catalog."),
    "catalog-selection-needed": (["confirm-declared-version-scope","matching-catalog"],
        "A matching catalog is available for a declared version. Confirm that declaration applies here and select its exact catalog."),
    "version-catalog-missing": (["version-specific-help","version-specific-parser-definition"],
        "Supply reviewed help or a parser definition for the declared version; another version is not a substitute."),
    "command-scope-missing": (["exact-command-prefix","version-specific-parser-definition"],
        "Provide the exact missing command or subcommand contract for the selected version."),
    "extension-unresolved": (["installed-extension-inventory","extension-cli-definition"],
        "Establish whether an installed extension defines this command and provide its matching interface."),
    "source-identity-ambiguous": (["entrypoint-binding","project-version-scope"],
        "Identify the unique entrypoint, project directory and implementation for the invocation."),
    "source-contract-unresolved": (["entrypoint-binding","static-parser-definition"],
        "Provide a closed, supported parser declaration for the actual entrypoint or reviewed external help."),
    "relative-executable-unresolved": (["working-directory","relative-source-file","interpreter-dialect"],
        "Identify the intended working directory, relative executable file and interpreter; do not run it to discover unknown behavior."),
    "project-task-contract-missing": (["task-manifest","literal-wrapper-target"],
        "Identify the task in its local package or task manifest and the exact command and argument forwarding it declares."),
    "command-inventory-only": (["argument-parser-definition"],
        "The command inventory does not establish argument acceptance; provide its exact parser definition."),
    "reference-only": (["exact-tool-version","verified-parser-contract"],
        "The reference documents or suggests spellings only; bind it to an exact version and a verified parser contract before rejecting unlisted arguments."),
    "reference-command-scope": (["exact-command-prefix","exact-tool-version","version-specific-help"],
        "A reference exists for the executable but not this exact scope; supply the matching command help or parser declaration."),
    "reference-spelling-unobserved": (["exact-option-declaration","exact-tool-version"],
        "The spelling was not observed in the available references. Obtain its exact version-specific declaration before treating the absence as an error."),
    "reference-conflict": (["reference-version-binding","authoritative-alias-or-value-contract"],
        "Resolve the conflicting option observations against the actual version and authoritative alias or value declaration."),
    "opaque-arguments": (["literal-safe-example","argument-boundaries"],
        "Provide an equivalent literal example with non-sensitive sample values and known argument boundaries instead of resolving or executing expansions."),
    "ambiguous-command-routing": (["exact-command-prefix","routing-contract"],
        "Identify the exact subcommand and option routing before checking its arguments."),
    "template-or-prompt": (["documentation-intent","literal-executable-example"],
        "Distinguish executable examples from usage templates or terminal output, and supply a literal example if checking is intended."),
    "incomplete-command": (["complete-logical-command"],
        "Complete the continuation, here-string or block comment in the same code block."),
    "shell-dialect-unverified": (["shell-dialect","shell-version"],
        "Identify the actual shell dialect and its version or builtin contract."),
    "positional-payload-boundary": (["payload-boundary","downstream-parser-contract"],
        "The proven parser scope ended at a positional payload. Supply the downstream contract only if that payload also needs validation."),
    "terminal-value-unresolved": (["literal-safe-example","option-value-arity"],
        "Supply a complete example using a non-sensitive literal value and the documented argument arity."),
    "option-abbreviation-unresolved": (["exact-option-spelling","abbreviation-contract"],
        "Use the documented full spelling, or establish the exact parser's abbreviation rules."),
    "conditional-option-unverified": (["activation-context","conditional-option-contract"],
        "Establish the platform, mode, version, or feature condition under which this option is available."),
    "value-semantics-unverified": (["option-value-domain","parser-version-context"],
        "Provide the option's exact type, allowed values and version or architecture constraints."),
    "parser-contract-incomplete": (["exact-parser-semantics"],
        "Provide the missing parser behavior for this scope; the current evidence does not justify a full validity claim."),
    "workflow-parser-unavailable": (["workflow-parser"],
        "Use the supported workflow parser dependency in the analysis environment; no repository workflow needs to be run."),
    "unsupported-shell-shape": (["literal-safe-example","shell-dialect"],
        "Use an equivalent supported literal example or establish the shell semantics without executing the original snippet."),
    "input-incomplete": (["complete-bounded-input"],
        "Narrow the scan or supply the skipped files and required metadata so the evidence set is complete."),
    "no-eligible-records": (["executable-documentation"],
        "Provide a supported documentation block containing literal executable examples."),
}

REFERENCE_STATUSES = {"supplied-help-prefix","repository-help-prefix","repository-completion-prefix","repository-cross-reference-prefix"}
VERSION_STATUSES = {"known-prefix-version-unresolved","known-executable-unmatched","known-prefix-other-catalog"}
SOURCE_STATUSES = {"source-command-unresolved","project-cli","project-local-file","project-script"}
REASON_BY_STATUS = {
    "uncovered-executable":"unknown-executable",
    "uncovered-in-selected-catalog":"command-scope-missing",
    "document-target-conflict":"version-conflict",
    "document-target-unavailable":"version-catalog-missing",
    "document-target-unresolved":"version-unverified",
    "document-target-catalog-unmatched":"command-scope-missing",
    "document-target-unsupported-context":"opaque-arguments",
    "document-target-capacity-limit":"input-incomplete",
    "reference-scope-unresolved":"reference-command-scope",
    "catalog-subcommand-absent-built-in":"extension-unresolved",
    "source-command-ambiguous":"source-identity-ambiguous",
    "project-relative-command-unresolved":"relative-executable-unresolved",
    "project-script-unresolved":"project-task-contract-missing",
    "project-task-unresolved":"project-task-contract-missing",
    "catalog-command-resolved":"command-inventory-only",
    "source-subcommand-unresolved":"ambiguous-command-routing",
    "opaque-arguments-known-prefix":"opaque-arguments",
    "opaque-arguments-unresolved":"opaque-arguments",
    "ambiguous-prompt-candidate":"template-or-prompt",
    "template-executable-unresolved":"template-or-prompt",
    "shell-builtin-candidate":"shell-dialect-unverified",
}
PARSER_REASONS = {
    "opaque-argument":"opaque-arguments",
    "positional-payload-boundary":"positional-payload-boundary",
    "missing-terminal-value":"terminal-value-unresolved",
    "abbreviated-option":"option-abbreviation-unresolved",
    "conditional-option-unverified":"conditional-option-unverified",
    "unverified-option-value":"value-semantics-unverified",
    "early-parser-ambiguity":"ambiguous-command-routing",
    "delegated-or-dynamic-option-unresolved":"ambiguous-command-routing",
    "unresolved-usage-option":"template-or-prompt",
    "unresolved-short-option":"parser-contract-incomplete",
    "contract-abstained":"parser-contract-incomplete",
}
PRESENTATION = {"introduced-config-output-candidate","completion-output-candidate","table-output-candidate","version-output-candidate"}
IGNORED = {
    "abandoned-continuation":"incomplete-command",
    "unclosed-powershell-data":"incomplete-command",
    "workflow-parser-unavailable":"workflow-parser-unavailable",
    "unresolved-expansion":"opaque-arguments",
    "unsupported-glob-or-tilde-marker":"opaque-arguments",
    "opaque-executable":"opaque-arguments",
    "ambiguous-prompt":"template-or-prompt",
    "not-supported-usage-template":"template-or-prompt",
    "nonliteral-executable":"unknown-executable",
}


def snapshot(counts):
    return {k:v for k,v in counts.items() if k in WATCH or k.startswith("parser:")}


class ResolutionPlanner:
    def __init__(self,version_report):
        self.groups={}
        self.totals=Counter()
        self.blocked=Counter()
        self.truncated=False
        self.versions={}
        for row in version_report.get("tools",[]):
            for preset in row.get("available_presets",[]):
                self.versions[preset]=row
        self.presentation={}

    def version_reason(self,catalogs):
        rows=[self.versions[x] for x in catalogs if x in self.versions]
        if any(x.get("status")=="conflicting-versions" or x.get("configured_version_mismatch") for x in rows):
            return "version-conflict"
        if any(x.get("status")=="catalog-unavailable" for x in rows):
            return "version-catalog-missing"
        if any(x.get("suggested_preset") in catalogs for x in rows):
            return "catalog-selection-needed"
        return "version-unverified"

    def add(self,command,reason,status,location,catalogs,states=()):
        key=(command,reason)
        self.blocked[reason]+=1
        if key not in self.groups:
            if len(self.groups)>=MAX_GROUPS:
                self.truncated=True;return
            proof,next_step=ACTIONS[reason]
            self.groups[key]={"command":command,"reason":reason,"occurrences":0,"locations":[],
                              "statuses":set(),"parser_states":set(),"catalog_candidates":set(),
                              "required_evidence":proof,"next_step":next_step}
        row=self.groups[key]
        row["occurrences"]+=1
        if len(row["locations"])<MAX_LOCATIONS and location not in row["locations"]:row["locations"].append(location)
        row["statuses"].add(status)
        row["parser_states"].update(states)
        row["catalog_candidates"].update(catalogs[:MAX_CATALOGS])

    def record(self,command,status,location,catalogs,before,counts,opaque=False):
        self.totals["interpreted_records"]+=1
        delta={key:value-before.get(key,0) for key,value in counts.items()
               if (key in WATCH or key.startswith("parser:")) and value>before.get(key,0)}
        states={key.split(":",1)[1] for key in delta if key.startswith("parser:")}
        finding=bool(delta.get("findings") or delta.get("command-rejected") or status in REJECTED)
        if finding:self.totals["proven_issue_records"]+=1
        reasons=set()
        if status in REJECTED:
            return
        if status in REFERENCE_STATUSES:reasons.add("reference-only")
        elif status in VERSION_STATUSES:reasons.add(self.version_reason(catalogs))
        elif status in SOURCE_STATUSES:reasons.add("source-contract-unresolved")
        elif status in REASON_BY_STATUS:reasons.add(REASON_BY_STATUS[status])
        elif status not in RESOLVED:reasons.add("parser-contract-incomplete")
        if opaque or delta.get("arguments-opaque"):reasons.add("opaque-arguments")
        if delta.get("argument-routing-unresolved"):reasons.add("ambiguous-command-routing")
        if delta.get("project-task-argument-unresolved"):reasons.add("project-task-contract-missing")
        if delta.get("definition-unresolved") and not reasons:reasons.add("parser-contract-incomplete")
        if delta.get("repository-cross-reference:conflicting-observations"):reasons.add("reference-conflict")
        if any(key.endswith(":spelling-not-observed") for key in delta):reasons.add("reference-spelling-unobserved")
        # A proven parser error already has a finding. Do not disguise it
        # as missing proof, but retain separately evidenced blockers.
        for state in states-SAFE_END:
            if state in PARSER_REASONS:reasons.add(PARSER_REASONS[state])
            elif not finding:reasons.add("parser-contract-incomplete")
        if reasons:
            self.totals["unresolved_records"]+=1
            if finding:self.totals["unresolved_records_with_proven_issue"]+=1
            for reason in sorted(reasons):self.add(command,reason,status,location,catalogs,states)
        elif not finding:
            self.totals["records_without_resolution_blocker"]+=1

    def ignored(self,reason,location):
        self.totals["ignored_records"]+=1
        if reason in PRESENTATION:
            self.totals["presentation_records"]+=1
            row=self.presentation.setdefault(reason,{"reason":reason,"occurrences":0,"locations":[]})
            row["occurrences"]+=1
            if len(row["locations"])<MAX_LOCATIONS:row["locations"].append(location)
            return
        self.totals["unresolved_ignored_records"]+=1
        self.add(None,IGNORED.get(reason,"unsupported-shell-shape"),reason,location,())

    def report(self,report):
        blockers=[]
        if report["partial"]:
            proof,step=ACTIONS["input-incomplete"]
            blockers.append({"reason":"input-incomplete","required_evidence":proof,"next_step":step,
                             "scan_indicators":{k:v for k,v in report["summary"].items() if v and (
                                 k.endswith("_limit") or k in {"skipped_unreadable","skipped_oversized","unlisted_records","target_malformed_directives"})},
                             "unreadable_manifest_count":sum(row.get("status")!="read" for row in
                                 report.get("manifest_sources",[])+report.get("version_suggestions",{}).get("sources",[])+report.get("project_task_sources",[])),
                             "reference_enumeration_partial":bool(report.get("repository_help_discovery",{}).get("partial"))})
        if report.get("interpretation",{}).get("truncated") or self.truncated:
            proof,step=ACTIONS["input-incomplete"]
            blockers.append({"reason":"report-truncated","required_evidence":proof,"next_step":"Narrow the scope to obtain a complete bounded report."})
        if not report["status_counts"]:
            proof,step=ACTIONS["no-eligible-records"]
            blockers.append({"reason":"no-eligible-records","required_evidence":proof,"next_step":step})
        rows=[]
        for row in self.groups.values():
            item=dict(row)
            for field in ("statuses","parser_states","catalog_candidates"):
                item[field]=sorted(row[field])[:MAX_CATALOGS]
            versions={}
            for preset in item["catalog_candidates"]:
                evidence=self.versions.get(preset)
                if evidence:
                    family=evidence["family"]
                    versions[family]={"family":family,"status":evidence["status"],
                                      "declared_versions":evidence.get("declared_versions",[])[:4],
                                      "suggested_preset":evidence.get("suggested_preset")}
            if versions:item["version_evidence"]=[versions[x] for x in sorted(versions)[:4]]
            rows.append(item)
        rows.sort(key=lambda x:(-x["occurrences"],x["reason"],x["command"] or ""))
        return {"schema":"docflags-resolution-plan/v1",
                "definition":"Missing evidence for unresolved records. Groups can overlap; absence and positive reference evidence do not establish runtime validity. No commands are executed.",
                "summary":dict(sorted(self.totals.items())),
                "reason_counts":dict(sorted(self.blocked.items())),
                "groups":rows,"presentation_records":sorted(self.presentation.values(),key=lambda x:x["reason"]),
                "input_blockers":blockers,"truncated":self.truncated}

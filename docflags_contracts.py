"""Conservative CLI contracts verified against closed parser source.

This scanner never executes a command. It stops before an ambiguous token,
never echoes argument values, and uses the original word order rather than
routing's normalized leaf arguments.
"""
import re
from docflags_shell import OPAQUE

_LITERAL = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}\Z")
_NUMERIC = re.compile(r"[A-Za-z0-9_+.-]{1,64}\Z")
_ABSTAIN = ("contract-abstained",None)


def _finding(line,key,flag,kind,token,related=(),expected_type=None):
    return kind,{"line":line,"command":" ".join(key),"flag":flag,
        "kind":kind,"suggestion":None,**getattr(token,"location",{}),
        **({"related_options":list(related)} if related else {}),
        **({"expected_type":expected_type} if expected_type else {})}


def argparse_contracts(line, words, specs, *, on_choice_mismatch=None):
    key=(words[0],)
    visited=[];seen=set();scope_token=words[0]
    i=1
    while i<len(words):
        flags=specs.get(key)
        contract=getattr(flags,"argparse_contract",None)
        if contract is None:return _ABSTAIN
        token=words[i]
        if token=="--":break
        if OPAQUE in token:return _ABSTAIN
        name,sep,value=token.partition("=")
        if name not in flags:
            # Argparse can defer unknown-option errors until after an action
            # has exited. The unknown spelling still has no acceptance proof.
            if (re.fullmatch(r"--[A-Za-z0-9][A-Za-z0-9_-]*|-[A-Za-z]",token)
                    and i+1<len(words) and words[i+1] in contract["early_options"]):
                return "early-parser-ambiguity",None
            # Never guess abbreviations, combined short options or positionals.
            child=key+(str(token),)
            if not token.startswith("-") and child in specs and getattr(flags,"source_parent",False):
                visited.append((key,contract,seen,scope_token))
                key=child;seen=set();scope_token=token;i+=1;continue
            if contract.get("required_subcommand") and re.fullmatch(r"[a-z][a-z0-9_-]{0,63}",token):
                # The closed parser has no positional argument before this
                # required subparser, so the first literal word must be a child.
                return _finding(line,key,"<subcommand>","unknown-subcommand",token)
            return _ABSTAIN
        if name in contract["early_options"]:
            # Help/version are terminating parser actions, but malformed
            # attached values are left to standard spelling/arity checks.
            return ("early-parser-exit",None) if not sep else _ABSTAIN
        takes=flags[name][1]
        if takes is None or (not takes and sep):return _ABSTAIN
        if takes:
            if not sep:
                i+=1
                if i>=len(words):return _finding(line,key,name,"missing-option-value",token)
                value=words[i]
                # A known option spelling or explicit terminator cannot be
                # consumed as a separate single Argparse argument. Do not
                # generalize this rule to unknown dash-prefixed literals.
                if value=="--" or value.partition("=")[0] in flags:
                    return _finding(line,key,name,"missing-option-value",token)
            # An opaque value can change token shape at runtime; stop rather
            # than infer subsequent ownership. Dash-prefixed values may be
            # options, and templates are not literal choice values.
            numeric=contract.get("numeric_types",{}).get(name)
            if OPAQUE in value or (value.startswith("-") and not (sep and numeric)):return _ABSTAIN
            if numeric:
                if not _NUMERIC.fullmatch(value):return _ABSTAIN
                # Bounded pure built-in conversion, never a project type callback.
                try:converted=int(value) if numeric=="int" else float(value)
                except ValueError:
                    return _finding(line,key,name,"invalid-option-type",token,expected_type="integer" if numeric=="int" else "number")
                allowed=contract.get("integer_choices",{}).get(name)
                if allowed is not None and converted not in allowed:
                    return _finding(line,key,name,"invalid-option-value",token)
                if name in contract.get("unverified_numeric_choices",()):return _ABSTAIN
            choices=contract["literal_choices"].get(name)
            if choices:
                if not _LITERAL.fullmatch(value):return _ABSTAIN
                if value not in choices:
                    if on_choice_mismatch is not None:
                        # Only the opt-in local review path sees the literal;
                        # normal lint findings never include incoming values.
                        on_choice_mismatch(token,words[i],len(name)+1 if sep else 0,value,choices)
                    return _finding(line,key,name,"invalid-option-value",token)
        for group in contract.get("exclusive_groups",()):
            active=next((action for action in group["actions"] if name in action["aliases"]),None)
            if active is not None:
                other=next((action for action in group["actions"] if action is not active and seen.intersection(action["aliases"])),None)
                if other is not None:return _finding(line,key,name,"conflicting-options",token,(other["flag"],))
        seen.add(name)
        i+=1
    contract=getattr(specs.get(key),"argparse_contract",None)
    if contract is None:return _ABSTAIN
    visited.append((key,contract,seen,scope_token))
    # A terminator closes option scanning, not the positional contract.
    # Never use its payload to satisfy requirements or to infer rejection.
    terminated=i<len(words)
    # Missing requirements are only sound after scanning the whole literal
    # invocation. In particular, a child's --help exits before a parent's
    # required options are checked. Examine inner scopes first, like argparse.
    for scope,current,used,anchor in reversed(visited):
        for requirement in current.get("required_options",()):
            if not used.intersection(requirement["aliases"]):
                if terminated:return _ABSTAIN
                return _finding(line,scope,requirement["flag"],"missing-required-option",anchor)
        for group in current.get("exclusive_groups",()):
            if group["required"] and not any(used.intersection(action["aliases"]) for action in group["actions"]):
                if terminated:return _ABSTAIN
                return _finding(line,scope,"<one-of>","missing-required-option-group",anchor,
                                tuple(action["flag"] for action in group["actions"]))
    if contract.get("required_subcommand"):
        if terminated:return _ABSTAIN
        return _finding(line,key,"<subcommand>","missing-subcommand",scope_token)
    return None,None


def native_enum_choices(line,words,key,flags):
    """Check only attested value options in an exact, pinned CLI leaf.

    This pflag subset accepts separated or attached single value spellings
    and native case-insensitive ASCII enums. Stop instead of guessing at
    clusters, positional or opaque payloads; do not infer other value types.
    """
    contract=flags.enum_contract
    if contract['comparison']!='ascii-case-insensitive':return _ABSTAIN
    choices=contract['choices']
    i=len(key)
    while i<len(words):
        token=words[i]
        if token=='--' or OPAQUE in token:return _ABSTAIN
        name,sep,value=token.partition('=')
        attached=False
        if name not in flags:
            if not token.startswith('--') and len(token)>2 and token[:2] in choices:
                name=token[:2];value=token[2:];attached=True
                if value.startswith('='):value=value[1:]
            else:return _ABSTAIN
        takes=flags[name][1]
        if takes is None or (not takes and sep):return _ABSTAIN
        if takes:
            if not sep and not attached:
                i+=1
                if i>=len(words):return _ABSTAIN
                value=words[i]
            if OPAQUE in value or value.startswith('-'):return _ABSTAIN
            if name in choices and not _LITERAL.fullmatch(value):return _ABSTAIN
            if name in choices and value.lower() not in choices[name]:
                location=dict(getattr(token,'location',{}))
                if attached and 'end_column' in location:location['end_column']=location['column']+len(name)
                return 'invalid-option-value',{'line':line,'command':' '.join(key),'flag':name,
                    'kind':'invalid-option-value','suggestion':None,**location}
        i+=1
    return None,None

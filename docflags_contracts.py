"""Conservative CLI contracts verified against closed parser source.

This scanner never executes a command. It stops before an ambiguous token,
never echoes argument values, and uses the original word order rather than
routing's normalized leaf arguments.
"""
import re
from docflags_shell import OPAQUE

_LITERAL = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}\Z")


def _finding(line,key,flag,kind,token):
    return kind,{"line":line,"command":" ".join(key),"flag":flag,
        "kind":kind,"suggestion":None,**getattr(token,"location",{})}


def argparse_contracts(line, words, specs):
    key=(words[0],)
    visited=[];seen=set();scope_token=words[0]
    i=1
    while i<len(words):
        flags=specs.get(key)
        contract=getattr(flags,"argparse_contract",None)
        if contract is None:return None,None
        token=words[i]
        if token=="--" or OPAQUE in token:return None,None
        name,sep,value=token.partition("=")
        if name not in flags:
            # Never guess abbreviations, combined short options or positionals.
            child=key+(str(token),)
            if not token.startswith("-") and child in specs and getattr(flags,"source_parent",False):
                visited.append((key,contract,seen,scope_token))
                key=child;seen=set();scope_token=token;i+=1;continue
            if contract.get("required_subcommand") and re.fullmatch(r"[a-z][a-z0-9_-]{0,63}",token):
                # The closed parser has no positional argument before this
                # required subparser, so the first literal word must be a child.
                return _finding(line,key,"<subcommand>","unknown-subcommand",token)
            return None,None
        if name in contract["early_options"]:
            # Help/version are terminating parser actions, but malformed
            # attached values are left to standard spelling/arity checks.
            return ("early-parser-exit",None) if not sep else (None,None)
        takes=flags[name][1]
        if takes is None or (not takes and sep):return None,None
        if takes:
            if not sep:
                i+=1
                if i>=len(words):return None,None
                value=words[i]
            # An opaque value can change token shape at runtime; stop rather
            # than infer subsequent ownership. Dash-prefixed values may be
            # options, and templates are not literal choice values.
            if OPAQUE in value or value.startswith("-"):return None,None
            choices=contract["literal_choices"].get(name)
            if choices and _LITERAL.fullmatch(value) and value not in choices:
                return _finding(line,key,name,"invalid-option-value",token)
        seen.add(name)
        i+=1
    contract=getattr(specs.get(key),"argparse_contract",None)
    if contract is None:return None,None
    visited.append((key,contract,seen,scope_token))
    # Missing requirements are only sound after scanning the whole literal
    # invocation. In particular, a child's --help exits before a parent's
    # required options are checked. Examine inner scopes first, like argparse.
    for scope,current,used,anchor in reversed(visited):
        for requirement in current.get("required_options",()):
            if not used.intersection(requirement["aliases"]):
                return _finding(line,scope,requirement["flag"],"missing-required-option",anchor)
    if contract.get("required_subcommand"):
        return _finding(line,key,"<subcommand>","missing-subcommand",scope_token)
    return None,None


def native_enum_choices(line,words,key,flags):
    """Check only attested value options in an exact, pinned CLI leaf.

    This pflag subset accepts separated or attached single value spellings
    and native case-insensitive ASCII enums. Stop instead of guessing at
    clusters, positional or opaque payloads; do not infer other value types.
    """
    contract=flags.enum_contract
    if contract['comparison']!='ascii-case-insensitive':return None,None
    choices=contract['choices']
    i=len(key)
    while i<len(words):
        token=words[i]
        if token=='--' or OPAQUE in token:return None,None
        name,sep,value=token.partition('=')
        attached=False
        if name not in flags:
            if not token.startswith('--') and len(token)>2 and token[:2] in choices:
                name=token[:2];value=token[2:];attached=True
                if value.startswith('='):value=value[1:]
            else:return None,None
        takes=flags[name][1]
        if takes is None or (not takes and sep):return None,None
        if takes:
            if not sep and not attached:
                i+=1
                if i>=len(words):return None,None
                value=words[i]
            if OPAQUE in value or value.startswith('-'):return None,None
            if name in choices and _LITERAL.fullmatch(value) and value.lower() not in choices[name]:
                location=dict(getattr(token,'location',{}))
                if attached and 'end_column' in location:location['end_column']=location['column']+len(name)
                return 'invalid-option-value',{'line':line,'command':' '.join(key),'flag':name,
                    'kind':'invalid-option-value','suggestion':None,**location}
        i+=1
    return None,None

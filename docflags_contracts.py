"""Conservative CLI contracts verified against closed parser source.

This scanner never executes a command. It stops before an ambiguous token,
never echoes argument values, and uses the original word order rather than
routing's normalized leaf arguments.
"""
import re
from docflags_shell import OPAQUE

_LITERAL = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}\Z")


def argparse_choices(line, words, specs):
    key=(words[0],)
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
                key=child;i+=1;continue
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
                return "invalid-option-value",{"line":line,"command":" ".join(key),"flag":name,
                    "kind":"invalid-option-value","suggestion":None,**getattr(token,"location",{})}
        i+=1
    return None,None

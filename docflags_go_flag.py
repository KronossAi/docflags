"""Static recognition of closed standard-library Go flag.Parse registrations.

Only explicitly run local Go files or single-file main packages are recognized.
Never build, import or execute the repository. The parser contract is initial
argument handling, not a proof of successful compilation or application behavior.
"""
from hashlib import sha256
import os
import re
from itertools import islice

from docflags_cobra import lex, pairs, pieces, string
from docflags_discovery import OPAQUE_NAME, safe_name
from docflags_local_scripts import _read_local
from docflags_shell import OPAQUE

IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,63}\Z")
FLAG_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}\Z")
TYPES = {"String":"string","Bool":"bool","Int":"int","Int64":"int64","Uint":"uint","Uint64":"uint64","Float64":"float64","Duration":"duration"}
IMPORTS = {"flag","fmt","os","log","time"}
GO_SUFFIXES={"aix","android","darwin","dragonfly","freebsd","illumos","ios","js","linux","netbsd","openbsd","plan9","solaris","wasip1","windows","386","amd64","arm","arm64","loong64","mips","mips64","mips64le","mipsle","ppc64","ppc64le","riscv64","s390x","wasm","hurd","nacl","zos","sparc64","ppc","amd64p32"}
MAX_FLAGS = 128
MAX_PACKAGE_ENTRIES = 256
BOOL = {"1","t","T","true","TRUE","True","0","f","F","false","FALSE","False"}


def go_source_target(root, target, following):
    """Bind go run to a single explicit file or a literal one-file directory."""
    if not isinstance(target,str) or len(target)>240 or target.startswith(("-", "/")):
        return None
    if target.endswith(".go") and target not in {".go","..go"}:
        # go run a.go b.go compiles both files, not a single-file contract.
        if following and str(following[0]).endswith(".go"):return None
        candidate=target if target.startswith("./") else "./"+target
        if not 1<=len(candidate[2:].split("/"))<=4 or not all(safe_name(x) for x in candidate[2:].split("/")):
            return None
        return candidate,"go run "+candidate
    if target!="." and not target.startswith("./"):return None
    parts=[] if target in {".","./"} else target[2:].split("/")
    if len(parts)>3 or not all(safe_name(x) for x in parts):
        return None
    folder=root
    try:
        for part in parts:
            folder=folder/part
            if folder.is_symlink():return None
        if not folder.is_dir():return None
        with os.scandir(folder) as iterator:
            items=list(islice(iterator,MAX_PACKAGE_ENTRIES+1))
        if len(items)>MAX_PACKAGE_ENTRIES:return None
        candidates=[]
        for entry in items:
            if not entry.name.endswith(".go") or entry.name.endswith("_test.go"):continue
            if entry.is_symlink() or not entry.is_file(follow_symlinks=False):return None
            if not safe_name(entry.name) or entry.name.removesuffix(".go").rsplit("_",1)[-1] in GO_SUFFIXES:return None
            candidates.append(entry.name)
        if len(candidates)!=1:return None
        return "./"+"/".join([*parts,candidates[0]]),"go run "+("." if not parts else "./"+"/".join(parts))
    except (OSError,ValueError,RuntimeError):return None


def integer_value(value,kind):
    """strconv.ParseInt/ParseUint base-0 syntax; don't assume native int width."""
    if not isinstance(value,str) or len(value)>256:
        return None
    sign,raw=("",value)
    if raw.startswith(("+","-")):sign,raw=raw[0],raw[1:]
    if kind.startswith("uint") and sign:return False
    if not raw:return False
    if raw[:2].lower() in {"0x","0o","0b"}:
        alphabet={"0x":"[0-9a-fA-F]","0o":"[0-7]","0b":"[01]"}[raw[:2].lower()]
        base={"0x":16,"0o":8,"0b":2}[raw[:2].lower()]
        digits=raw[2:]
        if not re.fullmatch(r"_?"+alphabet+r"(?:_?"+alphabet+r")*",digits):return False
    elif len(raw)>1 and raw[0]=="0":
        base=8;digits=raw
        if not re.fullmatch(r"[0-7](?:_?[0-7])*",digits):return False
    else:
        base=10;digits=raw
        if not re.fullmatch(r"[0-9](?:_?[0-9])*",digits):return False
    number=int(digits.replace("_",""),base)*(-1 if sign=="-" else 1)
    if kind.startswith("uint"):
        if not 0<=number<2**64:return False
        return None if kind=="uint" and number>=2**32 else True
    if not -(2**63)<=number<2**63:return False
    return None if kind=="int" and not -(2**31)<=number<2**31 else True


def float_value(value):
    # Decimal finite forms and strconv's named special values. Other
    # syntaxes (hex floats, arbitrarily large inputs) remain unverified.
    if len(value)>256:return None
    if value.lower() in {"nan","inf","+inf","-inf","infinity","+infinity","-infinity"}:return True
    digit=r"[0-9](?:_?[0-9])*"
    if re.fullmatch(r"[+-]?(?:"+digit+r"(?:\.(?:"+digit+r")?)?|\."+digit+r")(?:[eE][+-]?"+digit+r")?",value):
        try:
            from math import isinf
            return not isinf(float(value.replace("_","")))
        except ValueError:return None
    hex_digit=r"[0-9a-fA-F](?:_?[0-9a-fA-F])*"
    hex_pattern=r"(?:"+hex_digit+r"(?:\.(?:"+hex_digit+r")?)?|\."+hex_digit+r")"
    if re.fullmatch(r"[+-]?0[xX]_?"+hex_pattern+r"[pP][+-]?"+digit,value):
        # A leading underscore adjacent to the decimal point is not valid.
        if re.search(r"0[xX]_\.",value):return False
        try:
            from math import isinf
            return not isinf(float.fromhex(value.replace("_","")))
        except OverflowError:return False
        except ValueError:return None
    if value.lstrip("+-").lower().startswith("0x"):return None
    return False


DURATION_UNITS={"ns":1,"us":1000,"µs":1000,"μs":1000,"ms":1000000,"s":1000000000,"m":60000000000,"h":3600000000000}
DURATION_COMPONENT=re.compile(r"((?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+))(ns|us|µs|μs|ms|s|m|h)")
DURATION_CONSTANTS={"Nanosecond":1,"Microsecond":1000,"Millisecond":1000000,"Second":1000000000,"Minute":60000000000,"Hour":3600000000000}


def duration_value(value):
    """Check time.ParseDuration's unit grammar; abstain near overflow."""
    if len(value)>256:return None
    raw=value[1:] if value.startswith(("-","+")) else value
    if raw=="0":return True
    if not raw:return False
    current=0;total=0
    while current<len(raw):
        match=DURATION_COMPONENT.match(raw,current)
        if not match:return False
        digits,unit=match.groups()
        whole,_,fraction=digits.partition(".")
        factor=DURATION_UNITS[unit]
        part=int(whole or "0")*factor
        if fraction:part+=int(fraction)*factor//10**len(fraction)
        total+=part;current=match.end()
        if total>2**63+1024:return False
    if total>=2**63-1024:return None
    return True


def literal_default(token_list,kind,time_aliases=frozenset()):
    if kind=="string":return len(token_list)==1 and string(token_list[0]) is not None
    raw="".join(token_list)
    if kind=="bool":return token_list in (["true"],["false"])
    if kind=="duration":
        if len(token_list)==3 and token_list[0] in time_aliases and token_list[1]==".":
            return token_list[2] in DURATION_CONSTANTS
        if len(token_list)==5 and token_list[1]=="*" and token_list[2] in time_aliases and token_list[3]=="." and token_list[4] in DURATION_CONSTANTS:
            return token_list[0].isdigit() and int(token_list[0])*DURATION_CONSTANTS[token_list[4]]<2**63
        return len(token_list)==1 and token_list[0].isdigit() and integer_value(raw,"int64") is True
    if not (len(token_list)==1 and token_list[0][0:1].isdigit() or len(token_list)==2 and token_list[0] in {"+","-"} and token_list[1][0:1].isdigit()):
        return False
    if kind=="float64":return float_value(raw) is True
    return integer_value(raw,kind) is True


def import_block(tokens,ends):
    if tokens[:2]!=["package","main"]:raise ValueError("not a main package")
    i=2;names={};seen=set()
    while i<len(tokens) and tokens[i] in {"import",";"}:
        if tokens[i]==";":i+=1;continue
        i+=1
        limit=ends.get(i) if tokens[i]=="(" else None
        if limit is not None:i+=1
        while i<len(tokens) and (limit is None or i<limit):
            if tokens[i]==";":i+=1;continue
            alias=None
            if string(tokens[i]) is None:alias=tokens[i];i+=1
            path=string(tokens[i]);i+=1
            if path not in IMPORTS or path in seen:raise ValueError("unverified import")
            alias=alias or path
            if not IDENT.fullmatch(alias) or alias=="_" or alias in names:raise ValueError("invalid import alias")
            names[alias]=path;seen.add(path)
            if limit is None:break
        if limit is not None:i=limit+1
    flags=[k for k,v in names.items() if v=="flag"]
    if len(flags)!=1:raise ValueError("missing flag package")
    return flags[0],set(names),{k for k,v in names.items() if v=="time"},i


def go_flag_contract(root, executable):
    loaded=_read_local(root,executable)
    if loaded is None or not executable.endswith(".go"):return None
    path,source=loaded
    # Compiler directives and build constraints may introduce a different
    # program or compile-time behavior than this source models.
    if re.search(r"(?m)^[ \t]*//[ \t]*(?:go:|\+build|line\b|export\b)",source):return None
    try:
        t,lines=lex(source);ends=pairs(t)
        alias,imports,time_aliases,i=import_block(t,ends)
        options={};canonical={};types={};bound={};parse_line=None
        def boundary(end,limit):
            if end>=limit:return end
            if t[end]==";":return end+1
            if lines[end]>lines[end-1]:return end
            raise ValueError("unverified statement boundary")
        def bind(name,typ):
            if name=="_":return
            if not IDENT.fullmatch(name) or name in imports or name in bound:raise ValueError("ambiguous variable")
            bound[name]=typ
        def registration(start,limit,global_scope=False):
            j=start;name=None
            if t[j]=="var":
                name=t[j+1]
                if not IDENT.fullmatch(name):raise ValueError("variable")
                if t[j+2:j+3]!=["="]:
                    typ=t[j+2];end=j+3
                    if typ in time_aliases and t[j+3:j+5]==[".","Duration"]:
                        typ="duration";end=j+5
                    elif typ not in TYPES.values() or typ=="duration":raise ValueError("unverified variable declaration")
                    bind(name,typ)
                    return boundary(end,limit)
                j+=3
            elif not global_scope and j+1<limit and t[j+1] in {":=","="}:
                name=t[j]
                if t[j+1]=="=" and name!="_":raise ValueError("unverified assignment")
                j+=2
            elif global_scope:return None
            if t[j:j+2]!=[alias,"."] or j+3>=limit or t[j+3]!="(":return None
            method=t[j+2];end=ends.get(j+3)
            if end is None or end>=limit:raise ValueError("registration bounds")
            args=[t[a:b] for a,b in pieces(t,ends,j+4,end)]
            variable=method.endswith("Var")
            kind=TYPES.get(method[:-3] if variable else method)
            if kind is None or len(args)!=(4 if variable else 3):raise ValueError("unsupported registration")
            if variable:
                if name is not None or len(args[0])!=2 or args[0][0]!="&" or bound.get(args[0][1])!=kind:raise ValueError("unverified target")
                args=args[1:]
            elif name is not None:bind(name,"pointer")
            if len(args[0])!=1 or len(args[2])!=1 or string(args[2][0]) is None or not literal_default(args[1],kind,time_aliases):raise ValueError("dynamic registration")
            flag=string(args[0][0])
            if not flag or not FLAG_NAME.fullmatch(flag) or OPAQUE_NAME.fullmatch(flag) or flag in types or len(types)>=MAX_FLAGS:raise ValueError("invalid duplicate flag")
            types[flag]=kind
            for spelling in ("-"+flag,"--"+flag):
                options[spelling]=kind!="bool";canonical[spelling]="--"+flag
            return boundary(end+1,limit)
        # Literal package-level variable registrations and one main only.
        while i<len(t) and t[i]=="var":
            next_i=registration(i,len(t),True)
            if next_i is None:raise ValueError("unverified global")
            i=next_i
        if t[i:i+5]!=["func","main","(",")","{"]:return None
        end=ends.get(i+4)
        if end is None or any(token!=";" for token in t[end+1:]):return None
        j=i+5
        while j<end:
            if t[j]==";":j+=1;continue
            if t[j:j+5]==[alias,".","Parse","(",")"]:
                parse_line=lines[j]
                # No chained expression or multiple argument parser before
                # this call. Later application work is outside the contract.
                boundary(j+5,end);break
            next_j=registration(j,end)
            if next_j is None:raise ValueError("unverified preceding statement")
            j=next_j
        if parse_line is None or not types:return None
        for help_name in ("h","help"):
            if help_name not in types:
                for spelling in ("-"+help_name,"--"+help_name):
                    canonical[spelling]="--"+help_name;options[spelling]=False
        return {"source":{"file":path.relative_to(root).as_posix(),"sha256":sha256(source.encode()).hexdigest(),"line":parse_line},
                "framework":"go-stdlib-flag","scope_kind":"initial-go-flag-parser",
                "options":options,"canonical":canonical,"types":types,
                "early_options":[flag for flag in options if flag.lstrip("-") in {"h","help"} and flag.lstrip("-") not in types]}
    except (ValueError,IndexError,TypeError,RuntimeError,RecursionError):return None


def check_go_flag(words,contract):
    index=1;options=contract["options"];types=contract["types"]
    while index<len(words):
        token=str(words[index])
        if OPAQUE in token:return "opaque-argument",None
        if token=="--":return "explicit-end-of-options",None
        if token=="-" or not token.startswith("-"):return "positional-payload-boundary",None
        name,sep,value=token.partition("=")
        if name in contract["early_options"]:return "early-exit-option",None
        if name not in options:
            safe=name if re.fullmatch(r"--?[A-Za-z0-9][A-Za-z0-9_-]{0,63}",name) and not OPAQUE_NAME.fullmatch(name.lstrip("-")) else "<redacted>"
            return "unknown-option",safe
        typ=types[name.lstrip("-")]
        if not sep and typ!="bool":
            index+=1
            if index>=len(words):return "missing-option-value",name
            value=str(words[index])
            if OPAQUE in value:return "opaque-argument",None
        if typ=="bool":
            if sep and value not in BOOL:return "invalid-option-value",name
        elif typ!="string":
            accepted=float_value(value) if typ=="float64" else duration_value(value) if typ=="duration" else integer_value(value,typ)
            if accepted is None:return "unverified-option-value",None
            if not accepted:return "invalid-option-value",name
        index+=1
    return "scanned-to-parser-end",None

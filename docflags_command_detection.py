"""Resolve commands using freshly exported static source graph evidence."""
from collections import defaultdict
import re
from docflags_shell import OPAQUE
TOKEN=re.compile(r'[A-Za-z][A-Za-z0-9._-]{0,63}\Z');CHILD=re.compile(r'[a-z][a-z0-9_-]{0,63}\Z')

def _names(report,family):
    for entry in report.get('entrypoints',[]):yield entry.get('entrypoint') if family=='python' else entry.get('command')
    yield report.get('binary');yield from report.get('binaries',[])

class SourceCommandResolver:
    def __init__(self,exports,selected_roots=(),ambiguous=()):
        self.graphs={};identities=defaultdict(set);self.selected=set(selected_roots);self.ambiguous={key[0] for key in ambiguous if key}
        for family,report,export in exports:
            for name in _names(report,family):
                if isinstance(name,str) and TOKEN.fullmatch(name):identities[name].add(family)
            for name,row in export.get('commands',{}).items():
                key=tuple(name.split())
                if not key or len(key)>32 or not all(TOKEN.fullmatch(part) for part in key):continue
                identities[key[0]].add(family);self.graphs.setdefault((key[0],family),{})[key]=row
        self.ambiguous.update(root for root,families in identities.items() if len(families)>1)
        self.by_root={root:(family,rows) for (root,family),rows in self.graphs.items() if (root,) in rows and root not in self.ambiguous};self.known_roots=set(identities)
    def positive_prefix(self,words):
        if not words or words[0] in self.selected or words[0] not in self.by_root:return None
        _,rows=self.by_root[words[0]]
        return next((tuple(words[:n]) for n in range(min(len(words),32),0,-1) if tuple(words[:n]) in rows),None)
    def expected_children(self,name):
        key=tuple(name.split())
        if not key or key[0] not in self.by_root:return []
        _,rows=self.by_root[key[0]]
        return sorted(child[-1] for child in rows if len(child)==len(key)+1 and child[:-1]==key)[:32]
    def resolve(self,words):
        if not words:return None
        root=str(words[0]);key=(root,)
        if root in self.selected:return None
        if root in self.ambiguous:return root,'source-command-ambiguous'
        if root not in self.by_root:return (root,'source-command-unresolved') if root in self.known_roots else None
        family,rows=self.by_root[root];i=1
        while True:
            row=rows[key];parent=row.get('is_parent') is True
            if not parent:return ' '.join(key),'source-command-resolved'
            contract=row.get('argparse_contract',{}) if family=='python' else {};required=contract.get('required_subcommand') is True
            if i>=len(words):return ' '.join(key),'source-subcommand-missing' if required else 'source-command-resolved'
            token=str(words[i]);name,sep,_=token.partition('=')
            if token=='--' or OPAQUE in token:return ' '.join(key),'source-subcommand-unresolved'
            if token.startswith('-'):
                if name in set(contract.get('early_options',()))|{'--help','-h'} and not sep and name in row.get('options',{}):return ' '.join(key),'source-command-resolved'
                if family!='python' or not contract:return ' '.join(key),'source-subcommand-unresolved'
                spec=row.get('options',{}).get(name)
                if not spec or type(spec[1]) is not bool or (sep and not spec[1]):return ' '.join(key),'source-subcommand-unresolved'
                if spec[1] and not sep:
                    i+=1
                    if i>=len(words) or str(words[i]).startswith('-') or OPAQUE in str(words[i]):return ' '.join(key),'source-subcommand-unresolved'
                i+=1;continue
            child=(*key,token)
            if child in rows:key=child;i+=1;continue
            if required and CHILD.fullmatch(token):return ' '.join(key),'source-subcommand-rejected'
            return ' '.join(key),'source-subcommand-unresolved'

KIND_ROOTS=frozenset({'build','completion','create','delete','export','get','help','load','version','__complete','__completeNoDesc'})
def builtin_command_resolution(words,selected):
    if not words or words[0]!='kind' or 'kind-0.33.0' not in selected:return None
    i=1
    while i<len(words):
        token=str(words[i])
        if token in {'--help','-h','--version','--'} or OPAQUE in token:return None
        if token in {'--quiet','-q'}:i+=1;continue
        if token in {'--verbosity','-v'}:
            i+=1
            if i>=len(words) or not re.fullmatch(r'[0-9]{1,9}',str(words[i])):return None
            i+=1;continue
        if re.fullmatch(r'--verbosity=[0-9]{1,9}',token):i+=1;continue
        if token.startswith('-'):return None
        if token in KIND_ROOTS:
            return ('kind '+token,'catalog-command-resolved') if i+1==len(words) or str(words[i+1]) in {'-h','--help'} else None
        if CHILD.fullmatch(token):return 'kind','catalog-subcommand-rejected'
        return None
    return None

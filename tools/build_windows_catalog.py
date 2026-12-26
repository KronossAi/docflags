"""Build Windows-specific versioned catalogs from exact native runner evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import pprint
import re

CURL_COMMIT='68720b4837284335b2d63cb358f8f6ce65f5bc55'
CURL_SHA='b75e73968cf0efe09b1678f35da529196c61558607740390e98f5bc12102b440'
CURL_SOURCE=f'https://github.com/curl/curl/blob/{CURL_COMMIT}/src/tool_getparam.c'
WINDOWS_RUN='https://github.com/KronossAi/docflags/actions/runs/51947234757/job/160610833385'
ROW=re.compile(r'''\s*\{"([a-z0-9.\-]+)"\s*,\s*(ARG_[A-Z]+(?:\|ARG_[A-Z]+)*),\s*'(.)',\s*(C_[A-Z0-9_]+)\},''')
GUARDS={'#ifndef CURL_DISABLE_IPFS','#ifdef DEBUGBUILD','#ifdef USE_WATT32'}


def require(ok,message):
    if not ok:raise ValueError(message)


def curl_catalog(raw,proof):
    require(hashlib.sha256(raw).hexdigest()==CURL_SHA,'unexpected source')
    require(proof['version'].startswith('curl 8.21.0 (Windows)') and proof['valid_cluster_exit']==0 and proof['unknown_flag_exit']!=0,'native version/control mismatch')
    body=raw.decode().split('static const struct LongShort aliases[]= {',1)[1].split('\n};',1)[0]
    flags={};words=[];aliases={};conditional={};guard=None;pending='';rows=[]
    for line in body.splitlines():
        if not line.strip():continue
        if line.startswith('#if'):require(not guard and not pending and line in GUARDS,'unknown guard');guard=line;continue
        if line.startswith('#endif'):require(guard and not pending,'unbalanced guard');guard=None;continue
        pending+=line+'\n'
        if not line.rstrip().endswith('},'):continue
        m=ROW.fullmatch(pending.rstrip());require(m is not None,'unparsed row');name,mod,short,handler=m.groups();parts=mod.split('|');kind=parts[0];pending=''
        require(kind in {'ARG_BOOL','ARG_STRG','ARG_FILE','ARG_NONE','ARG_UNUM','ARG_SECS'} and set(parts[1:])<={'ARG_NO','ARG_TLS','ARG_DEPR','ARG_CLEAR'},'unknown type')
        takes=kind in {'ARG_STRG','ARG_FILE','ARG_UNUM','ARG_SECS'};arity=takes and name!='help';long='--'+name;spellings={long:arity}
        if kind=='ARG_BOOL':spellings['--no-'+name]=False
        if takes:spellings['--expand-'+name]=arity
        if short!=' ':spellings['-'+short]=arity
        short_target=('--no-'+name) if kind=='ARG_BOOL' and 'ARG_NO' in parts else long
        for flag,needs in spellings.items():
            require(flag not in flags,'duplicate spelling');flags[flag]=needs
            if flag.startswith('--expand-'):conditional[flag]='runtime curl variable expansion is not evaluated'
            if guard or 'ARG_TLS' in parts:conditional[flag]='availability depends on build and TLS backend'
            if flag.startswith('--'):words.append((short+':' if flag==short_target and short not in {' ',':'} else '')+flag[2:]+('=' if needs else ''))
        if short==':':aliases['-:']=short_target
        rows.append(name)
    require(not guard and not pending and len(rows)==283 and len(set(rows))==283,'registration count mismatch')
    for row in proof['declarations']:
        require(flags.get(row['long']) is row['requires_value'] and (not row['short'] or flags.get(row['short']) is row['requires_value']),'Windows help/source mismatch: '+row['long'])
    catalog={'commands':{'curl.exe':' '.join(words)},'aliases':{'curl.exe':aliases},'conditional_options':{'curl.exe':conditional},'sources':{'curl.exe':(CURL_SOURCE,WINDOWS_RUN)}}
    return catalog, len(flags)


def powershell_catalog(proof):
    require(proof['version']=='7.6.11' and proof['edition']=='Core' and proof['module']=='Microsoft.PowerShell.Management','PowerShell identity mismatch')
    require(all(v['exit']==0 for k,v in proof['native_controls'].items() if k!='unknown_parameter') and 'NamedParameterNotFound' in proof['native_controls']['unknown_parameter']['error'],'binding controls mismatch')
    words=[];aliases={};names=set()
    for param in proof['parameters']:
        name=param['name'];require(re.fullmatch(r'[A-Za-z][A-Za-z0-9]*',name) and not param['dynamic'],'unexpected parameter')
        require(name.casefold() not in names,'duplicate parameter');names.add(name.casefold());words.append('-'+name+('' if param['is_switch'] else '='))
        for alias in param['aliases']:
            require(re.fullmatch(r'[A-Za-z][A-Za-z0-9]*',alias) and alias.casefold() not in names,'duplicate alias');names.add(alias.casefold());aliases['-'+alias]='-'+name
    require(len(proof['parameters'])==23 and set(x['name'] for x in proof['parameter_sets'])=={'Path','LiteralPath'},'unexpected PowerShell parameter sets')
    for s in proof['parameter_sets']:
        pos={x['name']:x['position'] for x in s['parameters'] if x['position']>=0}
        require(pos==({'Destination':1,'Path':0} if s['name']=='Path' else {'Destination':1}),'unexpected positional binding')
    return {'commands':{'Move-Item':' '.join(words)},'aliases':{'Move-Item':aliases},'sources':{'Move-Item':(WINDOWS_RUN,'https://learn.microsoft.com/powershell/module/microsoft.powershell.management/move-item')}}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True);p.add_argument('--proof',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    proof=json.loads(a.proof.read_text());curl,count=curl_catalog(a.source.read_bytes(),proof['curl.exe']);ps=powershell_catalog(proof['powershell_core'])
    choco=proof['choco']
    require(choco['version']=='2.8.0' and choco['help_only'] and any('--package-parameters' in x for x in choco['declaration_lines']),'Chocolatey install help identity mismatch')
    catalog={'curl-windows-8.21.0':curl,'powershell-windows-7.6.11':ps,
             'choco-windows-2.8.0':{'commands':{'choco install':'help'},'sources':{'choco install':(WINDOWS_RUN,)}}}
    a.output.write_text('"""Exact Windows native catalog; generated by tools/build_windows_catalog.py."""\n\nWINDOWS_PRESETS = '+pprint.pformat(catalog,sort_dicts=True,width=100)+'\n')
    print('curl spellings',count,'PowerShell parameters',len(proof['powershell_core']['parameters']))

if __name__=='__main__':main()

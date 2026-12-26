"""Capture Windows-native command metadata using fixed help and WhatIf controls.

No project example is executed; no network transfer, package install, or real
file move is performed. The runner's actual versions and binaries are recorded
rather than assuming Windows PowerShell, PowerShell Core, and curl are identical.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ABSENT='--docflags-absent-windows'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def command(binary, args, work, env):
    return subprocess.run([str(binary),*args], cwd=work, env=env, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)


def capture_curl(binary, work, env):
    version=command(binary,['-q','--version'],work,env)
    help_=command(binary,['-q','--help','all'],work,env)
    if version.returncode or help_.returncode:
        raise ValueError('curl help/version not available')
    first=version.stdout.decode('utf-8',errors='strict').splitlines()[0]
    if not re.match(r'^curl \d+\.\d+\.\d+\b',first):raise ValueError('unexpected curl binary')
    declarations=[]
    for line in help_.stdout.decode('utf-8',errors='strict').splitlines():
        match=re.match(r'^\s+(?:(-\S), )?(--[a-z0-9.\-]+)(?: (<[^\n]*?>))?\s{2,}',line)
        if match:
            short,long,value=match.groups();declarations.append({'long':long,'short':short,'requires_value':bool(value) and long!='--help'})
    if len(declarations)<150 or len({x['long'] for x in declarations})!=len(declarations):raise ValueError('curl help inventory incomplete')
    accepted=command(binary,['-q','-Lo','sample','--help'],work,env)
    rejected=command(binary,['-q',ABSENT,'--help'],work,env)
    if accepted.returncode or not rejected.returncode or ABSENT.encode() not in rejected.stderr:
        raise ValueError('curl native controls not verified')
    return {'version':first,'binary_sha256':digest(binary.read_bytes()),'help_sha256':digest(help_.stdout),
            'declarations':declarations,'valid_cluster_exit':accepted.returncode,'unknown_flag_exit':rejected.returncode}

PS_METADATA=r'''
$ErrorActionPreference = 'Stop'
$c = Get-Command -Name Move-Item -CommandType Cmdlet
if ($c.Source -ne 'Microsoft.PowerShell.Management') { throw 'Unexpected cmdlet module' }
$parameters = @($c.Parameters.Values | Sort-Object Name | ForEach-Object {
    @{ name = $_.Name; aliases = @($_.Aliases | Sort-Object); type = $_.ParameterType.FullName;
       is_switch = ($_.ParameterType -eq [System.Management.Automation.SwitchParameter]); dynamic = $_.IsDynamic }
})
$sets = @($c.ParameterSets | Sort-Object Name | ForEach-Object {
  @{ name = $_.Name; parameters = @($_.Parameters | Sort-Object Name | ForEach-Object {
    @{ name = $_.Name; mandatory = $_.IsMandatory; position = $_.Position }
  }) }
})
@{ version = $PSVersionTable.PSVersion.ToString(); edition = $PSVersionTable.PSEdition;
   module = $c.Source; module_version = $c.Module.Version.ToString(); parameters = $parameters;
   parameter_sets = $sets } | ConvertTo-Json -Depth 10 -Compress
'''


def capture_move_item(binary, work, env):
    fixed=['-NoLogo','-NoProfile','-NonInteractive','-Command']
    meta=command(binary,[*fixed,PS_METADATA],work,env)
    if meta.returncode:raise ValueError('PowerShell metadata failed: '+meta.stderr.decode(errors='replace')[:200])
    proof=json.loads(meta.stdout.decode('utf-8-sig'))
    names={x['name'] for x in proof['parameters']}
    if not {'Path','LiteralPath','Destination','WhatIf'}<=names or proof['module']!='Microsoft.PowerShell.Management':
        raise ValueError('unexpected Move-Item metadata')
    src=Path(work)/'docflags-native-probe.txt';dst=Path(work)/'docflags-native-destination.txt';src.write_text('probe')
    # Fixed paths in the isolated temp directory, no user input or inspected code.
    quote=lambda p:"'"+str(p).replace("'","''")+"'"
    common=f"-Destination {quote(dst)} -WhatIf"
    outcomes={}
    for name,args in {'literal_path':f'-LiteralPath {quote(src)} {common}',
                      'positional':f'{quote(src)} {quote(dst)} -WhatIf',
                      'case_insensitive':f'-pAtH {quote(src)} {common}',
                      'unknown_parameter':f'-DocFlagsAbsentWindows {quote(src)} {common}'}.items():
        script="$ErrorActionPreference='Stop'; try { Microsoft.PowerShell.Management\\Move-Item "+args+"; exit 0 } catch { [Console]::Error.WriteLine($_.FullyQualifiedErrorId); exit 7 }"
        r=command(binary,[*fixed,script],work,env)
        if not src.is_file() or dst.exists():raise ValueError('WhatIf control modified filesystem')
        outcomes[name]={'exit':r.returncode,'error':r.stderr.decode('utf-8',errors='replace').strip()[:160]}
    if any(outcomes[k]['exit']!=0 for k in ('literal_path','positional','case_insensitive')) or outcomes['unknown_parameter']['exit']!=7 or 'NamedParameterNotFound' not in outcomes['unknown_parameter']['error']:
        raise ValueError('unexpected Move-Item binding controls')
    proof['native_controls']=outcomes;proof['binary_sha256']=digest(binary.read_bytes());return proof


def capture_choco(binary,work,env):
    version=command(binary,['--version'],work,env)
    help_=command(binary,['install','--help'],work,env)
    if version.returncode or help_.returncode:raise ValueError('Chocolatey help unavailable')
    # This is help metadata only: do not infer native rejection of unknown
    # options from a help invocation, which can short-circuit binding.
    declarations=[x.strip()[:160] for x in help_.stdout.decode('utf-8',errors='replace').splitlines() if re.match(r'^\s+(?:-\w|--\w)',x)]
    return {'version':version.stdout.decode(errors='replace').strip()[:64],'help_sha256':digest(help_.stdout),
            'binary_sha256':digest(binary.read_bytes()),'declaration_lines':declarations[:200], 'help_only':True}


def capture():
    if os.name!='nt':raise ValueError('Windows-only proof')
    system=Path(os.environ['SystemRoot']);curl=system/'System32'/'curl.exe'
    ps=system/'System32'/'WindowsPowerShell'/'v1.0'/'powershell.exe'
    with tempfile.TemporaryDirectory() as work:
        env=dict(os.environ);env.update({'HOME':work,'USERPROFILE':work,'CURL_HOME':work,'POWERSHELL_TELEMETRY_OPTOUT':'1'})
        proof={'schema':'docflags-windows-native-proof/v1','curl.exe':capture_curl(curl,work,env),
               'windows_powershell':capture_move_item(ps,work,env)}
        core=shutil.which('pwsh.exe')
        if core:proof['powershell_core']=capture_move_item(Path(core),work,env)
        choco=shutil.which('choco.exe')
        if choco:proof['choco']=capture_choco(Path(choco),work,env)
    return proof


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path);a=p.parse_args();proof=capture();raw=json.dumps(proof,sort_keys=True,separators=(',',':'))
    if a.output:a.output.write_text(raw+'\n',encoding='utf-8')
    print('DOCFLAGS_WINDOWS_NATIVE_PROOF='+raw)


if __name__=='__main__':main()

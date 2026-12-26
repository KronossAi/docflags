"""Reproduce exact GitHub CLI enum controls without contacting GitHub.

The official binary is checksummed before execution. Every invocation ends
in --help, so valid arguments never call a command's remote action; an isolated
home and loopback-only proxy guard against unintended network use.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from docflags import source_lint
from docflags_presets import load_preset


def cases(meta):
    for command,contracts in sorted(meta['contracts'].items()):
        for flag,contract in sorted(contracts.items()):
            values=contract['values']
            for value in values:yield command,flag+' '+value,True
            yield command,flag+'='+values[0].upper(),True
            bad='merged' if command=='gh issue list' and flag=='--state' else 'docflags_invalid'
            yield command,flag+'='+bad,False
            for short in contract['short_aliases']:
                yield command,short+values[-1],True
                yield command,short+bad,False


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('binary',type=Path)
    p.add_argument('--source-root',type=Path,required=True,help='checkout of the exact official source revision')
    args=p.parse_args();binary=args.binary.resolve(strict=True)
    meta=json.loads((ROOT/'fixtures/presets/gh-enum-contracts.json').read_text())
    def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
    if digest(binary)!=meta['binary_sha256']:raise ValueError('wrong official release binary')
    for name,sha in meta['source_sha256'].items():
        if digest(args.source_root/name)!=sha:raise ValueError(f'wrong official source: {name}')
    specs=load_preset('gh-'+meta['version']);valid=invalid=review_pairs=0
    with tempfile.TemporaryDirectory() as home:
        env={'HOME':home,'GH_CONFIG_DIR':home,'PATH':'/usr/bin:/bin','LC_ALL':'C',
             'GH_PROMPT_DISABLED':'1','GH_NO_UPDATE_NOTIFIER':'1','GH_TELEMETRY':'false',
             'HTTPS_PROXY':'http://127.0.0.1:9','HTTP_PROXY':'http://127.0.0.1:9','NO_PROXY':''}
        version=subprocess.check_output([str(binary),'--version'],cwd=home,env=env,text=True,timeout=10)
        if not version.startswith('gh version '+meta['version']+' '):raise ValueError('incorrect native version')
        for command,option,accepted in cases(meta):
            result=subprocess.run([str(binary),*command.split()[1:],*option.split(),'--help'],cwd=home,env=env,
                capture_output=True,text=True,timeout=10)
            if accepted:
                if result.returncode!=0 or 'USAGE' not in result.stdout:raise ValueError(f'native positive control failed {command}')
                valid+=1
            else:
                if result.returncode!=1 or 'valid values are' not in result.stderr:raise ValueError(f'native negative control failed {command}')
                invalid+=1
            findings,n=source_lint('```bash\n'+command+' '+option+' --help\n```',specs,shell_mode='structured',strict_options=True)
            if n!=1 or bool(findings)==accepted or not accepted and (len(findings)!=1 or findings[0]['kind']!='invalid-option-value'):
                raise ValueError(f'static/native mismatch {command}')
        from docflags_review import review_document
        for visibility in ('public','private'):
            old='--'+visibility;new='--visibility='+visibility
            document='```bash\ngh repo list '+old+'\n```\n'
            review,candidate=review_document(document,specs)
            if review['preview_edits']!=1 or candidate!=document.replace(old,new) or review['findings'][0]['preview_status']!='strict-static-recheck-passed':
                raise ValueError('review replacement not statically verified')
            for option in (old,new):
                result=subprocess.run([str(binary),'repo','list',option,'--help'],cwd=home,env=env,capture_output=True,text=True,timeout=10)
                if result.returncode!=0 or 'USAGE' not in result.stdout:raise ValueError('native review parser acceptance mismatch')
            review_pairs+=1
    print(json.dumps({'version':meta['version'],'source_files_verified':len(meta['source_sha256']),
          'command_prefixes':len(meta['contracts']),'enum_options':sum(map(len,meta['contracts'].values())),
          'native_accepted_static_accepted':valid,'native_rejected_static_rejected':invalid,'native_review_pairs':review_pairs},sort_keys=True))


if __name__=='__main__':main()

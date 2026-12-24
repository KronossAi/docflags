"""Capture Go 1.27.5 flag registrations from the verified official distribution.

The capture builds a disposable cmd/go overlay with a metadata-only branch at
main entry. It never dispatches Go commands or includes user source. Network,
telemetry, toolchain switching and external modules are disabled during build.
"""
import argparse
import hashlib
import json
from pathlib import Path
import pprint
import subprocess
import tarfile
import tempfile
import os
import re

VERSION='1.27.5'
ARCHIVE_HASH='174b28eaedab04ef98bf14ee72d24122d14f66fcde618c76028b61d9f88fff91'
CAPTURE='''
func captureDocFlags() {
 type entry struct { Flags map[string]bool `json:"flags"`; Custom bool `json:"custom"` }
 out:= map[string]entry{}
 var walk func(*base.Command)
 walk = func(c *base.Command) {
  if c.Runnable() {
   e:=entry{Flags: map[string]bool{},Custom:c.CustomFlags}
   c.Flag.VisitAll(func(f *flag.Flag) { b,ok:=f.Value.(interface{IsBoolFlag() bool}); e.Flags[f.Name]=!(ok && b.IsBoolFlag()) })
   out["go "+c.LongName()]=e
  }
  for _,sub:=range c.Commands { walk(sub) }
 }
 walk(base.Go)
 if err:=json.NewEncoder(os.Stdout).Encode(out);err!=nil { panic(err) }
}
'''


def capture(archive):
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=ARCHIVE_HASH:raise ValueError('Go archive hash mismatch')
    with tempfile.TemporaryDirectory(prefix='docflags-go-capture-') as name:
        work=Path(name)
        with tarfile.open(archive) as tar:tar.extractall(work,filter='data')
        goroot=work/'go';binary=goroot/'bin/go';source=goroot/'src/cmd/go/main.go';s=source.read_text()
        original=hashlib.sha256(source.read_bytes()).hexdigest();binary_hash=hashlib.sha256(binary.read_bytes()).hexdigest()
        env={'HOME':str(work/'home'),'PATH':str(goroot/'bin')+':/usr/bin:/bin','GOROOT':str(goroot),'GOPATH':str(work/'gopath'),
             'GOCACHE':str(work/'gocache'),'GOENV':'off','GOTELEMETRY':'off','GOTOOLCHAIN':'local','GOPROXY':'off','GOSUMDB':'off','CGO_ENABLED':'0'}
        (work/'home').mkdir()
        if subprocess.check_output([str(binary),'version'],env=env,text=True).strip()!=f'go version go{VERSION} linux/amd64':raise ValueError('Go version mismatch')
        if s.count('func main() {')!=1 or s.count('import (')!=1:raise ValueError('Unexpected Go main source')
        overlay=work/'main.go';overlay.write_text(s.replace('import (','import (\n"encoding/json"',1).replace('func main() {','func main() {\nif os.Getenv("DOCFLAGS_CAPTURE") == "1" { captureDocFlags(); return }',1)+CAPTURE)
        settings=work/'overlay.json';settings.write_text(json.dumps({'Replace':{str(source):str(overlay)}}))
        executable=work/'go-capture';subprocess.run([str(binary),'build','-overlay',str(settings),'-o',str(executable),'cmd/go'],env=env,cwd=work,check=True,timeout=300)
        parsed=json.loads(subprocess.check_output([str(executable)],env={**env,'DOCFLAGS_CAPTURE':'1'},cwd=work,text=True,timeout=30))
        return parsed,binary_hash,original


def emit(root,parsed,binary_hash,source_hash):
    commands={};aliases={};sources={};skipped=[];proof={}
    for key,entry in sorted(parsed.items()):
        if entry['custom']:
            skipped.append(key);continue
        assert re.fullmatch(r'go [a-z]+(?: [a-z]+)*',key),key
        entries=entry['flags']|{'h':False,'help':False}
        commands[key]=' '.join('-'+name+('=' if takes else '') for name,takes in sorted(entries.items()))
        aliases[key]={'--'+name:'-'+name for name in entries}
        sources[key]=(f'https://go.dev/dl/go{VERSION}.linux-amd64.tar.gz',f'https://github.com/golang/go/blob/go{VERSION}/src/cmd/go/main.go',f'https://github.com/golang/go/blob/go{VERSION}/src/flag/flag.go')
        proof[key]={'option_spellings':2*len(entries),'registered_flags':len(entry['flags'])}
    data={'commands':commands,'aliases':aliases,'sources':sources}
    (root/'docflags_go_presets.py').write_text('"""Go 1.27.5 flag.FlagSet registration facts from the verified distribution."""\n\nGO_PRESETS = '+pprint.pformat({f'go-{VERSION}':data},width=112,sort_dicts=True)+'\n')
    evidence={'version':VERSION,'archive_sha256':ARCHIVE_HASH,'binary_sha256':binary_hash,'source_main_sha256':source_hash,'skipped_custom_parsers':skipped,'commands':proof,'capture':'Compile metadata-only cmd/go overlay against exact verified distribution; no Go commands or documentation examples executed by capture binary.'}
    (root/'fixtures/presets/go-provenance.json').write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n')
    print(len(commands),sum(x['option_spellings'] for x in proof.values()),'skipped',skipped)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--root',type=Path,default=Path('.'));a=p.parse_args();emit(a.root,*capture(a.archive.resolve()))


if __name__=='__main__':main()

"""Prove explicit DOCKER_BUILDKIT=1 forwarding with fixed help-only probes."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from docflags_presets import load_preset
from tools.capture_buildx_0391_catalog import SHA as BUILDX_SHA, HIDDEN

DOCKER_SHA = '242c7a8de606afba2acada7c7af00d77f92c3601678b2f3a60911b49a892c722'
DOCKER_ARCHIVE_SHA = '4f798b3ee1e0140eab5bf30b0edc4e84f4cdb53255a429dc3bbae9524845d640'
DOCKER_URL = 'https://download.docker.com/linux/static/stable/x86_64/docker-27.5.1.tgz'
BUILDX_URL = 'https://github.com/docker/buildx/releases/download/v0.39.1/buildx-v0.39.1.linux-amd64'
ALIASES = ('build', 'image build', 'builder build')
ABSENT = '--docflags-forwarding-absent'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def visible_options(raw):
    options = {}
    active = False
    for line in raw.decode().splitlines():
        if line == 'Options:':
            active = True
            continue
        if not active or not line.lstrip().startswith('-'):
            continue
        cell = re.split(r' {2,}', line.strip(), maxsplit=1)[0]
        match = re.fullmatch(r'(?:(-[A-Za-z0-9]), )?(--[A-Za-z0-9][A-Za-z0-9-]*)(?: (\S+))?', cell)
        if not match:
            raise ValueError('unrecognized help option')
        short, long, arity = match.groups()
        for name in (short,long):
            if name:
                options[name] = (long, arity is not None)
    if not options:
        raise ValueError('empty forwarded option inventory')
    return options


def capture(docker, buildx):
    if digest(docker.read_bytes()) != DOCKER_SHA or digest(buildx.read_bytes()) != BUILDX_SHA:
        raise ValueError('unexpected binary bytes')
    flags = load_preset('buildx-0.39.1')[('docker','buildx','build')]
    result = {}
    with tempfile.TemporaryDirectory() as home:
        plugin = Path(home)/'cli-plugins'
        plugin.mkdir()
        shutil.copy2(buildx, plugin/'docker-buildx')
        env = {'HOME':home, 'DOCKER_CONFIG':home, 'PATH':'/usr/bin:/bin', 'LC_ALL':'C',
               'DOCKER_HOST':'unix:///nonexistent-docflags.sock', 'DOCKER_BUILDKIT':'1', 'BUILDX_EXPERIMENTAL':'0'}
        def run(*args):
            return subprocess.run([str(docker),*args], env=env, cwd=home, stdin=subprocess.DEVNULL,
                                  capture_output=True, timeout=10)
        version=run('--version').stdout.decode().strip()
        plugin_version=run('buildx','version').stdout.decode().strip()
        if version!='Docker version 27.5.1, build 9f9e405' or 'v0.39.1 334b63fe2bb0f0e89a8fd067704a0d113f57ec25' not in plugin_version:
            raise ValueError('version mismatch')
        canonical = run('buildx','build','--help')
        visible = visible_options(canonical.stdout)
        if any(flags.get(name) != spec for name,spec in visible.items()):
            raise ValueError('explicit native help disagrees with catalog')
        if set(flags)-set(visible) != set(HIDDEN['build']) | {'--help','-h'}:
            raise ValueError('unexpected hidden inventory')
        for alias in ALIASES:
            prefix = alias.split()
            help_result = run(*prefix,'--help')
            if help_result.returncode or not help_result.stdout.startswith(b'Usage:  docker buildx build ') or visible_options(help_result.stdout) != visible:
                raise ValueError('forwarded help mismatch')
            valid = run(*prefix,'--platform=local','-o','.','--help')
            bad = run(*prefix,ABSENT,'--help')
            if valid.returncode or valid.stdout!=help_result.stdout or bad.returncode==0 or ('unknown flag: '+ABSENT).encode() not in bad.stderr:
                raise ValueError('native valid/invalid control failed')
            hidden_count=0
            for name,(canonical_name,takes,sample) in HIDDEN['build'].items():
                words=[name,sample] if name.startswith('-') and not name.startswith('--') and takes else [name+'='+sample]
                hidden=run(*prefix,*words,'--help')
                if hidden.returncode or hidden.stdout != help_result.stdout:
                    raise ValueError('hidden forwarding mismatch: '+name)
                hidden_count+=1
            check=run(*prefix,'--check',ABSENT,'--help')
            if not check.returncode or ('unknown flag: '+ABSENT).encode() not in check.stderr:
                raise ValueError('optional check swallowed absent flag')
            result[alias]={'help_sha256':digest(help_result.stdout), 'visible_option_spellings':len(visible),
                           'hidden_probes_accepted':hidden_count, 'valid_control_exit':valid.returncode,
                           'invalid_control_exit':bad.returncode, 'unknown_after_optional_check_exit':check.returncode}
    return {'definition':'Exact official binaries, isolated empty config directory and nonexistent daemon socket, fixed help-only controls. No build, registry, daemon or user documents executed.',
            'docker':{'version':version,'binary_sha256':DOCKER_SHA,'archive_sha256':DOCKER_ARCHIVE_SHA,'url':DOCKER_URL},
            'buildx':{'version':plugin_version,'binary_sha256':BUILDX_SHA,'url':BUILDX_URL},
            'explicit_environment':'DOCKER_BUILDKIT=1','aliases':result,
            'forwarding_source':'https://github.com/docker/cli/blob/v27.5.1/cmd/docker/builder.go'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--docker',type=Path,required=True)
    p.add_argument('--buildx',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    r=capture(a.docker.resolve(),a.buildx.resolve())
    a.output.write_text(json.dumps(r,indent=2,sort_keys=True)+'\n')
    print(r['aliases'])

if __name__=='__main__':
    main()

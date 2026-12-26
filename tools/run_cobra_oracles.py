"""Build and execute only DocFlags-authored Cobra parser fixtures.

Use a trusted Go 1.27.5 toolchain. This helper may download checksummed,
version-pinned Go dependencies into a temporary cache. It never builds or runs
any repository being audited. The fixtures are the same ones used by unittest.
"""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
MOD='module example.com/demo\n\ngo 1.22\n\nrequire github.com/spf13/cobra v1.9.1\n\nrequire (\n\tgithub.com/inconshreveable/mousetrap v1.1.0 // indirect\n\tgithub.com/spf13/pflag v1.0.6 // indirect\n)\n'
SUM='github.com/cpuguy83/go-md2man/v2 v2.0.6/go.mod h1:oOW0eioCTA6cOiMLiUPZOpcVxMig6NIQQ7OS05n1F4g=\ngithub.com/inconshreveable/mousetrap v1.1.0 h1:wN+x4NVGpMsO7ErUn/mUI3vEoE6Jt13X2s0bqwp9tc8=\ngithub.com/inconshreveable/mousetrap v1.1.0/go.mod h1:vpF70FUmC8bwa3OWnCshd2FqLfsEA9PFc4w1p2J65bw=\ngithub.com/russross/blackfriday/v2 v2.1.0/go.mod h1:+Rmxgy9KzJVeS9/2gXHxylqXiyQDYRxCVz55jmeOWTM=\ngithub.com/spf13/cobra v1.9.1 h1:CXSaggrXdbHK9CF+8ywj8Amf7PBRmPCOJugH954Nnlo=\ngithub.com/spf13/cobra v1.9.1/go.mod h1:nDyEzZ8ogv936Cinf6g1RU9MRY64Ir93oCnqb9wxYW0=\ngithub.com/spf13/pflag v1.0.6 h1:jFzHGLGAlb3ruxLB8MhbI6A8+AQX/2eW4qeyNZXNp2o=\ngithub.com/spf13/pflag v1.0.6/go.mod h1:McXfInJRrz4CZXVZOBLb0bTZqETkiAhM9Iw0y3An2Bg=\ngopkg.in/check.v1 v0.0.0-20161208181325-20d25e280405/go.mod h1:Co6ibVJAznAaIkqp8huTwlJQCZ016jof/cbN4VW5Yz0=\ngopkg.in/yaml.v3 v3.0.1/go.mod h1:K4uyk7z7BCEPqu6E+C64Yfv1cQ7kz7rIZviUmN+EgEM=\n'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--go",type=Path,required=True,help="trusted Go 1.27.5 executable")
    parser.add_argument("--module-cache",type=Path,help="optional prepared Go module cache; disables network access")
    args=parser.parse_args()
    go=args.go.resolve(strict=True)
    version=subprocess.check_output([str(go),"version"],text=True,timeout=10).split()
    if len(version)<3 or version[:3]!=["go","version","go1.27.5"]:
        parser.error("expected Go 1.27.5")
    sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/"tests"))
    from test_cobra_source_catalog import SOURCE
    from test_cobra_factory_catalog import MAIN,ROOT as FACTORY_ROOT,CHILD,PARAM_ROOT,PARAM_CHILD
    cases={
        "DOCFLAGS_COBRA_TEST_BINARY":{"main.go":SOURCE},
        "DOCFLAGS_COBRA_FACTORY_TEST_BINARY":{"main.go":MAIN,"cmd/root.go":FACTORY_ROOT,"cmd/child/run.go":CHILD},
        "DOCFLAGS_COBRA_PARAMETER_TEST_BINARY":{"main.go":MAIN,"cmd/root.go":PARAM_ROOT,"cmd/child/run.go":PARAM_CHILD},
    }
    with tempfile.TemporaryDirectory(prefix="docflags-cobra-oracles-") as temp:
        base=Path(temp)
        # Do not inherit provider-specific Go settings, authentication or
        # project workspaces. All cache, build and source data are temporary.
        env={"PATH":os.environ.get("PATH",os.defpath),"HOME":str(base/"home"),
             "GOENV":"off","GOWORK":"off","GOTOOLCHAIN":"local","CGO_ENABLED":"0",
             "GOPATH":str(base/"gopath"),"GOCACHE":str(base/"gocache"),
             "GOPROXY":"https://proxy.golang.org","GOSUMDB":"sum.golang.org"}
        (base/"home").mkdir()
        if args.module_cache is not None:
            module_cache=args.module_cache.resolve(strict=True)
            if not module_cache.is_dir():parser.error("module cache must be a directory")
            env.update(GOMODCACHE=str(module_cache),GOPROXY="off",GOSUMDB="off")
        for index,(name,files) in enumerate(cases.items()):
            workspace=base/str(index);workspace.mkdir()
            for relative,text in {"go.mod":MOD,"go.sum":SUM,**files}.items():
                file=workspace/relative;file.parent.mkdir(parents=True,exist_ok=True);file.write_text(text,encoding="utf-8")
            binary=workspace/("demo.exe" if os.name=="nt" else "demo")
            subprocess.run([str(go),"mod","verify"],cwd=workspace,env=env,check=True,timeout=60)
            subprocess.run([str(go),"build","-mod=readonly","-buildvcs=false","-trimpath","-o",str(binary),"."],cwd=workspace,env=env,check=True,timeout=180)
            if (workspace/"go.mod").read_text()!=MOD or (workspace/"go.sum").read_text()!=SUM:
                raise RuntimeError("unexpected dependency metadata change")
            env[name]=str(binary)
        # Tests execute the already-built, controlled fixtures only.
        subprocess.run([sys.executable,"-m","unittest","discover","-s","tests","-p","test_cobra*_catalog.py","-v"],cwd=ROOT,env={**os.environ,**{key:env[key] for key in cases}},check=True,timeout=120)


if __name__=="__main__":main()

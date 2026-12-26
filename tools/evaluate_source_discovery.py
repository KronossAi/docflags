"""Reproduce the pinned source-discovery evidence and controlled audit controls.

Supply checked-out public repositories at exact recorded commits. No target
application, build script, or package manager is run. Native oracle tests are
separate and use controlled fixtures only.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

from docflags import normalize_catalog,source_lint
from docflags_source_catalog import analyze as python_analyze
from docflags_cobra import analyze as go_analyze
from docflags_commander import analyze as commander_analyze
from docflags_clap import analyze as rust_analyze
from docflags_picocli import analyze as java_analyze
from docflags_yargs import analyze as yargs_analyze
from docflags_dotnet import analyze as dotnet_analyze


PROJECTS={
 "python-source-discovery-smoke":("python",python_analyze,"summary", "summary"),
 "typer-source-discovery-smoke":("typer",python_analyze,"summary","summary"),
 "argparse-factory-discovery-smoke":("argparse-factory",python_analyze,"factory_summary","summary"),
 "cobra-source-discovery-smoke":("cobra",go_analyze,"summary","summary"),
 "cobra-factory-discovery-smoke":("cobra-factory",go_analyze,"factory_summary","factory_discovery.summary"),
 "commander-source-discovery-smoke":("commander",commander_analyze,"summary","summary"),
 "clap-source-discovery-smoke":("clap-derive",rust_analyze,"summary","summary"),
 "clap-builder-discovery-smoke":("clap-builder",rust_analyze,"builder_discovery.summary","builder_discovery.summary"),
 "picocli-source-discovery-smoke":("picocli",java_analyze,"report.summary","summary"),
 "yargs-source-discovery-smoke":("yargs",yargs_analyze,"report.summary","summary"),
 "dotnet-source-discovery-smoke":("dotnet",dotnet_analyze,"report.summary","summary"),
}


def lookup(obj,key):
    for part in key.split("."):obj=obj[part]
    return obj


def real_projects(corpus,overrides):
    output=[]
    for key,(family,analyzer,expected_key,actual_key) in PROJECTS.items():
        f=json.loads((ROOT/"fixtures/benchmark"/(key+".json")).read_text())
        checkout=Path(overrides.get(key,corpus/key)).resolve(strict=True)
        head=subprocess.check_output(["git","-c","core.fsmonitor=false","-C",str(checkout),"rev-parse","HEAD"],text=True,timeout=10).strip()
        if head!=f["commit"]:raise ValueError("repository revision mismatch: "+key)
        if subprocess.check_output(["git","-c","core.fsmonitor=false","-C",str(checkout),"status","--porcelain","--untracked-files=all"],text=True,timeout=10).strip():
            raise ValueError("modified pinned source: "+key)
        module=checkout/f.get("module",".")
        start=time.perf_counter();report,catalog=analyzer(module);elapsed=time.perf_counter()-start
        actual=lookup(report,actual_key);expected=lookup(f,expected_key)
        if actual!=expected:raise ValueError(f"{key}: expected {expected}, found {actual}")
        if catalog["commands"]:raise ValueError("unexpected authoritative catalog from partial real source: "+key)
        output.append({"family":family,"repository":f["repository"],"commit":head,"module":f.get("module","."),"evidence":actual,"catalog_prefixes":len(catalog["commands"]),"elapsed_ms":round(elapsed*1000,2),"matches_pinned_summary":True})
    return output


def test_module(name):
    spec=importlib.util.spec_from_file_location(name,ROOT/"tests"/(name+".py"))
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def write(root,files):
    for name,value in files.items():
        p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(value,encoding="utf-8")


def controls():
    """Known valid invocations from controlled source fixtures, plus mutations.

    These are deterministic regression examples, not population-level precision.
    Native execution is not part of this script.
    """
    a=test_module("test_argparse_factory_catalog")
    go=test_module("test_cobra_factory_catalog")
    js=test_module("test_commander_source_catalog")
    clap=test_module("test_clap_source_catalog")
    builder=test_module("test_clap_builder_catalog")
    graph=test_module("test_clap_graph_catalog")
    java=test_module("test_picocli_source_catalog")
    y=test_module("test_yargs_source_catalog")
    dn=test_module("test_dotnet_source_catalog")
    pkg,lock=y.metadata()
    cases=[
        ("argparse-factory",python_analyze,{"setup.cfg":"[options.entry_points]\nconsole_scripts =\n  demo = pkg.cli:main\n","src/pkg/__init__.py":'"""Demo package."""\n',"src/pkg/cli.py":a.CLI_SOURCE,"src/pkg/parser.py":a.PARSER,"src/pkg/options.py":a.OPTIONS},["demo --output x r --no-force","demo run --output x --quiet","demo r --force"]),
        ("click",python_analyze,{"setup.cfg":"[options.entry_points]\nconsole_scripts =\n  demo = cli:main\n","cli.py":"import click\n@click.group()\ndef main():\n    pass\n@main.command('run')\n@click.option('--output')\n@click.option('--color/--no-color')\ndef run(output,color):\n    pass\n"},["demo run --output x","demo run --no-color","demo run --color"]),
        ("typer",python_analyze,{"setup.cfg":"[options.entry_points]\nconsole_scripts =\n  demo = cli:app\n","cli.py":"import typer\napp = typer.Typer(add_completion=False)\n@app.command()\ndef run(output: str = typer.Option('x'), quiet: bool = typer.Option(False)):\n    pass\n"},["demo --output x","demo --quiet","demo --no-quiet"]),
        ("cobra-factory",go_analyze,{"go.mod":go.MANIFEST,"main.go":go.MAIN,"cmd/root.go":go.ROOT,"cmd/child/run.go":go.CHILD},["demo --config foo r -o out --force","demo run --config bar -o file","demo r --force"]),
        ("commander",commander_analyze,{"package.json":json.dumps(js.MANIFEST),"cli.cjs":js.SOURCE},["demo --config foo r --force","demo run --config bar --output out","demo run --version"]),
        ("clap-derive",rust_analyze,{"Cargo.toml":clap.MANIFEST,"src/main.rs":clap.SOURCE},["demo --config foo --quiet r -o out --force","demo run --config foo --output out","demo status --verbose"]),
        ("clap-builder",rust_analyze,{"Cargo.toml":builder.MANIFEST,"src/main.rs":builder.SOURCE},["demo --config foo --quiet r --out bar --force","demo run --config bar -o file","demo status -vv"]),
        ("clap-module",rust_analyze,{"Cargo.toml":graph.MANIFEST,"src/main.rs":graph.MAIN,"src/cli.rs":graph.CLI_MODULE,"src/cli/options.rs":graph.OPTIONS},["demo --config foo --quiet r --out bar -vv --no-color","demo run --config bar -o file","demo --version"]),
        ("picocli",java_analyze,{"pom.xml":java.POM,"src/main/java/Demo.java":java.SOURCE},["demo --config foo --quiet r -o bar --no-color","demo run --config bar -o file","demo run --help"]),
        ("yargs",yargs_analyze,{"package.json":json.dumps(pkg),"package-lock.json":json.dumps(lock),"cli.mjs":y.SOURCE},["demo --configFile foo r --outputFile bar --no-force","demo run --config-file bar --o file","demo run --no-output-file"]),
        ("dotnet",dotnet_analyze,{"demo.csproj":dn.PROJECT,"Program.cs":dn.SOURCE},["demo --config foo --quiet r -o bar --force","demo run --config bar -o file","demo run '-?'"]),
    ]
    rows=[];sentinel="--docflags-benchmark-unknown-option"
    for family,analyzer,files,commands in cases:
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);write(root,files)
            report,catalog=analyzer(root)
            if not catalog["commands"]:raise ValueError("controlled source not exportable: "+family)
            path=root/"catalog.json";path.write_text(json.dumps(catalog))
            specs=normalize_catalog(path)
            good=0;false=0;mutation=0;mutations_tested=0
            for command in commands:
                source="```bash\n"+command+"\n```"
                found,checked=source_lint(source,specs,shell_mode="structured")
                good+=checked;false+=len(found)
                # Replacing a literal known option (including before a child
                # prefix) can make route selection ambiguous; inject an absent
                # flag at the end instead, on a command we know was checked.
                if checked==1 and not found:
                    mutations_tested+=1
                    mutated="```bash\n"+command+" "+sentinel+"\n```"
                    bad,count=source_lint(mutated,specs,shell_mode="structured")
                    if count==1 and len(bad)==1 and bad[0]["flag"]==sentinel:mutation+=1
            rows.append({"family":family,"exported_prefixes":len(catalog["commands"]),"valid_examples":len(commands),"valid_checked":good,"false_findings":false,"mutations_tested":mutations_tested,"mutations_detected":mutation})
    return rows


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus",type=Path,required=True)
    parser.add_argument("--repo",action="append",default=[],metavar="FIXTURE=CHECKOUT")
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    overrides=dict(item.split("=",1) for item in args.repo)
    projects=real_projects(args.corpus,overrides)
    checks=controls()
    result={"definition":"Pinned source evidence, separate from deterministic controlled static-audit examples. No target code executed; no population-level precision claim.","real_projects":projects,"controlled_cases":checks,
            "summary":{"real_projects":len(projects),"real_catalog_prefixes":sum(x["catalog_prefixes"] for x in projects),"exported_control_prefixes":sum(x["exported_prefixes"] for x in checks),"valid_examples":sum(x["valid_examples"] for x in checks),"valid_checked":sum(x["valid_checked"] for x in checks),"false_findings":sum(x["false_findings"] for x in checks),"mutations_tested":sum(x["mutations_tested"] for x in checks),"mutations_detected":sum(x["mutations_detected"] for x in checks)}}
    args.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print(result["summary"])


if __name__=="__main__":main()

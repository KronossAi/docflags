"""Capture AWS CLI v2 parser registrations from an exact official source revision.

Use the source checkout at the pinned commit, its reviewed dependencies in
PYTHONPATH, no credentials/configuration, and AWS_EC2_METADATA_DISABLED=true.
The capture instantiates argument parsers only; it never invokes CLI operations.
"""
import argparse
import json
from pathlib import Path
import subprocess

VERSION='2.44.8'
COMMIT='cf1fccf34db466600aa114103c6e3b94acb12e23'
SERVICES=('s3api','sts','iam','ec2','lambda','ecs','eks','cloudformation','dynamodb','logs','ssm',
          'secretsmanager','ecr','cloudwatch','route53','sqs','sns','apigateway','apigatewayv2','rds',
          'cloudfront','kms','autoscaling','elbv2','stepfunctions','codebuild','codepipeline','events',
          'bedrock','bedrock-runtime','sagemaker')


def collect(parser):
    flags={}
    for action in parser._actions:
        for spelling in action.option_strings:
            if not spelling.startswith('--') or ' ' in spelling or '=' in spelling:
                raise ValueError(f'Unsupported spelling: {spelling!r}')
            takes=action.nargs not in (0,'?','*')
            if spelling in flags and flags[spelling]!=takes:raise ValueError(f'Conflicting arity: {spelling}')
            flags[spelling]=takes
    return flags


def capture(source):
    import awscli
    from awscli.clidriver import ArgTableArgParser, ServiceOperation, create_clidriver
    if awscli.__version__!=VERSION:raise ValueError('AWS CLI version mismatch')
    if Path(awscli.__file__).resolve().parent!=source/'awscli':raise ValueError('Wrong AWS CLI checkout imported')
    if subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip()!=COMMIT:
        raise ValueError('AWS CLI source commit mismatch')
    d=create_clidriver();table=d._get_command_table();globals_=collect(d.create_parser(table.copy()))
    output={};skipped=[];conflicts=[]
    for service in SERVICES:
        for name,operation in table[service].subcommand_table.items():
            key=f'aws {service} {name}'
            if not isinstance(operation,ServiceOperation):skipped.append(key);continue
            flags=collect(operation._create_operation_parser(operation.arg_table,operation.subcommand_table))
            output[key]=flags
    for name,op in table['s3'].subcommand_table.items():
        output[f'aws s3 {name}']=collect(ArgTableArgParser(op.arg_table,op.subcommand_table))
    # The driver parses global flags first. Do not silently override their
    # arity with operation-local declarations of the same spelling.
    for key,flags in output.items():
        for spelling in globals_.keys()&flags.keys():
            if globals_[spelling]!=flags[spelling]:conflicts.append((key,spelling));flags[spelling]=globals_[spelling]
    return globals_,output,skipped,conflicts


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--root',type=Path,default=Path('.'));a=p.parse_args()
    globals_,output,skipped,conflicts=capture(a.source.resolve())
    def encode(flags):return ' '.join(k[2:]+('=' if v else '') for k,v in sorted(flags.items()))
    lines=['"""AWS CLI v2 exact source parser registrations; no API calls."""','',f'AWS_V2_GLOBALS = {encode(globals_)!r}','','AWS_V2_COMMANDS = {']
    lines.extend(f'    {k!r}: {encode(v)!r},' for k,v in sorted(output.items()));lines.extend(['}','','AWS_V2_PRESETS = {',f'    "awscli-{VERSION}": {{','        "commands": {name: AWS_V2_GLOBALS + " " + options for name, options in AWS_V2_COMMANDS.items()},','        "sources": {','            name: (',f'                "https://github.com/aws/aws-cli/tree/{COMMIT}",','                "https://awscli.amazonaws.com/v2/documentation/api/latest/reference/" + "/".join(name.split()[1:]) + ".html",','            )','            for name in AWS_V2_COMMANDS','        },','    },','}',''])
    (a.root/'docflags_aws_v2_presets.py').write_text('\n'.join(lines),encoding='utf-8')
    counts={name:sum(k.startswith(f'aws {name} ') for k in output) for name in (*SERVICES,'s3')}
    evidence={'version':VERSION,'source_commit':COMMIT,'services':counts,'skipped_nonstandard_operations':sorted(skipped),'global_arity_conflicts':conflicts,'commands':{k:len(v|globals_) for k,v in sorted(output.items())},'capture':'Registered argparse actions of exact official AWS CLI v2 source; no operations invoked.'}
    (a.root/'fixtures/presets/aws-v2-provenance.json').write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n')
    print(counts,len(output),sum(evidence['commands'].values()),'conflicts',conflicts)


if __name__=='__main__':main()

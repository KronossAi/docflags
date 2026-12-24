"""Capture AWS CLI 1.46.3 option registrations without executing operations.

Run in an isolated environment with the SHA-verified official AWS CLI wheel,
no AWS configuration or credentials, and network disabled if available.
This developer-only tool imports the pinned CLI parser, never invokes driver.main.
"""
import argparse
import json
from pathlib import Path

VERSION = '1.46.3'
SERVICES = ('s3api', 'sts', 'iam', 'ec2', 'lambda', 'ecs', 'eks', 'cloudformation',
            'dynamodb', 'logs', 'ssm', 'secretsmanager', 'ecr')
WHEEL_HASH = '94c561c1b1b2cf0978ec8d87d956c26c807555438593eec29ea90602b9518cfb'


def collect(parser):
    flags = {}
    for action in parser._actions:
        for spelling in action.option_strings:
            if not spelling.startswith('--') or ' ' in spelling or '=' in spelling:
                raise ValueError(f'Unsupported spelling: {spelling!r}')
            # Variable/optional nargs must not consume the next flag. Static
            # scanning does not attempt validation of multi-value arguments.
            takes = action.nargs not in (0, '?', '*')
            if spelling in flags and flags[spelling] != takes:
                raise ValueError(f'Conflicting arity: {spelling}')
            flags[spelling] = takes
    return flags


def capture():
    import awscli
    from awscli.clidriver import ArgTableArgParser, ServiceOperation, create_clidriver
    if awscli.__version__ != VERSION:
        raise ValueError('AWS CLI version mismatch')
    d = create_clidriver()
    commands = d._get_command_table()
    globals_ = collect(d._create_parser(commands.copy()))
    output, skipped = {}, []
    for service in SERVICES:
        for name, operation in commands[service]._get_command_table().items():
            prefix = f'aws {service} {name}'
            if not isinstance(operation, ServiceOperation):
                skipped.append(prefix)
                continue
            output[prefix] = collect(operation._create_operation_parser(operation.arg_table))
    for name, operation in commands['s3'].subcommand_table.items():
        output[f'aws s3 {name}'] = collect(ArgTableArgParser(operation.arg_table, operation.subcommand_table))
    return globals_, output, skipped


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=Path('.'))
    args = p.parse_args()
    globals_, output, skipped = capture()
    encode = lambda flags: ' '.join(k[2:] + ('=' if v else '') for k, v in sorted(flags.items()))
    lines = ['"""Generated from pinned AWS CLI v1 parser registrations; no API calls."""', '',
             f'AWS_GLOBALS = {encode(globals_)!r}', '', 'AWS_COMMANDS = {']
    for prefix, flags in sorted(output.items()):
        lines.append(f'    {prefix!r}: {encode(flags)!r},')
    lines.extend(['}', '', 'AWS_PRESETS = {', f'    "awscli-{VERSION}": {{',
                  '        "commands": {name: AWS_GLOBALS + " " + options for name, options in AWS_COMMANDS.items()},',
                  '        "sources": {', '            name: (', f'                "https://pypi.org/project/awscli/{VERSION}/#files",',
                  '                "https://docs.aws.amazon.com/cli/v1/reference/" + "/".join(name.split()[1:]) + ".html",',
                  '            )', '            for name in AWS_COMMANDS', '        },', '    },', '}', ''])
    (args.root / 'docflags_aws_presets.py').write_text('\n'.join(lines), encoding='utf-8')
    counts = {name: sum(key.startswith(f'aws {name} ') for key in output) for name in (*SERVICES, 's3')}
    evidence = {'version': VERSION, 'wheel_sha256': WHEEL_HASH, 'services': counts,
                'skipped_nonstandard_operations': sorted(skipped),
                'commands': {k: len(v | globals_) for k, v in sorted(output.items())},
                'capture': 'Registered argparse actions of exact official AWS CLI wheel; no CLI operations invoked.'}
    (args.root / 'fixtures/presets/aws-provenance.json').write_text(json.dumps(evidence, indent=2, sort_keys=True)+'\n', encoding='utf-8')
    print(counts, len(output), sum(evidence['commands'].values()))


if __name__ == '__main__':
    main()

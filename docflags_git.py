"""Read-only Git metadata for opt-in changed-document audits."""
from fnmatch import fnmatchcase
import os
from pathlib import Path
import re
import stat
import subprocess

from docflags_documents import selected_document,allowed_hidden_document
from docflags_onboarding import MARKDOWN, IGNORED
from docflags_io import safe_path_text, workspace_path

REVISION = re.compile(r'(?:HEAD|[A-Za-z0-9][A-Za-z0-9_./-]{0,255})\Z')
SHA = re.compile(rb'(?:[0-9a-f]{40}|[0-9a-f]{64})\Z')
MAX_GIT_OUTPUT=16*1024*1024


def _git(root,*args,config_query=False):
    # No shell, external diff, text conversion, hooks, fsmonitor or remote
    # commands. Ignore inherited Git environment redirects and global config.
    env={k:v for k,v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull,GIT_OPTIONAL_LOCKS='0',
               GIT_TERMINAL_PROMPT='0',GIT_NO_REPLACE_OBJECTS='1',GIT_PAGER='cat',
               GIT_LITERAL_PATHSPECS='1',GIT_NO_LAZY_FETCH='1',GIT_PROTOCOL_FROM_USER='0',GIT_ALLOW_PROTOCOL='')
    cmd=['git','--no-pager','--no-replace-objects','-c',f'core.hooksPath={os.devnull}',
         '-c','core.fsmonitor=false','-c','core.untrackedCache=false','-c','protocol.allow=never',*args]
    try:
        # Drain both pipes concurrently, cap before writing to disk or memory,
        # and stop a command immediately on overflow. Works on Windows too.
        import threading
        output=bytearray();error=bytearray();overflow=[];reader_errors=[]
        with subprocess.Popen(cmd,cwd=root,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,stdin=subprocess.DEVNULL) as proc:
            def drain(pipe,buffer,limit,label):
                try:
                    while block:=pipe.read1(65536):
                        available=limit-len(buffer)
                        buffer.extend(block[:max(available,0)])
                        if len(block)>available:
                            overflow.append(label)
                            try:proc.kill()
                            except OSError:pass
                            return
                except OSError as exc:reader_errors.append(exc)
            threads=[threading.Thread(target=drain,args=(proc.stdout,output,MAX_GIT_OUTPUT,'stdout'),daemon=True),
                     threading.Thread(target=drain,args=(proc.stderr,error,64*1024,'stderr'),daemon=True)]
            for thread in threads:thread.start()
            try:proc.wait(timeout=20)
            except subprocess.TimeoutExpired:
                proc.kill();proc.wait();raise
            finally:
                for thread in threads:thread.join(timeout=2)
            if any(thread.is_alive() for thread in threads):raise ValueError('Git metadata streams did not close')
            if overflow:raise ValueError('Git metadata '+overflow[0]+' exceeds allowed output')
            if reader_errors:raise ValueError(f'Git metadata stream error: {reader_errors[0]}')
            if proc.returncode:
                if config_query:
                    if proc.returncode==1 and not output and not error:return None
                    raise ValueError('Git line-ending policy could not be verified')
                err=bytes(error[:4096]).decode('utf-8','replace').strip().splitlines()[:1]
                raise ValueError('Git metadata command failed: '+(err[0] if err else str(proc.returncode)))
            data=bytes(output)
    except (OSError,subprocess.TimeoutExpired) as e:
        raise ValueError(f'Git metadata unavailable: {e}') from e
    if len(data)>MAX_GIT_OUTPUT:raise ValueError('Git metadata output exceeds 16 MiB')
    return data


def _worktree_policy(root):
    """Keep local precedence. Import only a literal user autocrlf setting."""
    if _git(root,'config','--get','core.autocrlf',config_query=True) is not None:
        return (), 'repository'
    explicit=os.environ.get('GIT_CONFIG_GLOBAL')
    if explicit in ('',os.devnull):return (), 'isolated'
    if explicit is not None:
        paths=[Path(explicit)]
    else:
        home=Path.home()
        xdg=os.environ.get('XDG_CONFIG_HOME')
        paths=[home/'.gitconfig',(Path(xdg) if xdg else home/'.config')/'git'/'config']
    for path in paths:
        if not path.is_absolute() or path.drive.startswith('\\\\'):
            raise ValueError('worktree requires an absolute local Git configuration path')
        try:info=path.lstat()
        except FileNotFoundError:continue
        if not stat.S_ISREG(info.st_mode) or info.st_size>1024*1024:
            raise ValueError('worktree requires a bounded regular Git configuration file')
        # An isolated config reader never loads global hooks, includes,
        # credential helpers, aliases or filters into the diff process.
        query=('config','--file',str(path),'--no-includes')
        includes=_git(root,*query,'--name-only','--get-regexp',r'^include(if\..*)?\.path$',config_query=True)
        if includes is not None:
            raise ValueError('worktree cannot verify user Git includes; set repository core.autocrlf explicitly')
        raw=_git(root,*query,'--get','core.autocrlf',config_query=True)
        if raw is None:continue
        mode=raw.removesuffix(b'\n').lower()
        if mode not in (b'input',b'true',b'false'):
            raise ValueError('unsupported user core.autocrlf value for worktree comparison')
        return ('-c','core.autocrlf='+mode.decode('ascii')), 'user-autocrlf'
    return (), 'isolated'


def _object(root,rev):
    if not isinstance(rev,str) or not REVISION.fullmatch(rev) or '..' in rev or rev.endswith('/'):
        raise ValueError('changed-since must be a literal commit SHA, HEAD or Git ref')
    value=_git(root,'rev-parse','--verify','--end-of-options',rev+'^{commit}').strip()
    if not SHA.fullmatch(value):raise ValueError('Git ref did not resolve to an exact commit')
    return value.decode('ascii')


def changed_documents(root, base, paths=(), exclusions=(), include_formats=(), *, worktree=False):
    root=Path(root).resolve(strict=True);safe_path_text(root)
    top=Path(os.fsdecode(_git(root,'rev-parse','--show-toplevel').rstrip(b'\n'))).resolve(strict=True)
    if top!=root:raise ValueError('--changed-since requires --root to be the Git repository root')
    old=_object(root,base);head=_object(root,'HEAD')
    merge=_git(root,'merge-base',old,head).strip()
    if not SHA.fullmatch(merge):raise ValueError('no merge base available; fetch the base commit and history explicitly')
    merge=merge.decode('ascii')
    # Use mode - no rename detection: added destination is included, deleted
    # source omitted. Default is committed HEAD only; optional working tree
    # includes modified/staged and untracked nonignored files.
    diff_args=['diff','--name-only','--no-ext-diff','--no-textconv','--no-renames','--ignore-submodules=all','--diff-filter=ACMT','-z',merge]
    if not worktree:diff_args.append(head)
    options,policy=_worktree_policy(root) if worktree else ((),None)
    raw=_git(root,*options,*diff_args,'--')
    if worktree:raw+=_git(root,'ls-files','--others','--exclude-standard','-z','--')
    names=sorted({os.fsdecode(n) for n in raw.split(b'\0') if n})
    scopes=[workspace_path(root,path) for path in paths] if paths else [root]
    selected=[]; skipped=0
    for name in names:
        safe_path_text(name)
        lexical=Path(name)
        if lexical.is_absolute() or '..' in lexical.parts:raise ValueError('Git returned an unsafe path')
        if not selected_document(lexical,include_formats) or any(part in IGNORED or (part.startswith('.') and not (part=='.github' and allowed_hidden_document(lexical,include_formats))) for part in lexical.parts[:-1]):
            skipped+=1;continue
        file=root/lexical
        if file.is_symlink() or any(parent.is_symlink() for parent in file.parents if parent!=root and parent.is_relative_to(root)) or not file.is_file():
            skipped+=1;continue
        real=workspace_path(root,file,file=True)
        if not any(real==scope or (scope.is_dir() and real.is_relative_to(scope)) for scope in scopes):
            skipped+=1;continue
        if any(fnmatchcase(name,pattern) or ('/' not in pattern and fnmatchcase(lexical.name,pattern)) for pattern in exclusions):
            skipped+=1;continue
        selected.append(file)
    return selected,{'mode':'git-changed-files','base':old,'merge_base':merge,'head':head,
                     **({'worktree_line_endings':policy} if worktree else {}),
                     'include_worktree':worktree,'changed_paths':len(names),'selected_documents':len(selected),'excluded_paths':skipped,
                     'definition':'Scan current checkout versions of selected changed documents; not only changed lines.'}

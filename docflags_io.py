"""Bound input memory and restrict CI paths without affecting explicit local use."""
from pathlib import Path
import os
import stat

MAX_DOCUMENT_BYTES = 16 * 1024 * 1024
MAX_CATALOG_BYTES = 4 * 1024 * 1024
MAX_BASELINE_BYTES = 32 * 1024 * 1024
MAX_HELP_BYTES = 16 * 1024 * 1024
MAX_DOCUMENT_LINES = 200_000

# Aggregate limits for ordinary lint/audit invocations. Target/discovery modes
# retain their own smaller, explicit partial-report budgets.
MAX_SCAN_FILES=2048
MAX_SCAN_BYTES=128*1024*1024
MAX_SCAN_RECORDS=100_000
MAX_SCAN_FINDINGS=20_000


class DocumentBudget:
    """One invocation's input and output limits; never a partial success."""
    def __init__(self):
        self.files=0;self.bytes=0;self.records=0;self.findings=0

    def read(self,path):
        if self.files>=MAX_SCAN_FILES:raise ValueError('document count budget exceeded; narrow the selection')
        remaining=MAX_SCAN_BYTES-self.bytes
        try:text=read_text(path,min(MAX_DOCUMENT_BYTES,remaining))
        except ValueError as exc:
            if remaining<MAX_DOCUMENT_BYTES and 'input exceeds' in str(exc):
                raise ValueError('total input byte budget exceeded; narrow the selection') from exc
            raise
        self.files+=1;self.bytes+=len(text.encode('utf-8'))
        return text

    def observe_records(self,count=1):
        if self.records+count>MAX_SCAN_RECORDS:raise ValueError('audit record budget exceeded; narrow the selection')
        self.records+=count

    def observe_findings(self,count):
        if self.findings+count>MAX_SCAN_FINDINGS:raise ValueError('audit finding budget exceeded; narrow the selection')
        self.findings+=count


def reject_duplicate_keys(pairs):
    out={}
    for key,value in pairs:
        if key in out:
            raise ValueError(f'duplicate JSON key {key!r}')
        out[key]=value
    return out


def safe_path_text(path):
    value=str(path)
    if any(ord(c)<32 or 127<=ord(c)<160 or 0xD800<=ord(c)<=0xDFFF or ord(c) in (0x2028,0x2029) for c in value):
        raise ValueError(f'path contains control characters: {value!r}')
    return value


def read_text(path, max_bytes=MAX_DOCUMENT_BYTES):
    safe_path_text(path)
    path=Path(path)
    if not path.is_file():
        raise ValueError(f'{path}: expected a regular file')
    # Nonblocking open and descriptor-level validation also handle a file
    # replaced by a FIFO/device between path validation and open. This is
    # not a general filesystem sandbox against hostile concurrent writes.
    fd=os.open(path,os.O_RDONLY|getattr(os,'O_NONBLOCK',0)|getattr(os,'O_BINARY',0))
    with os.fdopen(fd,'rb') as f:
        info=os.fstat(f.fileno())
        if not stat.S_ISREG(info.st_mode):raise ValueError(f'{path}: expected a regular file')
        if info.st_size>max_bytes:raise ValueError(f'{path}: input exceeds {max_bytes} bytes')
        raw=f.read(max_bytes+1)
    if len(raw)>max_bytes:
        raise ValueError(f'{path}: input exceeds {max_bytes} bytes')
    try:
        return raw.decode('utf-8')
    except UnicodeDecodeError as err:
        raise ValueError(f'{path}: expected UTF-8 input') from err


def validate_document_shape(text):
    """Bound the line index memory used by document scanners and reports."""
    if not isinstance(text,str):raise ValueError('documentation must be text')
    if len(text)<=MAX_DOCUMENT_LINES:return
    count=text.count('\n')+text.count('\r')-text.count('\r\n')
    count+=sum(text.count(c) for c in '\v\f\x1c\x1d\x1e\x85\u2028\u2029')
    if text and text[-1] not in '\r\n\v\f\x1c\x1d\x1e\x85\u2028\u2029':count+=1
    if count>MAX_DOCUMENT_LINES:raise ValueError(f'document exceeds {MAX_DOCUMENT_LINES} logical lines')


def workspace_path(root,path,*,directory=False,file=False):
    safe_path_text(path)
    p=Path(path).resolve(strict=True)
    if not p.is_relative_to(root):
        raise ValueError(f'{path}: input resolves outside the workspace')
    if directory and not p.is_dir():raise ValueError(f'{path}: expected a directory')
    if file and not p.is_file():raise ValueError(f'{path}: expected a regular file')
    if not (p.is_file() or p.is_dir()):raise ValueError(f'{path}: expected a file or directory')
    return p


def validate_workspace(workspace, paths, *, catalog=None, baseline=None, audit_root=None):
    root=Path(workspace).resolve(strict=True)
    if not root.is_dir():raise ValueError('workspace root must be a directory')
    if audit_root is not None:workspace_path(root,audit_root,directory=True)
    for path in paths:workspace_path(root,path)
    if catalog is not None:
        from docflags_config import validate_catalog_references
        real=workspace_path(root,catalog,file=True)
        validate_catalog_references(root,real,allow_internal_parent=True)
    if baseline is not None:workspace_path(root,baseline,file=True)
    return root


def report_target(root,value):
    """Validate an exclusive report output path and existing ancestor scope."""
    root=Path(root).resolve(strict=True);safe_path_text(root);safe_path_text(value);raw=Path(value)
    if not value or raw.is_absolute() or '..' in raw.parts or any(part.casefold()=='.git' for part in raw.parts) or raw.name in {'','.','..'}:
        raise ValueError('use a non-empty, relative report path inside the checkout')
    path=root/raw;parent=path.parent
    if not parent.resolve().is_relative_to(root):raise ValueError('report directory is outside the checkout')
    if any(x.is_symlink() for x in path.parents if x!=root and x.is_relative_to(root)):
        raise ValueError('report directory cannot be a symlink')
    parent.mkdir(parents=True,exist_ok=True)
    if not parent.resolve().is_relative_to(root) or any(x.is_symlink() for x in path.parents if x!=root and x.is_relative_to(root)):
        raise ValueError('report directory is outside the checkout or a symlink')
    if path.exists() or path.is_symlink():raise ValueError('report path already exists')
    return parent.resolve()/path.name


def commit_report(root,value,temporary):
    """Publish the completed temp file without overwriting an existing path."""
    root=Path(root).resolve(strict=True);target=report_target(root,value)
    source=workspace_path(root,temporary,file=True)
    if source.parent!=target.parent:raise ValueError('report temporary file must share its output directory')
    # os.link addresses the destination as a file, never as a directory; if a
    # concurrent writer creates the destination this fails instead of moving
    # or overwriting anything. Hard links are supported by the hosted runners.
    os.link(source,target)

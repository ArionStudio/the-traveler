"""Persist console health and bounded native-log cursors; no desktop operations."""
import json
import re
import inspect
from pathlib import Path
from types import CodeType
from lifecycle import FreshLog, LifecycleError

BYTE_CURSOR_PROTOCOL = "traveler.console.byte-cursor.v1"
TEST_CURSOR_PROTOCOL = "traveler.console.test-generation-only.v1"


def _code_identity(code):
    # Reload changes class identity and source line numbers, not these execution
    # operands. Nested comprehensions must be checked as well as outer methods.
    return (code.co_code, tuple(_code_identity(v) if isinstance(v, CodeType) else v
                               for v in code.co_consts), code.co_names,
            code.co_varnames, code.co_freevars, code.co_cellvars,
            code.co_argcount, code.co_posonlyargcount, code.co_kwonlyargcount,
            code.co_flags, code.co_exceptiontable)


def _method_identity(value):
    kind=type(value)
    if kind in (classmethod,staticmethod):value=value.__func__
    if not inspect.isfunction(value):return None
    return kind, _code_identity(value.__code__), value.__defaults__, value.__kwdefaults__


def _reader_kind(log):
    """Recognize the real reader across reloads; no unknown mock fallback."""
    cls=type(log)
    marker=getattr(cls,'CONSOLE_CURSOR_PROTOCOL',None)
    if (cls.__name__==FreshLog.__name__ and cls.__qualname__==FreshLog.__qualname__ and
        cls.__module__==FreshLog.__module__ and marker in (None,BYTE_CURSOR_PROTOCOL)):
        # Old live objects may predate the marker. Accept only the actual same
        # source and complete byte-reader implementation, never structural duck
        # typing or a generation-only object with a borrowed class name.
        source=inspect.getsourcefile(cls)
        if (source is not None and Path(source).resolve()==Path(inspect.getsourcefile(FreshLog)).resolve() and
            all(_method_identity(cls.__dict__.get(name))==_method_identity(FreshLog.__dict__[name])
                for name in ('__init__','checkpoint','_header','_payload','read')) and
            cls.READ_BUDGET==FreshLog.READ_BUDGET and cls.READ_BLOCK==FreshLog.READ_BLOCK and
            not any(name in vars(log) for name in ('read','checkpoint','_header','_payload'))):
            return 'bytes'
    if marker==TEST_CURSOR_PROTOCOL:
        source=inspect.getsourcefile(cls)
        if (cls.__module__.split('.')[-1].startswith('test_') and source is not None and
            Path(source).resolve().parent==Path(__file__).resolve().parent and
            Path(source).name.startswith('test_') and callable(getattr(log,'read',None)) and
            not any(hasattr(log,name) for name in ('offset','head','head_length','partial'))):
            return 'test-generation'
    raise LifecycleError('Unsupported console log reader; exact byte-cursor protocol required')


def _validated_cursor(value,kind):
    if not isinstance(value,dict) or type(value.get('generation')) is not int or not 0<=value['generation']<=2147483647:
        raise LifecycleError('Invalid persisted console log cursor')
    if kind=='bytes':
        offset=value.get('offset');length=value.get('head_length');head=value.get('head');partial=value.get('partial')
        if (type(offset) is not int or not 0<=offset<=9223372036854775807 or
            type(length) is not int or not 0<=length<=min(128,offset) or
            not isinstance(head,str) or not re.fullmatch('[0-9a-f]{64}',head) or
            not isinstance(partial,str) or len(partial)>2097152 or len(partial)%2 or not re.fullmatch('[0-9a-f]*',partial)):
            raise LifecycleError('Invalid persisted console log offset')
        return offset,length,bytes.fromhex(head),bytes.fromhex(partial)
    if set(value)!={'generation'}:
        raise LifecycleError('Test adapter cannot adopt a native byte cursor')
    return None


def write_state(path, value):
    temporary=path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value,ensure_ascii=False,indent=2))
    temporary.replace(path)


def cursor(log):
    kind=_reader_kind(log)
    value={'generation':getattr(log,'generation',0)}
    if kind=='bytes':
        if not isinstance(log.head,bytes) or not isinstance(log.partial,bytes):
            raise LifecycleError('Initialized native byte cursor required')
        value.update(offset=log.offset,head=log.head.hex() if log.head is not None else None,
                     head_length=log.head_length,partial=log.partial.hex())
    _validated_cursor(value,kind)
    return value


def restore(log, value):
    kind=_reader_kind(log)
    fields=_validated_cursor(value,kind)
    if kind=='bytes':
        log.offset,log.head_length,log.head,log.partial=fields
    log.generation=value['generation']
    return value['generation']


def drain(life, generation):
    """Drain a fixed observed end, capped at 8 MiB; fail on rotation/stall."""
    log=life.log;rows=[]
    kind=_reader_kind(log)
    cursor(log)  # Validate full native fields before any remote read.
    if kind=='bytes':
        def size():
            with log.runner.sftp.open(log.path,'rb') as file:return file.stat().st_size
        end=life.remote_io(size)
        if end-log.offset>8*1024*1024:
            raise LifecycleError('Console native interval exceeds bounded drain')
        for _ in range(32):
            previous=log.offset;rows.extend(life.remote_io(log.read))
            if log.generation!=generation or log.offset>=end:break
            if log.offset<=previous:raise LifecycleError('Console native log drain stalled')
        else:raise LifecycleError('Console native interval exceeded chunk bound')
    else:rows=life.remote_io(log.read)
    if getattr(log,'generation',0)!=generation:
        raise LifecycleError('Console native log rotated; reconciliation required')
    return rows

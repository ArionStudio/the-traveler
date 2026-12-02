"""Run bounded cursor/drain against actual FreshLog with in-memory SFTP files."""
import hashlib
import io
import importlib
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
import unittest
import console_state
from lifecycle import FreshLog,LifecycleError


class MemoryFile(io.BytesIO):
    def stat(self):return SimpleNamespace(st_size=len(self.getbuffer()))


class MemorySFTP:
    def __init__(self):self.data=b'';self.opens=0
    def open(self,path,mode):
        self.opens+=1
        return MemoryFile(self.data)


class CursorTests(unittest.TestCase):
    def setUp(self):
        self.sftp=MemorySFTP();self.runner=SimpleNamespace(sftp=self.sftp)
        self.log=FreshLog(self.runner,path='private-editor.log')
        self.life=SimpleNamespace(log=self.log,remote_io=lambda function:function())
        self.sftp.data=b'first\n';self.log.checkpoint();self.saved=console_state.cursor(self.log)

    def test_restored_real_cursor_preserves_partial_and_reads_only_new_lines(self):
        self.sftp.data+=b'next\npart'
        self.assertEqual(console_state.drain(self.life,0),['next'])
        saved=console_state.cursor(self.log)
        replacement=FreshLog(self.runner,path='private-editor.log');console_state.restore(replacement,saved)
        self.life.log=replacement;self.sftp.data+=b'ial\n'
        self.assertEqual(console_state.drain(self.life,0),['partial'])
        self.assertEqual(replacement.partial,b'')

    def test_rotation_fails_closed_instead_of_adopting_new_log(self):
        self.sftp.data=b'other\n'
        with self.assertRaisesRegex(LifecycleError,'rotated'):console_state.drain(self.life,0)

    def test_invalid_cursors_reject_before_any_sftp_read(self):
        before=self.sftp.opens
        for update in ({'generation':True},{'generation':-1},{'offset':-1},{'head_length':129},
                       {'head':None},{'head':'bad'},{'partial':'0'},{'partial':'ZZ'}):
            with self.subTest(update=update),self.assertRaises(LifecycleError):console_state.restore(self.log,{**self.saved,**update})
        self.assertEqual(self.sftp.opens,before)

    def test_drains_multiple_actual_256k_chunks_to_observed_end(self):
        self.sftp.data+=b'x\n'*300000
        rows=console_state.drain(self.life,0)
        self.assertEqual(len(rows),300000)
        self.assertEqual(self.log.offset,len(self.sftp.data))

    def test_backlog_over_8mib_rejects_before_reading_or_advancing(self):
        self.sftp.data+=b'x'*(8*1024*1024+1)
        with self.assertRaisesRegex(LifecycleError,'bounded drain'):console_state.drain(self.life,0)
        self.assertEqual(console_state.cursor(self.log),self.saved)

    def test_stalled_native_read_is_rejected(self):
        self.sftp.data+=b'next\n'
        self.life.remote_io=lambda function:[] if getattr(function,'__name__','')=='read' else function()
        with self.assertRaisesRegex(LifecycleError,'stalled'):console_state.drain(self.life,0)

    def test_actual_module_reload_keeps_live_reader_full_cursor_and_bounded_drain(self):
        code=r'''
import importlib
from types import SimpleNamespace
import lifecycle,console_state
from test_console_state import MemorySFTP
sftp=MemorySFTP();sftp.data=b'first\n'
old=lifecycle.FreshLog(SimpleNamespace(sftp=sftp),path='owned-editor.log');old.checkpoint()
importlib.reload(lifecycle);importlib.reload(console_state)
assert not isinstance(old,lifecycle.FreshLog)
saved=console_state.cursor(old)
assert set(saved)=={'generation','offset','head','head_length','partial'}
new=lifecycle.FreshLog(old.runner,path=old.path);console_state.restore(new,saved)
sftp.data+=b'next\npart'
life=SimpleNamespace(log=old,remote_io=lambda f:f())
assert console_state.drain(life,0)==['next']
assert old.offset==len(sftp.data) and old.partial==b'part'
console_state.restore(new,console_state.cursor(old));life.log=new;sftp.data+=b'ial\n'
assert console_state.drain(life,0)==['partial']
print('actual reload/full-byte-cursor/drain passed')
'''
        result=subprocess.run([sys.executable,'-c',code],cwd=Path(__file__).parent,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)

    def test_live_reader_predating_marker_uses_exact_old_implementation(self):
        import lifecycle
        source=Path(lifecycle.__file__).read_text().replace(
            '    CONSOLE_CURSOR_PROTOCOL = "traveler.console.byte-cursor.v1"\n','')
        namespace={'__name__':'lifecycle','__file__':lifecycle.__file__}
        exec(compile(source,lifecycle.__file__,'exec'),namespace)
        old=namespace['FreshLog'](self.runner,path=self.log.path)
        self.assertNotIn('CONSOLE_CURSOR_PROTOCOL',type(old).__dict__)
        console_state.restore(old,self.saved)
        self.assertEqual(console_state.cursor(old),self.saved)
        self.life.log=old;self.sftp.data+=b'late\n'
        self.assertEqual(console_state.drain(self.life,0),['late'])

    def test_native_generation_only_restore_never_changes_live_fields(self):
        for value in [{'generation':0},{**self.saved,'offset':True},{**self.saved,'head_length':False}]:
            with self.assertRaises(LifecycleError):console_state.restore(self.log,value)
            self.assertEqual(console_state.cursor(self.log),self.saved)

    def test_unknown_or_borrowed_marker_reader_never_reads_or_mutates(self):
        class Unknown:
            CONSOLE_CURSOR_PROTOCOL=console_state.BYTE_CURSOR_PROTOCOL
            generation=0
            def read(self):raise AssertionError('Unknown reader was called')
        for log in [Unknown(),SimpleNamespace(generation=0,read=lambda:[])]:
            before=vars(log).copy();self.life.log=log
            for operation in [lambda:console_state.cursor(log),lambda:console_state.restore(log,{'generation':0}),lambda:console_state.drain(self.life,0)]:
                with self.assertRaisesRegex(LifecycleError,'Unsupported console log reader'):operation()
                self.assertEqual(vars(log),before)

    def test_modified_native_method_cannot_opt_into_generation_fallback(self):
        self.log.read=lambda:[]
        with self.assertRaisesRegex(LifecycleError,'Unsupported console log reader'):console_state.cursor(self.log)
        with self.assertRaisesRegex(LifecycleError,'Unsupported console log reader'):console_state.restore(self.log,{'generation':0})

    def test_explicit_test_adapter_remains_generation_only_and_rejects_native_fields(self):
        from test_smoke import Log
        log=Log([['test-only']]);self.life.log=log
        self.assertEqual(console_state.cursor(log),{'generation':0})
        self.assertEqual(console_state.restore(log,{'generation':0}),0)
        self.assertEqual(console_state.drain(self.life,0),['test-only'])
        with self.assertRaises(LifecycleError):console_state.restore(log,self.saved)


if __name__=='__main__':unittest.main()

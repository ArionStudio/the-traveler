"""Long native inspector scripts must travel as one pinned stdin payload, not argv."""
import base64
from datetime import timedelta
import hashlib
import io
import json
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import isolated_persistence as p
from test_smoke import NOW

class Channel:
    def __init__(self):self.shutdowns=0;self.timeouts=[];self.eof_received=True;self.closed=False;self.closes=0
    def settimeout(self,t):self.timeouts.append(t)
    def shutdown_write(self):self.shutdowns+=1
    def close(self):self.closes+=1;self.closed=True
    def exit_status_ready(self):return True
    def recv_exit_status(self):return 0

class Stream(io.BytesIO):
    def __init__(self,channel,value=b''):super().__init__(value);self.channel=channel;self.sent=b'';self.writes=0
    def write(self,value):self.sent+=value;self.writes+=1;return len(value)

class NativeRead(unittest.TestCase):
    def setUp(self):
        self.channel=Channel();self.stdin=Stream(self.channel);self.out=Stream(self.channel,b'{"complete":true}');self.err=Stream(self.channel)
        self.calls=[];self.records=[];self.now=NOW;self.return_code=0
        self.channel.recv_exit_status=lambda:self.return_code
        self.channel.recv_ready=lambda:self.out.tell()<len(self.out.getvalue())
        self.channel.recv_stderr_ready=lambda:self.err.tell()<len(self.err.getvalue())
        self.channel.recv=lambda n:self.out.read(n)
        self.channel.recv_stderr=lambda n:self.err.read(n)
        def execute(command,**args):self.calls.append((command,args));return self.stdin,self.out,self.err
        self.life=SimpleNamespace(runner=SimpleNamespace(ssh=SimpleNamespace(exec_command=execute)),not_after=NOW+timedelta(minutes=2),remaining=lambda:30,
            record=lambda name,value:self.records.append((name,value)),remote_io=lambda f,*args:f(*args))
        self.time=patch.object(p,'utc_now',side_effect=lambda:self.now);self.time.start();self.addCleanup(self.time.stop)
    def long_script(self):return "# Unicode notes: Zażółć gęślą jaźń 中文\n"+('# read-only payload padding\n'*450)+'@{complete=$true}|ConvertTo-Json -Compress'
    def wrapper(self):return base64.b64decode(self.calls[0][0].split('EncodedCommand ',1)[1]).decode('utf-16-le')

    def test_long_script_argv_under_8k_full_utf8_once_and_eof_before_read(self):
        script=self.long_script();self.assertGreater(len(base64.b64encode(script.encode('utf-16-le'))),8192)
        self.assertEqual(p.read_json(self.life,script),{'complete':True})
        self.assertEqual(len(self.calls),1);self.assertLess(len(self.calls[0][0]),8192);self.assertEqual(self.calls[0][1]['bufsize'],0)
        self.assertEqual(self.stdin.sent,script.encode('utf-8'));self.assertEqual(self.stdin.writes,1);self.assertEqual(self.channel.shutdowns,1)
        self.assertIn(hashlib.sha256(script.encode()).hexdigest(),self.wrapper())
        self.assertIn('ComputeHash',self.wrapper());self.assertIn('ScriptBlock',self.wrapper())
        self.assertLess(self.wrapper().index('ComputeHash'),self.wrapper().index('ScriptBlock'))
        self.assertIn('1048576',self.wrapper());self.assertIn('UtcNow',self.wrapper());self.assertIn('exit 1',self.wrapper())

    def test_short_script_retains_original_command_and_does_not_write_stdin(self):
        script='@{complete=$true}|ConvertTo-Json -Compress'
        self.assertEqual(p.read_json(self.life,script),{'complete':True});self.assertEqual(self.wrapper(),script)
        self.assertEqual(self.stdin.sent,b'');self.assertEqual(self.channel.shutdowns,0)

    def test_unknown_payload_write_does_not_retry_or_execute_another_command(self):
        def write(value):self.stdin.sent+=value[:10];self.stdin.writes+=1;raise TimeoutError('partial stdin unknown')
        self.stdin.write=write
        with self.assertRaises(TimeoutError):p.read_json(self.life,self.long_script())
        self.assertEqual(len(self.calls),1);self.assertEqual(self.stdin.writes,1)
        self.assertEqual(self.records[-1][0],'isolated-persistence-inspection-failure')

    def test_stale_cutoff_or_overlarge_payload_rejects_before_ssh(self):
        self.life.not_after=NOW
        with self.assertRaises(Exception):p.read_json(self.life,self.long_script())
        self.assertEqual(self.calls,[])
        self.life.not_after=NOW+timedelta(minutes=1)
        with self.assertRaises(Exception):p.read_json(self.life,'x'*1048577)
        self.assertEqual(self.calls,[])

    def test_payload_nonzero_stderr_malformed_and_output_bounds_remain_fatal(self):
        for mode in ('nonzero','stderr','malformed','bound'):
            with self.subTest(mode=mode):
                self.out=Stream(self.channel,b'not json' if mode=='malformed' else b'x'*(p.MAX_JSON+1) if mode=='bound' else b'{"complete":true}')
                self.err=Stream(self.channel,b'native error' if mode=='stderr' else b'');self.stdin=Stream(self.channel);self.return_code=1 if mode=='nonzero' else 0
                self.life.runner.ssh.exec_command=lambda command,**args:(self.stdin,self.out,self.err)
                with self.assertRaises(Exception):p.read_json(self.life,self.long_script())

    def test_timeout_preserves_partial_stdout_and_stderr_without_resubmission(self):
        self.out=Stream(self.channel,b'{"partial":');self.err=Stream(self.channel,b'native guard reached')
        self.channel.exit_status_ready=lambda:False
        clock=[0.0]
        def advance(seconds):clock[0]+=31
        with patch.object(p.time,'monotonic',side_effect=lambda:clock[0]),patch.object(p.time,'sleep',side_effect=advance):
            with self.assertRaises(TimeoutError):p.read_json(self.life,self.long_script())
        evidence=self.records[-1][1]
        self.assertEqual(evidence['stdout'],'{"partial":');self.assertEqual(evidence['stderr'],'native guard reached')
        self.assertEqual(evidence['errorType'],'TimeoutError');self.assertEqual(evidence['phase'],'native_output')
        self.assertEqual(len(self.calls),1);self.assertEqual(self.stdin.writes,1)

    def test_stderr_overflow_is_drained_before_stdout_eof_and_rejects_immediately(self):
        self.out=Stream(self.channel,b'');self.err=Stream(self.channel,b'x'*20000)
        self.channel.exit_status_ready=lambda:False
        with self.assertRaisesRegex(Exception,'stderr exceeds bound'):p.read_json(self.life,self.long_script())
        evidence=self.records[-1][1]
        self.assertEqual(evidence['stderrObservedBytes'],8193);self.assertEqual(len(self.calls),1)

    def test_utc_cutoff_during_output_wait_rejects_even_with_lifecycle_time_remaining(self):
        self.channel.exit_status_ready=lambda:False
        with patch.object(p.time,'sleep',side_effect=lambda seconds:setattr(self,'now',NOW+timedelta(minutes=3))):
            with self.assertRaises(TimeoutError):p.read_json(self.life,self.long_script())
        self.assertEqual(len(self.calls),1);self.assertEqual(self.records[-1][1]['stdout'],'{"complete":true}')

    def test_ssh_open_time_consumes_original_budget_before_stdin_write(self):
        clock=[0.0];execute=self.life.runner.ssh.exec_command
        def slow_execute(command,**args):
            result=execute(command,**args);clock[0]=31;return result
        self.life.runner.ssh.exec_command=slow_execute
        with patch.object(p.time,'monotonic',side_effect=lambda:clock[0]):
            with self.assertRaises(TimeoutError):p.read_json(self.life,self.long_script())
        self.assertEqual(self.stdin.writes,0);self.assertEqual(len(self.calls),1)
        self.assertEqual(self.records[-1][1]['phase'],'stdin_write')

    def test_actual_paramiko_channel_drains_both_buffers_and_exit_receipt(self):
        import paramiko
        channel=paramiko.Channel(1);channel.active=True;channel.transport=SimpleNamespace(_send_user_message=lambda message:None,_unlink_channel=lambda number:None)
        channel._feed(b'{"complete":true}')
        channel.in_stderr_buffer.feed(b'')
        channel.exit_status=0;channel.status_event.set();channel.eof_received=True
        self.stdin=Stream(self.channel);self.out=Stream(channel);self.err=Stream(channel)
        self.life.runner.ssh.exec_command=lambda command,**args:(self.stdin,self.out,self.err)
        self.assertEqual(p.read_json(self.life,self.long_script()),{'complete':True})
        self.assertEqual(self.stdin.writes,1)

    def test_actual_paramiko_exit_status_before_data_waits_for_eof_and_tail(self):
        import paramiko
        channel=paramiko.Channel(2);channel.active=True;channel.transport=SimpleNamespace(_send_user_message=lambda message:None,_unlink_channel=lambda number:None);channel.exit_status=0;channel.status_event.set()
        self.stdin=Stream(self.channel);self.out=Stream(channel);self.err=Stream(channel)
        self.life.runner.ssh.exec_command=lambda command,**args:(self.stdin,self.out,self.err)
        delivered=[]
        def arrive(seconds):
            self.assertFalse(channel.eof_received)
            channel._feed(b'{"complete":true}')
            channel.eof_received=True;delivered.append(True)
        with patch.object(p.time,'sleep',side_effect=arrive):
            self.assertEqual(p.read_json(self.life,self.long_script()),{'complete':True})
        self.assertEqual(delivered,[True]);self.assertEqual(self.stdin.writes,1)

    def test_exact_exec_channel_closed_on_success_rejection_and_partial_write(self):
        self.assertEqual(p.read_json(self.life,self.long_script()),{'complete':True})
        self.assertEqual(self.channel.closes,1)
        self.channel.closed=False;self.channel.closes=0;self.err=Stream(self.channel,b'native rejected')
        self.out=Stream(self.channel,b'{}');self.stdin=Stream(self.channel)
        with self.assertRaises(Exception):p.read_json(self.life,self.long_script())
        self.assertEqual(self.channel.closes,1)
        self.channel.closed=False;self.channel.closes=0
        self.stdin=Stream(self.channel)
        self.stdin.write=lambda value:(_ for _ in ()).throw(TimeoutError('unknown stdin'))
        with self.assertRaises(TimeoutError):p.read_json(self.life,self.long_script())
        self.assertEqual(self.channel.closes,1)
        self.assertEqual(len(self.calls),3)

    def test_actual_paramiko_file_close_does_not_release_channel_but_inspector_does(self):
        import paramiko
        channel=paramiko.Channel(3)
        channel.transport=SimpleNamespace(_send_user_message=lambda message:None,_unlink_channel=lambda number:None)
        channel.active=True;channel.eof_sent=True
        incoming=channel.makefile_stdin('wb',0);out=channel.makefile('rb',0);err=channel.makefile_stderr('rb',0)
        out.close();err.close();incoming.close()
        self.assertFalse(channel.closed) # Reproduces the old cleanup leak.
        channel._feed(b'{"complete":true}');channel.exit_status=0;channel.status_event.set();channel.eof_received=True
        self.life.runner.ssh.exec_command=lambda command,**args:(Stream(self.channel),channel.makefile('rb',0),channel.makefile_stderr('rb',0))
        self.assertEqual(p.read_json(self.life,self.long_script()),{'complete':True})
        self.assertTrue(channel.closed)

if __name__=='__main__':unittest.main()

"""Long native inspector scripts must travel as one pinned stdin payload, not argv."""
import base64
from datetime import timedelta
import hashlib
import io
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import isolated_persistence as p
from test_smoke import NOW

class Channel:
    def __init__(self):self.shutdowns=0;self.timeouts=[]
    def settimeout(self,t):self.timeouts.append(t)
    def shutdown_write(self):self.shutdowns+=1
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

if __name__=='__main__':unittest.main()

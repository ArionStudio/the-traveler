"""Real FreshLog restoration against exact raw receipt bytes; no Windows IO."""
import copy
import io
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
import isolated_persistence as p
import lifecycle
import persistence_cursor_repair as repair
from test_persistence_renewal import Renewal

class CursorRepair(unittest.TestCase):
    setUp=Renewal.setUp
    tearDown=Renewal.tearDown
    observe=Renewal.observe
    log_proof=Renewal.log_proof
    proof_now=Renewal.proof_now
    arm=Renewal.arm
    inputs=Renewal.inputs
    prepare=Renewal.prepare
    def setup_raw(self):
        self.prepare();self.health_path=self.life.directory/'console-session-state.json'
        self.health=json.loads(self.health_path.read_text());self.state=json.loads(self.broker.path.read_text())
        def line(prefix,fields):return prefix+'|'+'|'.join(k+'='+v for k,v in fields.items())+'\r\n'
        self.raw=(self.observation['nativeLog']+'\n'+line('TRAVELER_TEST',self.health['receipt'])+line('TRAVELER_PERSISTENCE',self.state['receipt'])+'ordinary log\n').encode()
        self.snapshot=self.life.directory/'raw.log';self.snapshot.write_bytes(self.raw)
        self.observation.update(nativeLog=self.raw.decode(),nativeLogSHA256=p.profile.sha(self.raw),nativeLogSnapshot=self.log_proof(self.raw.decode()))
        owner=self
        class File(io.BytesIO):
            def stat(self):return SimpleNamespace(st_size=len(owner.remote),st_mtime=owner.observation['nativeLogModifiedSeconds'])
        self.remote=self.raw;self.runner.sftp=SimpleNamespace(open=lambda *a:File(self.remote))
        self.life.log=lifecycle.FreshLog(self.runner,self.manifest['runtimeRoot']+'/bin/editor.log')
        return self.raw
    def repair(self):return repair.repair_missing_cursors(self.broker,self.snapshot,timeout=.5)

    def test_exact_offsets_original_bytes_and_timestamp_preserved(self):
        self.setup_raw();before=len(self.inputs());state_bytes=self.broker.path.read_bytes();health_bytes=self.health_path.read_bytes()
        result=self.repair();state=json.loads(self.broker.path.read_text());health=json.loads(self.health_path.read_text())
        self.assertEqual(len(self.inputs()),before)
        self.assertEqual(health['observedAtUtc'],self.health['observedAtUtc'])
        self.assertEqual(self.raw[result['armCursor']['offset']-2:result['armCursor']['offset']],b'\r\n')
        self.assertLess(result['armCursor']['offset'],len(self.raw))
        self.assertEqual(state['logCursor'],result['armCursor'])
        archive=Path(state['cursorRepair']).parent
        self.assertEqual((archive/'state-before.json').read_bytes(),state_bytes)
        self.assertEqual((archive/'health-before.json').read_bytes(),health_bytes)
        with self.assertRaises(lifecycle.LifecycleError):self.repair()

    def test_duplicate_or_late_foreign_receipt_cannot_reconstruct(self):
        self.setup_raw()
        for suffix in (b'TRAVELER_TEST|operation=begin|request_token=999\n',b'TRAVELER_PERSISTENCE|request=999\n',b'ProcessUnconscious\n'):
            with self.assertRaises(lifecycle.LifecycleError):repair.receipt_cursors(self.raw+suffix,self.health,self.state)
        with self.assertRaises(lifecycle.LifecycleError):repair.receipt_cursors(self.raw+self.raw,self.health,self.state)

    def test_current_prefix_mismatch_does_not_commit(self):
        self.setup_raw();self.snapshot.write_bytes(b'changed'+self.raw)
        with self.assertRaisesRegex(lifecycle.LifecycleError,'not a prefix'):self.repair()
        self.assertEqual(json.loads(self.broker.path.read_text())['logCursor'],{'generation':0})

    def test_late_native_after_inspector_is_drained(self):
        self.setup_raw();original=self.broker._target
        def target(main):
            original(main);self.remote+=b'TRAVELER_TEST|operation=begin|request_token=999\n'
        self.broker._target=target
        with self.assertRaisesRegex(lifecycle.LifecycleError,'Late native'):self.repair()
        self.assertFalse((self.life.directory/'persistence-cursor-repair-201').exists())

    def test_late_unknown_input_and_stage_reservation_reject(self):
        self.setup_raw();original=self.broker._target
        def target(main):
            original(main);self.life.record('unknown-request',{'action':'typekeys','id':'f'*32,'outcome':'unknown'})
        self.broker._target=target
        with self.assertRaisesRegex(lifecycle.LifecycleError,'Later or uncertain input'):self.repair()

    def test_missing_input_evidence_or_save_reservation_reject(self):
        self.setup_raw();(self.life.directory/'isolated-persistence-201-save.json').write_text('{}')
        with self.assertRaisesRegex(lifecycle.LifecycleError,'Later persistence reservation'):self.repair()

if __name__=='__main__':unittest.main()

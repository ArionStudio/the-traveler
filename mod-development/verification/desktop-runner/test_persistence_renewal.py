"""Protection renewal uses actual broker/native persistence receipt pipeline."""
import copy
import json
from datetime import timedelta
from unittest.mock import patch
import unittest
import isolated_persistence as p
import native_map
import lifecycle
import test_smoke as fixture
from test_isolated_persistence import Persistence,NOW

class Renewal(unittest.TestCase):
    setUp=Persistence.setUp
    tearDown=Persistence.tearDown
    observe=Persistence.observe
    log_proof=Persistence.log_proof
    proof_now=Persistence.proof_now
    arm=Persistence.arm
    stage=Persistence.stage
    inputs=Persistence.inputs

    def prepare(self):
        path=self.life.directory/'console-session-state.json'
        health=json.loads(path.read_text())
        health['receipt'].update(world_path='levels/test.w2w',lock_handle='3',game_paused='true',game_time_paused='true',closing_schema='1',close_prepared='false')
        p.write_state(path,health);self.arm()
        self.renew_lines=[fixture.native_line('status',501)+'|world_path=levels/test.w2w|lock_handle=3|game_paused=true|game_time_paused=true|closing_schema=1|close_prepared=false']
        original=self.runner.request
        def request(action,**data):
            result=original(action,**data)
            if action=='key' and data.get('key')=='ENTER' and self.command.startswith('traveler_test_status('):
                self.log.chunks.append(list(self.renew_lines))
            return result
        self.runner.request=request
        return health

    def renew(self,request_token=501):return self.broker.renew_protection(self.proof_now(),token=201,request_token=request_token,timeout=.5)

    def test_expired_begin_renew_then_one_save_preserves_native_session(self):
        old=self.prepare();old['observedAtUtc']=(NOW-timedelta(minutes=5)).isoformat()
        path=self.life.directory/'console-session-state.json';p.write_state(path,old)
        state=json.loads(self.broker.path.read_text());state['originalProtection']=old;p.write_state(self.broker.path,state)
        with self.assertRaisesRegex(lifecycle.LifecycleError,'stale'):self.stage('save')
        self.assertFalse((self.life.directory/'isolated-persistence-201-save.json').exists())
        self.assertTrue(self.renew()['protectionRenewed'])
        self.assertEqual(self.broker.state['sessionToken'],37)
        self.assertEqual(self.broker.state['originalProtection'],old)
        self.assertEqual(self.stage('save')['stage'],'save_completed')
        with self.assertRaises(lifecycle.LifecycleError):self.stage('save')
        self.assertEqual(sum(1 for action,data in self.inputs() if '_save(' in data.get('text','')),1)

    def test_generic_status_cannot_authorize_save(self):
        self.prepare();path=self.life.directory/'console-session-state.json';health=json.loads(path.read_text());health['receipt'].update(operation='status',request_token='999');p.write_state(path,health)
        with self.assertRaisesRegex(lifecycle.LifecycleError,'Original protected Begin'):self.stage('save')
        with self.assertRaisesRegex(lifecycle.LifecycleError,'Unowned session'):self.renew()

    def test_duplicate_foreign_begin_wrong_world_lock_pause_reject(self):
        for mutation in ('duplicate','begin','world','lock','pause'):
            with self.subTest(mutation=mutation):
                # Each failed attempt is permanently unknown; use a fresh fixture.
                case=Renewal();case.setUp()
                try:
                    case.prepare()
                    if mutation=='duplicate':case.renew_lines*=2
                    else:
                        old,new={'begin':('operation=status','operation=begin'),'world':('levels/test.w2w','levels/other.w2w'),'lock':('lock_handle=3','lock_handle=4'),'pause':('game_time_paused=true','game_time_paused=false')}[mutation]
                        case.renew_lines=[case.renew_lines[0].replace(old,new)]
                    with case.assertRaises(lifecycle.LifecycleError):case.renew()
                    case.assertEqual(json.loads(case.broker.path.read_text())['phase'],'unknown')
                    with case.assertRaises(lifecycle.LifecycleError):case.stage('save')
                finally:case.tearDown()

    def test_late_transition_after_inspection_rejects_and_keeps_unknown(self):
        self.prepare();original=self.broker._inspect;count=0
        def inspect():
            nonlocal count
            value=original();count+=1
            if count==2:self.log.chunks.append([fixture.native_line('begin',999)])
            return value
        self.broker._inspect=inspect
        with self.assertRaisesRegex(lifecycle.LifecycleError,'Foreign'):self.renew()
        self.assertEqual(json.loads(self.broker.path.read_text())['phase'],'unknown')

    def test_save_completion_allows_owned_replacement_lock_then_fences_it(self):
        self.prepare();self.renew();self.stage('save')
        self.renew_lines=[self.renew_lines[0].replace('request_token=501','request_token=502').replace('lock_handle=3','lock_handle=4')]
        self.assertTrue(self.renew(502)['protectionRenewed'])
        self.renew_lines=[self.renew_lines[0].replace('request_token=502','request_token=503').replace('lock_handle=4','lock_handle=5')]
        with self.assertRaisesRegex(lifecycle.LifecycleError,'Owned lock changed'):self.renew(503)

    def test_timeout_never_replays_or_saves(self):
        self.prepare();self.renew_lines=[]
        with self.assertRaises(lifecycle.LifecycleError):self.renew()
        before=len(self.inputs())
        with self.assertRaises(lifecycle.LifecycleError):self.renew(502)
        with self.assertRaises(lifecycle.LifecycleError):self.stage('save')
        self.assertEqual(len(self.inputs()),before)

    def test_intervening_begin_refuses_before_input(self):
        self.prepare();self.log.chunks.append([fixture.native_line('begin',999)]);before=len(self.inputs())
        with self.assertRaises(lifecycle.LifecycleError):self.renew()
        self.assertEqual(len(self.inputs()),before)

    def test_renewed_proof_still_expires_and_external_changes_reject(self):
        self.prepare();self.renew();path=self.life.directory/'console-session-state.json'
        with patch.object(native_map,'utc_now',return_value=NOW+timedelta(seconds=121)):
            with self.assertRaisesRegex(lifecycle.LifecycleError,'stale'):self.stage('save')
        health=json.loads(path.read_text());health['receipt']['lock_handle']='9';p.write_state(path,health)
        with self.assertRaisesRegex(lifecycle.LifecycleError,'renewal proof changed'):self.stage('save')

if __name__=='__main__':unittest.main()

"""Actual native-helper receipts through the driver; Windows boundaries mocked."""
import hashlib
import json
import subprocess
from pathlib import Path
from datetime import timedelta
import unittest
from unittest.mock import patch

from client import RequestTimeout
import lifecycle as life
import native_map
import console_state
import test_smoke as fixture
from test_smoke import native_line, NOW
import test_map_lifecycle as native


class NativeMapDriverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Execute the actual owned WS helper, not a hand-written receipt model.
        code=native.session.PREAMBLE+native.transpile(native.SOURCE.read_text())+'\n'+native.BOUNDARIES+r'''
        reset();begin();const groups=[];
        function save(){groups.push(logs.splice(0));}
        theGame.traveler_test_map_open(10);save();allocate();
        theGame.traveler_test_map_status(10,11);save();
        onHide=()=>{root=null;anyMenu=false;};
        theGame.traveler_test_map_close(10,12);save();
        theGame.traveler_test_map_status(10,13);save();
        console.log(JSON.stringify(groups));
        '''
        cls.actual=json.loads(subprocess.run(['node','-e',code],text=True,capture_output=True,check=True).stdout)

    def setUp(self):
        fixture.DriverTests.setUp(self)
        self.life.not_after=NOW+timedelta(hours=1)
        self.patches.extend([patch.object(native_map,'utc_now',return_value=NOW),patch.object(life,'utc_now',return_value=NOW)])
        for p in self.patches[-2:]:p.start()
        self.driver.execute('begin',self.proof,request_token=37,timeout=.5)
        self.runner.jobs=[];self.command=None;self.responses=list(self.actual)
        self.map=native_map.NativeMapDriver(self.life)
        self.proof_serial=1
        original=self.runner.request
        def request(action,**data):
            response=original(action,**data)
            if action=='typekeys':self.command=data['text']
            if action=='key' and data.get('key')=='ENTER' and self.command.startswith('traveler_test_map_'):
                if self.responses:self.log.chunks.append(self.responses.pop(0))
            return response
        self.runner.request=request

    def tearDown(self):fixture.DriverTests.tearDown(self)
    def inputs(self):return fixture.DriverTests.inputs(self)
    def proof_now(self):
        value={**self.proof,'id':f'{self.proof_serial:032x}','windowRect':[100,100,2000,1200],
               'evidenceSHA256':hashlib.sha256(Path(self.proof['evidencePath']).read_bytes()).hexdigest()}
        self.proof_serial+=1
        # Actual fresh worker geometry, not a hard-coded acceptance assumption.
        value['windowRect']=self.runner.request('status')['windows'][0]['rect']
        return value
    def open(self,token=10):return self.map.open(self.proof_now(),request_token=token,timeout=.5)
    def configured(self):
        self.open();return self.map.status(self.proof_now(),map_token=10,request_token=11,timeout=.5)
    def state(self):return json.loads(self.map.path.read_text())

    def test_actual_native_receipts_open_configure_close_closed_with_one_command_each(self):
        opened=self.open();configured=self.map.status(self.proof_now(),map_token=10,request_token=11,timeout=.5)
        closing=self.map.close(self.proof_now(),map_token=10,request_token=12,timeout=.5)
        closed=self.map.status(self.proof_now(),map_token=10,request_token=13,timeout=.5)
        self.assertEqual([r['receipt']['phase'] for r in (opened,configured,closing,closed)],['requested','configured','closing','closed'])
        self.assertTrue(configured['nativeConfigured'])
        for result in (opened,configured,closing,closed):
            for key in ('readyVerified','mapRenderedVerified','keyboardVerified','smokeVerified'):self.assertFalse(result[key])
            self.assertEqual(result['state'],'visual_pending')
            self.assertTrue(Path(result['capture']['file']).exists())
            self.assertFalse(result['consoleProofTemplate']['consoleOpenVerified'])
            self.assertFalse(result['consoleProofTemplate']['consoleInputEmptyVerified'])
        self.assertEqual([d.get('text') for a,d in self.inputs() if a=='typekeys'],[
            'traveler_test_map_open(10)','traveler_test_map_status(10,11)',
            'traveler_test_map_close(10,12)','traveler_test_map_status(10,13)'])
        self.assertEqual(len(self.inputs()),8)
        for token in range(10,14):
            reservation=json.loads((self.life.directory/f'native-map-request-{token}.json').read_text())
            self.assertEqual(len(reservation['inputIds']),2)

    def test_state_survives_new_driver_instance_with_exact_map_token(self):
        self.open();fresh=native_map.NativeMapDriver(self.life)
        result=fresh.status(self.proof_now(),map_token=10,request_token=11,timeout=.5)
        self.assertEqual(result['receipt']['phase'],'configured')
        self.assertEqual(fresh.state['mapToken'],10)

    def test_no_healthy_session_receipt_never_dispatches(self):
        (self.life.directory/'console-session-state.json').unlink()
        with self.assertRaisesRegex(life.LifecycleError,'healthy'):self.open()
        self.assertEqual(self.inputs(),[])

    def test_same_process_health_from_different_main_window_cannot_be_adopted(self):
        path=self.life.directory/'console-session-state.json';data=json.loads(path.read_text())
        data['identity']['hwnd']=999;path.write_text(json.dumps(data))
        with self.assertRaisesRegex(life.LifecycleError,'different main window'):self.open()
        self.assertEqual(self.inputs(),[])

    def test_unhealthy_old_schema_source_or_foreign_owner_refuses_before_input(self):
        path=self.life.directory/'console-session-state.json';original=json.loads(path.read_text())
        for change in ('unhealthy','schema','source','owner','expired','missinghealth'):
            data=json.loads(json.dumps(original))
            if change=='unhealthy':data['healthy']=False
            if change=='schema':data['receipt']['ready_schema']='1'
            if change=='source':data['receipt']['source_token']='foreign'
            if change=='owner':data['identity']['pid']=101
            if change=='expired':data['observedAtUtc']=(NOW-timedelta(seconds=121)).isoformat()
            if change=='missinghealth':data['receipt']['alive']='false'
            path.write_text(json.dumps(data))
            with self.subTest(change=change),self.assertRaises(life.LifecycleError):self.open()
        self.assertEqual(self.inputs(),[])

    def test_failed_or_ended_session_command_invalidates_old_healthy_proof(self):
        self.log.chunks=[[native_line('status',38,error='10')]]
        with self.assertRaises(life.LifecycleError):self.driver.execute('status',self.proof_now(),request_token=38,timeout=.5)
        before=len(self.inputs())
        with self.assertRaisesRegex(life.LifecycleError,'invalidated'):self.open()
        self.assertEqual(len(self.inputs()),before)
        self.assertFalse(json.loads((self.life.directory/'console-session-state.json').read_text())['healthy'])

    def test_intervening_death_loading_session_end_or_foreign_helper_blocks_before_input(self):
        for line in ('ProcessUnconscious',"NoSave lock 'LoadingScreen'",native_line('end',999,cleanup=True),
                     self.actual[0][-1].replace('request_token=10','request_token=999')):
            self.log.chunks=[[line]]
            with self.subTest(line=line),self.assertRaises(life.LifecycleError):self.open()
        self.assertEqual(self.inputs(),[])

    def test_native_rejection_never_reports_or_caches_configured(self):
        self.responses=[[self.actual[0][-1].replace('phase=requested|reason=','phase=rejected|reason=existing_menu').replace('request_accepted=true','request_accepted=false')]]
        with self.assertRaisesRegex(life.LifecycleError,'existing_menu'):self.open()
        self.assertIsNone(self.map.last_receipt);self.assertEqual(self.state()['phase'],'unknown')
        self.assertEqual(len(self.inputs()),2)

    def test_bad_tokens_injection_operations_and_foreign_map_do_not_type(self):
        for operation,request,map_token in (('open();evil',10,None),('open',True,None),('open',0,None),('open',2147483648,None),('status',11,0),('close',11,'10'),('open',10,10)):
            with self.subTest(operation=operation,request=request),self.assertRaises(ValueError):
                self.map.execute_map(operation,self.proof_now(),request_token=request,map_token=map_token)
        with self.assertRaisesRegex(life.LifecycleError,'Foreign'):self.map.status(self.proof_now(),map_token=10,request_token=11)
        self.assertEqual(self.inputs(),[])

    def test_close_requires_prior_configured_and_wrong_token_never_closes(self):
        self.open();before=len(self.inputs())
        with self.assertRaisesRegex(life.LifecycleError,'configured'):self.map.close(self.proof_now(),map_token=10,request_token=11)
        with self.assertRaisesRegex(life.LifecycleError,'Foreign'):self.map.status(self.proof_now(),map_token=9,request_token=11)
        self.assertEqual(len(self.inputs()),before)

    def test_duplicate_open_and_used_or_decreasing_tokens_never_replay(self):
        self.open();before=len(self.inputs())
        for token in (10,9,12):
            with self.subTest(token=token),self.assertRaises(life.LifecycleError):self.open(token)
        self.assertEqual(len(self.inputs()),before)

    def test_unknown_character_delivery_reserves_request_without_enter_or_retry(self):
        self.runner.timeout_action='typekeys'
        with self.assertRaisesRegex(life.LifecycleError,'recover ID'):self.open()
        self.runner.timeout_action=None
        with self.assertRaisesRegex(life.LifecycleError,'already used'):self.open()
        self.assertEqual([a for a,_ in self.inputs()],['typekeys'])
        self.assertTrue((self.life.directory/'native-map-request-10.json').exists())

    def test_unknown_enter_keeps_identity_for_status_without_open_replay(self):
        self.runner.timeout_action='key'
        with self.assertRaisesRegex(life.LifecycleError,'recover ID'):self.open()
        self.runner.timeout_action=None;self.responses=[self.actual[1]]
        result=self.map.status(self.proof_now(),map_token=10,request_token=11,timeout=.5)
        self.assertEqual(result['receipt']['phase'],'configured')
        self.assertEqual(sum(a=='typekeys' and d['text']=='traveler_test_map_open(10)' for a,d in self.inputs()),1)

    def test_close_attempt_cannot_be_repeated_even_after_unknown_enter(self):
        self.configured();self.runner.timeout_action='key'
        with self.assertRaises(life.LifecycleError):self.map.close(self.proof_now(),map_token=10,request_token=12,timeout=.5)
        self.runner.timeout_action=None;before=len(self.inputs())
        with self.assertRaisesRegex(life.LifecycleError,'previous close|configured'):self.map.close(self.proof_now(),map_token=10,request_token=13)
        self.assertEqual(len(self.inputs()),before)

    def test_configured_field_correlation_duplicate_and_overclaim_reject(self):
        line=self.actual[0][-1]
        variants=[line.replace('schema=1','schema=2'),line.replace('map_token=10','map_token=9'),
                  line.replace('operation=open','operation=status'),line+'|phase=requested',
                  line.replace('ready=false','ready=true'),line.replace('configured=false','configured=true')]
        for index,bad in enumerate(variants):
            token=10+index;self.map.path.unlink(missing_ok=True);self.responses=[[bad.replace('request_token=10',f'request_token={token}').replace('map_token=10',f'map_token={token}')]]
            with self.subTest(bad=bad),self.assertRaises(life.LifecycleError):self.open(token)
        self.assertIsNone(self.map.last_receipt)

    def test_missing_receipt_times_out_without_retry(self):
        self.responses=[[]]
        with self.assertRaisesRegex(life.LifecycleError,'deadline'):self.open()
        self.assertEqual(len(self.inputs()),2)

    def test_death_after_receipt_during_second_drain_or_capture_invalidates(self):
        original=self.runner.capture_download
        def dying(response,path):original(response,path);self.log.chunks.append(['ProcessUnconscious'])
        self.runner.capture_download=dying
        with self.assertRaisesRegex(life.LifecycleError,'Death'):self.open()
        self.assertIsNone(self.map.last_receipt);self.assertEqual(self.state()['phase'],'unknown')

    def test_foreground_geometry_and_hash_changes_withhold_input(self):
        proof=self.proof_now();proof['windowRect']=[1,2,3,4]
        with self.assertRaisesRegex(life.LifecycleError,'geometry/hash'):self.map.open(proof,request_token=10)
        proof=self.proof_now();proof['evidenceSHA256']='0'*64
        with self.assertRaisesRegex(life.LifecycleError,'geometry/hash'):self.map.open(proof,request_token=10)
        self.runner.lose_focus=True
        with self.assertRaisesRegex(life.LifecycleError,'foreground'):self.open()
        self.assertEqual(self.inputs(),[])

    def test_expired_lease_and_session_changed_never_send_any_key(self):
        self.life.not_after=NOW
        with self.assertRaisesRegex(life.LifecycleError,'unexpired'):self.open()
        self.life.not_after=NOW+timedelta(hours=1);self.life.session['state']='game_close_started'
        with self.assertRaises(life.LifecycleError):self.open()
        self.assertEqual(self.inputs(),[])

    def test_log_rotation_before_command_withholds_all_input(self):
        original=self.log.read
        def rotated():self.log.generation+=1;return original()
        self.log.read=rotated
        with self.assertRaisesRegex(life.LifecycleError,'rotated'):self.open()
        self.assertEqual(self.inputs(),[])

    def test_manual_map_close_between_calls_is_not_adopted(self):
        self.configured();self.log.chunks=[['StartFade_fadeOut = OnClosingMenu']];before=len(self.inputs())
        with self.assertRaisesRegex(life.LifecycleError,'outside'):self.map.status(self.proof_now(),map_token=10,request_token=12)
        self.assertEqual(len(self.inputs()),before)

    def test_pending_status_is_observation_only_not_configured_or_automatic_poll(self):
        self.open();self.responses=[[self.actual[1][-1].replace('phase=configured','phase=pending').replace('configured=true','configured=false')]]
        result=self.map.status(self.proof_now(),map_token=10,request_token=11,timeout=.5)
        self.assertEqual(result['receipt']['phase'],'pending');self.assertFalse(result['nativeConfigured'])
        self.assertEqual(len(self.inputs()),4)

    def test_same_receipt_repeated_is_ambiguous_not_success(self):
        self.responses=[[self.actual[0][-1]]*2]
        with self.assertRaisesRegex(life.LifecycleError,'Ambiguous'):self.open()
        self.assertIsNone(self.map.last_receipt)

    def test_delayed_owned_close_can_report_still_configured_then_closed(self):
        self.configured();self.map.close(self.proof_now(),map_token=10,request_token=12,timeout=.5)
        self.responses=[[self.actual[1][-1].replace('request_token=11','request_token=13')]]
        self.map.status(self.proof_now(),map_token=10,request_token=13,timeout=.5)
        self.log.chunks=[['StartFade_fadeOut = OnClosingMenu']]
        self.responses=[[self.actual[3][-1].replace('request_token=13','request_token=14')]]
        result=self.map.status(self.proof_now(),map_token=10,request_token=14,timeout=.5)
        self.assertEqual(result['receipt']['phase'],'closed')

    def test_health_refresh_from_session_status_restarts_only_health_cursor_not_map_identity(self):
        self.open();self.log.chunks=[[native_line('status',38)]]
        self.driver.execute('status',self.proof_now(),request_token=38,timeout=.5)
        result=self.map.status(self.proof_now(),map_token=10,request_token=11,timeout=.5)
        self.assertEqual(result['receipt']['phase'],'configured');self.assertEqual(self.state()['healthRequest'],'38')

    def test_lost_geometry_after_typing_withholds_enter_and_reserves_unknown(self):
        original=self.runner.request
        def lose(action,**data):
            result=original(action,**data)
            if action=='typekeys':self.runner.lose_focus=True
            return result
        self.runner.request=lose
        with self.assertRaisesRegex(life.LifecycleError,'foreground'):self.open()
        self.assertEqual([a for a,_ in self.inputs()],['typekeys'])
        self.assertEqual(self.state()['phase'],'unknown')


if __name__=='__main__':unittest.main()

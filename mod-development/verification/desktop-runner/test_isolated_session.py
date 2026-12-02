"""Actual copied attachment and input/controller delegation; no Windows calls."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from datetime import timedelta
from unittest.mock import patch

import isolated_session as session
import isolated_lifecycle as bridge
import lifecycle
from client import RequestTimeout
import test_acceptance as acceptance_fixtures
import test_isolated_lifecycle as attached


class InputTests(unittest.TestCase):
    # Reuse only the boundary fixture setup, not its ordinary acceptance tests.
    def setUp(self):
        acceptance_fixtures.AcceptanceTests.setUp(self)
        self.session_time=patch.object(session,'utc_now',return_value=acceptance_fixtures.NOW);self.session_time.start()
        self.life.session.update(isolatedOperationId='a'*32,isolatedRequireProtectionHeld=True)
        self.life.persist()
    def tearDown(self):
        self.session_time.stop();acceptance_fixtures.AcceptanceTests.tearDown(self)
    inputs=acceptance_fixtures.AcceptanceTests.inputs
    def fresh(self):
        result=session.capture(self.life,timeout=.5);path=Path(result['capture']['file'])
        proof={**result['identity'],'id':f'{100+self.proof_id:032x}','observedAtUtc':session.utc_now().isoformat(),
               'evidencePath':str(path),'evidenceSHA256':result['captureSHA256'],'windowRect':result['windowRect'],
               'visualVerified':True,'clickTargetVerified':True,'clickPoint':{'x':200,'y':140},
               'keyActionVerified':True,'key':'CONSOLE'}
        self.proof_id+=1;return proof
    def test_exact_capture_click_delegates_guarded_input_and_returns_pending_pixels(self):
        result=session.input_once(self.life,self.fresh(),timeout=.5)
        self.assertEqual([a for a,d in self.inputs()],['click'])
        self.assertEqual(result['state'],'visual_pending');self.assertFalse(result['smokeVerified'])
        self.assertFalse(result['result']['visualVerified'])
        self.assertTrue(self.inputs()[0][1]['requireForeground']);self.assertIn('notAfterUtc',self.inputs()[0][1])
    def test_exact_key_semantics_preserve_n_f_c_as_explicit_native_test_actions(self):
        for key in ('N','F','C'):
            proof=self.fresh();proof['key']=key
            session.input_once(self.life,proof,key=key,timeout=.5)
        self.assertEqual([d.get('key') for a,d in self.inputs()],['N','F','C'])
        proof=self.fresh();proof['key']='P'
        with self.assertRaises(lifecycle.LifecycleError):session.input_once(self.life,proof,key='P',timeout=.5)
        self.assertEqual(len(self.inputs()),3)
    def test_invalid_missing_boolean_fractional_or_outside_click_sends_nothing(self):
        original=self.fresh()
        for changes in ({'clickTargetVerified':False},{'clickPoint':None},{'clickPoint':{'x':True,'y':2}},
                        {'clickPoint':{'x':2,'y':2.5}},{'clickPoint':{'x':-1,'y':2}},{'clickPoint':{'x':2576,'y':2}},
                        {'keyActionVerified':False}):
            with self.subTest(changes=changes),self.assertRaises(lifecycle.LifecycleError):
                session.input_once(self.life,{**original,**changes},key='CONSOLE' if 'keyActionVerified' in changes else None,timeout=.5)
        self.assertFalse(self.inputs())
    def test_hash_capture_age_geometry_and_foreign_process_fail_without_input(self):
        original=self.fresh()
        for changes in ({'pid':999},{'evidenceSHA256':'f'*64},{'windowRect':[0,0,3200,1740]},
                        {'observedAtUtc':(session.utc_now()-timedelta(seconds=31)).isoformat()}):
            with self.subTest(changes=changes),self.assertRaises(lifecycle.LifecycleError):session.input_once(self.life,{**original,**changes},timeout=.5)
        receipt=next(self.root.glob('isolated-capture-*.json'));row=json.loads(receipt.read_text())
        row['capturedAtUtc']=(session.utc_now()-timedelta(seconds=31)).isoformat();receipt.write_text(json.dumps(row))
        with self.assertRaises(lifecycle.LifecycleError):session.input_once(self.life,original,timeout=.5)
        self.assertFalse(self.inputs())
    def test_unknown_click_has_durable_reservation_and_cannot_replay(self):
        proof=self.fresh();self.runner.timeout_action='click'
        with self.assertRaises(lifecycle.LifecycleError):session.input_once(self.life,proof,timeout=.5)
        self.runner.timeout_action=None
        with self.assertRaisesRegex(lifecycle.LifecycleError,'reserved'):session.input_once(self.life,proof,timeout=.5)
        self.assertEqual(len(self.inputs()),1)
        row=json.loads(next(self.root.glob('isolated-input-*.json')).read_text());self.assertEqual(row['state'],'failed_or_unknown')
    def test_review_expiring_after_durable_reservation_sends_no_input(self):
        proof=self.fresh();original=session.bootstrap.atomic_new
        def expire(path,row):
            original(path,row)
            session.utc_now=lambda:acceptance_fixtures.NOW+timedelta(seconds=31)
        with patch.object(session.bootstrap,'atomic_new',side_effect=expire):
            with self.assertRaisesRegex(lifecycle.LifecycleError,'expired'):session.input_once(self.life,proof,timeout=.5)
        self.assertFalse(self.inputs())
        self.assertEqual(json.loads(next(self.root.glob('isolated-input-*.json')).read_text())['state'],'failed_or_unknown')

    def test_ordinary_session_and_lost_foreground_are_not_adopted(self):
        proof=self.fresh();self.life.session.pop('isolatedOperationId')
        with self.assertRaises(lifecycle.LifecycleError):session.input_once(self.life,proof,timeout=.5)
        self.life.session['isolatedOperationId']='a'*32;self.runner.lose_focus=True
        with self.assertRaises(lifecycle.LifecycleError):session.input_once(self.life,proof,timeout=.5)
        self.assertFalse(self.inputs());self.assertFalse(any(a=='focus' for a,d in self.runner.jobs))


class CLITests(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory();self.addCleanup(self.directory.cleanup);self.root=Path(self.directory.name)
        self.files={}
        for name in ('manifest','owner','bootstrap-proof','fixture-spec','fixture-receipt','proof'):
            path=self.root/(name+'.json')
            value=attached.fixtures.fixture() if name=='manifest' else {'field':name}
            if name=='manifest':value['notAfterUtc']=(acceptance_fixtures.NOW+timedelta(hours=1)).isoformat()
            path.write_text(json.dumps(value));self.files[name]=path
        self.args=[value for name in ('manifest','owner','bootstrap-proof','fixture-spec','fixture-receipt') for value in ('--'+name,str(self.files[name]))]
        self.args+=['--evidence-dir',str(self.root),'--exclusive-desktop','--not-after',(acceptance_fixtures.NOW+timedelta(minutes=30)).isoformat()]
        self.life=object()
    def run_cli(self,command,*extra,**patches):
        transport=contextlib.nullcontext(object())
        with patch.object(session,'DesktopRunner',return_value=transport),patch.object(session.bridge,'load_attached',return_value=self.life) as load,patch.object(session,'utc_now',return_value=acceptance_fixtures.NOW),contextlib.redirect_stdout(io.StringIO()):
            with contextlib.ExitStack() as stack:
                mocks={name:stack.enter_context(patch.object(session,name,value)) for name,value in patches.items()}
                value=session.main([command,*self.args,*extra])
                return value,load,mocks
    def test_cli_delegates_exact_attachment_inputs_without_original_lifecycle_construction(self):
        with patch.object(session,'capture',return_value={'pending':True}) as capture:
            result,load,_=self.run_cli('capture')
        self.assertTrue(result['pending']);capture.assert_called_once_with(self.life,timeout=30)
        arguments=load.call_args.args;self.assertEqual(arguments[1],self.root)
        self.assertIs(type(arguments[2]),session.profile.ValidatedManifest)
        self.assertEqual(session.profile.fingerprint(arguments[2]),session.profile.fingerprint(json.loads(self.files['manifest'].read_text())))
        self.assertEqual(arguments[2]['notAfterUtc'],json.loads(self.files['manifest'].read_text())['notAfterUtc'])
        self.assertEqual(list(arguments[3:]),[{'field':'owner'},{'field':'bootstrap-proof'},{'field':'fixture-spec'},{'field':'fixture-receipt'}])
        self.assertTrue(load.call_args.kwargs['exclusive'])
    def test_health_and_protected_close_delegate_existing_driver_no_end_command(self):
        for command in ('begin','status','prepare-close','close'):
            with self.subTest(command=command),patch.object(session,'ConsoleReceiptDriver') as driver:
                driver.return_value.execute.return_value={'pending':False};driver.return_value.stop_and_close.return_value={'closed':True}
                self.run_cli(command,'--proof',str(self.files['proof']),'--request-token','123')
                if command=='close':driver.return_value.stop_and_close.assert_called_once()
                else:driver.return_value.execute.assert_called_once_with(command.replace('-','_'),{'field':'proof'},request_token=123,timeout=30)
        self.assertNotIn('end',session.COMMANDS);self.assertNotIn('save',session.COMMANDS);self.assertNotIn('launch',session.COMMANDS)
    def test_acceptance_manual_and_recapture_delegate_controllers_with_attached_life(self):
        for command,cls,step in (('acceptance','Acceptance','planner_list'),('manual','ManualAcceptance','open')):
            with self.subTest(command=command),patch.object(session,cls) as controller:
                controller.return_value.step.return_value={'visual_pending':True}
                self.run_cli(command,'--step',step,'--proof',str(self.files['proof']))
                controller.assert_called_once_with(self.life);controller.return_value.step.assert_called_once_with(step,{'field':'proof'},timeout=30)
            with patch.object(session,cls) as controller:
                controller.return_value.recapture.return_value={'pending':True};self.run_cli(command,'--step','capture')
                controller.return_value.recapture.assert_called_once_with(timeout=30)
    def test_viewport_delegates_without_implicit_map_open(self):
        with patch.object(session,'ConsoleReceiptDriver') as driver:
            driver.return_value.activate_viewport.return_value={'pending':True};self.run_cli('activate-viewport')
            driver.return_value.activate_viewport.assert_called_once_with(open_map=False,timeout=30)
    def test_invalid_scope_or_expired_cutoff_rejects_before_transport(self):
        for command,extra in (('key',[]),('click',[]),('status',['--proof',str(self.files['proof']),'--request-token','0']),
                              ('manual',['--step','unknown','--proof',str(self.files['proof'])]),('capture',['--request-token','1']),
                              ('capture',['--not-after',(acceptance_fixtures.NOW-timedelta(seconds=1)).isoformat()])):
            with self.subTest(command=command,extra=extra),patch.object(session,'DesktopRunner') as transport,patch.object(session,'utc_now',return_value=acceptance_fixtures.NOW),contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):
                session.main([command,*self.args,*extra])
            transport.assert_not_called()
    def test_real_load_attached_retains_copied_freshlog_and_rejects_foreign_saved_process(self):
        fixture=attached.BridgeTests();fixture.setUp()
        try:
            life=fixture.attach();life.session['state']='fixture_loaded';life.persist()
            with patch.object(bridge,'utc_now',return_value=attached.fixtures.NOW):
                loaded=bridge.load_attached(fixture.runner,fixture.temp.name,fixture.m,fixture.owner,fixture.proof,fixture.spec,fixture.receipt,exclusive=True,not_after=fixture.m['notAfterUtc'])
                self.assertEqual(loaded.log.path,fixture.m['runtimeRoot']+'/bin/editor.log')
                self.assertNotEqual(loaded.log.path,lifecycle.EDITOR_LOG)
                life.session['pid']=999;life.persist()
                with self.assertRaisesRegex(ValueError,'identity'):bridge.load_attached(fixture.runner,fixture.temp.name,fixture.m,fixture.owner,fixture.proof,fixture.spec,fixture.receipt,exclusive=True,not_after=fixture.m['notAfterUtc'])
        finally:fixture.doCleanups()


if __name__=='__main__':unittest.main()

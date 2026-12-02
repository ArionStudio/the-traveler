"""Execute actual manual orchestration with log/worker boundary fixtures only."""
import hashlib
from datetime import timedelta
from pathlib import Path
import unittest
from unittest.mock import patch

import manual_acceptance as manual
import lifecycle as life
import test_acceptance as fixtures
from test_acceptance import ui,listed


def m_ui(stage,request=0,owner='journal-browser:1',generation=1,**extra):
    return 'TRAVELER_MANUAL_UI|'+'|'.join(f'{k}={v}' for k,v in dict(stage=stage,request=request,owner=owner,generation=generation,**extra).items())+"'"


def response(action,request,epoch=42,revision=97,count=0,owner='journal-browser:1',generation=1):
    rows=[m_ui('dispatch',request,owner,generation,reason=action)]
    if action!='describe':
        for operation in [dict(begin='begin_empty',move='move_unverified').get(action,action),'read']:
            rows.append('TRAVELER_MANUAL_SELECTION|schema=1|operation='+operation+f'|request={request}|epoch={epoch}|revision={revision}|active=true|count={count}|reason=|dependencies=unknown|navigation=false')
    # Real SetFlashObject callback accepts before the subsequent WS receipt.
    rows.append(m_ui('accepted',0,owner,generation,reason='native_selection'))
    rows.append('TRAVELER_MANUAL_BRIDGE|schema=1|stage=publish_submitted|action='+action+f'|request={request}|generation={generation}|complete=true|applied='+str(action in ('begin','add','remove','move')).lower()+f'|rows={count}|reason=')
    return rows


class ManualTests(unittest.TestCase):
    def setUp(self):
        fixtures.AcceptanceTests.setUp(self)
        self.manual_patch=patch.object(manual,'utc_now',return_value=life.utc_now());self.manual_patch.start()
        self.case=manual.ManualAcceptance(self.life)
        self.native=[listed()+response('describe',3),[m_ui('tab',reason='selected')],response('begin',4),
          [m_ui('tab',reason='known')],response('add',6,revision=98,count=1),[],response('add',7,revision=99,count=2),
          [m_ui('tab',reason='selected')],response('move',8,revision=100,count=2),
          [ui('details_dispatch',9),ui('details_accepted',9)],[],[ui('close',9)],[],
          ['GFX CONFIG UI [ MapMenu ]','[Script_MapTimer] UpdateData END'],
          [line.replace('journal-browser:1','journal-browser:2').replace('open:1','open:2') for line in listed()]+response('describe',10,owner='journal-browser:2')+response('read',11,revision=100,count=2,owner='journal-browser:2'),
          [],response('remove',12,revision=101,count=1,owner='journal-browser:2'),response('remove',13,revision=102,count=0,owner='journal-browser:2')]

    def tearDown(self):
        self.manual_patch.stop();fixtures.AcceptanceTests.tearDown(self)

    inputs=fixtures.AcceptanceTests.inputs

    def proof(self):
        index=self.case.state['nextIndex'];self.proof_id+=1
        path=Path(self.previous['capture']['file']) if self.previous else self.root/'initial-map.png'
        if not path.exists():path.write_bytes(b'caller reviewed native image')
        return {**self.life.session,'hwnd':1,'id':f'{self.proof_id:032x}','state':manual.STEPS[index][1],
           'observedAtUtc':manual.utc_now().isoformat(),'evidencePath':str(path),'evidenceSHA256':hashlib.sha256(path.read_bytes()).hexdigest(),'visualVerified':True,'windowRect':list(life.TOOLBAR_RECT),'plannerEntryVerified':True,'plannerEntryPoint':{'x':200,'y':140},
           'activeTabVerified':'known' if index in (4,6) else 'selected','selectedCountVerified':0,
           **{k:True for k in ('newEmptyListButtonVerified','previousListAbsentVerified','addButtonVerified','differentKnownStopVerified','twoSelectedStopsVerified','firstSelectedStopHighlightedVerified','moveDownButtonVerified','selectedStopResolvedVerified','retainedOrderVerified','removeButtonVerified','oneSelectedStopVerified')}}

    def step(self,proof=None):
        index=self.case.state['nextIndex'];self.log.chunks=([[]] if index else [])+[self.native[index]]
        self.previous=self.case.step(manual.STEPS[index][0],proof or self.proof(),timeout=.5);return self.previous

    def through(self,index):
        while self.case.state['nextIndex']<=index:self.step()

    def test_open_and_reopen_click_without_sending_p(self):
        self.through(14)
        self.assertEqual([a for a,d in self.inputs() if a=='click'],['click','click'])
        self.assertFalse(any(d.get('key')=='P' for a,d in self.inputs()))

    def test_complete_native_structural_sequence_retains_cas_and_never_claims_visual_order(self):
        self.through(17)
        self.assertEqual([d.get('key') for _,d in self.inputs()],[None if s[2]=='CLICK' else s[2] for s in manual.STEPS])
        self.assertEqual(self.inputs()[8][1]['key'],'PERIOD')
        self.assertNotIn('PAGEDOWN',[d.get('key') for _,d in self.inputs()])
        self.assertNotIn('PAGEUP',[d.get('key') for _,d in self.inputs()])
        self.assertEqual(self.case.state['store'],dict(epoch=42,revision=102,count=0))
        self.assertEqual(self.case.state['journal']['owner'],'journal-browser:2')
        self.assertTrue(all(row['state']=='visual_pending' and row['smokeVerified'] is False for row in self.case.state['steps']))
        self.assertFalse(self.case.state['steps'][8]['native']['exactOrderVerified'])
        self.assertEqual(self.case.state['steps'][13]['inputIds'].__len__(),1)
        self.assertEqual(self.inputs()[13][1]['holdMs'],20)

    def test_entry_bad_point_semantics_and_stale_proof_send_no_input(self):
        for change in ({'plannerEntryVerified':False},{'plannerEntryPoint':None},
                       {'plannerEntryPoint':{'x':True,'y':140}}, {'plannerEntryPoint':{'x':200,'y':140.5}},
                       {'plannerEntryPoint':{'x':2576,'y':140}}, {'plannerEntryPoint':{'x':200,'y':-1}},
                       {'observedAtUtc':(manual.utc_now()-timedelta(seconds=121)).isoformat()}):
            with self.subTest(change=change),self.assertRaises(life.LifecycleError):self.step({**self.proof(),**change})
        self.assertFalse(self.inputs());self.assertFalse(self.case.state['steps'])

    def test_reopen_requires_new_reviewed_entry_point_without_reserving_bad_proof(self):
        self.through(13);before=len(self.inputs());proof=self.proof();proof.pop('plannerEntryPoint')
        with self.assertRaisesRegex(life.LifecycleError,'entry point'):self.step(proof)
        self.assertEqual(len(self.inputs()),before);self.assertEqual(self.case.state['nextIndex'],14)
        self.step();self.assertEqual(self.inputs()[-1][0],'click')

    def test_unknown_entry_click_is_never_replayed_after_reload(self):
        self.runner.timeout_action='click'
        with self.assertRaises(life.LifecycleError):self.step()
        self.runner.timeout_action=None;self.case=manual.ManualAcceptance(self.life)
        with self.assertRaisesRegex(life.LifecycleError,'reserved'):self.step()
        self.assertEqual(len(self.inputs()),1)

    def test_begin_does_not_assume_initial_revision_or_epoch_constants(self):
        self.through(2);self.assertFalse(self.previous['native']['nativeCASObserved'])
        self.assertEqual(self.case.state['store']['revision'],97)

    def test_previous_list_requires_explicit_discard_and_is_not_supported(self):
        self.through(1);proof=self.proof();proof['selectedCountVerified']=2
        with self.assertRaisesRegex(life.LifecycleError,'discard unsupported'):self.step(proof)
        self.assertNotIn('Y',[d.get('key') for _,d in self.inputs()])

    def test_no_implicit_new_list_without_fresh_visual_button_empty_proof(self):
        self.through(1)
        for changes in ({'newEmptyListButtonVerified':False},{'previousListAbsentVerified':False},{'activeTabVerified':'known'},{'selectedCountVerified':True}):
            with self.subTest(changes=changes),self.assertRaises(life.LifecycleError):self.step({**self.proof(),**changes})
        self.assertEqual(len(self.inputs()),2)

    def test_native_cas_drift_refuses_outcome_and_cannot_replay(self):
        self.through(3);self.native[4]=response('add',6,revision=99,count=1)
        with self.assertRaisesRegex(life.LifecycleError,'CAS'):self.step()
        with self.assertRaisesRegex(life.LifecycleError,'reserved'):manual.ManualAcceptance(self.life).step('add_first',self.proof())
        self.assertEqual([d.get('key') for _,d in self.inputs()].count('X'),1)

    def test_reopen_retention_failure_does_not_remove_or_begin(self):
        self.through(13);self.native[14]=[line.replace('count=2','count=1').replace('rows=2','rows=1') for line in self.native[14]]
        with self.assertRaisesRegex(life.LifecycleError,'retention'):self.step()
        self.assertEqual(self.case.state['store']['count'],2)
        self.assertEqual([d.get('key') for _,d in self.inputs()].count('Y'),1)

    def test_same_binding_reopen_not_falsely_proved(self):
        self.through(13);self.native[14]=[line.replace('journal-browser:2','journal-browser:1').replace('open:2','open:1') for line in self.native[14]]
        with self.assertRaisesRegex(life.LifecycleError,'new binding'):self.step()

    def test_foreign_or_uncorrelated_bridge_cannot_authorize_mutation_success(self):
        self.through(1);self.native[2]=[r.replace('request=4','request=5') if 'TRAVELER_MANUAL_BRIDGE' in r else r for r in self.native[2]]
        with self.assertRaises(life.LifecycleError):self.step()
        self.assertEqual([d.get('key') for _,d in self.inputs()].count('Y'),1)

    def test_ui_accept_must_follow_positive_dispatch_but_can_precede_publication(self):
        result=manual.manual_gate(response('begin',4),dict(owner='journal-browser:1',generation=1),'begin')
        self.assertEqual(result['request'],4)
        rows=response('begin',4);accepted=rows.pop(3);rows.insert(0,accepted)
        self.assertIsNone(manual.manual_gate(rows,dict(owner='journal-browser:1',generation=1),'begin'))

    def test_repeated_dispatch_is_ambiguous_not_retried(self):
        rows=response('add',6,revision=98,count=1)+[m_ui('dispatch',7,reason='add')]
        with self.assertRaisesRegex(life.LifecycleError,'more than once'):manual.manual_gate(rows,dict(owner='journal-browser:1',generation=1),'add')

    def test_rejection_timeout_or_failed_native_result_fail_closed(self):
        for rows in ([m_ui('timeout')],response('begin',4)+[m_ui('rejected')],[r.replace('complete=true','complete=false') for r in response('begin',4)],response('begin',4)+['TRAVELER_MANUAL_BRIDGE|stage=publish_rejected|request=4']):
            with self.subTest(rows=rows),self.assertRaises(life.LifecycleError):manual.manual_gate(rows,dict(owner='journal-browser:1',generation=1),'begin')

    def test_geometry_changed_since_review_blocks_first_input(self):
        proof=self.proof();proof['windowRect']=[0,0,3200,1740]
        with self.assertRaisesRegex(life.LifecycleError,'geometry'):self.step(proof)
        self.assertFalse(self.inputs())

    def test_previous_capture_geometry_cannot_be_relabelled(self):
        self.step();proof=self.proof();proof['windowRect']=[0,0,3200,1740]
        with self.assertRaisesRegex(life.LifecycleError,'capture geometry'):self.step(proof)
        self.assertEqual(len(self.inputs()),1)

    def test_geometry_change_after_log_checkpoint_is_reserved_without_input(self):
        original=self.case._geometry
        self.case._geometry=lambda main:(_ for _ in ()).throw(life.LifecycleError('geometry changed'))
        with self.assertRaises(life.LifecycleError):self.step()
        self.assertFalse(self.inputs())
        self.case._geometry=original
        with self.assertRaisesRegex(life.LifecycleError,'reserved'):self.step()

    def test_foreground_loss_never_refocuses(self):
        self.runner.lose_focus=True
        with self.assertRaises(life.LifecycleError):self.step()
        self.assertFalse(self.inputs());self.assertFalse(any(a=='focus' for a,_ in self.runner.jobs))

    def test_wrong_image_identity_or_visual_state_blocks_before_reservation(self):
        for changes in ({'visualVerified':False},{'evidenceSHA256':'0'*64},{'pid':999},{'state':'manual_list'}):
            with self.subTest(changes=changes),self.assertRaises(life.LifecycleError):self.step({**self.proof(),**changes})
        self.assertFalse(self.inputs())

    def test_intervening_foreign_store_edit_is_not_adopted_before_add(self):
        self.through(3);self.log.chunks=[response('add',999,revision=98,count=1)]
        with self.assertRaisesRegex(life.LifecycleError,'between reviewed'):self.case.step('add_first',self.proof(),timeout=.5)
        self.assertEqual(len(self.inputs()),4)

    def test_unconscious_transition_aborts_without_replay(self):
        self.step();self.native[1]=['ProcessUnconscious']
        with self.assertRaises(life.LifecycleError):self.step()
        self.assertEqual(self.case.state['steps'][-1]['state'],'failed_or_unknown')

    def test_map_closed_after_reviewed_reopen_blocks_click_before_dispatch(self):
        self.through(13);before=len(self.inputs());self.log.chunks=[['StartFade_fadeOut = OnClosingMenu'],self.native[14]]
        with self.assertRaisesRegex(life.LifecycleError,'initialized map closed'):self.case.step('reopen',self.proof(),timeout=.5)
        self.assertEqual(len(self.inputs()),before)
        with self.assertRaisesRegex(life.LifecycleError,'reserved'):self.case.step('reopen',self.proof(),timeout=.5)

    def test_map_closed_before_recapture_never_refreshes_valid_visual_evidence(self):
        self.through(13);before=len(self.inputs());self.log.chunks=[['StartFade_fadeOut = OnClosingMenu']]
        with self.assertRaisesRegex(life.LifecycleError,'initialized map closed'):self.case.recapture(timeout=.5)
        self.assertEqual(len(self.inputs()),before)

    def test_rebinding_during_native_action_does_not_preserve_old_owner(self):
        self.through(7);self.native[8]+=[ui('configure_accepted',11,owner='journal-browser:2',seed='open:2')]
        with self.assertRaisesRegex(life.LifecycleError,'binding changed'):self.step()
        self.assertEqual(self.case.state['journal']['owner'],'journal-browser:1')
        self.assertEqual(self.case.state['steps'][-1]['state'],'failed_or_unknown')

    def test_rebinding_during_capture_cannot_complete_old_action(self):
        self.through(7);original=self.life.capture_window
        def changed(main):
            capture=original(main);self.log.chunks=[[ui('configure_accepted',11,owner='journal-browser:2',seed='open:2')]];return capture
        self.life.capture_window=changed
        with self.assertRaisesRegex(life.LifecycleError,'binding changed'):self.step()
        self.assertEqual(self.case.state['store']['revision'],99)

    def test_read_only_recapture_preserves_history_and_never_sends_key(self):
        self.step();before=len(self.inputs());self.log.chunks=[];old=self.previous['capture']['file']
        self.previous=self.case.recapture(timeout=.5)
        self.assertNotEqual(self.previous['capture']['file'],old)
        self.assertEqual(self.previous['captureHistory'][0]['capture']['file'],old)
        self.assertEqual(len(self.inputs()),before)
        self.step()


if __name__=='__main__':unittest.main()

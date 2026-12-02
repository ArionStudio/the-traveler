"""Execute real acceptance orchestration with worker/log boundary fixtures."""
import contextlib,io,json,hashlib
from datetime import timedelta
from pathlib import Path
import tempfile,unittest
from unittest.mock import patch
import acceptance as accept
import lifecycle as life
import smoke
from client import RequestTimeout
from test_lifecycle import FakeRunner,Clock,OWNER
from test_smoke import Log,NOW


def ui(stage,request=1,owner='journal-browser:1',generation=1,**extra):
    fields={'stage':stage,'request':request,'owner':owner,'generation':generation,'seed':'open:1',**extra}
    return "[Info][Gui] Scaleform Text: 'TRAVELER_JOURNAL_UI|"+'|'.join(f'{k}={v}' for k,v in fields.items())+"'"
def listed():return [ui('open_dispatch',0),ui('configure_accepted',0),ui('catalogue_accepted'),ui('draw_rows',reason='native_draw_commands_issued',count=8)]
def route(stage,**extra):return 'TRAVELER_ROUTE_UI|token=9|stage='+stage+'|'+ '|'.join(f'{k}={v}' for k,v in extra.items())
def scanned(fail=False):
    if fail:return [route('request_dispatched',generation=2),'MAP_ROUTE_RESULT|token=9|status=no_corridor_available|point_count=0|probe=scan|solver_status=no_corridor_available',route('clear',reason='response_metadata_or_count')]
    return [route('request_dispatched',generation=2),'MAP_ROUTE_RESULT|token=9|status=ok|point_count=3|probe=scan',route('frame_consumed',count=3,generation=2),route('draw_commands_issued',count=3)]


class AcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory();self.root=Path(self.directory.name);self.clock=Clock()
        self.runner=FakeRunner();self.runner.phase='loaded';self.log=Log([])
        original=self.runner.request
        def inputs(action,**data):
            if action in ('typekeys','key','click'):
                self.runner.jobs.append((action,data))
                if self.runner.timeout_action==action:raise RequestTimeout('a'*32)
                return {'id':f'{len(self.runner.jobs):032x}','ok':True,'inputDispatched':True}
            return original(action,**data)
        self.runner.request=inputs
        self.patches=[patch.object(life.time,'monotonic',self.clock.monotonic),patch.object(life.time,'sleep',self.clock.sleep),patch.object(life,'utc_now',return_value=NOW),patch.object(accept,'utc_now',return_value=NOW),patch.object(smoke,'utc_now',return_value=NOW)]
        for item in self.patches:item.start()
        self.life=life.Lifecycle(self.runner,self.root,exclusive_desktop=True,log=self.log,not_after=NOW+timedelta(hours=1))
        self.life.session={**OWNER,'state':'fixture_loaded','project':life.PROJECT,'fixture':life.FIXTURE};self.life.persist()
        self.case=accept.Acceptance(self.life);self.proof_id=0;self.previous=None
        self.native=[listed(),[ui('focus_dispatch',2),ui('details_accepted',2),ui('focus_ack',2)],[],[ui('close',2)],[],['GFX CONFIG UI [ MapMenu ]','[Script_MapTimer] UpdateData END'],[],scanned()]
    def test_planner_entry_clicks_reviewed_point_without_sending_p(self):
        self.step()
        self.assertEqual([(a,d.get('key')) for a,d in self.inputs()],[('click',None)])
        self.assertEqual({k:self.inputs()[0][1][k] for k in ('x','y')},{'x':200,'y':140})

    def test_entry_requires_explicit_semantic_geometry_and_strict_integer_point(self):
        changes=({'plannerEntryVerified':False},{'plannerEntryVerified':1},{'plannerEntryPoint':None},
                 {'plannerEntryPoint':{'x':True,'y':140}}, {'plannerEntryPoint':{'x':200.0,'y':140}},
                 {'plannerEntryPoint':{'x':-1,'y':140}}, {'plannerEntryPoint':{'x':2576,'y':140}},
                 {'plannerEntryPoint':{'x':200,'y':1408}}, {'plannerEntryPoint':{'x':200,'y':False}},
                 {'windowRect':[0,0,3200,1740]})
        for change in changes:
            with self.subTest(change=change),self.assertRaises(life.LifecycleError):
                self.case.step('planner_list',{**self.proof(),**change},timeout=.5)
        self.assertFalse(self.inputs());self.assertFalse(self.case.state['steps'])

    def test_entry_geometry_changed_during_checkpoint_blocks_click_and_replay(self):
        original=self.runner.rows
        def delay():
            self.runner.rows=lambda:[{**row,'rect':[0,0,3200,1740]} for row in original()]
        self.log.checkpoint=delay
        with self.assertRaisesRegex(life.LifecycleError,'geometry changed'):self.step()
        self.assertFalse(self.inputs())
        self.runner.rows=original
        with self.assertRaisesRegex(life.LifecycleError,'reserved'):self.step()

    def test_map_reopen_single_short_press(self):
        self.through(5)
        self.assertEqual(self.inputs()[-1][1]['holdMs'],20)
        self.assertEqual([d['holdMs'] for a,d in self.inputs()[:-1] if a=='key'],[120]*4)
    def test_old_map_close_before_fresh_init_is_allowed(self):
        self.through(4)
        self.native[5].insert(0,'SaveStateData OnClosingMenu')
        result=self.step()
        self.assertTrue(result['native']['nativeMapInitialized'])
    def test_map_closes_during_capture_rejected(self):
        self.through(4);self.log.chunks=[[],self.native[5],['StartFade_fadeOut = OnClosingMenu']]
        with self.assertRaisesRegex(life.LifecycleError,'closed after initialization'):
            self.case.step('map_open',self.proof(),timeout=.5)

    def test_map_reopen_closing_after_init_rejected(self):
        self.through(4)
        self.native[5].append('NoSave lock OnClosingMenu')
        with self.assertRaisesRegex(life.LifecycleError,'closed after initialization'):self.step()
        self.assertEqual(len([x for x in self.inputs() if x[1].get('key')=='M']),2)
    def test_map_closes_during_recapture_rejected(self):
        self.through(5);self.log.chunks=[['StartFade_fadeOut = OnClosingMenu']]
        with self.assertRaisesRegex(life.LifecycleError,'initialized map closed'):self.case.recapture()

    def tearDown(self):
        for item in self.patches:item.stop()
        self.directory.cleanup()
    def inputs(self):return [(a,d) for a,d in self.runner.jobs if a in ('key','typekeys','click')]
    def proof(self,state=None):
        index=self.case.state['nextIndex'];self.proof_id+=1
        path=Path(self.previous['capture']['file']) if self.previous else self.root/'initial-map.png'
        if not path.exists():path.write_bytes(b'explicit reviewed map image')
        result={**OWNER,'hwnd':1,'id':f'{self.proof_id:032x}','observedAtUtc':NOW.isoformat(),'evidencePath':str(path),
                'evidenceSHA256':hashlib.sha256(path.read_bytes()).hexdigest(),'visualVerified':True,'state':state or accept.STEPS[index][1], 'windowRect':list(life.TOOLBAR_RECT), 'plannerEntryVerified':True, 'plannerEntryPoint':{'x':200,'y':140}}
        if result['state']=='console':result.update(consoleOpenVerified=True,consoleInputEmptyVerified=True)
        return result
    def step(self,proof=None):
        index=self.case.state['nextIndex'];self.log.chunks=([[]] if index else [])+[self.native[index]]
        self.previous=self.case.step(accept.STEPS[index][0],proof or self.proof(),timeout=.5)
        return self.previous
    def through(self,index):
        while self.case.state['nextIndex']<=index:self.step()
    def test_actual_complete_sequence_fresh_gates_capture_review_and_typekeys_only(self):
        self.through(7)
        self.assertEqual(self.case.state['nextIndex'],8)
        self.assertEqual([(a,d.get('key',d.get('text'))) for a,d in self.inputs()],
                         [('click',None),('key','ENTER'),('key','ESC'),('key','ESC'),('key','M'),('key','M'),('key','CONSOLE'),('typekeys','traveler_probe_map_scan()'),('key','ENTER')])
        self.assertTrue(all(d['requireForeground'] and d['notAfterUtc'] for _,d in self.inputs()))
        self.assertTrue(all(r['state']=='visual_pending' and r['smokeVerified'] is False for r in self.case.state['steps']))
        self.assertTrue(self.previous['native']['nativeDrawCommandsIssued']);self.assertFalse(self.previous['native']['routeVisibleVerified'])
        self.assertEqual(len(list(self.root.glob('acceptance-step-*.json'))),8)
    def test_next_input_withheld_without_preceding_capture_review(self):
        self.step();proof=self.proof();proof['visualVerified']=False
        with self.assertRaises(life.LifecycleError):self.step(proof)
        self.assertEqual(len(self.inputs()),1)
    def test_stale_other_identity_other_image_and_wrong_state_reject_before_input(self):
        for change in ({'pid':999},{'state':'gameplay'},{'evidenceSHA256':'0'*64},{'observedAtUtc':(NOW-timedelta(seconds=121)).isoformat()}):
            with self.subTest(change=change),self.assertRaises(life.LifecycleError):self.case.step('planner_list',{**self.proof(),**change})
        self.assertFalse(self.inputs())
    def test_proof_expiring_during_log_checkpoint_withholds_first_input(self):
        original=self.log.checkpoint
        def delay():
            original();accept.utc_now=lambda:NOW+timedelta(seconds=121)
        self.log.checkpoint=delay
        with self.assertRaisesRegex(life.LifecycleError,'expired before input'):self.step()
        self.assertFalse(self.inputs())
    def test_foreign_catalogue_cannot_authorize_enter(self):
        self.native[0]=[ui('open_dispatch',0),ui('configure_accepted',0),ui('catalogue_accepted',owner='foreign'),ui('draw_rows',owner='foreign',reason='native_draw_commands_issued',count=8)]
        with self.assertRaises(life.LifecycleError):self.step()
        self.assertEqual([d.get('key') for _,d in self.inputs()],[None])
        with self.assertRaisesRegex(life.LifecycleError,'reserved'):accept.Acceptance(self.life).step('planner_list',self.proof())
    def test_unknown_input_is_reserved_not_replayed(self):
        self.runner.timeout_action='click'
        with self.assertRaisesRegex(life.LifecycleError,'recover ID'):self.step()
        self.runner.timeout_action=None
        with self.assertRaisesRegex(life.LifecycleError,'reserved'):accept.Acceptance(self.life).step('planner_list',self.proof())
        (self.root/'acceptance-step-00-planner_list.json').unlink()
        with self.assertRaisesRegex(life.LifecycleError,'reserved'):accept.Acceptance(self.life).step('planner_list',self.proof())
        self.assertEqual(len(self.inputs()),1)
    def test_focus_loss_never_refocuses_or_sends_key(self):
        self.runner.lose_focus=True
        with self.assertRaises(life.LifecycleError):self.step()
        self.assertFalse(self.inputs());self.assertFalse(any(a=='focus' for a,_ in self.runner.jobs))
    def test_details_need_exact_owner_generation_request_not_just_key_receipt(self):
        self.step();self.native[1]=[ui('focus_dispatch',2),ui('details_accepted',3),ui('details_accepted',2,generation=2)]
        with self.assertRaises(life.LifecycleError):self.step()
        self.assertEqual([d.get('key') for _,d in self.inputs()],[None,'ENTER'])
    def test_map_native_initialization_does_not_authorize_console_without_image_proof(self):
        self.through(5);self.assertTrue(self.previous['native']['nativeMapInitialized']);self.assertFalse(self.previous['native']['mapRenderedVerified'])
        proof=self.proof();proof['state']='gameplay'
        with self.assertRaises(life.LifecycleError):self.step(proof)
        self.assertFalse(any(d.get('key')=='CONSOLE' for _,d in self.inputs()))
    def test_route_failures_are_empty_clear_outcomes_not_routes(self):
        self.native[7]=scanned(fail=True);self.through(7)
        result=self.previous['native'];self.assertEqual(result['pointCount'],0)
        self.assertTrue(result['nativeFailureClearObserved']);self.assertFalse(result['routeVisibleVerified'])
    def test_route_scan_wrong_mode_foreign_result_or_missing_draw_rejected(self):
        for mode in ('foreign','wrong_mode','no_draw','changed_request'):
            rows=scanned()
            if mode=='foreign':rows[1]=rows[1].replace('token=9','token=8')
            elif mode=='wrong_mode':rows[1]=rows[1].replace('probe=scan','probe=short')
            elif mode=='no_draw':rows.pop()
            else:rows.append(route('request_dispatched',generation=3))
            with self.subTest(mode=mode):
                if mode in ('wrong_mode','changed_request'):
                    with self.assertRaises(life.LifecycleError):accept.route_gate(rows)
                else:self.assertIsNone(accept.route_gate(rows))
    def test_route_unconfirmed_typekeys_never_sends_enter(self):
        self.through(6);original=self.runner.request
        def bad(action,**data):
            result=original(action,**data)
            if action=='typekeys':result['inputDispatched']=False
            return result
        self.runner.request=bad;before=len(self.inputs())
        with self.assertRaises(life.LifecycleError):self.step()
        self.assertEqual([a for a,_ in self.inputs()[before:]],['typekeys'])
    def test_death_or_rotated_log_blocks_native_gate(self):
        self.native[0]=listed()+['ProcessUnconscious']
        with self.assertRaises(life.LifecycleError):self.step()
        self.assertEqual(len(self.inputs()),1)
    def test_later_death_during_capture_invalidates_earlier_good_receipts(self):
        original=self.life.capture_window
        def later(*args):
            value=original(*args);self.log.chunks.append(['ProcessUnconscious']);return value
        self.life.capture_window=later
        with self.assertRaisesRegex(life.LifecycleError,'invalidated acceptance'):self.step()
        self.assertEqual(self.case.state['nextIndex'],0)
    def test_seed_and_fresh_open_marker_are_part_of_journal_scope(self):
        self.assertIsNone(accept.journal_gate('planner_list',listed()[1:],None))
        rows=listed();rows[2]=ui('catalogue_accepted',seed='foreign')
        self.assertIsNone(accept.journal_gate('planner_list',rows,None))
    def test_old_capture_cannot_be_freshened_by_rewriting_only_proof_time(self):
        self.step();self.previous['finishedUtc']=(NOW-timedelta(hours=1)).isoformat();self.case.persist()
        with self.assertRaisesRegex(life.LifecycleError,'capture is stale'):self.step()
        self.assertEqual(len(self.inputs()),1)
    def test_review_age_exact120_allowed_but121_rejected_for_proof_and_capture(self):
        self.step();self.previous['finishedUtc']=(NOW-timedelta(seconds=120)).isoformat();self.case.persist()
        proof=self.proof();proof['observedAtUtc']=(NOW-timedelta(seconds=120)).isoformat()
        self.step(proof);self.assertEqual(len(self.inputs()),2)
        self.previous['finishedUtc']=(NOW-timedelta(seconds=121)).isoformat();self.case.persist()
        with self.assertRaisesRegex(life.LifecycleError,'capture is stale'):self.step()
        self.assertEqual(len(self.inputs()),2)
    def test_recapture_refreshes_evidence_preserves_history_and_never_sends_input(self):
        self.step();old=self.previous['capture']['file'];old_hash=self.previous['captureSHA256'];before=len(self.inputs())
        self.previous['finishedUtc']=(NOW-timedelta(hours=1)).isoformat();self.case.persist()
        self.case=accept.Acceptance(self.life);self.previous=self.case.recapture(timeout=.5)
        self.assertNotEqual(self.previous['capture']['file'],old)
        self.assertEqual(self.previous['captureHistory'][0]['capture']['file'],old)
        self.assertEqual(self.previous['captureHistory'][0]['captureSHA256'],old_hash)
        self.assertEqual(len(self.inputs()),before)
        self.step();self.assertEqual(self.case.state['nextIndex'],2)
    def test_recapture_rejects_native_death_rotation_and_owned_context_invalidation(self):
        self.step()
        for chunk in (['ProcessUnconscious'],[ui('context_invalidated',2)]):
            self.log.chunks=[chunk]
            with self.assertRaises(life.LifecycleError):self.case.recapture(timeout=.5)
        self.log.chunks=[]
        original=self.log.read
        def rotate():self.log.generation+=1;return original()
        self.log.read=rotate
        with self.assertRaises(life.LifecycleError):self.case.recapture(timeout=.5)
        self.assertEqual(len(self.inputs()),1)
    def test_recapture_rejects_matching_close_or_new_owner_generation_seed(self):
        self.step()
        for chunk in ([ui('close',2)],[ui('configure_accepted',0,owner='new-owner')],
                      [ui('configure_accepted',0,generation=2)],[ui('configure_accepted',0,seed='open:2')]):
            self.log.chunks=[chunk]
            with self.subTest(chunk=chunk),self.assertRaises(life.LifecycleError):self.case.recapture(timeout=.5)
        self.assertEqual(len(self.inputs()),1)
    def test_route_recapture_rejects_clear_or_new_request_after_previous_success(self):
        self.through(7);before=len(self.inputs())
        for chunk in ([route('clear',reason='map_changed')],[route('request_dispatched',generation=3)]):
            self.log.chunks=[chunk]
            with self.subTest(chunk=chunk),self.assertRaises(life.LifecycleError):self.case.recapture(timeout=.5)
        self.assertEqual(len(self.inputs()),before)
    def test_native_close_between_image_and_next_step_is_scanned_before_enter(self):
        self.step();self.log.chunks=[[ui('close',2)]]
        with self.assertRaises(life.LifecycleError):self.case.step('planner_details',self.proof(),timeout=.5)
        self.assertEqual([d.get('key') for _,d in self.inputs()],[None])
    def test_actual_freshlog_map_close_blocks_next_reserved_console_step(self):
        self.through(5)
        class Remote:
            data=b'preserved native header\n'
            def open(inner,*args):
                value=io.BytesIO(inner.data)
                value.stat=lambda:type('Stat',(),{'st_size':len(inner.data)})()
                return value
        remote=Remote();self.runner.sftp=remote;self.life.log=life.FreshLog(self.runner)
        self.life.log.checkpoint();self.case.state['logCursor']=self.case._cursor();self.case.persist()
        remote.data+=b'StartFade_fadeOut = OnClosingMenu\n'
        before=len(self.inputs())
        with self.assertRaisesRegex(life.LifecycleError,'initialized map closed'):
            self.case.step('console_open',self.proof(),timeout=.5)
        self.assertEqual(len(self.inputs()),before)
        self.assertEqual(self.case.state['nextIndex'],6)
        self.assertEqual(self.case.state['steps'][-1]['state'],'failed_or_unknown')
        self.case=accept.Acceptance(self.life)
        with self.assertRaisesRegex(life.LifecycleError,'already reserved'):
            self.case.step('console_open',self.proof(),timeout=.5)
        self.assertEqual(len(self.inputs()),before)

    def test_actual_freshlog_cursor_json_roundtrip_and_partial_utf8_on_recapture(self):
        class Remote:
            data=b'native header\n'
            def open(inner,*args):
                value=io.BytesIO(inner.data)
                value.stat=lambda:type('Stat',(),{'st_size':len(inner.data)})()
                return value
        remote=Remote();self.runner.sftp=remote;self.life.log=life.FreshLog(self.runner)
        original=self.runner.request
        def input_log(action,**data):
            result=original(action,**data)
            if action=='click':remote.data+='\n'.join(listed()).encode()+b'\n\xce'
            return result
        self.runner.request=input_log
        self.previous=self.case.step('planner_list',self.proof(),timeout=.5)
        saved=json.loads((self.root/'acceptance-state.json').read_text())['logCursor']
        self.assertIsInstance(saved['head'],str);self.assertEqual(len(saved['head']),64);self.assertEqual(saved['partial'],'ce')
        expected_head=self.life.log.head;self.life.log=life.FreshLog(self.runner);self.case=accept.Acceptance(self.life)
        remote.data+=b'\xbc\n'
        self.previous=self.case.recapture(timeout=.5)
        self.assertEqual(self.life.log.head,expected_head);self.assertEqual(self.life.log.partial,b'')
        self.assertEqual(self.life.log.offset,len(remote.data));self.assertEqual(len(self.inputs()),1)
        self.assertIn('μ',(self.root/'acceptance-recapture-01-planner_list.log').read_text())
        for change in ({'offset':True},{'head':'not-a-hash'},{'partial':'a'},{'head_length':129},{'generation':-1}):
            self.case.state['logCursor']={**saved,**change}
            with self.subTest(change=change),self.assertRaises(life.LifecycleError):self.case._restore_cursor()
    def test_actual_freshlog_long_interval_late_close_blocks_enter_and_recapture(self):
        class Remote:
            data=b'header\n'
            def open(inner,*args):
                value=io.BytesIO(inner.data);value.stat=lambda:type('Stat',(),{'st_size':len(inner.data)})();return value
        remote=Remote();self.runner.sftp=remote;self.life.log=life.FreshLog(self.runner)
        original=self.runner.request
        def input_log(action,**data):
            result=original(action,**data)
            if action=='click':remote.data+='\n'.join(listed()).encode()+b'\n'
            return result
        self.runner.request=input_log;self.previous=self.case.step('planner_list',self.proof(),timeout=.5)
        remote.data+=b'ordinary native noise\n'*20000+ui('close',2).encode()+b'\n'
        self.assertGreater(len(remote.data)-self.life.log.offset,262144)
        with self.assertRaisesRegex(life.LifecycleError,'context invalidated'):self.case.recapture(timeout=.5)
        self.life.log=life.FreshLog(self.runner);self.case=accept.Acceptance(self.life)
        with self.assertRaisesRegex(life.LifecycleError,'context invalidated'):self.case.step('planner_details',self.proof(),timeout=.5)
        self.assertEqual([d.get('key') for _,d in self.inputs()],[None])
    def test_actual_freshlog_oversized_interval_aborts_without_scanning_or_input(self):
        log=life.FreshLog(self.runner);log.offset=100
        class Remote:
            def open(inner,*args):
                file=io.BytesIO();file.stat=lambda:type('Stat',(),{'st_size':100+accept.MAX_TAIL_BYTES+1})();return file
        self.runner.sftp=Remote();self.life.log=log;self.life.deadline=self.clock.monotonic()+1
        with self.assertRaisesRegex(life.LifecycleError,'bounded log drain'):self.case._tail(0,[])
        self.assertEqual(log.offset,100);self.assertFalse(self.inputs())
    def test_capture_tail_cannot_retain_closed_changed_or_invalidated_journal(self):
        for tail in ([ui('context_invalidated',2)],[ui('close',2)],[ui('configure_accepted',0,owner='new-owner')]):
            case_dir=self.root/f'tail-{len(list(self.root.glob("tail-*")))}';case_dir.mkdir()
            # Separate actual acceptance state; the worker fixture stays the same owned process.
            controller=life.Lifecycle(self.runner,case_dir,exclusive_desktop=True,log=self.log,not_after=NOW+timedelta(hours=1))
            controller.session=self.life.session.copy();case=accept.Acceptance(controller)
            self.log.chunks=[listed()]
            original=controller.capture_window
            def capture(window,tail=tail,original=original):value=original(window);self.log.chunks.append(tail);return value
            controller.capture_window=capture
            with self.subTest(tail=tail),self.assertRaises(life.LifecycleError):case.step('planner_list',self.proof(),timeout=.5)
            self.assertEqual(case.state['nextIndex'],0)
    def test_route_clear_after_draw_invalidates_success(self):
        with self.assertRaisesRegex(life.LifecycleError,'after drawing'):accept.route_gate(scanned()+[route('clear',reason='menu_deactivated')])
    def test_reloaded_controller_resumes_only_next_safe_unreserved_step(self):
        self.step();self.case=accept.Acceptance(self.life);self.step()
        self.assertEqual(self.case.state['nextIndex'],2);self.assertEqual(len(self.inputs()),2)
    def test_cli_checks_actual_timeout_parse_expiry_and_required_lease(self):
        args=['planner_list','--proof','proof.json','--evidence-dir',str(self.root),'--exclusive-desktop','--not-after',(NOW+timedelta(hours=1)).isoformat()]
        self.assertEqual(accept.arguments(args+['--timeout','600']).timeout,600)
        for extra in ('nan','inf','0','-1'):
            with self.subTest(value=extra),contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):accept.arguments(args+['--timeout',extra])

if __name__=='__main__':unittest.main()

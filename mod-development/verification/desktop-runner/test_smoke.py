"""Run real driver/lifecycle against deterministic input and fresh-log boundaries."""
import json
from datetime import datetime, timezone
from pathlib import Path
import tempfile
import subprocess
import test_session as native
import unittest
from unittest.mock import patch

from client import RequestTimeout
import lifecycle as life
import smoke
from test_lifecycle import Clock, FakeRunner, OWNER, ready_line

SOURCE = "test-session-paused-v2"
NOW = datetime(2026, 10, 8, 2, tzinfo=timezone.utc)


def native_line(operation="begin", token=37, source=SOURCE, *, error="0", cleanup=False):
    line = ready_line().replace("operation=begin", "operation=" + operation).replace("error=0", "error=" + error)
    if cleanup:
        line = line.replace("lock_owned=true", "lock_owned=false").replace("pause_owned=true", "pause_owned=false").replace("ready=true", "ready=false")
    if operation=='prepare_close':
        if source==SOURCE:source=smoke.CLOSE_SOURCE_TOKEN
        line+='|closing_schema=1|close_prepared=true'
    return line + "|source_token=" + source + "|request_token=" + str(token)


class Log:
    CONSOLE_CURSOR_PROTOCOL = "traveler.console.test-generation-only.v1"
    generation = 0
    def __init__(self, chunks):
        self.chunks = list(chunks)
        self.checkpoints = 0
    def checkpoint(self):self.checkpoints += 1
    def read(self):
        return self.chunks.pop(0) if self.chunks else []


class DriverTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.clock = Clock()
        self.runner = FakeRunner();self.runner.phase = "loaded"
        original = self.runner.request
        def inputs(action, **data):
            if action in ("typekeys", "key"):
                self.runner.jobs.append((action, data))
                if self.runner.timeout_action == action:raise RequestTimeout("a" * 32)
                return {"id": f"{len(self.runner.jobs):032x}", "ok": True, "inputDispatched": True}
            return original(action, **data)
        self.runner.request = inputs
        self.log = Log([[native_line()]])
        self.life = life.Lifecycle(self.runner, self.directory.name, exclusive_desktop=True, log=self.log)
        self.life.session = {**OWNER, "state": "fixture_loaded", "project": life.PROJECT, "fixture": life.FIXTURE}
        self.driver = smoke.ConsoleReceiptDriver(self.life, source_token=SOURCE)
        evidence = Path(self.directory.name) / "console.png";evidence.write_bytes(b"explicit visual evidence")
        self.proof = {**OWNER, "hwnd": 1, "id": "f" * 32, "observedAtUtc": NOW.isoformat(),
                      "consoleOpenVerified": True, "consoleInputEmptyVerified": True, "evidencePath": str(evidence)}
        self.patches = [patch.object(life.time, "monotonic", self.clock.monotonic),
                        patch.object(life.time, "sleep", self.clock.sleep),
                        patch.object(smoke, "utc_now", return_value=NOW)]
        for p in self.patches:p.start()
    def tearDown(self):
        for p in self.patches:p.stop()
        self.directory.cleanup()
    def inputs(self):return [(a,d) for a,d in self.runner.jobs if a in ("typekeys","key")]
    def execute(self, **kwargs):return self.driver.execute("begin", self.proof, request_token=37, timeout=.5, **kwargs)

    def test_verified_job_types_and_enters_once_then_matches_fresh_receipt(self):
        result = self.execute()
        self.assertTrue(result["readyVerified"])
        self.assertFalse(result["smokeVerified"])
        self.assertEqual([(a,d.get("text",d.get("key"))) for a,d in self.inputs()],
                         [("typekeys","traveler_test_begin(37)"),("key","ENTER")])
        self.assertEqual(self.log.checkpoints,1)
        self.assertTrue((Path(self.directory.name)/"console-receipts.log").exists())
        self.assertTrue(all(d["requireForeground"] for _,d in self.inputs()))

    def test_unknown_typekeys_never_sends_enter_or_replays_proof(self):
        self.runner.timeout_action="typekeys"
        with self.assertRaisesRegex(life.LifecycleError,"recover ID"):self.execute()
        self.runner.timeout_action=None
        with self.assertRaisesRegex(smoke.SmokeError,"already used"):self.execute()
        self.assertEqual([a for a,_ in self.inputs()],["typekeys"])

    def test_unconfirmed_character_delivery_withholds_enter(self):
        original=self.runner.request
        def unconfirmed(action,**data):
            response=original(action,**data)
            if action=="typekeys":response["inputDispatched"]=False
            return response
        self.runner.request=unconfirmed
        with self.assertRaisesRegex(smoke.SmokeError,"Enter withheld"):self.execute()
        self.assertEqual([a for a,_ in self.inputs()],["typekeys"])

    def test_failed_new_job_does_not_leave_cached_ready_receipt(self):
        self.execute()
        self.proof["id"]="d"*32
        self.log.chunks=[[native_line("status",token=38,error="10")]]
        with self.assertRaisesRegex(smoke.SmokeError,"rejected: 10"):
            self.driver.execute("status",self.proof,request_token=38,timeout=.1)
        self.assertIsNone(self.driver.last_receipt)

    def test_unknown_enter_is_not_repeated(self):
        self.runner.timeout_action="key"
        with self.assertRaisesRegex(life.LifecycleError,"recover ID"):self.execute()
        self.assertEqual([a for a,_ in self.inputs()],["typekeys","key"])

    def test_wrong_operation_schema_source_or_token_cannot_satisfy_wait(self):
        for index,line in enumerate((native_line("status"),native_line().replace("ready_schema=2","ready_schema=1"),
                                    native_line(source="old-source"),native_line(token=36))):
            with self.subTest(line=line):
                self.proof["id"]=f"{len(self.runner.jobs)+1:032x}"
                token=37+index
                self.log.chunks=[[line.replace("request_token=37","request_token="+str(token))]]
                with self.assertRaisesRegex(life.LifecycleError,"deadline"):
                    self.driver.execute("begin",self.proof,request_token=token,timeout=.5)
        self.assertEqual(len(self.inputs()),8)

    def test_foreign_healthy_receipt_cannot_lend_readiness_to_matching_unhealthy_receipt(self):
        self.log.chunks=[[native_line().replace("alive=true","alive=false"),native_line(token=999,source="foreign-source")]]
        with self.assertRaisesRegex(smoke.SmokeError,"healthy"):
            self.execute()
        self.assertIsNone(self.driver.last_receipt)

    def test_matching_failed_native_receipt_rejects_without_retry(self):
        self.log.chunks=[[native_line(error="9")]]
        with self.assertRaisesRegex(smoke.SmokeError,"rejected: 9"):self.execute()
        self.assertEqual(len(self.inputs()),2)

    def test_death_after_receipt_in_same_batch_or_followup_read_rejects(self):
        for index,chunks in enumerate(([[native_line(),"NoSave lock 'player_death'"],], [[native_line()],["ProcessUnconscious"]])):
            token=37+index
            self.proof["id"]=f"{len(self.runner.jobs)+1:032x}"
            self.log.chunks=[[line.replace("request_token=37","request_token="+str(token)) for line in chunk] for chunk in chunks]
            with self.assertRaisesRegex(smoke.SmokeError,"death or loading"):
                self.driver.execute("begin",self.proof,request_token=token,timeout=.5)
        self.assertEqual(len(self.inputs()),4)

    def test_visual_precondition_recent_empty_owned_and_enabled_before_any_input(self):
        for changes in ({"consoleOpenVerified":False},{"consoleInputEmptyVerified":False},
                        {"observedAtUtc":"2026-10-08T01:59:00Z"},{"observedAtUtc":"2026-10-08T02:01:00Z"},
                        {"pid":101},{"hwnd":9},{"evidencePath":"missing"}):
            with self.subTest(changes=changes):
                with self.assertRaises((smoke.SmokeError,ValueError)):
                    self.driver.execute("begin",{**self.proof,**changes},request_token=37)
        self.assertEqual(self.inputs(),[])

    def test_command_allowlist_and_integer_token_reject_injection(self):
        for operation,token in (("begin();kill",37),("begin",True),("begin",0),("begin",2147483648),("status","37")):
            with self.assertRaises(ValueError):self.driver.execute(operation,self.proof,request_token=token)
        self.assertEqual(self.runner.jobs,[])

    def test_lost_foreground_never_refocuses_or_types(self):
        self.runner.lose_focus=True
        with self.assertRaisesRegex(smoke.SmokeError,"foreground"):self.execute()
        self.assertFalse(any(a in ("focus","typekeys","key") for a,_ in self.runner.jobs))

    def test_authorization_cutoff_still_blocks_console_input(self):
        self.life.not_after=NOW
        with patch.object(life,"utc_now",return_value=NOW):
            with self.assertRaisesRegex(life.LifecycleError,"expired"):self.execute()
        self.assertEqual(self.inputs(),[])

    def test_log_rotation_fails_without_repeating_command(self):
        original=self.log.read
        def rotated():self.log.generation+=1;return original()
        self.log.read=rotated
        with self.assertRaisesRegex(smoke.SmokeError,"rotated"):self.execute()
        self.assertEqual(len(self.inputs()),2)

    def test_finish_retains_owned_protection_then_normal_close_without_end(self):
        self.log.chunks=[[native_line("prepare_close")]]
        result=self.driver.stop_and_close(proof=self.proof,request_token=37,timeout=2)
        self.assertTrue(result["cleanCloseVerified"])
        self.assertEqual([a for a,_ in self.runner.jobs if a in ("typekeys","key","menu","click","close")],
                         ["typekeys","key","menu","click","close"])
        self.assertEqual([d['text'] for a,d in self.inputs() if a=='typekeys'],['traveler_test_prepare_close(37)'])
        self.assertFalse(json.loads((Path(self.directory.name)/'console-session-state.json').read_text())['healthy'])

    def test_missing_retained_lock_or_pause_withholds_normal_close(self):
        self.log.chunks=[[native_line("prepare_close").replace('lock_owned=true','lock_owned=false')]]
        with self.assertRaisesRegex(smoke.SmokeError,"did not retain"):
            self.driver.stop_and_close(proof=self.proof,request_token=37)
        self.assertFalse(any(a in ("menu","close") for a,_ in self.runner.jobs))

    def test_old_end_or_wrong_close_protocol_cannot_satisfy_finish(self):
        for index,line in enumerate((native_line('end',cleanup=True),native_line('prepare_close').replace('closing_schema=1','closing_schema=0'),native_line('prepare_close').replace('close_prepared=true','close_prepared=false'))):
            self.proof['id']=f'{index+1:032x}';token=37+index
            self.log.chunks=[[line.replace('request_token=37',f'request_token={token}')]]
            with self.subTest(line=line),self.assertRaises(life.LifecycleError):self.driver.stop_and_close(proof=self.proof,request_token=token,timeout=.5)
        self.assertFalse(any(a in ('menu','close') for a,_ in self.runner.jobs))

    def test_actual_witcherscript_prepare_close_receipt_drives_protected_finish(self):
        program=native.PREAMBLE+native.transpile(native.SOURCE.read_text())+'\nreset();theGame.traveler_test_begin(1);logs=[];theGame.traveler_test_prepare_close(37);console.log(JSON.stringify({logs,calls,locked:saveLocks.has(71),paused:pauseReasons.has(OWN)}));'
        completed=subprocess.run(['node','-e',program],text=True,capture_output=True,timeout=10,check=True)
        result=json.loads(completed.stdout)
        self.assertTrue(result['locked'] and result['paused'])
        self.assertEqual([row[0] for row in result['calls']],['Pause','CreateNoSaveLock'])
        self.log.chunks=[result['logs']]
        closed=self.driver.stop_and_close(proof=self.proof,request_token=37,timeout=2)
        self.assertTrue(closed['cleanCloseVerified'])
        self.assertFalse(closed['smokeVerified'])

    def test_protected_receipt_then_observed_unlock_withholds_close(self):
        self.log.chunks=[[native_line('prepare_close')],["NoSave unlock 'TheTravelerVerificationSession'. Lock count: 0"]]
        with self.assertRaisesRegex(life.LifecycleError,'protection was released'):
            self.driver.stop_and_close(proof=self.proof,request_token=37,timeout=.5)
        self.assertFalse(any(action in ('menu','close') for action,_ in self.runner.jobs))

    def test_normal_close_failure_never_sends_end_or_unlock_recovery(self):
        self.log.chunks=[[native_line('prepare_close')]];self.runner.block_exit=True
        with self.assertRaises(life.LifecycleError):self.driver.stop_and_close(proof=self.proof,request_token=37,timeout=.5)
        self.assertEqual([data['text'] for action,data in self.inputs() if action=='typekeys'],['traveler_test_prepare_close(37)'])
        self.assertEqual(self.driver.last_receipt['lock_owned'],'true')
        self.assertEqual(self.driver.last_receipt['pause_owned'],'true')

    def viewport_fixture(self, *, duplicate=False, outside=False):
        original=self.runner.controls
        def controls(target):
            rows=original(target)
            viewport={"name":"EditorViewport","nativeHandle":137118,"type":"ControlType.Pane",
                      "rect":[114,133,1800,1000] if not outside else [-100,133,1800,1000]}
            return rows+[viewport]+([viewport] if duplicate else [])
        self.runner.controls=controls
        original_request=self.runner.request
        def click(action,**data):
            if action=="click":
                self.runner.jobs.append((action,data))
                if self.runner.timeout_action==action:raise RequestTimeout("a"*32)
                return {"id":f"{len(self.runner.jobs):032x}","ok":True,"inputDispatched":True}
            return original_request(action,**data)
        self.runner.request=click

    def test_activation_left_clicks_exact_viewport_once_and_captures_without_claiming_gameplay(self):
        self.viewport_fixture()
        result=self.driver.activate_viewport()
        clicks=[data for action,data in self.runner.jobs if action=="click"]
        self.assertEqual([(data["x"],data["y"]) for data in clicks],[(1022,641)])
        self.assertFalse(result["gameInputActiveVerified"] or result["mapRenderedVerified"] or result["consoleOpenVerified"])
        self.assertTrue(Path(result["capture"]["file"]).exists())
        self.assertFalse(any(action in ("gamefocus","childfocus","key","focus") for action,_ in self.runner.jobs))
        with self.assertRaisesRegex(smoke.SmokeError,"already attempted"):self.driver.activate_viewport()
        self.assertEqual(sum(action=="click" for action,_ in self.runner.jobs),1)

    def test_activation_optional_m_requires_fresh_native_map_receipt(self):
        self.viewport_fixture()
        self.log.chunks=[["GFX CONFIG UI [ MapMenu ]","[Script_MapTimer] UpdateData END"]]
        result=self.driver.activate_viewport(open_map=True,timeout=.5)
        self.assertTrue(result["nativeMapInitialized"])
        self.assertFalse(result["mapRenderedVerified"])
        keys=[data for action,data in self.runner.jobs if action=="key"]
        self.assertEqual([(data["key"],data["holdMs"]) for data in keys],[("M",20)])
        self.assertEqual(self.log.checkpoints,1)

    def test_activation_m_consumed_only_as_resume_cannot_claim_map_or_retry(self):
        self.viewport_fixture();self.log.chunks=[]
        with self.assertRaisesRegex(life.LifecycleError,"deadline"):
            self.driver.activate_viewport(open_map=True,timeout=.1)
        self.assertEqual(sum(action=="key" for action,_ in self.runner.jobs),1)
        self.assertFalse(any(action in ("typekeys","gamefocus","focus") for action,_ in self.runner.jobs))

    def test_activation_ambiguous_viewport_withholds_all_input(self):
        self.viewport_fixture(duplicate=True)
        with self.assertRaisesRegex(life.LifecycleError,"ambiguous"):self.driver.activate_viewport()
        self.assertFalse(any(action in ("click","key") for action,_ in self.runner.jobs))

    def test_activation_outside_viewport_withholds_all_input(self):
        self.viewport_fixture(outside=True)
        with self.assertRaisesRegex(smoke.SmokeError,"bounds"):self.driver.activate_viewport()
        self.assertFalse(any(action in ("click","key") for action,_ in self.runner.jobs))

    def test_activation_unknown_click_outcome_is_reserved_and_withholds_m(self):
        self.viewport_fixture();self.runner.timeout_action="click"
        with self.assertRaisesRegex(life.LifecycleError,"recover ID"):self.driver.activate_viewport(open_map=True)
        with self.assertRaisesRegex(smoke.SmokeError,"already attempted"):self.driver.activate_viewport(open_map=True)
        self.assertFalse(any(action=="key" for action,_ in self.runner.jobs))

    def test_pending_state_never_types_cleanup_or_force_closes(self):
        self.life.session["state"]="game_close_started"
        with self.assertRaisesRegex(life.LifecycleError,"reconciliation"):self.driver.stop_and_close()
        self.assertEqual(self.inputs(),[])

    def test_map_gate_uses_fresh_ordered_native_events_and_sends_no_input(self):
        self.log.chunks=[["GFX CONFIG UI [ MapMenu ]"],["[Script_MapTimer] UpdateData END"]]
        self.driver.checkpoint_map(timeout=.5)
        result=self.driver.wait_map_initialized(timeout=.5)
        self.assertTrue(result["nativeMapInitialized"])
        self.assertFalse(result["mapRenderedVerified"])
        self.assertEqual(self.inputs(),[])

    def test_map_gate_missing_or_reversed_events_times_out(self):
        self.log.chunks=[["[Script_MapTimer] UpdateData END","GFX CONFIG UI [ MapMenu ]"]]
        self.driver.checkpoint_map(timeout=.1)
        with self.assertRaisesRegex(life.LifecycleError,"deadline"):self.driver.wait_map_initialized(timeout=.1)
        self.assertEqual(self.inputs(),[])

    def test_new_visual_proof_cannot_reuse_native_request_identity(self):
        self.execute()
        self.proof["id"]="e"*32
        with self.assertRaisesRegex(smoke.SmokeError,"already used"):self.execute()
        self.assertEqual(len(self.inputs()),2)

    def test_map_wait_requires_fresh_checkpoint_and_cannot_be_replayed(self):
        with self.assertRaisesRegex(smoke.SmokeError,"checkpoint"):self.driver.wait_map_initialized()
        self.log.chunks=[["GFX CONFIG UI [ MapMenu ]","[Script_MapTimer] UpdateData END"]]
        self.driver.checkpoint_map()
        self.driver.wait_map_initialized()
        with self.assertRaisesRegex(smoke.SmokeError,"checkpoint"):self.driver.wait_map_initialized()
        self.assertEqual(self.inputs(),[])

    def test_actual_witcherscript_receipts_feed_real_driver_begin_status_end(self):
        program=native.PREAMBLE+native.transpile(native.SOURCE.read_text())+"\nreset();theGame.traveler_test_begin(37);theGame.traveler_test_status(38);theGame.traveler_test_end(39);console.log(JSON.stringify(logs));"
        script=Path(self.directory.name)/"native-session.js";script.write_text(program)
        completed=subprocess.run(["node",str(script)],text=True,capture_output=True,timeout=10,check=True)
        rows=json.loads(completed.stdout)
        self.assertEqual(len(rows),3)
        for index,operation in enumerate(("begin","status","end")):
            self.proof["id"]=f"{index+1:032x}"
            self.log.chunks=[[rows[index]]]
            result=self.driver.execute(operation,self.proof,request_token=37+index,timeout=.5)
            self.assertEqual(result["receipt"]["operation"],operation)
            self.assertEqual(result["readyVerified"],operation!="end")
        self.assertEqual(len(self.inputs()),6)

    def test_map_checkpoint_cannot_claim_other_unowned_editor(self):
        self.life.session=None
        with self.assertRaisesRegex(smoke.SmokeError,"owned loaded"):self.driver.checkpoint_map()
        self.assertEqual(self.runner.jobs,[])

    def test_duplicate_receipt_fields_reject_ambiguous_status(self):
        self.log.chunks=[[native_line()+"|ready=false"]]
        with self.assertRaisesRegex(smoke.SmokeError,"Ambiguous"):self.execute()


if __name__=="__main__":unittest.main()

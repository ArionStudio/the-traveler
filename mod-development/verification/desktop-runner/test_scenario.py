"""Run actual scenario/lifecycle/receipt driver with worker and log fixtures."""
import contextlib
from datetime import datetime,timezone,timedelta
import io
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

from client import RequestTimeout
import lifecycle as life
import scenario
import smoke
from test_lifecycle import Clock,FakeLog,FakeRunner,OWNER,node,load_lines
from test_smoke import native_line

NOW=datetime(2026,10,8,3,tzinfo=timezone.utc)


class ScenarioLog(FakeLog):
    generation=0
    def __init__(self,runner):
        super().__init__(runner);self.chunks=[]
    def read(self):return self.chunks.pop(0) if self.chunks else super().read()


class ScenarioRunner(FakeRunner):
    def __init__(self):
        super().__init__();self.native_log=ScenarioLog(self);self.command=None
        self.lose_after_activation_capture=False;self.loaded_captures=0
    def controls(self,target):
        rows=super().controls(target)
        if self.phase=="loaded":rows.append(node("EditorViewport",nativeHandle=137118,rect=(100,150,1200,600)))
        return rows
    def request(self,action,timeout=15,**data):
        if action in ("key","typekeys") or (action=="click" and self.phase=="loaded"):
            self.jobs.append((action,data))
            if self.timeout_action==action:raise RequestTimeout("a"*32)
            if action=="typekeys":self.command=data["text"]
            elif action=="key" and data["key"]=="M":
                self.native_log.chunks.append(["GFX CONFIG UI [ MapMenu ]","[Script_MapTimer] UpdateData END"])
            elif action=="key" and data["key"]=="ENTER":
                op,token=re.fullmatch(r'traveler_test_(begin|status|end|prepare_close)\(([0-9]+)\)',self.command).groups()
                self.native_log.chunks.append([native_line(op,int(token),cleanup=op=="end")])
            return {"id":f"{len(self.jobs):032x}","ok":True,"inputDispatched":True}
        return super().request(action,timeout=timeout,**data)
    def capture_download(self,response,path):
        super().capture_download(response,path)
        if self.phase=="loaded":self.loaded_captures+=1
        if self.lose_after_activation_capture and self.loaded_captures==2:self.lose_focus=True


class ScenarioTests(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory();self.runner=ScenarioRunner();self.clock=Clock()
        self.patches=[patch.object(life.time,"monotonic",self.clock.monotonic),patch.object(life.time,"sleep",self.clock.sleep),
                      patch.object(life,"utc_now",return_value=NOW),patch.object(scenario,"utc_now",return_value=NOW),
                      patch.object(smoke,"utc_now",return_value=NOW)]
        for p in self.patches:p.start()
        self.life=scenario.ScenarioLifecycle(self.runner,self.directory.name,exclusive_desktop=True,log=self.runner.native_log,not_after=NOW+timedelta(hours=1),save_cache_dir=Path(self.directory.name)/'cache')
        self.scenario=scenario.Scenario(self.life)
    def tearDown(self):
        for p in self.patches:p.stop()
        self.directory.cleanup()
    def keys(self):return [d["key"] for a,d in self.runner.jobs if a=="key"]

    def test_prepare_uses_actual_start_viewport_and_one_console_toggle_with_no_health_claim(self):
        result=self.scenario.prepare()
        self.assertEqual(self.keys(),["M","CONSOLE"])
        self.assertEqual([(d['key'],d.get('holdMs')) for a,d in self.runner.jobs if a=='key'],
                         [('M',20),('CONSOLE',None)])
        self.assertEqual(sum(a=="launch" for a,_ in self.runner.jobs),1)
        self.assertTrue(result["nativeMapInitialized"] and result["visualPending"])
        self.assertFalse(result["readyVerified"] or result["smokeVerified"])
        self.assertFalse(result["consoleProofTemplate"]["consoleOpenVerified"])
        self.assertFalse(result["consoleProofTemplate"]["consoleInputEmptyVerified"])
        self.assertTrue(Path(result["capture"]["file"]).exists())
        self.assertEqual(json.loads(self.scenario.attempt_path.read_text())["stage"],"complete")
        self.assertGreaterEqual(self.clock.now,1)
        self.assertFalse(any(a=="typekeys" for a,_ in self.runner.jobs))
        backup=json.loads((Path(self.directory.name)/'save-snapshot-before-launch.json').read_text())
        self.assertTrue(backup['complete'])
        self.assertEqual({row['name'] for row in backup['files']},set(self.runner.save_files.files))

    def test_cold_prepare_save_failure_withholds_launch_and_all_viewport_input(self):
        self.runner.save_files.fail_file='SaveA.sav'
        with self.assertRaises(OSError):self.scenario.prepare()
        self.assertFalse(any(action!='status' for action,_ in self.runner.jobs))
        attempt=json.loads(self.scenario.attempt_path.read_text())
        self.assertTrue(attempt['failed']);self.assertEqual(attempt['stage'],'lifecycle')
        self.assertFalse((Path(self.directory.name)/'save-snapshot-before-launch.json').exists())

    def test_prepare_cannot_replay_completed_inputs_even_with_new_process_instance(self):
        self.scenario.prepare();before=list(self.runner.jobs)
        again=scenario.Scenario(self.life)
        with self.assertRaisesRegex(life.LifecycleError,"already exists|already attempted"):
            again.prepare()
        self.assertEqual(self.runner.jobs,before)

    def test_native_prepare_opens_gameplay_console_without_m_or_implicit_begin(self):
        result=self.scenario.prepare(map_mode='native')
        self.assertEqual(self.keys(),['CONSOLE'])
        self.assertFalse(any(a=='typekeys' for a,_ in self.runner.jobs))
        self.assertFalse(result['nativeMapInitialized'] or result['readyVerified'])
        self.assertEqual(result['mapMode'],'native')
        self.assertEqual(result['expectedVisualState'],'gameplay_console')
        self.assertFalse(result['consoleProofTemplate']['consoleOpenVerified'])
        self.assertEqual(json.loads(self.scenario.attempt_path.read_text())['mapMode'],'native')

    def test_invalid_map_mode_fails_before_any_desktop_operation(self):
        with self.assertRaises(ValueError):self.scenario.prepare(map_mode='native();exec')
        self.assertEqual(self.runner.jobs,[])

    def test_native_prepare_completed_or_unknown_console_cannot_be_replayed(self):
        original=self.runner.request
        def unknown(action,**data):
            if action=='key' and data.get('key')=='CONSOLE':self.runner.timeout_action='key'
            return original(action,**data)
        self.runner.request=unknown
        with self.assertRaises(life.LifecycleError):self.scenario.prepare(map_mode='native')
        before=list(self.runner.jobs)
        with self.assertRaises(life.LifecycleError):self.scenario.prepare(map_mode='native')
        self.assertEqual(self.runner.jobs,before);self.assertEqual(self.keys(),['CONSOLE'])

    def test_unknown_console_toggle_cannot_be_repeated(self):
        original=self.runner.request
        def unknown(action,**data):
            if action=="key" and data.get("key")=="CONSOLE":self.runner.timeout_action="key"
            return original(action,**data)
        self.runner.request=unknown
        with self.assertRaisesRegex(life.LifecycleError,"recover ID"):self.scenario.prepare()
        self.assertEqual(self.keys(),["M","CONSOLE"])
        before=list(self.runner.jobs)
        with self.assertRaises(life.LifecycleError):self.scenario.prepare()
        self.assertEqual(self.runner.jobs,before)
        self.assertEqual(json.loads(self.scenario.attempt_path.read_text())["stage"],"console")

    def test_lost_foreground_after_activation_withholds_console_and_never_refocuses(self):
        self.runner.lose_after_activation_capture=True
        with self.assertRaisesRegex(life.LifecycleError,"lease lost"):self.scenario.prepare()
        self.assertEqual(self.keys(),["M"])
        self.assertEqual(sum(a=="focus" for a,_ in self.runner.jobs),1)

    def test_explicit_resume_uses_owned_project_open_without_launching_again(self):
        self.runner.phase="project"
        self.life.session={**OWNER,"state":"project_open","project":life.PROJECT,"fixture":life.FIXTURE};self.life.persist()
        result=self.scenario.prepare(resume=True)
        self.assertEqual(result["state"],"visual_pending")
        self.assertFalse(any(a=="launch" for a,_ in self.runner.jobs))
        self.assertEqual(self.keys(),["M","CONSOLE"])
        self.assertEqual(self.runner.save_files.commands,[])
        self.assertFalse((Path(self.directory.name)/'save-snapshot-attempt.json').exists())

    def test_resume_cannot_repeat_loaded_or_uncertain_fixture_input(self):
        self.runner.phase="loaded"
        for state in ("fixture_loaded","fixture_load_started","game_close_started"):
            self.life.session={**OWNER,"state":state,"project":life.PROJECT,"fixture":life.FIXTURE}
            with self.assertRaisesRegex(life.LifecycleError,"project_open"):self.scenario.prepare(resume=True)
        self.assertEqual(self.runner.jobs,[])

    def test_explicit_resume_can_finish_only_prior_project_open_start_boundary(self):
        self.runner.phase="project"
        self.life.session={**OWNER,"state":"project_open","project":life.PROJECT,"fixture":life.FIXTURE};self.life.persist()
        self.scenario.attempt_path.write_text(json.dumps({"id":"f"*32,"mode":"start","stage":"lifecycle","failed":True}))
        result=self.scenario.prepare(resume=True)
        self.assertTrue(result["nativeMapInitialized"])
        self.assertEqual(json.loads(self.scenario.attempt_path.read_text())["resumedAttempt"],"f"*32)
        self.assertFalse(any(a=="launch" for a,_ in self.runner.jobs))

    def test_resume_cannot_race_an_inflight_prepare_attempt(self):
        self.runner.phase="project"
        self.life.session={**OWNER,"state":"project_open","project":life.PROJECT,"fixture":life.FIXTURE}
        self.scenario.attempt_path.write_text(json.dumps({"id":"f"*32,"mode":"start","stage":"lifecycle","complete":False}))
        with self.assertRaisesRegex(life.LifecycleError,"already attempted"):
            self.scenario.prepare(resume=True)
        self.assertEqual(self.runner.jobs,[])

    def test_global_preparation_deadline_bounds_inherited_progress_extensions(self):
        original=self.runner.native_log.read
        def slow():
            if self.runner.phase=="loaded":self.clock.now+=2
            return original()
        self.runner.native_log.read=slow
        with self.assertRaisesRegex(life.LifecycleError,"deadline"):self.scenario.prepare(timeout=1)
        self.assertFalse(any(a=="key" for a,_ in self.runner.jobs))
        self.assertIsNone(self.life.operation_deadline)

    def test_proof_is_not_self_certified_and_execute_then_finish_use_exact_receipts(self):
        prepared=self.scenario.prepare();proof=prepared["consoleProofTemplate"]
        with self.assertRaisesRegex(smoke.SmokeError,"visually verified"):
            self.scenario.execute("begin",proof,request_token=1001)
        reviewed={**proof,"consoleOpenVerified":True,"consoleInputEmptyVerified":True}
        result=self.scenario.execute("begin",reviewed,request_token=1001)
        self.assertTrue(result["readyVerified"])
        cleanup={**reviewed,"id":"e"*32}
        closed=self.scenario.finish(cleanup,request_token=1002)
        self.assertTrue(closed["cleanCloseVerified"])
        self.assertEqual(self.runner.phase,"closed")
        self.assertFalse(any(a in ("kill","gamefocus","childfocus") for a,_ in self.runner.jobs))

    def test_prepare_needs_explicit_cutoff_and_exclusive_lease_before_requests(self):
        self.life.exclusive=False
        with self.assertRaisesRegex(life.LifecycleError,"exclusive"):self.scenario.prepare()
        self.life.exclusive=True;self.life.not_after=None
        with self.assertRaisesRegex(life.LifecycleError,"cutoff"):self.scenario.prepare()
        self.assertEqual(self.runner.jobs,[])

    def cli(self,*extra):
        return scenario.arguments(["prepare","--evidence-dir",self.directory.name,"--exclusive-desktop",
                                   "--not-after","2026-10-08T04:00:00Z",*extra])
    def test_cli_requires_exclusive_lease_cutoff_and_command_specific_proof(self):
        base=["--evidence-dir",self.directory.name]
        invalid=[ ["prepare",*base], ["prepare",*base,"--exclusive-desktop"],
                  ["prepare",*base,"--exclusive-desktop","--not-after","2026-10-08T02:00:00Z"],
                  ["execute",*base,"--exclusive-desktop","--not-after","2026-10-08T04:00:00Z"],
                  ["prepare",*base,"--exclusive-desktop","--not-after","2026-10-08T04:00:00Z","--proof","proof.json"] ]
        for argv in invalid:
            with self.subTest(argv=argv),contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):scenario.arguments(argv)
        self.assertEqual(self.runner.jobs,[])
        self.assertTrue(self.cli("--resume").resume)

    def test_cli_timeout_parses_numeric_strings_and_rejects_nonfinite_or_nonpositive(self):
        self.assertEqual(self.cli("--timeout","600").timeout,600.0)
        self.assertEqual(self.cli("--timeout","0.5").timeout,0.5)
        for value in ("NaN","inf","-inf","-1","0","text"):
            with self.subTest(value=value),contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):
                self.cli("--timeout",value)

    def test_cli_native_map_options_stay_separate_from_session_commands(self):
        self.assertEqual(self.cli('--map-mode','native').map_mode,'native')
        self.assertIsNone(self.cli().map_mode)
        base=['--evidence-dir',self.directory.name,'--exclusive-desktop','--not-after','2026-10-08T04:00:00Z',
              '--proof','proof.json','--request-token','10']
        opened=scenario.arguments(['map',*base,'--operation','open'])
        self.assertEqual(opened.operation,'open');self.assertIsNone(opened.map_token)
        status=scenario.arguments(['map',*base,'--operation','status','--map-token','9'])
        self.assertEqual(status.map_token,9)
        for argv in (['map',*base,'--operation','begin'],['map',*base,'--operation','close'],
                     ['map',*base,'--operation','open','--map-token','10'],
                     ['execute',*base,'--operation','open'],['execute',*base,'--operation','status','--map-mode','native'],
                     ['finish',*base,'--map-token','10']):
            with self.subTest(argv=argv),contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):scenario.arguments(argv)


if __name__=="__main__":unittest.main()

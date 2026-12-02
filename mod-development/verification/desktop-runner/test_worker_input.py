"""Execute worker's actual C# control flow after syntax-only JavaScript lowering.

Win32/Process APIs are boundary mocks. This does not prove PowerShell compilation,
SendInput delivery, viewport behavior or native pan/zoom acceptance.
"""
import json,re,subprocess,unittest
from pathlib import Path

WORKER=Path(__file__).with_name('worker.ps1')


def body(source,name):
    match=re.search(r'public (?:static )?\w+ '+name+r'\([^\n]*?\)\s*\{',source)
    if not match:raise ValueError('Missing actual C# method '+name)
    start=match.end();depth=1;end=start
    while depth:
        if source[end]=='{':depth+=1
        if source[end]=='}':depth-=1
        end+=1
    return source[start:end-1]


def lower(value):
    value=re.sub(r'new (?:ArgumentException|Exception)\(', 'new Error(',value)
    value=value.replace('unchecked((uint)delta)','(delta >>> 0)')
    value=re.sub(r'\((?:int|long|double|ushort|uint)\)','',value)
    value=value.replace('MidpointRounding.AwayFromZero','0')
    value=value.replace('Math.Round','RoundAwayFromZero').replace('Math.Abs','Math.abs')
    value=value.replace('.Length','.length').replace('.Count','.length')
    value=re.sub(r'\b(?:int|bool|IntPtr|TravelerCursorObservation|TravelerCursorPosition) (\w+)\s*=',r'let \1=',value)
    value=re.sub(r'\bTravelerDesktop\.(?:RECT|POINT) (\w+);',r'let \1={};',value)
    value=value.replace('out current','current').replace('out actual','actual').replace('out physical','physical')
    value=re.sub(r'(0x[\da-fA-F]+|\d+)u\b',r'\1',value)
    value=value.replace('.StartsWith(','.startsWith(').replace(',StringComparison.Ordinal','')
    value=re.sub(r'using\(Process p=(.*?)\) \{',r'let p=\1;try {',value)
    if 'let p=' in value:
        pos=value.index('\n  if(!TravelerDesktop.IsWindow')
        value=value[:pos].rstrip()+' finally {p.Dispose();}\n'+value[pos:]
    return value


def actual_program(source=None):
    source=WORKER.read_text() if source is None else source
    result=[]
    params={'ObserveCursor':'port,progress,phase,increment,requestedX,requestedY','KeyCode':'key','Wheel':'port,progress,x,y,notches,intervalMs',
            'Drag':'port,progress,x,y,endX,endY,durationMs,steps',
            'DragRelative':'port,progress,dx,dy,durationMs,steps',
            'MoveRelative':'port,progress,dx,dy,durationMs,steps',
            'KeySequence':'port,progress,keys,holds,gaps'}
    executor=source.split('public static class TravelerInputExecutor {',1)[1].split('// END TravelerGuardedInput',1)[0]
    for name,args in params.items():result.append(f'function {name}({args}){{{lower(body(executor,name))}}}')
    for name,args in {'WheelBits':'delta','NormalizeAxis':'coordinate,origin,length'}.items():
        result.append(f'function {name}({args}){{{lower(body(source,name))}}}')
    native=source.split('public class TravelerNativeInputPort:',1)[1].split("\n'@",1)[0]
    for name,args in {'ObserveCursor':'phase,increment,requestedX,requestedY','Guard':'','Point':'x,y','Move':'x,y','CurrentPoint':'','MoveRelative':'dx,dy','ButtonsUp':'','Wheel':'delta','Left':'up','Key':'code,up'}.items():
        result.append(f'function Native{name}(env{"," if args else ""}{args}){{with(env){{{lower(body(native,name))}}}}}')
    return '\n'.join(result)


BOUNDARIES=r'''
const assert=require('assert');
function RoundAwayFromZero(value){return value<0?-Math.round(-value):Math.round(value);}
class TravelerCursorPosition{constructor(){this.X=this.Y=0;}}
class TravelerCursorObservation{constructor(){this.Phase='';this.Increment=this.ElapsedMs=0;this.Available=this.PhysicalAvailable=false;this.RequestedScreenX=this.RequestedScreenY=this.ActualScreenX=this.ActualScreenY=this.ActualPhysicalX=this.ActualPhysicalY=this.DriftX=this.DriftY=0;}}
function progress(){const observations=[];observations.Add=x=>observations.push(x);return {CursorObservations:observations,CursorObservationTruncated:false,Completed:0,InputAttempted:false,InputDispatched:false,PointerMoveAttempted:false,PointerMoved:false,ReleaseAttempted:false,Released:false};}
function port(fail={}){
 const events=[],counts={};
 const p={events,time:0,cursor:{X:0,Y:0},origin:[-10,-20],afterWait:null};
 for(const name of ['Guard','Move','MoveRelative','ButtonsUp','Wheel','Left','Key','Wait'])p[name]=(...args)=>{
  events.push([name,...args]);counts[name]=(counts[name]||0)+1;
  if(fail[name]===counts[name])throw new Error('boundary '+name);
  if(name==='MoveRelative'){p.cursor.X+=args[0];p.cursor.Y+=args[1];}
  if(name==='Move')p.cursor={X:p.origin[0]+args[0],Y:p.origin[1]+args[1]};
  if(name==='Wait'){p.time+=args[0];if(p.afterWait)p.afterWait();}
 };
 p.CurrentPoint=()=>{events.push(['CurrentPoint']);counts.CurrentPoint=(counts.CurrentPoint||0)+1;if(fail.CurrentPoint===counts.CurrentPoint)throw new Error('boundary CurrentPoint');return {X:p.cursor.X-p.origin[0],Y:p.cursor.Y-p.origin[1]};};
 p.ObserveCursor=(phase,increment,x,y)=>{events.push(['ObserveCursor',phase,increment,x,y]);return {Phase:phase,Increment:increment,ElapsedMs:p.time,Available:true,RequestedScreenX:p.origin[0]+x,RequestedScreenY:p.origin[1]+y,ActualPhysicalX:p.cursor.X,ActualPhysicalY:p.cursor.Y,DriftX:p.cursor.X-(p.origin[0]+x),DriftY:p.cursor.Y-(p.origin[1]+y)};};
 return p;
}
function nativeEnv(){
 const e={pid:42,session:1,window:9,started:'2026-10-08T01:00:00.0000000Z',rect:[-10,-10,990,790],cutoff:100,
  elapsed:{ElapsedMilliseconds:0},DateTimeOffset:{UtcNow:1},time:1,processName:'editor',processSession:1,processStart:'2026-10-08T01:00:00.0000000Z',
  fg:9,owner:42,enabled:true,minimized:false,isWindow:true,title:'traveler_automation - The Witcher 3 REDkit',actualRect:[-10,-10,990,790],hit:9,child:false,cursor:{X:0,Y:0},disposed:0,events:[],mouseButtonsDown:new Set()};
 e.Process={GetProcessById:()=>({ProcessName:e.processName,SessionId:e.processSession,StartTime:{ToUniversalTime:()=>({ToString:()=>e.processStart})},Dispose:()=>{e.disposed++;}})};
 e.TravelerDesktop={IsWindow:()=>e.isWindow,Owner:()=>e.owner,IsWindowEnabled:()=>e.enabled,IsIconic:()=>e.minimized,GetForegroundWindow:()=>e.fg,Title:()=>e.title,
  GetWindowRect:(_,r)=>{[r.Left,r.Top,r.Right,r.Bottom]=e.actualRect;return true;},
  GetSystemMetrics:n=>({76:-1920,77:-1080,78:3840,79:2160}[n]),NormalizeAxis,
  WindowFromPoint:()=>e.hit,IsChild:()=>e.child,
  MoveMouseBy:(dx,dy)=>{e.events.push(['relative',dx,dy]);e.cursor.X+=dx;e.cursor.Y+=dy;},
  MoveMouseTo:(x,y)=>{e.events.push(['move',x,y]);e.cursor={X:x,Y:y};},
  GetCursorPos:r=>{Object.assign(r,e.cursor);return true;},
  GetAsyncKeyState:key=>e.mouseButtonsDown.has(key)?-32768:0,
  GetPhysicalCursorPos:r=>{Object.assign(r,e.cursor);return true;},
  Mouse:(flags,data)=>e.events.push(['mouse',flags,data]),WheelBits,
  Key:(key,up)=>e.events.push(['key',key,up])};
 e.Guard=()=>NativeGuard(e);e.Point=(x,y)=>NativePoint(e,x,y);e.CurrentPoint=()=>NativeCurrentPoint(e);
 return e;
}
'''


class WorkerInputTests(unittest.TestCase):
    def execute(self,checks,source=None):
        script=BOUNDARIES+'\n'+actual_program(source)+'\n'+checks
        result=subprocess.run(['node','-e',script],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_signed_notches_and_guard_per_increment(self):
        self.execute('''for(const n of [3,-3]){let p=port(),s=progress();Wheel(p,s,10,20,n,40);
        assert.equal(s.Completed,3);assert.equal(p.time,120);
        assert.deepEqual(p.events.filter(x=>x[0]==='Wheel'),Array(3).fill(['Wheel',n>0?120:-120]));
        for(let i=0;i<p.events.length;i++)if(p.events[i][0]==='Wheel')assert.equal(p.events[i-1][0],'Guard');}''')
    def test_wheel_invalid_has_zero_mutations(self):
        self.execute('''for(const n of [0,13,-13]){let p=port();assert.throws(()=>Wheel(p,progress(),0,0,n,40));assert.equal(p.events.length,0);}''')
    def test_wheel_focus_loss_stops_remaining(self):
        self.execute('''let p=port({Guard:4}),s=progress();assert.throws(()=>Wheel(p,s,10,20,4,40));assert.equal(s.Completed,1);assert.equal(p.events.filter(x=>x[0]==='Wheel').length,1);''')
    def test_drag_actual_interpolation_duration_and_release(self):
        self.execute('''let p=port(),s=progress();Drag(p,s,10,20,110,70,240,4);
        assert.deepEqual(p.events.filter(x=>x[0]==='Move'),[['Move',10,20],['Move',35,33],['Move',60,45],['Move',85,58],['Move',110,70]]);
        assert.equal(p.time,300);assert.equal(s.Completed,4);assert.equal(s.Released,true);
        assert.deepEqual(p.events.filter(x=>x[0]==='Left'),[['Left',false],['Left',true]]);''')
    def test_drag_settles_initial_pointer_before_button_down(self):
        self.execute("let p=port(),s=progress();Drag(p,s,10,20,110,70,240,4);let move=p.events.findIndex(x=>x[0]==='Move'),down=p.events.findIndex(x=>x[0]==='Left'&&!x[1]);assert.deepEqual(p.events.slice(move+1,down).filter(x=>x[0]!=='ObserveCursor'),[['Wait',60],['Guard']]);assert.equal(p.time,300);")
    def test_drag_focus_loss_during_initial_settle_never_presses_button(self):
        self.execute("let p=port({Wait:1}),s=progress();assert.throws(()=>Drag(p,s,10,20,110,70,240,4));assert.equal(p.events.filter(x=>x[0]==='Left').length,0);assert.equal(s.InputAttempted,false);assert.equal(s.PointerMoved,true);assert.equal(s.ReleaseAttempted,false);")

    def test_drag_prevalidates_bounds(self):
        self.execute('''for(const [d,n] of [[99,4],[2001,4],[200,1],[200,33]]){let p=port();assert.throws(()=>Drag(p,progress(),1,2,3,4,d,n));assert.equal(p.events.length,0);}''')
    def test_drag_failure_each_stage_always_releases(self):
        self.execute('''for(const fail of [{Wait:2},{Move:3},{Guard:4},{Left:1}]){let p=port(fail),s=progress();assert.throws(()=>Drag(p,s,0,0,100,100,200,4));assert.deepEqual(p.events.filter(x=>x[0]==='Left').at(-1),['Left',true]);assert.equal(s.Released,true);}''')
    def test_release_failure_keeps_unknown_release(self):
        self.execute('''let p=port({Left:2}),s=progress();assert.throws(()=>Drag(p,s,0,0,100,100,200,4));assert.equal(s.ReleaseAttempted,true);assert.equal(s.Released,false);''')
    def test_sequence_real_four_keys_and_guards(self):
        self.execute('''let p=port(),s=progress();KeySequence(p,s,['P','ENTER','ESC','ESC'],[60,60,60,60],[20,20,20,20]);
        assert.equal(s.Completed,4);assert.equal(p.time,320);
        assert.deepEqual(p.events.filter(x=>x[0]==='Key'),[['Key',80,false],['Key',80,true],['Key',13,false],['Key',13,true],['Key',27,false],['Key',27,true],['Key',27,false],['Key',27,true]]);
        for(let i=0;i<p.events.length;i++)if(p.events[i][0]==='Key'&&!p.events[i][2])assert.equal(p.events[i-1][0],'Guard');''')
    def test_sequence_validates_whole_job_before_first_key(self):
        self.execute('''for(const keys of [['P','CONSOLE'],Array(17).fill('P')]){let p=port();assert.throws(()=>KeySequence(p,progress(),keys,keys.map(()=>60),keys.map(()=>20)));assert.equal(p.events.length,0);}
        let p=port();assert.throws(()=>KeySequence(p,progress(),Array(6).fill('P'),Array(6).fill(500),Array(6).fill(500)));assert.equal(p.events.length,0);''')
    def test_sequence_focus_loss_releases_current_key_no_replay(self):
        self.execute('''let p=port({Wait:3}),s=progress();assert.throws(()=>KeySequence(p,s,['P','ENTER','ESC'],[60,60,60],[20,20,20]));
        assert.deepEqual(p.events.filter(x=>x[0]==='Key'),[['Key',80,false],['Key',80,true],['Key',13,false],['Key',13,true]]);assert.equal(s.Completed,1);assert.equal(s.Released,true);''')
    def test_encoding_native_signed_wheel_and_negative_monitor(self):
        self.execute('''assert.equal(WheelBits(-120),4294967176);assert.equal(WheelBits(120),120);assert.throws(()=>WheelBits(240));
        assert.equal(NormalizeAxis(-1920,-1920,3840),0);assert.equal(NormalizeAxis(1919,-1920,3840),65535);assert.throws(()=>NormalizeAxis(1920,-1920,3840));assert.throws(()=>NormalizeAxis(-1921,-1920,3840));''')
    def test_native_guard_exact_process_and_foreground(self):
        self.execute('''for(const mutate of [e=>e.fg=10,e=>e.owner=43,e=>e.processStart='old',e=>e.processName='other',e=>e.processSession=2,e=>e.minimized=true,e=>e.enabled=false,e=>e.isWindow=false,e=>e.title='personal - The Witcher 3 REDkit',e=>e.actualRect[2]++,e=>e.elapsed.ElapsedMilliseconds=5000,e=>e.DateTimeOffset.UtcNow=100]){let e=nativeEnv();mutate(e);assert.throws(()=>NativeGuard(e));assert.equal(e.events.length,0);}
        let e=nativeEnv();NativeGuard(e);assert.equal(e.disposed,1);''')
    def test_native_point_rejects_same_process_sibling_coverage(self):
        self.execute('''let e=nativeEnv();e.hit=10;assert.throws(()=>NativePoint(e,20,20));e.child=true;NativePoint(e,20,20);
        for(const point of [[-1,0],[1000,0],[0,800]])assert.throws(()=>NativePoint(e,...point));''')
    def test_native_release_after_cutoff_is_still_allowed(self):
        self.execute('''let e=nativeEnv();e.DateTimeOffset.UtcNow=100;
        assert.throws(()=>NativeLeft(e,false));assert.throws(()=>NativeKey(e,80,false));
        NativeLeft(e,true);NativeKey(e,80,true);assert.deepEqual(e.events,[['mouse',4,0],['key',80,true]]);''')
    def test_native_move_clamping_rejected_before_wheel(self):
        self.execute('''let e=nativeEnv();e.TravelerDesktop.MoveMouseTo=(x,y)=>e.cursor={X:x+5,Y:y};assert.throws(()=>NativeMove(e,20,20));''')
    def test_drag_observes_every_wait_against_last_requested_target(self):
        self.execute("let p=port(),s=progress();Drag(p,s,10,20,110,70,240,4);const h=s.CursorObservations;assert.equal(h.length,10);assert.deepEqual(h.map(x=>[x.Phase,x.Increment,x.RequestedScreenX,x.RequestedScreenY]),[['before_wait',0,0,0],['after_wait',0,0,0],['before_wait',1,0,0],['after_wait',1,0,0],['before_wait',2,25,13],['after_wait',2,25,13],['before_wait',3,50,25],['after_wait',3,50,25],['before_wait',4,75,38],['after_wait',4,75,38]]);assert.deepEqual(h.map(x=>x.ElapsedMs),[0,60,60,120,120,180,180,240,240,300]);assert.ok(h.every(x=>x.Available&&x.DriftX===0&&x.DriftY===0));assert.equal(s.CursorObservationTruncated,false);")
    def test_drag_detects_simulated_recenter_during_wait_without_changing_inputs(self):
        self.execute("let p=port(),s=progress();p.afterWait=()=>{p.cursor={X:500,Y:600};};Drag(p,s,10,20,110,70,240,4);assert.equal(s.CursorObservations[0].DriftX,0);assert.equal(s.CursorObservations[1].ActualPhysicalX,500);assert.equal(s.CursorObservations[1].DriftX,500);assert.equal(s.CursorObservations[1].DriftY,600);assert.equal(s.CursorObservations[2].DriftX,500);assert.deepEqual(p.events.filter(x=>x[0]==='Move'),[['Move',10,20],['Move',35,33],['Move',60,45],['Move',85,58],['Move',110,70]]);assert.equal(s.Released,true);assert.equal(s.Completed,4);assert.equal(p.time,300);")
    def test_max32_drag_steps_exact66_observation_bound(self):
        self.execute("let p=port(),s=progress();Drag(p,s,10,20,42,52,320,32);assert.equal(s.CursorObservations.length,66);assert.equal(s.CursorObservationTruncated,false);assert.equal(s.Completed,32);assert.equal(s.CursorObservations.at(-1).Increment,32);assert.equal(s.CursorObservations.at(-1).RequestedScreenX,31);ObserveCursor(p,s,'extra',33,42,52);assert.equal(s.CursorObservations.length,66);assert.equal(s.CursorObservationTruncated,true);assert.equal(s.Released,true);")
    def test_interrupted_wait_retains_bounded_partial_history_and_releases(self):
        self.execute("let p=port({Wait:3}),s=progress();assert.throws(()=>Drag(p,s,10,20,110,70,240,4));assert.equal(s.CursorObservations.length,5);assert.equal(s.CursorObservations.at(-1).Phase,'before_wait');assert.equal(s.CursorObservations.at(-1).Increment,2);assert.equal(s.Completed,1);assert.equal(s.Released,true);assert.deepEqual(p.events.filter(x=>x[0]==='Left').at(-1),['Left',true]);")
    def test_native_observation_is_read_only_and_records_same_space_drift_plus_physical(self):
        self.execute("let e=nativeEnv();e.elapsed.ElapsedMilliseconds=23;e.cursor={X:-20,Y:35};e.TravelerDesktop.GetPhysicalCursorPos=r=>{r.X=-40;r.Y=70;return true;};const s=NativeObserveCursor(e,'after_wait',4,20,40);assert.equal(s.Phase,'after_wait');assert.equal(s.Increment,4);assert.equal(s.ElapsedMs,23);assert.equal(s.RequestedScreenX,10);assert.equal(s.RequestedScreenY,30);assert.equal(s.ActualScreenX,-20);assert.equal(s.ActualScreenY,35);assert.equal(s.ActualPhysicalX,-40);assert.equal(s.ActualPhysicalY,70);assert.equal(s.DriftX,-30);assert.equal(s.DriftY,5);assert.equal(s.Available,true);assert.equal(s.PhysicalAvailable,true);assert.equal(e.disposed,0);assert.deepEqual(e.events,[]);")
    def test_native_cursor_read_failure_is_unknown_not_zero_measurement(self):
        self.execute("let e=nativeEnv();e.TravelerDesktop.GetCursorPos=()=>false;e.TravelerDesktop.GetPhysicalCursorPos=()=>false;const s=NativeObserveCursor(e,'before_wait',0,20,40);assert.equal(s.Available,false);assert.equal(s.PhysicalAvailable,false);assert.equal(s.RequestedScreenX,10);assert.equal(s.DriftX,0);assert.equal(e.disposed,0);assert.deepEqual(e.events,[]);")
    def test_missing_cursor_sample_does_not_abort_or_alter_input(self):
        self.execute("let p=port(),s=progress();p.ObserveCursor=(phase,increment,x,y)=>({Phase:phase,Increment:increment,Available:false,PhysicalAvailable:false});Drag(p,s,0,0,100,100,200,4);assert.equal(s.CursorObservations.length,10);assert.equal(s.Released,true);assert.equal(s.Completed,4);assert.equal(p.time,260);assert.deepEqual(p.events.filter(x=>x[0]==='Left'),[['Left',false],['Left',true]]);")
    def test_native_drift_subtraction_does_not_overflow_int32(self):
        self.execute("let e=nativeEnv();e.rect=[2147483600,2147483600,2147483647,2147483647];e.cursor={X:-2147483648,Y:-2147483648};const s=NativeObserveCursor(e,'after_wait',1,20,20);assert.equal(s.DriftX,-4294967268);assert.equal(s.DriftY,-4294967268);")
    def test_missing_after_wait_observation_mutation_is_detected(self):
        source=WORKER.read_text().replace('ObserveCursor(port,progress,"after_wait",i,requestedX,requestedY);','')
        with self.assertRaises(AssertionError):
            self.execute("let s=progress();Drag(port(),s,10,20,110,70,240,4);assert.equal(s.CursorObservations.length,10);",source)
    def test_unbounded_history_mutation_is_detected(self):
        source=WORKER.read_text().replace('if(progress.CursorObservations.Count<66)','if(true)')
        with self.assertRaises(AssertionError):
            self.execute("let p=port(),s=progress();Drag(p,s,10,20,42,52,320,32);ObserveCursor(p,s,'extra',33,42,52);assert.equal(s.CursorObservations.length,66);",source)

    def test_powershell_boundary_dispatch_and_partial_receipt_contract(self):
        # PowerShell execution remains a native gate; assert boundary wiring only.
        source=WORKER.read_text()
        for name,method in [('wheel','Wheel'),('drag','Drag'),('keySequence','KeySequence')]:
            region=source.split("     '"+name+"' {",1)[1].split("\n     '",1)[0]
            self.assertIn('[TravelerInputExecutor]::'+method+'(',region)
            self.assertIn('finally{GuardedProgress $progress $result $complete}',region)
        self.assertIn('$job.exclusiveDesktop -isnot [bool]',source)
        self.assertIn('$job.requireForeground -isnot [bool]',source)
        self.assertIn('$result.applicationEffectVerified=$false',source)
        self.assertIn('$result.inputOutcomeUnknown=$result.partialDispatched',source)
        self.assertIn('$result.cursorObservations=@($progress.CursorObservations.ToArray())',source)
        self.assertIn('$result.cursorObservationSchema=1',source)
        self.assertIn('GetPhysicalCursorPos(out POINT point)',source)

    def test_single_key_manual_controls_have_exact_virtual_key_codes(self):
        # Read the actual PowerShell allowlist; PS execution is a native gate.
        region=WORKER.read_text().split("     'key' {",1)[1].split("\n     '",1)[0]
        literal=re.search(r'\$keys=@\{([^}]+)\}',region).group(1)
        mapping=dict((name,int(code)) for name,code in re.findall(r'(\w+)=(\d+)',literal))
        for name,code in {'X':88,'Y':89,'PAGEUP':33,'PAGEDOWN':34,'COMMA':188,'PERIOD':190}.items():
            self.assertEqual(mapping.get(name),code,name)

    def test_single_key_extension_keeps_sequence_allowlist_narrow(self):
        self.execute('''for(const key of ['X','Y','PAGEUP','PAGEDOWN','COMMA','PERIOD']){
            assert.throws(()=>KeyCode(key));let p=port(),s=progress();
            assert.throws(()=>KeySequence(p,s,[key],[60],[0]));
            assert.deepEqual(p.events,[]);assert.equal(s.InputAttempted,false);
        }''')

    def test_single_key_control_guard_and_release_seams_are_preserved(self):
        region=WORKER.read_text().split("     'key' {",1)[1].split("\n     '",1)[0]
        self.assertLess(region.index('$h=Target $job'),region.index('FocusInput $job $h'))
        self.assertLess(region.index('AssertForeground $h'),region.index('[TravelerDesktop]::Key('))
        self.assertIn('HoldForeground $h $held}finally{',region)
        self.assertIn('[TravelerDesktop]::Key($keys[$key],$true)',region)
        self.assertIn('$held -lt 20 -or $held -gt 500',region)
        self.assertIn('if(!$keys.ContainsKey($key))',region)
    def test_mutated_missing_release_is_detected(self):
        source=WORKER.read_text().replace('progress.ReleaseAttempted=true;port.Left(true);progress.Released=true;','progress.ReleaseAttempted=true;progress.Released=true;',1)
        with self.assertRaises(AssertionError):
            self.execute("let p=port({Wait:2});assert.throws(()=>Drag(p,progress(),0,0,100,100,200,4));assert.deepEqual(p.events.at(-1),['Left',true]);",source)
    def test_mutated_missing_per_notch_guard_is_detected(self):
        source=WORKER.read_text().replace('progress.PointerMoved=true;port.Guard();progress.InputAttempted=true;port.Wheel(delta);','progress.PointerMoved=true;progress.InputAttempted=true;port.Wheel(delta);',1)
        with self.assertRaises(AssertionError):
            self.execute("let p=port();Wheel(p,progress(),0,0,2,40);for(let i=0;i<p.events.length;i++)if(p.events[i][0]==='Wheel')assert.equal(p.events[i-1][0],'Guard');",source)

if __name__=='__main__':unittest.main()

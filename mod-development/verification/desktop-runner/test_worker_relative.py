"""Actual relative-drag executor/native-port source; OS transport is mocked."""
import unittest
import test_worker_input as base
from test_worker_input import WORKER, body

class RelativeMoveTests(unittest.TestCase):
    execute=base.WorkerInputTests.execute

    def test_no_warp_button_or_key_input_exact_packets_and_observations(self):
        self.execute("let p=port(),s=progress();MoveRelative(p,s,120,80,400,8);assert.equal(p.events.filter(x=>['Move','Left','Key','Wheel'].includes(x[0])).length,0);assert.deepEqual(p.events.filter(x=>x[0]==='MoveRelative'),Array(8).fill(['MoveRelative',15,10]));assert.equal(s.Completed,8);assert.equal(s.InputDispatched,true);assert.equal(s.ReleaseAttempted,false);assert.equal(p.time,400);assert.equal(s.CursorObservations.length,18);")

    def test_signed_total_motion_exact_with_bounded_packets(self):
        self.execute("for(const [dx,dy] of [[-120,-80],[-7,3],[256,0],[1,0]]){let p=port(),s=progress();MoveRelative(p,s,dx,dy,800,32);const packets=p.events.filter(x=>x[0]==='MoveRelative');assert.equal(packets.reduce((n,x)=>n+x[1],0),dx);assert.equal(packets.reduce((n,x)=>n+x[2],0),dy);assert.ok(packets.every(x=>Math.abs(x[1])+Math.abs(x[2])<=32));assert.equal(s.Completed,32);}")

    def test_invalid_schedule_before_any_boundary(self):
        self.execute("for(const args of [[0,0,400,8],[257,0,400,8],[200,100,400,16],[100,0,99,8],[100,0,2001,8],[100,0,400,1],[100,0,400,33],[120,80,400,2]]){let p=port();assert.throws(()=>MoveRelative(p,progress(),...args));assert.deepEqual(p.events,[]);}")

    def test_button_check_precedes_every_relative_packet(self):
        self.execute("let p=port();MoveRelative(p,progress(),120,80,400,8);for(let i=0;i<p.events.length;i++)if(p.events[i][0]==='MoveRelative')assert.equal(p.events[i-1][0],'ButtonsUp');")

    def test_initial_button_or_cursor_guard_failure_injects_nothing(self):
        self.execute("for(const fail of [{ButtonsUp:1},{CurrentPoint:1},{Guard:1}]){let p=port(fail),s=progress();assert.throws(()=>MoveRelative(p,s,120,80,400,8));assert.equal(p.events.filter(x=>['Move','MoveRelative','Left'].includes(x[0])).length,0);assert.equal(s.InputDispatched,false);assert.equal(s.ReleaseAttempted,false);}")

    def test_partial_failure_never_replays_or_releases_foreign_button(self):
        self.execute("let p=port({MoveRelative:3}),s=progress();assert.throws(()=>MoveRelative(p,s,120,80,400,8));assert.equal(s.Completed,2);assert.equal(p.events.filter(x=>x[0]==='MoveRelative').length,3);assert.equal(s.InputDispatched,true);assert.equal(s.PointerMoveAttempted,true);assert.equal(s.ReleaseAttempted,false);assert.equal(p.events.filter(x=>x[0]==='Left').length,0);")

    def test_button_pressed_during_wait_aborts_before_next_packet(self):
        self.execute("let p=port(),s=progress(),down=false;p.afterWait=()=>down=true;p.ButtonsUp=()=>{p.events.push(['ButtonsUp']);if(down)throw Error('button pressed');};assert.throws(()=>MoveRelative(p,s,120,80,400,8));assert.equal(p.events.filter(x=>x[0]==='MoveRelative').length,1);assert.equal(p.events.filter(x=>x[0]==='Left').length,0);assert.equal(s.Completed,0);")

    def test_cursor_drift_after_wait_aborts_without_replay(self):
        self.execute("let p=port(),s=progress();p.afterWait=()=>p.cursor.X+=5;assert.throws(()=>MoveRelative(p,s,120,80,400,8));assert.equal(p.events.filter(x=>x[0]==='MoveRelative').length,1);assert.equal(s.Completed,0);")

    def test_no_effect_packet_receipt_does_not_claim_pixel_motion(self):
        self.execute("let p=port(),s=progress();p.MoveRelative=(dx,dy)=>p.events.push(['MoveRelative',dx,dy]);MoveRelative(p,s,120,80,400,8);assert.equal(s.Completed,8);assert.equal(s.PointerMoveAttempted,true);assert.equal(s.PointerMoved,false);assert.equal(s.InputDispatched,true);")

    def test_native_all_five_mouse_buttons_high_bit_block(self):
        self.execute("for(const key of [1,2,4,5,6]){let e=nativeEnv();e.mouseButtonsDown.add(key);assert.throws(()=>NativeButtonsUp(e));assert.deepEqual(e.events,[]);}let e=nativeEnv();e.TravelerDesktop.GetAsyncKeyState=()=>1;NativeButtonsUp(e);assert.deepEqual(e.events,[]);")

    def test_native_button_read_focus_or_deadline_loss_rejects(self):
        self.execute("for(const change of [e=>e.fg=10,e=>e.DateTimeOffset.UtcNow=100]){let e=nativeEnv();e.TravelerDesktop.GetAsyncKeyState=()=>{change(e);return 0;};assert.throws(()=>NativeButtonsUp(e));assert.deepEqual(e.events,[]);}")

    def test_native_current_point_and_relative_envelope_remain_guarded(self):
        self.execute("let e=nativeEnv();e.cursor={X:490,Y:390};NativeButtonsUp(e);NativeMoveRelative(e,15,10);assert.deepEqual(e.events,[['relative',15,10]]);for(const mutate of [e=>e.hit=10,e=>e.cursor={X:0,Y:0},e=>e.processStart='changed']){let f=nativeEnv();f.cursor={X:490,Y:390};mutate(f);assert.throws(()=>{NativeButtonsUp(f);NativeMoveRelative(f,15,10);});assert.deepEqual(f.events,[]);}")

    def test_powershell_move_wiring_no_buttons_no_absolute(self):
        source=WORKER.read_text();part=source.split("     'moveRelative' {",1)[1].split("\n     '",1)[0]
        self.assertIn("InputInteger $job.dx -256 256",part);self.assertIn("InputInteger $job.dy -256 256",part)
        self.assertIn('[TravelerInputExecutor]::MoveRelative(',part)
        self.assertIn('finally{GuardedProgress $progress $result $complete}',part)
        self.assertIn("$result.nativeCursorVerified=$false",part)
        self.assertNotIn('Left(',part);self.assertNotIn('MoveMouseTo',part);self.assertNotIn('FocusTarget',part)


class RelativeDragTests(unittest.TestCase):
    execute=base.WorkerInputTests.execute
    def test_current_cursor_no_absolute_warp_exact_bounded_packets(self):
        self.execute("let p=port(),s=progress();p.cursor={X:490,Y:480};DragRelative(p,s,120,80,400,8);assert.equal(p.events.filter(x=>x[0]==='Move').length,0);assert.deepEqual(p.events.filter(x=>x[0]==='MoveRelative'),Array(8).fill(['MoveRelative',15,10]));assert.deepEqual(p.cursor,{X:610,Y:560});assert.equal(s.Completed,8);assert.equal(s.Released,true);assert.equal(p.time,400);assert.equal(s.CursorObservations.length,18);")
    def test_negative_direction_preserves_sum_and_packet_bound(self):
        self.execute("for(const [dx,dy] of [[-120,-80],[120,-80],[-7,3],[1,0]]){let p=port(),s=progress();DragRelative(p,s,dx,dy,320,32);const packets=p.events.filter(x=>x[0]==='MoveRelative');assert.equal(packets.reduce((n,x)=>n+x[1],0),dx);assert.equal(packets.reduce((n,x)=>n+x[2],0),dy);assert.ok(packets.every(x=>Math.abs(x[1])+Math.abs(x[2])<=32));assert.equal(s.Released,true);assert.equal(s.CursorObservations.length,66);}")
    def test_invalid_all_prevalidated_before_any_boundary(self):
        self.execute("for(const args of [[0,0,400,8],[257,0,400,8],[200,100,400,16],[100,0,99,8],[100,0,2001,8],[100,0,400,1],[100,0,400,33],[120,80,400,2]]){let p=port();assert.throws(()=>DragRelative(p,progress(),...args));assert.deepEqual(p.events,[]);}")
    def test_interruptions_release_and_never_replay(self):
        self.execute("for(const fail of [{Wait:2},{MoveRelative:2},{CurrentPoint:4},{Guard:3},{Left:1}]){let p=port(fail),s=progress();assert.throws(()=>DragRelative(p,s,120,80,400,8));assert.equal(s.Released,true);assert.deepEqual(p.events.filter(x=>x[0]==='Left').at(-1),['Left',true]);assert.ok(p.events.filter(x=>x[0]==='MoveRelative').length<=2);}")
    def test_wait_cursor_drift_aborts_and_releases(self):
        self.execute("let p=port(),s=progress();p.afterWait=()=>p.cursor.X+=5;assert.throws(()=>DragRelative(p,s,120,80,400,8));assert.equal(p.events.filter(x=>x[0]==='MoveRelative').length,1);assert.equal(s.Completed,0);assert.equal(s.Released,true);assert.equal(s.CursorObservations.length,3);")
    def test_native_relative_uses_only_move_packet_and_guards_owned_measured_cursor(self):
        self.execute("let e=nativeEnv();e.cursor={X:490,Y:390};NativeMoveRelative(e,15,10);assert.deepEqual(e.events,[['relative',15,10]]);assert.deepEqual(e.cursor,{X:505,Y:400});for(const args of [[33,0],[20,20],[0,0]]){let f=nativeEnv();assert.throws(()=>NativeMoveRelative(f,...args));assert.deepEqual(f.events,[]);}")
    def test_native_relative_rejects_unknown_cursor_or_edge_before_injection(self):
        self.execute("for(const mutate of [e=>e.TravelerDesktop.GetCursorPos=()=>false,e=>e.cursor={X:0,Y:0},e=>e.fg=10,e=>e.hit=10]){let e=nativeEnv();e.cursor={X:490,Y:390};mutate(e);assert.throws(()=>NativeMoveRelative(e,15,10));assert.deepEqual(e.events,[]);}")
    def test_native_relative_measures_acceleration_and_bounds_unexpected_motion(self):
        self.execute("let e=nativeEnv();e.cursor={X:490,Y:390};e.TravelerDesktop.MoveMouseBy=(dx,dy)=>{e.events.push(['relative',dx,dy]);e.cursor.X+=dx*3;e.cursor.Y+=dy*3;};NativeMoveRelative(e,15,10);assert.deepEqual(e.cursor,{X:535,Y:420});let f=nativeEnv();f.cursor={X:490,Y:390};f.TravelerDesktop.MoveMouseBy=(dx,dy)=>f.cursor.X+=130;assert.throws(()=>NativeMoveRelative(f,15,10));")
    def test_exact_total_bound_and_maximum_packet(self):
        self.execute("let p=port(),s=progress();DragRelative(p,s,256,0,800,8);assert.equal(s.Completed,8);assert.deepEqual(p.events.filter(x=>x[0]==='MoveRelative'),Array(8).fill(['MoveRelative',32,0]));let q=port();DragRelative(q,progress(),-256,0,800,8);assert.deepEqual(q.events.filter(x=>x[0]==='MoveRelative'),Array(8).fill(['MoveRelative',-32,0]));")
    def test_relative_encoding_has_no_absolute_or_virtual_desktop_flags(self):
        encoded=body(WORKER.read_text(),'MoveMouseBy')
        self.assertIn('i.data.mouse.dwFlags=0x0001u;',encoded)
        self.assertIn('i.data.mouse.dx=dx;i.data.mouse.dy=dy;',encoded)
        self.assertNotIn('NormalizeAxis',encoded);self.assertNotIn('SetCursorPos',encoded)
    def test_initial_cursor_failure_never_presses_button(self):
        self.execute("let p=port({CurrentPoint:1}),s=progress();assert.throws(()=>DragRelative(p,s,120,80,400,8));assert.equal(p.events.filter(x=>x[0]==='Left').length,0);assert.equal(s.InputAttempted,false);")
    def test_release_failure_remains_unknown(self):
        self.execute("let p=port({Left:2}),s=progress();assert.throws(()=>DragRelative(p,s,120,80,400,8));assert.equal(s.ReleaseAttempted,true);assert.equal(s.Released,false);")
    def test_foreign_cursor_after_packet_stops_and_release_remains_available(self):
        self.execute("let e=nativeEnv();e.cursor={X:490,Y:390};e.TravelerDesktop.MoveMouseBy=()=>{e.hit=10;};assert.throws(()=>NativeMoveRelative(e,15,10));e.DateTimeOffset.UtcNow=100;NativeLeft(e,true);assert.deepEqual(e.events,[['mouse',4,0]]);")
    def test_expired_lease_before_relative_packet_injects_nothing(self):
        self.execute("let e=nativeEnv();e.cursor={X:490,Y:390};e.DateTimeOffset.UtcNow=100;assert.throws(()=>NativeMoveRelative(e,15,10));assert.deepEqual(e.events,[]);")
    def test_no_replay_after_partial_relative_move_failure(self):
        self.execute("let p=port({MoveRelative:3}),s=progress();assert.throws(()=>DragRelative(p,s,120,80,400,8));assert.equal(s.Completed,2);assert.equal(p.events.filter(x=>x[0]==='MoveRelative').length,3);assert.equal(s.Released,true);assert.equal(s.PointerMoveAttempted,true);")
    def test_receipt_does_not_claim_cursor_motion_when_packet_has_no_observed_effect(self):
        self.execute("let p=port(),s=progress();p.MoveRelative=(dx,dy)=>p.events.push(['MoveRelative',dx,dy]);DragRelative(p,s,120,80,400,8);assert.equal(s.PointerMoveAttempted,true);assert.equal(s.PointerMoved,false);assert.equal(s.Completed,8);assert.equal(s.Released,true);")
    def test_mutation_absolute_warp_is_detected(self):
        source=WORKER.read_text().replace('port.Guard();TravelerCursorPosition start=port.CurrentPoint();','port.Move(10,10);port.Guard();TravelerCursorPosition start=port.CurrentPoint();',1)
        with self.assertRaises(AssertionError):
            self.execute("let p=port();DragRelative(p,progress(),120,80,400,8);assert.equal(p.events.filter(x=>x[0]==='Move').length,0);",source)
    def test_mutation_missing_relative_release_is_detected(self):
        source=WORKER.read_text();start=source.index(' public static void DragRelative(');end=source.index(' public static void KeySequence(',start)
        part=source[start:end].replace('port.Left(true);','')
        with self.assertRaises(AssertionError):
            self.execute("let p=port(),s=progress();DragRelative(p,s,120,80,400,8);assert.deepEqual(p.events.filter(x=>x[0]==='Left').at(-1),['Left',true]);",source[:start]+part+source[end:])
    def test_original_drag_byte_identical(self):
        import hashlib
        self.assertEqual(hashlib.sha256(body(WORKER.read_text(),'Drag').encode()).hexdigest(),'9eb71544ea816818cf6ae7b368604178eb646a55a5f4dc9e8b84eac3717cdc70')
    def test_powershell_relative_wiring_bounded_typed_no_replay(self):
        s=WORKER.read_text();r=s.split("     'dragRelative' {",1)[1].split("\n     '",1)[0]
        self.assertIn("InputInteger $job.dx -256 256",r);self.assertIn("InputInteger $job.dy -256 256",r)
        self.assertIn('[TravelerInputExecutor]::DragRelative(',r);self.assertIn('finally{GuardedProgress $progress $result $complete}',r)
        self.assertNotIn('MoveMouseTo',r);self.assertNotIn('FocusTarget',r)

if __name__=='__main__':unittest.main()

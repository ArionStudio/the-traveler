from pathlib import Path
p=Path(__file__).resolve().parent;prev=p.parent/'planner-details-v18'
s=(prev/'MapMenu.as').read_text().replace('[WP18]','[WP19]')
s=s.replace('        private var wpTraceFrames:int = 0;', '        private var wpTraceFrames:int = 0;\n        private var wpInputTraceCount:uint = 0;',1)
native='''		override public function handleInput( event:InputEvent ) : void
		{
			CommonUtils.fixupKeyCode(event.details);
            if(wpHandleInput(event)) return;'''
replace='''		override public function handleInput( event:InputEvent ) : void
		{
            wpInputTraceCount++;
            var diagnosticInput:Boolean = wpInputTraceCount<=12;
            if(diagnosticInput) trace("[WP19] native handleInput entry");
            if(diagnosticInput) trace("[WP19] native fixup before");
			CommonUtils.fixupKeyCode(event.details);
            if(diagnosticInput) trace("[WP19] native fixup after");
            if(wpHandleInput(event)) return;'''
assert s.count(native)==1
s=s.replace(native,replace,1)
old='''        private function wpHandleInput(event:InputEvent):Boolean
        {
            if(!wpReady'''
new='''        private function wpHandleInput(event:InputEvent):Boolean
        {
            if(wpInputTraceCount<=12) trace("[WP19] planner handleInput entry");
            if(!wpReady'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='                if(down){trace("[WP19] matched Planner input code="+d.code);if(wpOpen) wpClose(); else wpShow();}'
new='                trace("[WP19] matched Planner input consumed code="+d.code);'
assert s.count(old)==1
s=s.replace(old,new,1)
(p/'MapMenu.as').write_text(s)
t=(prev/'test-projection.py').read_text().replace('var wpTraceFrames=0;', 'var wpTraceFrames=0,wpInputTraceCount=0;').replace('wpTraceFrames=0;newRows=0;', 'wpTraceFrames=0;wpInputTraceCount=0;newRows=0;')
extra=r'''
test('diagnostic consumes P and R1 in both phases without opening or closing any panel',()=>{
 const originalShow=wpShow,originalClose=wpClose;let calls=0;
 wpShow=wpClose=function(){calls++;throw new Error('P diagnostic must never open or close');};
 try{
  for(const open of [false,true])for(const code of [KeyCode.P,KeyCode.PAD_RIGHT_SHOULDER])for(const value of ['down','up']){
   wpOpen=open;const beforeDraws=draws,beforeEvents=events.length;const event=input(code,value);
   assert.equal(wpHandleInput(event),true);assert.equal(event.handled,true);assert.equal(event.stopped,true);assert.equal(wpOpen,open);assert.equal(draws,beforeDraws);assert.equal(events.length,beforeEvents);
  }
  assert.equal(calls,0);
 }finally{wpShow=originalShow;wpClose=originalClose;}
});
test('diagnostic P from uncreated panel never constructs rows or footer',()=>{
 uncreatePanel();wpInit();const event=input(KeyCode.P);assert.equal(wpHandleInput(event),true);assert.equal(wpOpen,false);assert.equal(wpPanel,null);assert.equal(wpInfo,null);assert.equal(newRows,0);assert.equal(newHints,1);
});
'''
t=t.replace('if(failures.length){',extra+'if(failures.length){').replace("'of 43'","'of 45'").replace("'43 checks passed'","'45 checks passed'")
(p/'test-projection.py').write_text(t)
(p/'build_private.py').write_text((prev/'build_private.py').read_text())
print('Private v19 consume-only input diagnostic ready')

from pathlib import Path
p=Path(__file__).resolve().parent;prev=p.parent/'planner-details-v15'
s=(prev/'MapMenu.as').read_text()
flag='        private var wpMouseReady:Boolean = false;'
assert s.count(flag)==1
s=s.replace(flag,flag+'\n        private var wpPlacementReady:Boolean = false;')
line='            addEventListener(Event.ENTER_FRAME,wpUpdatePlacement,false,0,true);\n'
assert s.count(line)==1
s=s.replace(line,'',1)
guard='            if(!wpReady || !IsLayer(LAYER_HUB) || m_blockNavigation || m_loadingState || m_userPinPanelShown) return;'
assert s.count(guard)==1
block='''
            if(!wpPlacementReady)
            {
                addEventListener(Event.ENTER_FRAME,wpUpdatePlacement,false,0,true);
                wpPlacementReady = true;
            }'''
s=s.replace(guard,guard+block,1)
(p/'MapMenu.as').write_text(s)
t=(prev/'promotion/test-projection.py').read_text()
t=t.replace("source = (Path(__file__).resolve().parent / 'source/PlannerMapSlice.as.inc').read_text()", "source = (Path(__file__).resolve().parent / 'MapMenu.as').read_text()")
t=t.replace("localization = (Path(__file__).resolve().parent / 'source/PlannerMapLocalization.as.inc').read_text()",'localization = source')
t=t.replace('var wpMouseReady=false;', 'var wpMouseReady=false,wpPlacementReady=false;var frameListeners=[];')
t=t.replace('function addEventListener(){}', 'function addEventListener(...args){frameListeners.push(args);}')
t=t.replace('newRows=0;newHints=0;wpMouseReady=false;', 'newRows=0;newHints=0;wpMouseReady=false;wpPlacementReady=false;frameListeners=[];')
extra=r'''
test('actual cold map init installs no own frame listener until permitted P',()=>{
 uncreatePanel();wpInit();assert.equal(frameListeners.length,0);assert.equal(wpPlacementReady,false);
 for(const guard of [()=>wpReady=false,()=>hubLayer=false,()=>m_blockNavigation=true,()=>m_loadingState=true,()=>m_userPinPanelShown=true]){
  wpReady=true;hubLayer=true;m_blockNavigation=false;m_loadingState=false;m_userPinPanelShown=false;guard();wpShow();assert.equal(frameListeners.length,0);assert.equal(wpPlacementReady,false);
 }
});
test('first permitted opening installs actual placement handler once across reopen',()=>{
 uncreatePanel();wpInit();wpShow();assert.equal(frameListeners.length,1);assert.equal(frameListeners[0][0],Event.ENTER_FRAME);assert.equal(frameListeners[0][1],wpUpdatePlacement);assert.equal(frameListeners[0][2],false);assert.equal(frameListeners[0][4],true);assert.equal(wpPlacementReady,true);
 wpClose();wpShow();assert.equal(frameListeners.length,1);assert.equal(wpRows.length,4);assert.equal(newRows,6);assert.equal(wpMouseReady,true);
});
'''
t=t.replace('if(failures.length){',extra+'if(failures.length){').replace("'of 43'","'of 45'").replace("'43 checks passed'","'45 checks passed'")
(p/'test-projection.py').write_text(t)
(p/'build_private.py').write_text((prev/'build_private.py').read_text().replace("Path('/tmp/witcher-audit/planner-details-v15')",'Path(__file__).resolve().parent'))
print('Private v16 ready')

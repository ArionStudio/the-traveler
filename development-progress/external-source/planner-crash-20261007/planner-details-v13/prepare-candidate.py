from pathlib import Path
root=Path('/tmp/witcher-audit/planner-details-v13')
source=Path('/tmp/witcher-audit/planner-details-v12/MapMenu.as').read_text()
info='''            wpInfo.mouseEnabled = true;
            wpInfo.addEventListener(MouseEvent.MOUSE_WHEEL,wpScrollDetails,false,0,true);
'''
footer='''            wpFooter.mouseChildren = true;
            wpConfirmHint.clickable = true;
            wpConfirmHint.mouseEnabled = true;
            wpConfirmHint.mouseChildren = true;
            wpConfirmHint.addEventListener(ButtonEvent.CLICK,wpOpenDetailsClick,false,0,true);
            wpConfirmHint.addEventListener(GestureEventEx.GESTURE_TAP,wpOpenDetailsClick,false,0,true);
            wpBackHint.clickable = true;
            wpBackHint.mouseEnabled = true;
            wpBackHint.mouseChildren = true;
            wpBackHint.addEventListener(ButtonEvent.CLICK,wpBackClick,false,0,true);
            wpBackHint.addEventListener(GestureEventEx.GESTURE_TAP,wpBackClick,false,0,true);
'''
assert source.count(info)==1 and source.count(footer)==1
source=source.replace(info,'').replace(footer,'')
source=source.replace('        private var wpReady:Boolean = false;','        private var wpReady:Boolean = false;\n        private var wpMouseReady:Boolean = false;')
helper='''        // Delay native pointer bindings until the map is ready and the planner opens.
        private function wpActivateMouse():void
        {
            if(wpMouseReady) return;
'''+info+footer+'''            wpMouseReady = true;
        }

'''
source=source.replace('        private function wpShow():void\n',helper+'        private function wpShow():void\n')
guard='            if(!wpReady || !IsLayer(LAYER_HUB) || m_blockNavigation || m_loadingState || m_userPinPanelShown) return;'
assert source.count(guard)==1
source=source.replace(guard,guard+'\n            wpActivateMouse();')
(root/'MapMenu.as').write_text(source)
# Preserve all existing semantic coverage, execute the actual private candidate functions.
test=Path('/home/user/projects/private/the-traveler/mod-development/native-ui-probe/test-projection.py').read_text()
test=test.replace("source = (Path(__file__).resolve().parent / 'source/PlannerMapSlice.as.inc').read_text()","source = (Path(__file__).resolve().parent / 'MapMenu.as').read_text()")
test=test.replace("localization = (Path(__file__).resolve().parent / 'source/PlannerMapLocalization.as.inc').read_text()",'localization = source')
test=test.replace("'wpShow','wpClose'","'wpShow','wpActivateMouse','wpClose'")
test=test.replace("const uint =", "const MouseEvent={MOUSE_WHEEL:'wheel'}; const ButtonEvent={CLICK:'click'}; const GestureEventEx={GESTURE_TAP:'tap'};\nfunction wpScrollDetails(){}\nvar wpMouseReady=false;\nfunction eventTarget(target){target.listeners=[];target.addEventListener=function(...args){this.listeners.push(args);};return target;}\nconst uint =")
test=test.replace('function IsLayer(value){return true;}','var hubLayer=true; function IsLayer(value){return hubLayer;}')
test=test.replace('function reset(){','function reset(){\n wpMouseReady=false;hubLayer=true;m_blockNavigation=false;m_loadingState=false;m_userPinPanelShown=false;')
test=test.replace('wpTrackerVisible=true;\n}', 'wpTrackerVisible=true;eventTarget(wpInfo);eventTarget(wpFooter);eventTarget(wpConfirmHint);eventTarget(wpBackHint);\n}')
extra=r'''
test('guarded planner opening leaves pointer bindings dormant',()=>{
 const guards=[()=>wpReady=false,()=>hubLayer=false,()=>m_blockNavigation=true,()=>m_loadingState=true,()=>m_userPinPanelShown=true];
 for(const guard of guards){reset();guard();wpShow();assert.equal(wpMouseReady,false);for(const target of [wpInfo,wpConfirmHint,wpBackHint])assert.equal(target.listeners.length,0);assert.equal(draws,0);}
});
test('first permitted opening enables actual wheel and native footer handlers before drawing',()=>{
 const original=wpDraw; let observed=false;
 wpDraw=function(){assert.equal(wpMouseReady,true);assert.equal(wpInfo.mouseEnabled,true);assert.equal(wpFooter.mouseChildren,true);assert.equal(wpInfo.listeners[0][0],'wheel');assert.equal(wpInfo.listeners[0][1],wpScrollDetails);
  for(const [target,handler] of [[wpConfirmHint,wpOpenDetailsClick],[wpBackHint,wpBackClick]]){assert.equal(target.clickable,true);assert.equal(target.mouseEnabled,true);assert.equal(target.mouseChildren,true);assert.deepEqual(target.listeners.map(x=>x[0]),['click','tap']);for(const registration of target.listeners){assert.equal(registration[1],handler);assert.equal(registration[4],true);}}
  observed=true;original();};
 try{wpShow();assert.equal(observed,true);assert.equal(wpPanel.visible,true);}finally{wpDraw=original;}
});
test('reopening does not duplicate native pointer subscriptions',()=>{
 wpShow();wpClose();wpShow();wpActivateMouse();assert.equal(wpInfo.listeners.length,1);assert.equal(wpConfirmHint.listeners.length,2);assert.equal(wpBackHint.listeners.length,2);assert.equal(wpMouseReady,true);
});
'''
test=test.replace("if(failures.length){",extra+"if(failures.length){").replace("'of 33'","'of 36'").replace("'33 checks passed'","'36 checks passed'")
(root/'test-projection.py').write_text(test)
print('Private source and behavioral test prepared')

from pathlib import Path
p=Path('/tmp/witcher-audit/planner-details-v15');prev=Path('/tmp/witcher-audit/planner-details-v14')
s=(prev/'MapMenu.as').read_text()
start=s.index('            wpPanel = new Sprite();',s.index('private function wpInit'))
end=s.index('            wpRebuildData();',start)
construction=s[start:end]
s=s[:start]+s[end:]
helper='''        // Native map opens with only its small entry; expanded clips are created on demand.
        private function wpEnsurePanel():void
        {
            if(wpPanel) return;
'''+construction+'''        }

'''
s=s.replace('        // Shipped feedback symbol owns',helper+'        // Shipped feedback symbol owns',1)
s=s.replace('            wpActivateMouse();','            wpEnsurePanel();\n            wpActivateMouse();',1)
s=s.replace('            if(!wpBackHint) return;\n            var input:InputManager', '''            if(!wpBackHint)
            {
                var entryInput:InputManager = InputManager.getInstance();
                var entryState:String = "entry:"+entryInput.isGamepad()+":"+entryInput.gamepadType+":"+entryInput.isMouse()+":"+wpEntry.visible+":"+wpLanguage();
                if(force || entryState!=wpHintState)
                {
                    wpHintState = entryState;
                    wpEntry.label = wpText("planner");
                    wpEntry.updateDataFromStage();
                    updateQTButtons();
                }
                return;
            }
            var input:InputManager''',1)
s=s.replace('''        private function wpDrawPreservingScroll():void
        {
''','''        private function wpDrawPreservingScroll():void
        {
            if(!wpInfo) return;
''',1)
s=s.replace('var previousScroll:int = (wpInfo["tfObjective"] as TextField).scrollV;', 'var previousScroll:int = wpInfo ? (wpInfo["tfObjective"] as TextField).scrollV : 1;',1)
s=s.replace('if(preserved && wpDetails) (wpInfo["tfObjective"] as TextField).scrollV=previousScroll;', 'if(preserved && wpDetails && wpInfo) (wpInfo["tfObjective"] as TextField).scrollV=previousScroll;',1)
s=s.replace('            wpPanel.visible = hub && wpOpen;', '            if(wpPanel) wpPanel.visible = hub && wpOpen;',1)
s=s.replace('''            wpPanel.x = bar.right - 20;
            wpPanel.y = bar.bottom + 8;''','''            if(wpPanel)
            {
                wpPanel.x = bar.right - 20;
                wpPanel.y = bar.bottom + 8;
            }''',1)
(p/'MapMenu.as').write_text(s)
t=(prev/'test-projection.py').read_text()
t=t.replace("'wpShow','wpActivateMouse'", "'wpShow','wpInit','wpEnsurePanel','wpRebuildData','wpUpdatePlacement','wpActivateMouse'")
t=t.replace('uint|TextField|MovieClip', 'uint|Sprite|Rectangle|TextField|MovieClip')
t=t.replace('const MouseEvent={MOUSE_WHEEL:', "const NavigationCode={GAMEPAD_R1:'r1',DPAD_UP:'up',DPAD_UP_DOWN:'updown',GAMEPAD_A:'a',GAMEPAD_B:'b'};\nconst Event={ENTER_FRAME:'frame'};\nclass Sprite {constructor(){this.children=[];}addChild(child){this.children.push(child);}}\nvar newRows=0,newHints=0;function wpMakeRow(){newRows++;return eventTarget(row());}\nfunction wpMakeHint(parent,pad,key,label,scale=0.75){newHints++;return eventTarget(button(label));}\nfunction wpToggleClick(){} function wpNativeTrackerInput(){} function wpStopMouse(){}\nfunction addChild(child){} function addEventListener(){}\nvar mcQTButtons={btnChangeObj:eventTarget({y:0}),btnChangeQuest:eventTarget({}),mcBackground:{getBounds(){return {right:800,bottom:80};}}};\nconst MouseEvent={MOUSE_OVER:'over',CLICK:'click',MOUSE_WHEEL:")
t=t.replace("GameEvent.CALL='call';", "GameEvent.CALL='call';GameEvent.REGISTER='register';")
t=t.replace('wpMouseReady=false;hubLayer=true;', 'newRows=0;newHints=0;wpMouseReady=false;hubLayer=true;')
extra=r'''
function uncreatePanel(){wpOpen=false;wpPanel=null;wpInfo=null;wpFooter=null;wpRows=[];wpUpHint=null;wpSelectHint=null;wpConfirmHint=null;wpBackHint=null;wpReady=false;}
test('actual map init creates only native entry and no expanded clips or text',()=>{
 uncreatePanel();const originalDraw=wpDraw;wpDraw=function(){throw new Error('Premature expanded draw');};
 try{wpInit();assert.equal(newHints,1);assert.equal(newRows,0);assert.equal(wpPanel,null);assert.equal(wpInfo,null);assert.equal(wpFooter,null);assert.equal(wpReady,true);assert.equal(events[0].name,'map.planner.snapshot');assert.equal(wpMouseReady,false);
  wpUpdatePlacement({});assert.equal(newRows,0);assert.equal(wpEntry.visible,true);wpDrawPreservingScroll();
 }finally{wpDraw=originalDraw;}
});
test('snapshot while panel is uncreated preserves data without native body reads',()=>{
 uncreatePanel();wpReady=true;wpEntry=button();const originalDraw=wpDraw;wpDraw=wpRenderForTest;
 try{wpReceiveSnapshot(snapshot(7,[objective(1),objective(2)],'Long cached journal prose. '.repeat(100),'Cached quest'));assert.equal(wpQuestTag,7);assert.equal(wpData.length,2);assert.equal(wpPanel,null);assert.equal(newRows,0);wpNativeQuestChanged({questName:'Cached quest'});wpUpdatePlacement({});assert.equal(wpPanel,null);assert.equal(wpHasSnapshot,true);}finally{wpDraw=originalDraw;}
});
test('first guarded opening constructs once and renders the cached journal',()=>{
 uncreatePanel();wpReady=true;wpEntry=button();wpQuest=snapshot(7,[objective(1)],'Cached native mission prose','Cached quest');wpQuestTag=7;wpHasSnapshot=true;wpData=wpQuest.objectives;
 m_loadingState=true;wpShow();assert.equal(wpPanel,null);assert.equal(newRows,0);
 m_loadingState=false;wpShow();assert.equal(newRows,6);assert.equal(newHints,4);assert.equal(wpRows.length,4);assert.ok(wpInfo.text.includes('Cached native mission prose'));assert.equal(wpMouseReady,true);
 const panel=wpPanel;wpClose();wpShow();assert.equal(wpPanel,panel);assert.equal(newRows,6);assert.equal(newHints,4);assert.equal(wpConfirmHint.listeners.length,2);
});
'''
t=t.replace('if(failures.length){',extra+'if(failures.length){').replace("'of 38'","'of 41'").replace("'38 checks passed'","'41 checks passed'")
(p/'test-projection.py').write_text(t)
(p/'build_private.py').write_text((prev/'build_private.py').read_text().replace('planner-details-v14','planner-details-v15'))
print('Private v15 source and test prepared')

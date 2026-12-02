from pathlib import Path
p=Path(__file__).resolve().parent;prev=p.parent/'planner-details-v16'
s=(prev/'MapMenu.as').read_text()
s=s.replace('        private var wpPlacementReady:Boolean = false;','        private var wpPlacementReady:Boolean = false;\n        private var wpTraceFrames:int = 0;',1)
def transform(name,callback):
 global s
 start=s.index('private function '+name+'(');body=s.index('{',start);depth=1;end=body+1
 while depth:
  depth+=(s[end]=='{')-(s[end]=='}');end+=1
 s=s[:start]+callback(s[start:end])+s[end:]
def mark(text,line,label):
 assert text.count(line)==1,(label,line)
 indent=line[:len(line)-len(line.lstrip())]
 return text.replace(line,indent+'trace("[WP17] '+label+' before");\n'+line+'\n'+indent+'trace("[WP17] '+label+' after");',1)
def init(text):
 text=mark(text,'            wpEntry = wpMakeHint(mcQTButtons,NavigationCode.GAMEPAD_R1,KeyCode.P,wpText("planner"),1);','init entry creation')
 text=mark(text,'            wpRebuildData();','init rebuild')
 text=mark(text,'            dispatchEvent(new GameEvent(GameEvent.REGISTER,"map.planner.snapshot",[wpReceiveSnapshot]));','init snapshot registration')
 return text.replace('            wpReady = true;','            trace("[WP17] init entry configuration complete");\n            wpReady = true;',1)
transform('wpInit',init)
def ensure(text):
 text=text.replace('            if(wpPanel) return;','            trace("[WP17] ensurePanel entry");\n            if(wpPanel) return;',1)
 text=mark(text,'            wpPanel = new Sprite();','panel Sprite constructor')
 text=text.replace('                var row:MovieClip = wpMakeRow();','                trace("[WP17] row "+i+" constructor before");\n                var row:MovieClip = wpMakeRow();\n                trace("[WP17] row "+i+" constructor after");',1)
 text=text.replace('                row.validateNow();','                trace("[WP17] row "+i+" validate before");\n                row.validateNow();\n                trace("[WP17] row "+i+" validate after");',1)
 for line,label in [('            wpInfo = wpMakeRow();','info constructor'),('            wpInfo.validateNow();','info validate'),('            wpFooter = wpMakeRow();','footer constructor'),('            wpFooter.validateNow();','footer validate'),('            wpSetText(wpFooter,"",false,true);','footer text'),('            wpUpHint = wpMakeHint(wpFooter,NavigationCode.DPAD_UP,KeyCode.UP,"");','hint up'),('            wpSelectHint = wpMakeHint(wpFooter,NavigationCode.DPAD_UP_DOWN,KeyCode.DOWN,wpText("select"));','hint select'),('            wpConfirmHint = wpMakeHint(wpFooter,NavigationCode.GAMEPAD_A,KeyCode.ENTER,wpText("details"));','hint confirm'),('            wpBackHint = wpMakeHint(wpFooter,NavigationCode.GAMEPAD_B,KeyCode.ESCAPE,wpText("map"));','hint back')]:text=mark(text,line,label)
 return text
transform('wpEnsurePanel',ensure)
def show(text):
 text=text.replace('            if(!wpReady', '            trace("[WP17] show entry");\n            if(!wpReady',1)
 for line,label in [('                addEventListener(Event.ENTER_FRAME,wpUpdatePlacement,false,0,true);','show frame registration'),('            wpEnsurePanel();','show ensurePanel'),('            wpActivateMouse();','show mouse activation'),('            wpDraw();','show draw'),('            wpRequestData();','show request data')]:text=mark(text,line,label)
 return text.replace('            wpPanel.visible = true;','            wpPanel.visible = true;\n            trace("[WP17] show panel visible");',1)
transform('wpShow',show)
transform('wpToggleClick',lambda text:text.replace('            event.stopImmediatePropagation();','            trace("[WP17] toggle click");\n            event.stopImmediatePropagation();',1))
transform('wpHandleInput',lambda text:text.replace('                if(down){if(wpOpen) wpClose(); else wpShow();}','                if(down){trace("[WP17] matched Planner input code="+d.code);if(wpOpen) wpClose(); else wpShow();}',1))
def quest(text):
 text=text.replace('            var changed:Boolean', '            trace("[WP17] native quest callback entry");\n            var changed:Boolean',1)
 return text.replace('            if(wpOpen && wpReady) wpRequestData();','            if(wpOpen && wpReady) wpRequestData();\n            trace("[WP17] native quest callback exit");',1)
transform('wpNativeQuestChanged',quest)
def frame(text):
 text=text.replace('            var hub:Boolean', '            var diagnostic:Boolean = wpTraceFrames<2;\n            if(diagnostic){wpTraceFrames++;trace("[WP17] frame "+wpTraceFrames+" entry");}\n            var hub:Boolean',1)
 for line,label in [('            wpUpdateLanguage();','language'),('            wpLayoutHints();','layout hints'),('            var bar:Rectangle = mcQTButtons.mcBackground.getBounds(this);','bar bounds'),('            wpRequestTick(getTimer());','request tick')]:
  assert text.count(line)==1
  text=text.replace(line,'            if(diagnostic) trace("[WP17] frame "+wpTraceFrames+" '+label+' before");\n'+line+'\n            if(diagnostic) trace("[WP17] frame "+wpTraceFrames+" '+label+' after");',1)
 return text
transform('wpUpdatePlacement',frame)
(p/'MapMenu.as').write_text(s)
t=(prev/'test-projection.py').read_text().replace('var wpMouseReady=false,wpPlacementReady=false;', 'function trace(){}\nvar wpTraceFrames=0;\nvar wpMouseReady=false,wpPlacementReady=false;').replace('newRows=0;newHints=0;wpMouseReady=false;', 'wpTraceFrames=0;newRows=0;newHints=0;wpMouseReady=false;')
(p/'test-projection.py').write_text(t)
(p/'build_private.py').write_text((prev/'build_private.py').read_text())
print('Private v17 diagnostic prepared')

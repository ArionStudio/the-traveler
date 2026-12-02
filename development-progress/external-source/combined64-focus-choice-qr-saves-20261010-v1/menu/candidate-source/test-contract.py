"""Check shipped save APIs, stock input precedence and actual SWF geometry."""
import importlib.util,json,re,xml.etree.ElementTree as E
from pathlib import Path
HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('save_contract_compose',HERE/'compose.py');C=importlib.util.module_from_spec(s);s.loader.exec_module(C)
STOCK=Path('/tmp/witcher-audit/onboarding-avm2-v4/readback/scripts')
native=Path('/tmp/witcher-feasibility-current/scripts')
full,changed=C.compose(C.BASE.read_text());methods=C.J.methods(full)
body=methods['handleInputNavigate'];hook=body.index('if(nsInput(param1))return;')
for popup in ['switchFeaturesPopUp','mcCustomDialogMarketing','mcCloudSavesModalDialog','mcMyRewardsPanel','mcErrorDialog']:
 assert body.index(popup)<hook,popup
assert body.index('if(!this.inPanel)')<hook
module=(STOCK/'red/game/witcher3/menus/mainmenu/SaveSlotListModule.as').read_text()
module_methods=C.J.methods(module)
scroll=(STOCK/'red/game/witcher3/controls/W3ScrollingList.as').read_text()
for text in [module_methods['handleInputNavigate'],C.J.methods(scroll)['handleInput']]:
 assert 'KeyCode.F'not in text and 'NavigationCode.GAMEPAD_L1'not in text and 'NavigationCode.GAMEPAD_R1'not in text and 'NavigationCode.GAMEPAD_R2'not in text
assert 'activateSelectedSlot'not in module_methods['onSaveSlotSelected']
assert 'OnLoadGameCalled' in module_methods['activateSelectedSlot']
assert 'mcSaveSlotListModule.showWithData(param1,SaveSlotListModule.SLOT_MODE_LOAD);nsBegin(param1);' in methods['handleRecievedLoadSlots']
print('PASS stock popup precedence and unused Load-view F/L1; highlight never loads')
r4=(native/'game/r4Game.ws').read_text();struct=re.search(r'import struct SSavegameInfo\s*{(.*?)}',r4,re.S)[1]
fields=re.findall(r'import var (\w+)\s*:\s*(\w+)',struct)
assert fields==[('filename','string'),('slotType','ESaveGameType'),('slotIndex','int'),('comboStatus','ESaveComboStatus')]
ws=(native/'game/gui/main_menu/ingameMenu.ws').read_text()
for expected in ['CheckModdedSave( saveGameRef, allowModCheck )','LoadSaveRequested(saveGameRef)','theGame.LoadGameInit( saveSlotRef, fromDeathScreen )']:
 assert re.sub(r'\s','',expected)in re.sub(r'\s','',ws),expected
assert not any(k in (HERE/'PlannerNativeSaves.as.inc').read_text() for k in ['OnLoadGameCalled','LoadGameInit','OnDeleteSaveCalled','OnPlannerLibraryApply'])
print('PASS exact four-field native save declaration; no owned load/delete/write dispatch')
root=E.parse('/tmp/witcher-audit/native-save-menu-layout.xml').getroot()
def find(**kw):return next(x for x in root.iter()if all(x.get(k)==v for k,v in kw.items()))
def xy(t):m=t.find('matrix');return float(m.get('translateX'))/20,float(m.get('translateY'))/20
module_xy=xy(find(name='mcSaveSlotListModule'));sprite=find(spriteId='688');row=next(x for x in sprite.iter()if x.get('name')=='mcSaveSlotItem1');row_xy=xy(row)
renderer=find(spriteId='681');field=next(x for x in renderer.iter()if x.get('name')=='textField');field_xy=xy(field)
left=module_xy[0]+row_xy[0]+field_xy[0]
preview=next(x for x in sprite.iter()if x.get('name')=='mcSlotPreview');preview_left=module_xy[0]+xy(preview)[0]
tooltip=next(x for x in sprite.iter()if x.get('name')=='mcSaveTooltip');tooltip_top=module_xy[1]+xy(tooltip)[1]
assert module_xy==(647,170) and left==571.55 and preview_left==1648
assert 64+440<left and 170+680<tooltip_top
assert 'mcSaveSlotListModule.x ='not in C.BASE.read_text() and 'mcSaveSlotListModule.y ='not in C.BASE.read_text()
print('PASS actual sprite688/681 geometry '+json.dumps(dict(nativeRowLeft=left,screenshotLeft=preview_left,tooltipTop=tooltip_top,ownedPanel=[64,170,440,680])))
assert changed==['mgInit','mgCancel','lbReceive','handleRecievedLoadSlots','onSaveSlotSelected','onSaveScreenshotLoaded','onSetModioBorderVisibility','handleNavigateBack','handleInputNavigate']
print('PASS nine parent-menu hooks only; stock save module and native handlers unchanged')

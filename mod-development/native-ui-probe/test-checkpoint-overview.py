#!/usr/bin/env python3
"""Actual checkpoint core+metadata decisions; engine serialization/keyboard is separate."""
from pathlib import Path
import importlib.util, re, subprocess, tempfile, sys
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('overview_base',ROOT/'test-run-preferences-bridge.py');B=importlib.util.module_from_spec(spec);spec.loader.exec_module(B)
C=B.C
SOURCE=ROOT/'source/planner_checkpoint_overview.ws'
FIXTURE=r'''
let metadataBuildHook,metadataPublishHook,keyboards,keyboardText,keyboardHook;
function NativeKeyboardConfig(){return {inputScope:0,titleStr:"",defaultStr:""};}
function GetLocStringByKeyExt(key){return key;}
var theInput;
function NativeKeyboardState(){return {finished:false,Finish(){this.finished=true;},Start(){keyboards.push(this);}};}
function completeKeyboard(){NativeKeyboardEdit(keyboards.at(-1));}
const overviewBaseReset=reset,overviewStorage=GetMenuFlashValueStorage;
GetMenuFlashValueStorage=function(){const s=overviewStorage();return {CreateTempFlashObject(){if(metadataBuildHook){const h=metadataBuildHook;metadataBuildHook=null;h();}return s.CreateTempFlashObject();},SetFlashObject(k,v){s.SetFlashObject(k,v);if(metadataPublishHook){const h=metadataPublishHook;metadataPublishHook=null;h();}}};};
function wrapped_OnSaveStarted(type){}
function wrapped_OnSaveCompleted(type,ok){}
reset=function(){overviewBaseReset();travelerPlannerCheckpointLabelSchema=travelerPlannerCheckpointSavePhase=travelerPlannerCheckpointSaveLoad=travelerPlannerCheckpointSaveRevision=0;travelerPlannerCheckpointTitle=travelerPlannerCheckpointNote='';travelerPlannerCheckpointSaveType=0;
 travelerCheckpointOverviewRequest=travelerCheckpointOverviewGeneration=travelerCheckpointOverviewReadRequest=travelerCheckpointOverviewReadLoad=travelerCheckpointOverviewReadRevision=travelerCheckpointOverviewReadGeneration=0;travelerCheckpointOverviewOwner=travelerCheckpointOverviewReadOwner='';travelerCheckpointOverviewActive=travelerCheckpointOverviewReadReady=false;metadataBuildHook=metadataPublishHook=null;travelerCheckpointOverviewKeyboard=null;keyboards=[];keyboardText='Unicode日本語';keyboardHook=null;theInput={OpenVirtualKeyboard(config){if(keyboardHook)keyboardHook();return keyboardText;}};
 Object.assign(mapFixture,{TravelerCheckpointOverviewIntentCurrent,TravelerCheckpointOverviewNativeCurrent,TravelerCheckpointOverviewReserve,TravelerCheckpointOverviewPublish,TravelerCheckpointOverviewTextCurrent,TravelerCheckpointOverviewTextReceived});
 Object.assign(gameFixture,{TravelerPlannerCheckpointOverviewRead,TravelerPlannerCheckpointOverviewApply});
};
function setup(){twoGoals();initialize();add();add('q','b');}
function readMeta(token=1,owner=travelerJournalBrowserOwner,gen=travelerJournalBrowserGeneration){OnPlannerReadCheckpointOverview(token,owner,gen);return publications.filter(x=>x.event==='map.planner.checkpoint.overview').at(-1)?.data;}
function applyMeta(run='Run A',branch='Branch A',title='Before choice',note='日本語\nNotes | : "',confirm=false,token=2,read=1,load=travelerPlannerCheckpointLoadSerial,rev=travelerPlannerCheckpointRevision){OnPlannerApplyCheckpointOverview(token,travelerJournalBrowserOwner,travelerJournalBrowserGeneration,read,load,rev,run,branch,title,note,confirm);return publications.filter(x=>x.event==='map.planner.checkpoint.overview').at(-1)?.data;}
function cancelMeta(token=travelerCheckpointOverviewRequest){OnPlannerCancelCheckpointOverview(token,travelerJournalBrowserOwner,travelerJournalBrowserGeneration);}
function metadataFields(){return {labelSchema:travelerPlannerCheckpointLabelSchema,title:travelerPlannerCheckpointTitle,note:travelerPlannerCheckpointNote};}
'''
TESTS=r'''
test('old save exposes unassigned metadata without creating a list or names',()=>{twoGoals();loadStart(true);const before=savedFields(),d=readMeta();assert.equal(d.success,true);assert.equal(d.associationAssigned,false);assert.equal(d.initialized,false);assert.equal(d.runName,'');assert.equal(d.checkpointNote,'');assert.deepEqual(savedFields(),before);});
test('explicit Unicode labels apply to current checkpoint only; order/preferences untouched',()=>{setup();const before=savedFields(),order=members();readMeta();const d=applyMeta();assert.equal(d.success,true);assert.equal(d.applied,true);assert.equal(d.checkpointNote,'日本語\nNotes | : "');assert.deepEqual(members(),order);assert.deepEqual(prefs(),before.travelerPlannerCheckpointPreferences);assert.equal(d.checkpointRevision,before.travelerPlannerCheckpointRevision+1);assert.equal(d.nativeSavePhase,0);assert.ok(!calls.some(x=>/SaveGame|SetTracked|LoadGame/.test(String(x))));});
test('explicit clear association requires consent and never assigns on mere load',()=>{setup();readMeta();applyMeta();readMeta(3);const before=savedFields();applyMeta('','','','',false,4,3);assert.equal(publications.at(-1).data.reason,'unassign_confirmation_required');assert.deepEqual(savedFields(),before);readMeta(5);applyMeta('','','','',true,6,5);assert.equal(TravelerPlannerCheckpointOverviewRead().associationAssigned,false);});
test('invalid bounds/partial association reject atomically',()=>{for(const values of [['a','','',''],['','b','',''],['a'.repeat(97),'b','',''],['a','b','x'.repeat(161),''],['a','b','','x'.repeat(2049)]]){reset();setup();readMeta();const before=savedFields();applyMeta(...values);assert.equal(publications.at(-1).data.applied,false);assert.deepEqual(savedFields(),before);assert.deepEqual(metadataFields(),{labelSchema:0,title:'',note:''});}});
test('foreign read cannot discard valid authority; generation mismatch cannot apply',()=>{setup();readMeta();readMeta(2,'foreign');assert.equal(travelerCheckpointOverviewReadReady,true);travelerJournalBrowserGeneration++;const before=savedFields();applyMeta();assert.deepEqual(savedFields(),before);assert.equal(publications.at(-1).data.reason,'stale_read');});
test('read nonce/replay/cancel cannot write or replay',()=>{for(const mode of ['wrong','cancel','replay']){reset();setup();readMeta();if(mode==='cancel')cancelMeta(1);if(mode==='replay')applyMeta();const before=savedFields(),labels=metadataFields();applyMeta('a','b','','',false,mode==='replay'?3:2,mode==='wrong'?99:1);assert.deepEqual(savedFields(),before);assert.deepEqual(metadataFields(),labels);}});
test('native Facts cancellation or newer read prevents old metadata commit',()=>{for(const mode of ['cancel','newer','load']){reset();setup();readMeta();const before=savedFields();factReadHook=()=>{factReadHook=null;if(mode==='cancel')cancelMeta(2);if(mode==='newer')readMeta(3);if(mode==='load')OnGameStarting(true);};applyMeta();assert.deepEqual(savedFields(),before);assert.equal(travelerPlannerCheckpointLabelSchema,0);if(mode==='newer')assert.equal(travelerCheckpointOverviewReadRequest,3);}});
test('Flash construction cancellation and publication reentry preserve newer read',()=>{setup();metadataBuildHook=()=>cancelMeta(1);readMeta();assert.equal(publications.length,0);reset();setup();metadataPublishHook=()=>readMeta(3);readMeta();assert.equal(travelerCheckpointOverviewReadRequest,3);assert.equal(travelerCheckpointOverviewReadReady,true);assert.equal(publications.at(-1).data.requestId,3);});
test('current checkpoint edit rejects older read revision',()=>{setup();const d=readMeta();remove('q','b');const before=savedFields();applyMeta('a','b','','',false,2,1,d.loadSerial,d.checkpointRevision);assert.deepEqual(savedFields(),before);assert.equal(publications.at(-1).data.reason,'stale_checkpoint');});
test('declared saved labels roundtrip at explicit simulated engine boundary, earlier load restores earlier note',()=>{setup();readMeta();applyMeta();const first=savedFields();readMeta(3);applyMeta('Later run','Later branch','Later','Later note',false,4,3);const later=savedFields();nativeReload(first);assert.equal(TravelerPlannerCheckpointOverviewRead().checkpointNote,'日本語\nNotes | : "');nativeReload(later);assert.equal(TravelerPlannerCheckpointOverviewRead().checkpointNote,'Later note');});
test('new game and NG+ quarantine preserve no invented association/history',()=>{setup();readMeta();applyMeta();const old=savedFields();nativeReload(old,false);assert.equal(TravelerPlannerCheckpointOverviewRead().runName,'');assert.equal(TravelerPlannerCheckpointOverviewRead().checkpointTitle,'');ngplus=true;nativeReload(old);assert.equal(TravelerPlannerCheckpointOverviewRead().success,false);});
test('native save phase reports callback observation only, changed revision never claims current success',()=>{setup();readMeta();applyMeta();OnSaveStarted(1);OnSaveCompleted(1,true);let d=TravelerPlannerCheckpointOverviewRead();assert.equal(d.nativeSavePhase,2);assert.equal(d.nativeSaveRevision,d.checkpointRevision);OnSaveStarted(1);readMeta(3);applyMeta('a','b','','',false,4,3);OnSaveCompleted(1,true);assert.equal(TravelerPlannerCheckpointOverviewRead().nativeSavePhase,4);});
test('overlapping or wrong-type native callbacks cannot certify a save',()=>{setup();OnSaveStarted(1);OnSaveStarted(1);OnSaveCompleted(1,true);assert.equal(TravelerPlannerCheckpointOverviewRead().nativeSavePhase,4);reset();setup();OnSaveStarted(1);OnSaveCompleted(2,true);assert.equal(TravelerPlannerCheckpointOverviewRead().nativeSavePhase,4);});
test('world changes in native Facts veto metadata commit',()=>{setup();readMeta();const before=savedFields();factReadHook=()=>{factReadHook=null;worldFixture={};};applyMeta();assert.deepEqual(savedFields(),before);assert.equal(travelerPlannerCheckpointLabelSchema,0);});
test('new NG+ mode at final native Facts cannot migrate old association',()=>{setup();readMeta();const before=savedFields();factReadHook=()=>{factReadHook=null;ngplus=true;};applyMeta();assert.deepEqual(savedFields(),before);assert.equal(publications.at(-1).data.reason,'mode_boundary_requires_new_list');});
test('native keyboard retains exact edit pair and never writes checkpoint until Apply',()=>{setup();readMeta();const before=savedFields();OnPlannerEditCheckpointLabel(2,travelerJournalBrowserOwner,travelerJournalBrowserGeneration,1,travelerPlannerCheckpointLoadSerial,travelerPlannerCheckpointRevision,'checkpointNote','Draft');assert.equal(keyboards.length,1);completeKeyboard();const d=publications.at(-1).data;assert.equal(d.kind,'text');assert.equal(d.field,'checkpointNote');assert.equal(d.text,'Unicode日本語');assert.equal(d.applied,false);assert.deepEqual(savedFields(),before);assert.equal(travelerCheckpointOverviewReadReady,true);});
test('native keyboard cancellation/newer read/load/input handle veto stale return',()=>{for(const mode of ['cancel','newer','load','input']){reset();setup();readMeta();OnPlannerEditCheckpointLabel(2,travelerJournalBrowserOwner,travelerJournalBrowserGeneration,1,travelerPlannerCheckpointLoadSerial,travelerPlannerCheckpointRevision,'checkpointNote','');const before=savedFields(),n=publications.length;keyboardHook=()=>{if(mode==='cancel')cancelMeta(2);if(mode==='newer')readMeta(3);if(mode==='load')OnGameStarting(true);if(mode==='input')theInput={};};completeKeyboard();assert.deepEqual(savedFields(),before);assert.equal(publications.length,n+(mode==='newer'?1:0));}});
test('empty or oversized native text rejects as cancelled or invalid without saved mutation',()=>{for(const text of ['', 'x'.repeat(2049)]){reset();setup();readMeta();const before=savedFields();OnPlannerEditCheckpointLabel(2,travelerJournalBrowserOwner,travelerJournalBrowserGeneration,1,travelerPlannerCheckpointLoadSerial,travelerPlannerCheckpointRevision,'checkpointNote','');keyboardText=text;completeKeyboard();assert.equal(publications.at(-1).data.success,false);assert.equal(publications.at(-1).data.text,'');assert.deepEqual(savedFields(),before);}});
if(failed)process.exit(1);console.log(passed+' actual checkpoint metadata cases passed');
'''
def lower_keyboard(source):
    entry=re.search(r'entry function Edit\(\) : void\s*\{',source)
    start=entry.end();end=start;depth=1
    while depth:
        depth+=(source[end]=='{')-(source[end]=='}');end+=1
    body=source[start:end-1].replace("GotoState('Idle');",'')
    for match in reversed(list(re.finditer(r'(?:statemachine class TravelerCheckpointTextInput extends CR4MenuBase|state (?:Idle|Editing) in TravelerCheckpointTextInput)\s*\{',source))):
        begin=match.start();finish=match.end();depth=1
        while depth:
            depth+=(source[finish]=='{')-(source[finish]=='}');finish+=1
        source=source[:begin]+source[finish:]
    source=source.replace('keyboard = new TravelerCheckpointTextInput in this;', 'keyboard = NativeKeyboardState();')
    source=source.replace('var config : SVirtualKeyboardConfig;', 'var config : SVirtualKeyboardConfig = NativeKeyboardConfig();')
    source=re.sub(r':\s*(?:TravelerCheckpointTextInput|SVirtualKeyboardConfig)(?=[\s,)\{])','',source)
    return source+'\nfunction NativeKeyboardEdit(parent) {'+body+'}\n'

def run(source):
    cp=C.SOURCE.read_text();original=C.MANUAL.SOURCE.read_text()
    for name in re.findall(r'@wrapMethod\(CR4GuiManager\)\s*function\s+(TravelerManual\w+|OnGameStart)\(',cp):original=re.sub(r'function\s+'+name+r'\(', 'function '+('stock_'+name if name=='OnGameStart' else 'wrapped_'+name)+'(',original)
    cp=re.sub(r'function TravelerPlannerCheckpointResetOwned\(', 'function wrapped_TravelerPlannerCheckpointResetOwned(',cp)
    fields=re.findall(r'@addField\(CR4Game\)\s*private saved var (\w+)\s*:',cp+source)
    program=C.PREAMBLE+C.MANUAL.NATIVE.transpile(C.MANUAL.NATIVE.OWNER_SOURCE.read_text())+C.MANUAL.NATIVE.transpile(C.MANUAL.NATIVE.SOURCE.read_text())+C.MANUAL.transpile(original)+C.MANUAL.transpile(C.MANUAL.PROBE.read_text())+C.transpile(cp)+'\nconst SAVED_FIELDS='+repr(fields)+';\n'+re.sub(r":\s*ESaveGameType(?=[\s,)\{])","",B.transpile(lower_keyboard(source)))+'\nvar m_menuState="GlobalMap",m_configUICalled=true;\n'+FIXTURE+TESTS
    with tempfile.TemporaryDirectory(prefix='traveler-checkpoint-overview-') as d:
        p=Path(d)/'test.cjs';p.write_text(program);return subprocess.run(['node',str(p)],capture_output=True,text=True,timeout=30)
def main():
    source=SOURCE.read_text();result=run(source);print(result.stdout,end='');print(result.stderr,end='')
    if result.returncode:return result.returncode
    if '--mutations' in sys.argv:
        mutations={
          'unassign consent ignored':('&& !unassignConfirmed','&& false'),
          'read nonce ignored':('readRequestId != travelerCheckpointOverviewReadRequest','false'),
          'generation authority ignored':('generation != travelerCheckpointOverviewReadGeneration || ',''),
          'native world fence ignored':('if (!mapMenu.TravelerCheckpointOverviewNativeCurrent(requestId, this)) return "stale_intent";', 'if (false) return "stale_intent";'),
          'NG mode fence omitted':('travelerPlannerCheckpointSchema == 1 && currentNewGamePlus != travelerPlannerCheckpointNewGamePlus','false'),
          'keyboard input handle ignored':('theInput != parent.input || theGame != parent.game || !parent.mapMenu','theGame != parent.game || !parent.mapMenu'),
          'keyboard upper bound ignored':('else if (StrLen(text) > maximum)','else if (false)'),
          'overlap save callback ignored':('if (travelerPlannerCheckpointSavePhase == 1) travelerPlannerCheckpointSavePhase = 4;', 'if (false) travelerPlannerCheckpointSavePhase = 4;'),
        }
        for name,(before,after) in mutations.items():
            assert before in source,name;r=run(source.replace(before,after));assert r.returncode and 'FAIL ' in r.stderr and 'SyntaxError' not in r.stderr,name
        print(str(len(mutations))+' metadata behavioral mutations rejected')
    return 0
if __name__=='__main__':raise SystemExit(main())

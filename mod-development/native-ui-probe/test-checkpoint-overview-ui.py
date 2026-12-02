#!/usr/bin/env python3
"""Actual metadata AS controls and actual checkpoint WS→AS flow, local only."""
import importlib.util,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('checkpoint_ui_base',ROOT/'test-run-preferences-ui.py');B=importlib.util.module_from_spec(spec);spec.loader.exec_module(B)
SOURCE=ROOT/'source/PlannerCheckpointOverview.as.inc'
TAIL=r'''
 coInit();
 function reply(patch={}){const p=coPending;coReceive({schemaVersion:1,requestId:p.token,kind:p.kind,owner:p.owner,bindingGeneration:p.generation,success:true,reason:'',applied:p.kind==='apply',loadSerial:1,checkpointRevision:p.kind==='apply'?4:3,associationAssigned:false,initialized:true,stopCount:2,nativeSavePhase:0,nativeSaveRevision:0,runName:'',branchName:'',checkpointTitle:'',checkpointNote:'',field:p.field,text:'日本語 draft',...patch});}
 return {OpenTravelerCheckpointOverview,coQueue,coFrame,coReceive,coClear,coClose,coDraw,coHandleInput,reply,events,
 state(){return {active:coActive,pending:coPending,draft:coDraft?{...coDraft}:null,read:coRead,revision:coRevision,load:coLoad,index:coIndex,message:coMessage,dirty:coDirty};},
 index(i){coIndex=i;},time(t){time=t;},clockHook(h){clockHook=h;},hook(h){onEvent=h;},cancelHook(h){onCancel=h;},owner(x){wjOwner=x;},generation(x){wjGeneration=x;},
 keyboard(){keyboardMode=true;coDraw();for(const row of coRows)row.tfObjective.getTextFormat=()=>({});coHeld={"$13":true};cfHeld={"$13":true};},keyboardAccept(text){const c=teContext;teContext=null;if(c.current())c.accept(text);},keyboardCancel(){teContext=null;},held(){return {...coHeld,...cfHeld};},controls(){return {panel:coPanel,rows:coRows,entry:coEntry,edit:coEditButton,clear:coClearButton,apply:coApplyButton,help:coHelp,footer:coFooter};},
 input(code,value='down'){const e={handled:false,details:{code,value},stopImmediatePropagation(){}};return {owned:coHandleInput(e),handled:e.handled};}
 };
}
function opened(){const d=driver();assert.equal(d.OpenTravelerCheckpointOverview(),true);d.coFrame(null);d.reply();return d;}
function uiCalls(d,name){return d.events.filter(e=>e.name===name);}
let passed=0,failed=0;function test(name,fn){try{fn();passed++;console.log('PASS '+name);}catch(e){failed++;console.log('FAIL '+name+' '+e.stack);}}
'''
TESTS=r'''
test('read is later-frame only, receive does not call native recursively',()=>{const d=driver();d.OpenTravelerCheckpointOverview();assert.equal(uiCalls(d,'OnPlannerReadCheckpointOverview').length,0);d.hook(e=>{if(e.name==='OnPlannerReadCheckpointOverview'){const n=d.events.length;d.reply();assert.equal(d.events.length,n);}});d.coFrame(null);assert.ok(d.state().draft);d.coFrame(null);assert.equal(uiCalls(d,'OnPlannerReadCheckpointOverview').length,1);});
test('physical editor clears opening holds, preserves draft until Apply and rejects changed owner',()=>{const d=opened();d.keyboard();d.index(3);assert.equal(d.coQueue('text'),true);assert.deepEqual(d.held(),{});d.keyboardCancel();assert.equal(d.state().dirty,false);assert.equal(d.coQueue('text'),true);d.keyboardAccept('Typed note');assert.equal(d.state().draft.checkpointNote,'Typed note');assert.equal(uiCalls(d,'OnPlannerEditCheckpointLabel').length,0);assert.equal(uiCalls(d,'OnPlannerApplyCheckpointOverview').length,0);d.coQueue('text');d.owner('changed');d.keyboardAccept('Stale');assert.equal(d.state().draft.checkpointNote,'Typed note');});
test('native text result remains a local draft until explicit Apply',()=>{const d=opened();d.index(3);d.coQueue('text');d.coFrame(null);assert.equal(uiCalls(d,'OnPlannerApplyCheckpointOverview').length,0);d.reply();assert.equal(d.state().draft.checkpointNote,'日本語 draft');assert.equal(d.state().dirty,true);assert.equal(d.coQueue('apply'),true);d.coFrame(null);const args=uiCalls(d,'OnPlannerApplyCheckpointOverview')[0].args;assert.equal(args.length,11);assert.equal(args[9],'日本語 draft');d.reply();assert.equal(d.state().read,0);assert.equal(d.coQueue('apply'),false);assert.equal(d.state().message,'plannerMetadataApplied');});
test('native empty cancellation preserves exact prior draft and read authority',()=>{const d=opened();d.index(3);d.coQueue('text');d.coFrame(null);d.reply({success:false,reason:'input_cancelled',text:''});assert.equal(d.state().draft.checkpointNote,'');assert.ok(d.state().read>0);assert.equal(d.coQueue('text'),true);});
test('explicit unassign action clears paired draft keys with Apply confirmation',()=>{const d=driver();d.OpenTravelerCheckpointOverview();d.coFrame(null);d.reply({runName:'My run',branchName:'My branch',associationAssigned:true});d.coClear();assert.equal(d.state().draft.runName,'');assert.equal(d.state().draft.branchName,'');d.coQueue('apply');d.coFrame(null);assert.equal(uiCalls(d,'OnPlannerApplyCheckpointOverview')[0].args[10],true);});
test('partial run/branch draft cannot apply before both explicitly named',()=>{const d=opened();d.index(0);d.coQueue('text');d.coFrame(null);d.reply({text:'Run A'});assert.equal(d.coQueue('apply'),false);d.index(1);d.coQueue('text');d.coFrame(null);d.reply({text:'Branch A'});assert.equal(d.coQueue('apply'),true);});
test('close before queued Apply prevents any write and only sends cancel',()=>{const d=opened();d.index(3);d.coClear();d.coQueue('apply');d.coClose();d.coFrame(null);assert.equal(uiCalls(d,'OnPlannerApplyCheckpointOverview').length,0);assert.equal(uiCalls(d,'OnPlannerCancelCheckpointOverview').length,1);});
test('cached/foreign replies cannot replace intent',()=>{const d=driver();d.OpenTravelerCheckpointOverview();d.reply();assert.equal(d.state().draft,null);d.coFrame(null);d.reply({requestId:999});assert.ok(d.state().pending);d.reply({owner:'foreign'});assert.ok(d.state().pending);d.reply();assert.ok(d.state().draft);});
test('invalid matching types/schema/revisions hide draft and prevent uncertain replay',()=>{for(const patch of [{schemaVersion:2},{applied:true},{success:'true'},{loadSerial:0},{checkpointNote:1},{checkpointNote:'x'.repeat(2049)},{nativeSavePhase:5}]){const d=driver();d.OpenTravelerCheckpointOverview();d.coFrame(null);d.reply(patch);assert.equal(d.state().draft,null);assert.equal(d.coQueue('apply'),false);}const d=opened();d.coClear();d.coQueue('apply');d.coFrame(null);d.reply({checkpointRevision:3});assert.equal(d.state().draft,null);assert.equal(uiCalls(d,'OnPlannerApplyCheckpointOverview').length,1);});
test('late getter and clock/new read never overwrite newer queued intent',()=>{const d=opened();d.OpenTravelerCheckpointOverview();d.coFrame(null);const p=d.state().pending;const data={schemaVersion:1,requestId:p.token,kind:'read',owner:p.owner,bindingGeneration:p.generation,success:true,reason:'',applied:false,loadSerial:1,checkpointRevision:3,runName:'',branchName:'',checkpointTitle:'',get checkpointNote(){d.OpenTravelerCheckpointOverview();return '';}};d.coReceive(data);assert.ok(d.state().pending.token>p.token);assert.equal(d.state().draft,null);const e=opened();let newer=0;e.clockHook(()=>{e.clockHook(null);e.OpenTravelerCheckpointOverview();newer=e.state().pending.token;});assert.equal(e.coQueue('text'),false);assert.equal(e.state().pending.token,newer);});
test('timeout clock reentry cannot clear newer request',()=>{const d=opened();d.coQueue('text');d.time(120101);let newer=0;d.clockHook(()=>{d.clockHook(null);d.OpenTravelerCheckpointOverview();newer=d.state().pending.token;});d.coFrame(null);assert.equal(d.state().pending.token,newer);});
test('cancel/detail cleanup reentry preserves new intent',()=>{const d=driver();d.OpenTravelerCheckpointOverview();let fired=false;d.cancelHook(kind=>{if(kind==='details'&&!fired){fired=true;d.OpenTravelerCheckpointOverview();}});d.coFrame(null);assert.equal(uiCalls(d,'OnPlannerReadCheckpointOverview').length,0);d.coFrame(null);assert.equal(uiCalls(d,'OnPlannerReadCheckpointOverview').length,1);});
test('owner/generation change and timeout disable all writes',()=>{for(const change of [d=>d.owner('new'),d=>d.generation(2),d=>d.time(120101)]){const d=opened();d.coQueue('text');change(d);d.coFrame(null);assert.equal(d.state().draft,null);assert.equal(uiCalls(d,'OnPlannerEditCheckpointLabel').length,0);}});
test('all four fields reachable; no native/global keys or triggers consumed',()=>{const d=opened();for(let n=0;n<3;n++){d.input(40);d.input(40,'up');}assert.equal(d.state().index,3);d.input(13);d.input(13);d.coFrame(null);assert.equal(uiCalls(d,'OnPlannerEditCheckpointLabel').length,1);for(const code of [67,70,78,80,88,89,188,190,150,151,145,146]){assert.equal(d.input(code).owned,false);assert.equal(d.input(code,'up').owned,false);}});
test('native row actions/preview layout remain bounded with all fields',()=>{const d=opened();d.coDraw();const c=d.controls();assert.equal(c.rows.filter(r=>r.visible).length,4);for(const r of c.rows)assert.ok(r.mcBackground.height<=84);assert.equal(c.edit.ndPlainAction,true);assert.equal(c.edit.key,undefined);assert.ok(c.footer.y+c.footer.mcBackground.height<=900);assert.ok(c.help.text.includes('plannerMetadataScope'));});
if(failed)process.exit(1);console.log(passed+' actual checkpoint metadata AS cases passed');
'''
def program(source):
    header=B.program('').split(' rsInit();',1)[0]
    header=header.replace('let time=100,','let clockHook=null,time=100,').replace('function getTimer(){return time;}','function getTimer(){if(clockHook)clockHook();return time;}')
    header+='\nlet keyboardMode=false;const InputManager={getInstance(){return {isGamepad(){return !keyboardMode;}};}};function teClose(){teContext=null;}let teContext=null;var cfHeld={};function teOpen(title,value,maximum,multiline,format,accept,current){if(teContext || !current())return false;teContext={value,accept,current};return true;}\nlet rsActive=false;function rsClose(){}\nfunction wmNativeReservedInput(code){return [67,70,78,80,150,151,145,146].includes(code);}\n'
    return header+B.lower(source)+TAIL+TESTS

def run(source):return B.C.execute(program(source))
def pipeline(source):
    spec=importlib.util.spec_from_file_location('overview_native',ROOT/'test-checkpoint-overview.py');N=importlib.util.module_from_spec(spec);spec.loader.exec_module(N)
    base=program(source).split('let passed=0,failed=0;function test',1)[0].replace("const assert=require('node:assert/strict');",'')
    N.TESTS=base+r'''
function bound(){const d=driver();d.hook(e=>{const handlers={OnPlannerReadCheckpointOverview,OnPlannerApplyCheckpointOverview,OnPlannerCancelCheckpointOverview,OnPlannerEditCheckpointLabel};if(handlers[e.name]){metadataPublishHook=()=>d.coReceive(publications.at(-1).data);handlers[e.name](...e.args);}});return d;}
test('actual CP/native keyboard draft/explicit Apply yields exact Unicode saved labels',()=>{setup();const before=savedFields(),d=bound();d.OpenTravelerCheckpointOverview();d.coFrame(null);d.index(3);d.coQueue('text');d.coFrame(null);keyboardText='Actual日本語 note';completeKeyboard();assert.deepEqual(savedFields(),before);assert.equal(d.state().draft.checkpointNote,keyboardText);d.coQueue('apply');d.coFrame(null);assert.equal(travelerPlannerCheckpointNote,keyboardText);assert.equal(d.state().message,'plannerMetadataApplied');assert.deepEqual(members(),[['quest:q','journal:a'],['quest:q','journal:b']]);});
test('actual current checkpoint CAS changes reject staged metadata without overwrite',()=>{setup();const d=bound();d.OpenTravelerCheckpointOverview();d.coFrame(null);d.index(3);d.coClear();remove('q','b');const before=savedFields();d.coQueue('apply');d.coFrame(null);assert.deepEqual(savedFields(),before);assert.equal(d.state().draft,null);});
test('actual native keyboard cancel never clears saved notes or writes automatically',()=>{setup();readMeta();applyMeta('a','b','','Existing');const before=savedFields(),d=bound();d.OpenTravelerCheckpointOverview();d.coFrame(null);d.index(3);d.coQueue('text');d.coFrame(null);keyboardText='';completeKeyboard();assert.equal(d.state().draft.checkpointNote,'Existing');assert.deepEqual(savedFields(),before);});
if(failed)process.exit(1);console.log(passed+' actual WS→metadata UI cases passed');
'''
    return N.run(N.SOURCE.read_text())
def main():
    source=SOURCE.read_text()
    for fn in [run,pipeline]:
        r=fn(source);print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
    if '--mutations' in sys.argv:
        edits={'eager read':('return true;\n        }\n        private function coQueue', 'coFrame(null);return true;\n        }\n        private function coQueue'),
        'late getter fence omitted':('if(coPending!==intent || !current) return;', 'if(!current) return;'),
        'construction fence omitted':('if(coSerial!=serial || coDraft!==draft || coRead!=read || coPending!=null || !coCurrent()) return false;', 'if(!coCurrent()) return false;'),
        'frame newer fence omitted':('if(coPending!==intent) return;', ''),
        'cleanup newer fence omitted':('wjCancelDetail();if(coPending!==intent || !coCurrent()) return;', 'wjCancelDetail();'),
        'revision ignored':('intent.revision+1:intent.revision','intent.revision:intent.revision'),
        'global keys catchall':('if(!confirm && !back && !previous && !next) return false;', ''),
        'uncertain apply retried':('coDraft=null;coRead=0;coMessage="plannerMetadataFailed";', 'coMessage="plannerMetadataFailed";')}
        for name,(a,b) in edits.items():
            assert a in source,name;r=run(source.replace(a,b));assert r.returncode and 'FAIL ' in r.stdout and 'SyntaxError' not in r.stderr,name
        print(str(len(edits))+' AS metadata mutations rejected')
if __name__=='__main__':main()

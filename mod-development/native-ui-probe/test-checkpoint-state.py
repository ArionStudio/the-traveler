#!/usr/bin/env python3
"""Execute owned save-bound WS plus actual membership/owner implementations.

The native serialization boundary copies ONLY declared CR4Game saved fields.
This tests source behavior, not REDengine serialization or annotation linkage.
No game/project/profile/config files or native saves are written.
"""
import hashlib
import importlib.util
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'source/planner_checkpoint_state.ws'
spec=importlib.util.spec_from_file_location('checkpoint_manual',ROOT/'test-manual-selection.py')
MANUAL=importlib.util.module_from_spec(spec);spec.loader.exec_module(MANUAL)


def transpile(source):
    replacements=[]
    for match in re.finditer(r'@(add|wrap)Method\((CR4Game|CR4GuiManager)\)\s*function\s+(\w+)\s*\(',source):
        start=source.index('{',match.end());end=start+1;depth=1
        while depth:
            depth+=(source[end]=='{')-(source[end]=='}');end+=1
        body=source[start:end].replace('this','gameFixture' if match[2]=='CR4Game' else 'guiFixture')
        if match[1]=='wrap':body=body.replace('wrappedMethod(',f'wrapped_{match[3]}(')
        replacements.append((start,end,body))
    for start,end,body in reversed(replacements):source=source[:start]+body+source[end:]
    source=re.sub(r'@(?:addField|addMethod|wrapMethod)\((?:CR4Game|CR4GuiManager)\)','',source)
    source=source.replace('private saved var','var').replace('private var','var').replace('saved var','var')
    factories=[]
    def structure(match):
        name,body=match.groups();fields=[]
        for declaration in re.finditer(r'var\s+([^:;]+)\s*:\s*(array<\w+>|\w+)\s*;',body):
            kind=declaration[2]
            default='new WSArray()' if kind.startswith('array<') else {'int':'0','bool':'false','string':'""'}.get(kind,f'{kind}()')
            fields += [n.strip()+':'+default for n in declaration[1].split(',')]
        factories.append('function '+name+'(){return {'+','.join(fields)+'};}')
        return ''
    source=re.sub(r'struct (TravelerPlanner\w+)\s*\{([^}]+)\}',structure,source)
    source=re.sub(r'var\s+(\w+)\s*:\s*(TravelerPlanner\w+|TravelerManualSelectionPair)\s*;',r'var \1 : \2 = \2();',source)
    source=re.sub(r':\s*array<TravelerPlanner\w+>(?=[\s,)\{])','',source)
    source=re.sub(r'\boptional\s+(\w+)\s*:\s*string(?=\s*[,)])',r'\1 : string = ""',source)
    lowered=MANUAL.NATIVE.transpile(source)
    lowered=re.sub(r':\s*(?:TravelerPlanner\w+|CR4Game|CWorld)(?=[\s,)\{])','',lowered)
    # Explicit native value-type boundary; do not emulate adapter control flow.
    lowered=re.sub(r'(travelerPlannerCheckpointStops|travelerPlannerCheckpointPreferences|result\.preferences)\s*=\s*([^;]+);',
                   r'\1 = wsValue(\2);',lowered)
    assert not re.search(r'@|\bstruct\b|:\s*TravelerPlanner|\bsaved\b',lowered)
    return '\n'.join(factories)+'\n'+lowered


PREAMBLE=MANUAL.PREAMBLE+r'''
let gameFixture,ngplus,factReadHook,guiReadHook,checkpointWrappedCalls;
function wsValue(value){if(Array.isArray(value)){const out=new WSArray();for(const row of value)out.PushBack(wsValue(row));return out;}if(value&&value.constructor===Object){const out={};for(const [key,row]of Object.entries(value))out[key]=wsValue(row);return out;}return value;}
function FactsQuerySum(key){assert.equal(key,'NewGamePlus');calls.push('FactsQuerySum');if(factReadHook)factReadHook();return ngplus?1:0;}
function GetGuiManager(){return gameFixture.GetGuiManager();}
function wrapped_OnGameStarting(restored){checkpointWrappedCalls.push(['OnGameStarting',restored]);}
function wrapped_OnGameStarted(restored){checkpointWrappedCalls.push(['OnGameStarted',restored]);}
function wrapped_OnGameEnded(){checkpointWrappedCalls.push(['OnGameEnded']);}
function wrapped_OnGameStart(value){return stock_OnGameStart(value);}
function wrapped_OnWorldStart(value){checkpointWrappedCalls.push(['OnWorldStart',value]);}
const checkpointResetBase=reset;
reset=function(){checkpointResetBase();ngplus=false;factReadHook=guiReadHook=null;checkpointWrappedCalls=[];
 travelerPlannerCheckpointSchema=travelerPlannerCheckpointRevision=travelerPlannerCheckpointLoadSerial=0;
 travelerPlannerCheckpointRunKey=travelerPlannerCheckpointBranchKey='';travelerPlannerCheckpointStops=new WSArray();travelerPlannerCheckpointPreferences=TravelerPlannerRunPreferences();travelerPlannerCheckpointManualInitialized=travelerPlannerCheckpointNewGamePlus=travelerPlannerCheckpointReady=travelerPlannerCheckpointModeBoundary=false;travelerPlannerAppliedLoadSerial=travelerPlannerAppliedRevision=0;
 Object.assign(guiFixture,{TravelerPlannerCheckpointApply,TravelerPlannerCheckpointCapture,TravelerPlannerCheckpointCaptureCurrent,TravelerPlannerCheckpointCaptureNativeCurrent});
 gameFixture=theGame={...theGame,GetGuiManager(){if(guiReadHook)guiReadHook();return guiFixture;},TravelerPlannerCheckpointReceipt,TravelerPlannerCheckpointResetOwned,TravelerPlannerCheckpointValidate,TravelerPlannerCheckpointGetLoadSerial,TravelerPlannerCheckpointCurrent,TravelerPlannerCheckpointRead,TravelerPlannerCheckpointCommit,TravelerPlannerCheckpointAssociate,TravelerPlannerCheckpointSetPreferences};
};
function loadStart(restored=true){OnGameStarting(restored);OnGameStart(false);OnGameStarted(restored);}
function initialize(){loadStart(false);return begin();}
function savedFields(){return Object.fromEntries(SAVED_FIELDS.map(name=>[name,wsValue(eval(name))]));}
function restoreFields(value){for(const name of SAVED_FIELDS){assert.ok(Object.hasOwn(value,name));eval(name+' = wsValue(value[name])');}}
function nativeReload(value,restored=true,gameFirst=false){restoreFields(value);OnGameStarting(restored);if(gameFirst){OnGameStarted(restored);OnGameStart(false);}else{OnGameStart(false);OnGameStarted(restored);}}
function prefs(){return TravelerPlannerCheckpointRead().preferences;}
function setPrefs(value=prefs(),token=40){return TravelerPlannerCheckpointSetPreferences(value,travelerPlannerCheckpointLoadSerial,travelerPlannerCheckpointRevision,token);}
function associated(run='user-run-A',branch='user-branch-A'){return TravelerPlannerCheckpointAssociate(run,branch,travelerPlannerCheckpointLoadSerial,travelerPlannerCheckpointRevision,41);}
'''

TESTS=r'''
test('old save defaults remain uninitialized and unassigned, no automatic list creation',()=>{twoGoals();loadStart(true);const r=TravelerPlannerCheckpointRead();assert.equal(r.success,true);assert.equal(r.initialized,false);assert.equal(r.associationAssigned,false);assert.equal(r.runKey,'');assert.equal(r.branchKey,'');assert.deepEqual(members(),[]);assert.equal(travelerManualSelectionActive,false);assert.equal(add(),'selection_invalidated');});
test('accepted default run preferences match declared information/order/transport scope',()=>{loadStart(true);assert.deepEqual(prefs(),{respectLevels:true,levelMargin:5,fastTravelMode:0,fastTravelThresholdMetres:0,ordinaryTravelMode:0,allowBoatShortcuts:true,preserveDestination:true,allowMeditation:true,includeRevealedLocations:false,informationScope:0,manualOrdering:false});assert.equal(setPrefs(),'');assert.equal(TravelerPlannerCheckpointRead().initialized,false);assert.equal(travelerManualSelectionActive,false);});
test('explicit natural-mode preferences and association persist without creating membership',()=>{twoGoals();loadStart(true);const value=prefs();value.levelMargin=8;assert.equal(setPrefs(value),'');assert.equal(associated(),'');const before=savedFields();nativeReload(before);assert.equal(prefs().levelMargin,8);assert.equal(TravelerPlannerCheckpointRead().runKey,'user-run-A');assert.equal(TravelerPlannerCheckpointRead().initialized,false);assert.equal(travelerManualSelectionActive,false);assert.deepEqual(members(),[]);assert.equal(begin(),'');assert.equal(TravelerPlannerCheckpointRead().initialized,true);assert.equal(prefs().levelMargin,8);});
test('natural-mode setting native getter reentry cannot initialize stale state',()=>{loadStart(true);const before=savedFields();factReadHook=()=>{factReadHook=null;OnGameStarting(true);};assert.equal(setPrefs(),'context_changed');assert.deepEqual(savedFields(),before);assert.equal(travelerPlannerCheckpointReady,false);});
test('actual begin/add/move/remove capture only exact membership with original return values',()=>{twoGoals();assert.equal(initialize(),'');assert.equal(add(),'');assert.equal(add('q','b'),'');assert.equal(move('q','a',1),'');assert.deepEqual(Array.from(TravelerPlannerCheckpointRead().stops,p=>[p.questId,p.objectiveId]),members());assert.equal(remove('q','b'),'');assert.equal(travelerPlannerCheckpointStops[0].objectiveId,'journal:a');assert.ok(diagnostics.some(x=>x.includes('|stage=capture_move|')&&x.includes('|reason=|disk_durability=unverified|')));assert.equal(statuses.get(entries.get('a')),JS_Active);assert.ok(!calls.includes('GetTrackedQuest'));});
test('native-boundary older checkpoint restores earlier membership/preferences/association without later progress',()=>{twoGoals();initialize();add();associated();const old=savedFields();add('q','b');let value=prefs();value.levelMargin=15;setPrefs(value);associated('user-run-A','user-branch-later');statuses.set(entries.get('a'),JS_Success);nativeReload(old);assert.deepEqual(members(),[['quest:q','journal:a']]);assert.equal(prefs().levelMargin,5);assert.equal(TravelerPlannerCheckpointRead().branchKey,'user-branch-A');assert.equal(read().rows[0].completed,true);statuses.set(entries.get('a'),JS_Active);assert.equal(read().rows[0].completed,false);assert.equal(travelerPlannerCheckpointLoadSerial,2);});
test('later and older loads retain exact source snapshot independently of prior transient state',()=>{twoGoals();initialize();add();const old=savedFields();add('q','b');const later=savedFields();nativeReload(old);assert.equal(members().length,1);nativeReload(later);assert.equal(members().length,2);nativeReload(old);assert.equal(members().length,1);});
test('actual native world end/start restores retained checkpoint membership without native progress writes',()=>{twoGoals();initialize();add();OnWorldEnd();assert.equal(travelerManualSelectionActive,false);worldFixture={};OnWorldStart(false);assert.equal(travelerManualSelectionActive,true);assert.equal(members()[0][1],'journal:a');assert.equal(travelerManualSelectionWorld,worldFixture);OnPlannerOpenJournalBrowser('world-refresh');assert.equal(read().rows[0].completed,false);});
test('both native lifecycle orderings restore after original GUI invalidation',()=>{for(const gameFirst of [false,true]){reset();twoGoals();initialize();add();const value=savedFields();nativeReload(value,true,gameFirst);assert.equal(travelerManualSelectionActive,true);assert.equal(members().length,1);assert.equal(read().success,true);}});
test('repeated apply in identical live context does not churn UI CAS or alter rows',()=>{twoGoals();initialize();add();assert.equal(TravelerPlannerCheckpointApply(),'');const epoch=travelerManualSelectionEpoch,rev=travelerManualSelectionRevision;assert.equal(TravelerPlannerCheckpointApply(),'already_applied');assert.equal(travelerManualSelectionEpoch,epoch);assert.equal(travelerManualSelectionRevision,rev);});
test('normal new-game starting clears owned checkpoint values with no fabricated run association',()=>{twoGoals();initialize();add();associated();const value=savedFields();nativeReload(value,false);const r=TravelerPlannerCheckpointRead();assert.equal(r.initialized,false);assert.equal(r.runKey,'');assert.equal(r.branchKey,'');assert.deepEqual(members(),[]);assert.equal(prefs().levelMargin,5);});
test('NG+ mode mismatch is quarantined until explicit new empty list, never inherits run/history',()=>{twoGoals();initialize();add();associated();const value=savedFields();ngplus=true;nativeReload(value,true);assert.equal(TravelerPlannerCheckpointRead().reason,'mode_boundary_requires_new_list');assert.equal(travelerManualSelectionActive,false);const oldRevision=travelerPlannerCheckpointRevision;assert.equal(begin(),'');assert.equal(travelerPlannerCheckpointRevision,oldRevision+1);assert.equal(TravelerPlannerCheckpointRead().runKey,'');assert.equal(TravelerPlannerCheckpointRead().branchKey,'');assert.equal(travelerPlannerCheckpointStops.length,0);assert.equal(travelerPlannerCheckpointNewGamePlus,true);});
test('loading a genuine NG+ checkpoint retains its own selected state',()=>{twoGoals();ngplus=true;initialize();add();associated('NG-user-run','NG-user-branch');const value=savedFields();add('q','b');nativeReload(value);assert.equal(TravelerPlannerCheckpointRead().success,true);assert.equal(TravelerPlannerCheckpointRead().runKey,'NG-user-run');assert.deepEqual(members(),[['quest:q','journal:a']]);});
test('full opaque native identities roundtrip source serializer unchanged',()=>{const q="STORY - Chapter 1 - Ciri's footsteps 78F7725E-43AE9EE2-361B119F-28DDF476",a='目标|left:right\nquote"',b='目标|left:right:right';catalogueQuest(q,[catalogueGoal(a),catalogueGoal(b)]);initialize();assert.equal(add(q,a),'');assert.equal(add(q,b),'');const value=savedFields();nativeReload(value);assert.deepEqual(members(),[['quest:'+q,'journal:'+a],['quest:'+q,'journal:'+b]]);});
test('serialization boundaries do not persist native refs/completion/browser GUI revision',()=>{twoGoals();initialize();add();const value=savedFields();assert.equal(Object.keys(value).length,8);assert.deepEqual(Object.keys(value.travelerPlannerCheckpointStops[0]).sort(),['objectiveId','questId']);assert.ok(!JSON.stringify(value).includes('completed'));assert.ok(!Object.keys(value).some(x=>/LoadSerial|Ready|World|Journal|GUI/.test(x)));});
test('rejected duplicate/stale native store edit leaves prior saved candidate untouched',()=>{twoGoals();initialize();add();const before=savedFields();assert.equal(add(),'duplicate_stop');assert.equal(TravelerManualSelectionRemove(...args(4,0,0),'quest:q','journal:a'),'stale_revision');assert.deepEqual(savedFields(),before);assert.ok(diagnostics.some(x=>x.includes('|stage=capture_add|')&&x.includes('|reason=store_rejected|')));});
test('postmutation capture failure never changes original success or claims disk durability',()=>{twoGoals();initialize();const before=savedFields();travelerPlannerCheckpointReady=false;assert.equal(add(),'');assert.equal(members().length,1);assert.deepEqual(savedFields(),before);assert.match(diagnostics.at(-1),/stage=capture_add.*reason=session_not_ready\|disk_durability=unverified/);});
test('stale loaded checkpoint revision/generation cannot change preferences or association',()=>{twoGoals();initialize();const serial=travelerPlannerCheckpointLoadSerial,rev=travelerPlannerCheckpointRevision,value=prefs();add();assert.equal(TravelerPlannerCheckpointSetPreferences(value,serial,rev,8),'stale_context');const snapshot=savedFields();nativeReload(snapshot);assert.equal(TravelerPlannerCheckpointAssociate('foreign','branch',serial,travelerPlannerCheckpointRevision,9),'stale_context');assert.equal(TravelerPlannerCheckpointRead().runKey,'');});
test('explicit preference value copy never copies selected membership/progress or aliases caller object',()=>{twoGoals();initialize();add();const value=prefs();value.levelMargin=9;value.respectLevels=false;value.informationScope=1;value.manualOrdering=true;assert.equal(setPrefs(value),'');value.levelMargin=44;assert.equal(prefs().levelMargin,9);const exposed=prefs();exposed.levelMargin=48;assert.equal(prefs().levelMargin,9);assert.deepEqual(members(),[['quest:q','journal:a']]);});
test('invalid preference bounds and threshold mode refuse without mutation',()=>{twoGoals();initialize();const before=savedFields();for(const patch of [{levelMargin:-1},{levelMargin:101},{fastTravelMode:3},{fastTravelMode:1,fastTravelThresholdMetres:0},{fastTravelThresholdMetres:1000001},{ordinaryTravelMode:4},{informationScope:2}]){assert.equal(setPrefs({...prefs(),...patch}),'invalid_preferences');assert.deepEqual(savedFields(),before);}assert.equal(setPrefs({...prefs(),fastTravelMode:1,fastTravelThresholdMetres:1000}),'');});
test('foreign mode transition blocks settings and association until explicit new list',()=>{twoGoals();initialize();add();const value=savedFields();ngplus=true;nativeReload(value);assert.equal(setPrefs(),'mode_boundary_requires_new_list');assert.equal(associated(),'mode_boundary_requires_new_list');assert.equal(travelerPlannerCheckpointStops.length,1);});
test('malformed or duplicate saved rows never activate or partially restore a selected list',()=>{twoGoals();initialize();add();const value=savedFields();for(const patch of [{travelerPlannerCheckpointSchema:99},{travelerPlannerCheckpointStops:[{questId:'bad',objectiveId:'journal:a'}]},{travelerPlannerCheckpointStops:Array.from({length:65},()=>({questId:'quest:q',objectiveId:'journal:a'}))},{travelerPlannerCheckpointStops:[{questId:'quest:q',objectiveId:'journal:a'},{questId:'quest:other',objectiveId:'journal:a'}]}]){const original=wsValue({...value,...patch});nativeReload(original);assert.equal(TravelerPlannerCheckpointRead().success,false);assert.equal(travelerManualSelectionActive,false);assert.deepEqual(savedFields(),original);}});
test('native session loss or GUI replacement rejects restore and capture',()=>{twoGoals();initialize();add();const before=savedFields();guiReadHook=()=>{theGame=null;};assert.equal(TravelerPlannerCheckpointApply(),'context_changed');assert.deepEqual(savedFields(),before);theGame=gameFixture;guiReadHook=null;gameFixture.GetGuiManager=()=>({});assert.equal(TravelerPlannerCheckpointCapture(90,false),'selection_not_current');assert.deepEqual(savedFields(),before);});
test('final native fact read starting another load cannot publish stale candidate',()=>{twoGoals();initialize();const before=savedFields();factReadHook=()=>{factReadHook=null;OnGameStarting(true);};assert.equal(add(),'');assert.deepEqual(savedFields(),before);assert.match(diagnostics.at(-1),/stage=capture_add.*reason=context_changed/);});
test('native fact read invalidating GUI selection cannot publish stale capture',()=>{twoGoals();initialize();const before=savedFields();factReadHook=()=>{factReadHook=null;OnWorldEnd();};assert.equal(add(),'');assert.deepEqual(savedFields(),before);assert.equal(travelerManualSelectionActive,false);assert.match(diagnostics.at(-1),/stage=capture_add.*reason=selection_changed/);});
test('final native identity reads reject replaced GUI world and journal before capture',()=>{for(const target of ['gui','world','journal']){reset();twoGoals();initialize();const before=savedFields();factReadHook=()=>{factReadHook=null;if(target==='gui')gameFixture.GetGuiManager=()=>({});if(target==='world')worldFixture={};if(target==='journal')gameFixture.GetJournalManager=()=>({});};assert.equal(add(),'');assert.deepEqual(savedFields(),before);assert.match(diagnostics.at(-1),/stage=capture_add.*reason=selection_changed/);}});
test('final capture native identity getter cannot bypass latest game or GUI CAS',()=>{for(const boundary of ['load','worldend']){reset();twoGoals();initialize();const before=savedFields();factReadHook=()=>{factReadHook=null;guiReadHook=()=>{guiReadHook=null;if(boundary==='load')OnGameStarting(true);else OnWorldEnd();};};assert.equal(add(),'');assert.deepEqual(savedFields(),before);assert.match(diagnostics.at(-1),/stage=capture_add.*reason=(selection_changed|context_changed)/);}});
test('native started fact lookup cannot mark a newer unfinished load ready',()=>{twoGoals();OnGameStarting(false);factReadHook=()=>{factReadHook=null;OnGameStarting(true);};OnGameStarted(false);assert.equal(travelerPlannerCheckpointReady,false);assert.equal(travelerPlannerCheckpointLoadSerial,2);assert.equal(TravelerPlannerCheckpointRead().success,false);assert.match(diagnostics.at(-1),/stage=started_rejected.*reason=context_changed/);});
test('game end hides readiness without clearing saved state, original events still called once',()=>{twoGoals();initialize();add();const value=savedFields();OnGameEnded();OnGameEnd();assert.equal(travelerManualSelectionActive,false);assert.equal(TravelerPlannerCheckpointRead().reason,'session_not_ready');assert.deepEqual(savedFields(),value);assert.equal(checkpointWrappedCalls.filter(x=>x[0]=='OnGameEnded').length,1);});
test('revision and load serial exhaustion fail closed without resetting counter or saved rows',()=>{twoGoals();initialize();add();travelerPlannerCheckpointRevision=2147483647;const before=savedFields();assert.equal(setPrefs(),'revision_exhausted');assert.equal(associated(),'revision_exhausted');assert.equal(add('q','b'),'');assert.deepEqual(savedFields(),before);travelerPlannerCheckpointLoadSerial=2147483647;OnGameStarting(true);OnGameStarted(true);assert.equal(travelerPlannerCheckpointReady,false);assert.equal(travelerPlannerCheckpointLoadSerial,2147483647);});
test('bounded structural diagnostics never print opaque association or native quest prose',()=>{twoGoals();initialize();add();associated('SECRET\n|run','SECRET branch');const receipts=diagnostics.filter(x=>x.startsWith('TRAVELER_CHECKPOINT|'));assert.ok(receipts.length>0);assert.ok(receipts.every(x=>x.length<400&&!/[\r\n]/.test(x)&&!x.includes('SECRET')&&x.includes('disk_durability=unverified')));});
if(failed)process.exit(1);console.log(passed+' actual checkpoint integration cases passed');
'''


def run(source):
    original=MANUAL.SOURCE.read_text()
    names=re.findall(r'@wrapMethod\(CR4GuiManager\)\s*function\s+(TravelerManual\w+|OnGameStart)\(',source)
    for name in names:original=re.sub(r'function\s+'+name+r'\(', 'function '+('stock_'+name if name=='OnGameStart' else 'wrapped_'+name)+'(',original)
    fields=re.findall(r'@addField\(CR4Game\)\s*private saved var (\w+)\s*:',source)
    with tempfile.TemporaryDirectory(prefix='traveler-checkpoint-') as directory:
        path=Path(directory)/'test.cjs'
        path.write_text(PREAMBLE+MANUAL.NATIVE.transpile(MANUAL.NATIVE.OWNER_SOURCE.read_text())+MANUAL.NATIVE.transpile(MANUAL.NATIVE.SOURCE.read_text())+MANUAL.transpile(original)+MANUAL.transpile(MANUAL.PROBE.read_text())+transpile(source)+'\nconst SAVED_FIELDS='+repr(fields)+';\n'+TESTS)
        return subprocess.run(['node',str(path)],capture_output=True,text=True,timeout=30)


def main():
    source=SOURCE.read_text()
    # Native WCC TOKEN_STATE is reserved even though JavaScript accepts it.
    assert not re.search(r'\bvar\s+[^;:]*\bstate\b\s*:|[,(]\s*state\s*:',source), "native reserved identifier: state"
    result=run(source);print(result.stdout,end='');print(result.stderr,end='')
    if result.returncode:return result.returncode
    assert not re.search(r'\b(?:SaveGame|FactsAdd|FactsSet|SetTrackedQuest|SaveUserSettings|SetVarValue|SetPosition|SetGameTime)\s*\(',source)
    if '--mutations' in sys.argv:
        mutations={
            'skip capture after accepted native add':('if (result == "") captureReason = TravelerPlannerCheckpointCapture(token, false);','if (result == "") captureReason = "";'),
            'ignore restored flag and clear checkpoint':('if (!restored) TravelerPlannerCheckpointResetOwned();','TravelerPlannerCheckpointResetOwned();'),
            'ignore new game boundary':('if (!restored) TravelerPlannerCheckpointResetOwned();',''),
            'skip exact saved objective duplicate':('if (stops[i].objectiveId == stops[j].objectiveId) return "duplicate_stop";','if (false) return "duplicate_stop";'),
            'forget mode boundary isolation':('travelerPlannerCheckpointSchema == 1 && travelerPlannerCheckpointNewGamePlus != currentNewGamePlus','false'),
            'accept stale association load':('loadSerial == travelerPlannerCheckpointLoadSerial && revision == travelerPlannerCheckpointRevision','revision == travelerPlannerCheckpointRevision'),
            'allow capture after load reentry':('if (!TravelerPlannerCheckpointCurrent(loadSerial, savedRevision)) return "context_changed";',''),
            'ignore final native capture identity':('if (!gui || !gui.TravelerPlannerCheckpointCaptureNativeCurrent(this, selectionEpoch, selectionRevision)) return "selection_changed";',''),
            'end readiness remains active':('travelerPlannerCheckpointReady = false;\n    wrappedMethod();','wrappedMethod();'),
        }
        for label,(before,after) in mutations.items():
            assert before in source,label;result=run(source.replace(before,after))
            assert result.returncode and ('FAIL ' in result.stdout or 'AssertionError' in result.stderr) and 'SyntaxError' not in result.stderr,label
        print(str(len(mutations))+' behavioral mutations rejected')
    print('Source SHA256 '+hashlib.sha256(source.encode()).hexdigest())
    return 0


if __name__=='__main__':raise SystemExit(main())

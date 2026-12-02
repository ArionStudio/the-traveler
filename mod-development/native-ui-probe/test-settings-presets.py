#!/usr/bin/env python3
"""Execute actual preset/storage/checkpoint methods at mocked engine boundaries.
No REDengine compile, disk persistence or native UI acceptance is implied.
"""
from pathlib import Path
import argparse, importlib.util, re, subprocess
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'source/planner_settings_presets.ws'

def check_native_array_receivers(source):
    # WCC rejects Size() on an array-returning call, although the JavaScript
    # lowering accepts it. This catches that observed syntax mismatch only;
    # it is not a substitute for native compilation.
    code=re.sub(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"', '', source, flags=re.S)
    if re.search(r'\)\s*\.\s*Size\s*\(', code):
        raise ValueError('WCC requires an array variable before Size()')

def body_end(source,start):
    end=start;depth=1
    while depth:
        depth+=(source[end]=='{')-(source[end]=='}');end+=1
    return end

def lower(source):
    # Execute the latent keyboard entry with the same context checks.
    entry=re.search(r'entry function Edit\(\) : void\s*\{',source)
    keyboard=''
    if entry:
        end=body_end(source,entry.end());keyboard='function NativeKeyboardEdit(parent){'+source[entry.end():end-1]+'}'
        for m in reversed(list(re.finditer(r'(?:statemachine class TravelerPresetTextInput extends CR4MenuBase|state (?:Idle|Editing) in TravelerPresetTextInput)\s*\{',source))):
            end=body_end(source,m.end());source=source[:m.start()]+source[end:]
        source=source.replace('new TravelerPresetTextInput in this','NativeKeyboardState()')
    # Value-type owner substitution follows the class annotation.
    for m in reversed(list(re.finditer(r'@addMethod\((CR4Game|CR4IngameMenu)\)\s*(?:function|event)\s+\w+[^\{]+\{',source))):
        end=body_end(source,m.end());source=source[:m.end()]+re.sub(r'\bthis\b','gameFixture' if m[1]=='CR4Game' else 'menuFixture',source[m.end():end])+source[end:]
    source+=keyboard
    # Native out-string references. Wrappers only marshal values, never decisions.
    for name,args in [('TravelerLibraryTake',['remaining','value']),('TravelerLibraryParseHead',['bank','revision','count']),('TravelerLibraryStorageDecode',['decoded'])]:
        m=re.search(r'function '+name+r'\([^\n]+\)\s*:\s*\w+\s*\{',source)
        if not m:continue
        end=body_end(source,m.end());body=source[m.end():end-1]
        for arg in args:body=re.sub(r'(?<!\.)\b'+arg+r'\b',arg+'.value',body)
        source=source[:m.end()]+body+source[end-1:]
    source=re.sub(r'(?<!function )TravelerLibraryTake\((\w+), (\d+), ([\w.]+)\)',r'take(\1, \2, v=>\1=v, v=>\3=v)',source)
    source=source.replace('TravelerLibraryParseHead(result.head, result.bank, result.revision, count)','parseHead(result.head,v=>result.bank=v,v=>result.revision=v,v=>count=v)')
    source=source.replace('TravelerLibraryStorageDecode(stored, decoded)','decode(stored,v=>decoded=v)')
    factories=[]
    def structure(m):
        fields=[]
        for d in re.finditer(r'(?:saved\s+)?var\s+([^:;]+)\s*:\s*(array<\w+>|\w+)\s*;',m[2]):
            default='[]' if d[2].startswith('array<') else {'int':'0','bool':'false','string':'""'}.get(d[2],d[2]+'()')
            fields.extend(n.strip()+':'+default for n in d[1].split(','))
        factories.append('function '+m[1]+'(){return {'+','.join(fields)+'};}');return ''
    source=re.sub(r'struct (\w+)\s*\{([^}]+)\}',structure,source)
    structs=set(re.findall(r'function (Traveler\w+)\(\)', '\n'.join(factories)))
    source=re.sub(r'//[^\n]*','',source)
    source=re.sub(r'@\w+\([^\n]+\)\s*','',source).replace('private saved var','var').replace('private var','var').replace('event ','function ')
    source=source.replace('(CInGameConfigWrapper)','').replace('(CR4Menu)','')
    def decl(m):
        kind=m[2];default='[]' if kind.startswith('array<') else {'int':'0','bool':'false','string':'""','SVirtualKeyboardConfig':'{}'}.get(kind,kind+'()' if kind in structs else 'null')
        return 'var '+','.join(n.strip()+'='+default for n in m[1].split(','))+';'
    source=re.sub(r'var ([\w, ]+)\s*:\s*(array<\w+>|\w+);',decl,source)
    source=re.sub(r'\b(?:out|optional)\s+','',source)
    source=re.sub(r':\s*\w+(?:<\w+>)?(?=[\s,)\{])','',source)
    source=source.replace('.Size()','.length').replace('.Clear()','.splice(0)').replace('.PushBack(','.pushValue(')
    # WS structs/arrays have copy semantics. Keep those boundaries in the fixture.
    source=re.sub(r'(snapshot|travelerPresetSnapshot|records|record|result\.preferences|travelerPlannerCheckpointPreferences) = ([\w.]+);',r'\1 = structuredClone(\2);',source)
    return '\n'.join(factories)+'\n'+source

def function(source,name):
    m=re.search(r'function '+name+r'\([^\n]+\)[^\{]*\{',source);end=body_end(source,m.end());return source[m.start():end]

def sources(presets):
    library=(ROOT/'source/planner_checkpoint_library.ws').read_text()
    codec='\n'.join(function(library,n) for n in ['TravelerLibraryUnsigned','TravelerLibraryPack','TravelerLibraryTake','TravelerLibraryStorageEncode','TravelerLibraryStorageDecode','TravelerLibraryHead','TravelerLibraryParseHead','TravelerLibraryKey'])
    shared=(ROOT/'source/planner_shared_preferences.ws').read_text().split('// This explicit diagnostic')[0]
    cp=(ROOT/'source/planner_checkpoint_state.ws').read_text().split('@addMethod(CR4GuiManager)')[0]
    parser=(ROOT/'source/planner_run_preferences_bridge.ws').read_text().split('@addField(CR4MapMenu)')[0]
    return lower(codec+'\n'+shared+'\n'+cp+'\n'+parser+'\n'+presets)

PRE=r'''
const assert=require('node:assert/strict');
Object.defineProperty(Array.prototype,'pushValue',{value:function(v){this.push(structuredClone(v));}});
const StrLen=s=>s.length,StrMid=(s,a,n)=>n===undefined?s.slice(a):s.slice(a,a+n),StrFindFirst=(s,q)=>s.indexOf(q),StrReplaceAll=(s,a,b)=>s.split(a).join(b),StrChar=n=>String.fromCharCode(n),IntToString=n=>String(n),StringToInt=(s,d)=>/^-?\d+$/.test(s)&&Number(s)>=-2147483648&&Number(s)<=2147483647?Number(s):d;
function take(s,max,setS,setV){const a={value:s},b={value:''},ok=TravelerLibraryTake(a,max,b);setS(a.value);setV(b.value);return ok;}
function parseHead(s,setB,setR,setC){const b={value:0},r={value:0},c={value:0},ok=TravelerLibraryParseHead(s,b,r,c);setB(b.value);setR(r.value);setC(c.value);return ok;}
function decode(s,setV){const v={value:''},ok=TravelerLibraryStorageDecode(s,v);setV(v.value);return ok;}
let theGame,gameFixture,menuFixture={},gui,cfg,currentMenu,values,writes,flushes,publications,readHook,writeHook,flushHook,storageHook,factHook,keyboards,theInput;
let passed=0;
function traveler_manual_selection_identity(q,o){return q.startsWith('quest:')&&o.startsWith('journal:');}
function FactsQuerySum(){if(factHook)factHook();return 0;}
function LogChannel(){}
function NativeKeyboardState(){return {Start(){keyboards.push(this);},Finish(){this.finished=true;}};}
function GetLocStringByKeyExt(s){return s;}
function GetMenuFlashValueStorage(){return {CreateTempFlashObject(){if(storageHook)storageHook();return {data:{},SetMemberFlashInt(k,v){this.data[k]=v;},SetMemberFlashString(k,v){this.data[k]=v;},SetMemberFlashBool(k,v){this.data[k]=v;},SetMemberFlashArray(k,v){this.data[k]=v.data;}};},CreateTempFlashArray(){return {data:[],PushBackFlashObject(v){this.data.push(v.data);}};},SetFlashObject(k,v){publications.push({event:k,...v.data});}};}
function reset(){
 values=new Map([['the_traveler_presets/head','1:0:0:0'],['the_traveler_presets/ready0','1:0:0:0']]);writes=[];flushes=0;publications=[];keyboards=[];readHook=writeHook=flushHook=storageHook=factHook=null;
 travelerPresetRequest=travelerPresetRead=0;travelerPresetActive=travelerPresetBusy=false;travelerPresetSnapshot=TravelerPresetSnapshot();
 travelerPlannerCheckpointSchema=1;travelerPlannerCheckpointRevision=4;travelerPlannerCheckpointLoadSerial=7;travelerPlannerCheckpointReady=true;travelerPlannerCheckpointModeBoundary=false;travelerPlannerCheckpointRunKey='explicit-run';travelerPlannerCheckpointBranchKey='explicit-branch';travelerPlannerCheckpointStops=[{questId:'quest:q',objectiveId:'journal:goal'}];travelerPlannerCheckpointManualInitialized=true;travelerPlannerCheckpointNewGamePlus=false;travelerPlannerCheckpointPreferences=traveler_planner_run_preferences_default();
 Object.assign(menuFixture,{TravelerPresetCurrent,TravelerPresetTextCurrent,TravelerPresetTextReceived});currentMenu=menuFixture;gui={GetRootMenu(){return currentMenu;}};
 cfg={GetGroupIdx(){return 0;},GetGroupsNum(){return 1;},GetRawConfigValueByStr(g,k){const v=values.get(g+'/'+k)||'';if(readHook)readHook(g,k);return v;},SetRawConfigValueByStr(g,k,v){writes.push([g,k,v]);values.set(g+'/'+k,v);if(writeHook)writeHook(g,k);}};
 gameFixture=theGame={GetGuiManager(){return gui;},GetInGameConfigWrapper(){return cfg;},SaveUserSettings(){flushes++;if(flushHook)flushHook();},TravelerPlannerCheckpointRead,TravelerPlannerCheckpointCurrent,TravelerPresetApplyRun};
 theInput={OpenVirtualKeyboard(){return 'Native name';}};
}
function read(id=travelerPresetRequest+1){OnPlannerPresetRead(id);return publications.at(-1);}
function commit(operation,id='',label='',request=travelerPresetRequest+1,confirmed=true){OnPlannerPresetCommit(request,travelerPresetRead,travelerPresetSnapshot.head,operation,id,label,confirmed);return publications.at(-1);}
function make(label='My preset'){read();const r=commit('save','',label);assert.equal(r.success,true);read();return publications.at(-1).rows.at(-1).id;}
function cp(){return structuredClone({schema:travelerPlannerCheckpointSchema,revision:travelerPlannerCheckpointRevision,run:travelerPlannerCheckpointRunKey,branch:travelerPlannerCheckpointBranchKey,stops:travelerPlannerCheckpointStops,initialized:travelerPlannerCheckpointManualInitialized,preferences:travelerPlannerCheckpointPreferences});}
function test(name,fn){reset();try{fn();passed++;console.log('PASS '+name);}catch(e){console.error('FAIL '+name);throw e;}}
'''
CASES=r'''
test('read is pure and captures only declared scopes, no implicit run source',()=>{const before=cp();const r=read();assert.equal(r.success,true);assert.equal(r.runSourcesAvailable,false);assert.deepEqual(r.rows,[]);assert.equal(r.currentRun,'1|5|0|0|0|1|1|1|0|0|0');assert.equal(TravelerPresetSharedValues(r.currentShared).length,12);assert.deepEqual(writes,[]);assert.equal(flushes,0);assert.deepEqual(cp(),before);});
test('main menu can save shared-only template without a loaded checkpoint',()=>{travelerPlannerCheckpointReady=false;const id=make();assert.equal(id,'preset:1');assert.equal(publications.at(-1).rows[0].run,'');const before=cp();commit('apply_run',id);assert.equal(publications.at(-1).success,false);assert.deepEqual(cp(),before);});
test('Unicode names roundtrip length-prefixed encoded storage without active mutation',()=>{const before=cp();const id=make('日本語 <&;=%C10 "');assert.equal(publications.at(-1).rows[0].label,'日本語 <&;=%C10 "');assert.deepEqual(cp(),before);assert.ok(writes.every(x=>x[0]==='the_traveler_presets'));assert.equal(publications.at(-1).durabilityVerified,false);assert.equal(id,'preset:1');});
test('new-run projection copies only run preferences and does not mutate template or profile',()=>{make();const record=structuredClone(travelerPresetSnapshot.records[0]),before=JSON.stringify([...values]);const projected=TravelerPresetNewRun(record);assert.equal(projected.valid,true);projected.preferences.levelMargin=99;assert.equal(TravelerPresetNewRun(record).preferences.levelMargin,5);assert.equal(JSON.stringify([...values]),before);assert.deepEqual(Object.keys(projected).sort(),['preferences','valid']);});
test('explicit run Apply copies independently and preserves membership/association/shared settings',()=>{const id=make();travelerPlannerCheckpointPreferences.levelMargin=22;travelerPlannerCheckpointRevision++;read();const before=cp(),profile=JSON.stringify([...values]);commit('apply_run',id);assert.equal(publications.at(-1).success,true);assert.equal(travelerPlannerCheckpointPreferences.levelMargin,5);assert.equal(travelerPlannerCheckpointRevision,before.revision+1);assert.deepEqual(travelerPlannerCheckpointStops,before.stops);assert.equal(travelerPlannerCheckpointRunKey,before.run);assert.equal(travelerPlannerCheckpointBranchKey,before.branch);assert.equal(JSON.stringify([...values]),profile);read();commit('delete',id);assert.equal(travelerPlannerCheckpointPreferences.levelMargin,5);});
test('applying manual preference cannot initialize or import itinerary',()=>{travelerPlannerCheckpointPreferences.manualOrdering=true;const id=make();travelerPlannerCheckpointSchema=0;travelerPlannerCheckpointRevision=0;travelerPlannerCheckpointRunKey=travelerPlannerCheckpointBranchKey='';travelerPlannerCheckpointStops=[];travelerPlannerCheckpointManualInitialized=false;read();commit('apply_run',id);assert.equal(publications.at(-1).success,true);assert.equal(travelerPlannerCheckpointPreferences.manualOrdering,true);assert.deepEqual(travelerPlannerCheckpointStops,[]);assert.equal(travelerPlannerCheckpointManualInitialized,false);assert.equal(travelerPlannerCheckpointRunKey,'');});
test('rename preserves identity, delete does not recycle IDs or alter applied values',()=>{const id=make();commit('rename',id,'Second name');read();assert.equal(publications.at(-1).rows[0].id,id);assert.equal(publications.at(-1).rows[0].label,'Second name');commit('delete',id);const next=make('Next');assert.equal(next,'preset:4');});
test('duplicate names reject rather than silently overwrite',()=>{make();const head=values.get('the_traveler_presets/head');commit('save','','My preset');assert.equal(publications.at(-1).reason,'duplicate_name');assert.equal(values.get('the_traveler_presets/head'),head);});
test('cancel, unconfirmed, replay and wrong IDs never write',()=>{const id=make(),before=writes.length;commit('delete',id,'',travelerPresetRequest+1,false);assert.equal(writes.length,before);OnPlannerPresetCancel(travelerPresetRequest);commit('delete',id);assert.equal(writes.length,before);read();commit('delete','preset:999');assert.equal(writes.length,before);const r=travelerPresetRequest;commit('save','','Replay',r);assert.equal(writes.length,before);});
test('stale head cannot rename or apply',()=>{const id=make();const before=cp(),n=writes.length;values.set('the_traveler_presets/head','1:0:99:0');commit('apply_run',id);assert.equal(writes.length,n);assert.deepEqual(cp(),before);assert.equal(publications.at(-1).reason,'stale_presets');});
test('load/revision changes after preview reject run Apply',()=>{for(const field of ['load','revision']){reset();const id=make();if(field==='load')travelerPlannerCheckpointLoadSerial++;else travelerPlannerCheckpointRevision++;const before=cp();commit('apply_run',id);assert.equal(publications.at(-1).reason,'stale_checkpoint');assert.deepEqual(cp(),before);}});
test('facts read cancellation cannot commit checkpoint values',()=>{const id=make();travelerPlannerCheckpointPreferences.levelMargin=20;read();const before=cp();factHook=()=>OnPlannerPresetCancel(travelerPresetRequest);commit('apply_run',id);assert.deepEqual(cp(),before);});
test('shared Apply preserves checkpoint and onboarding lifecycle',()=>{const id=make();values.set('the_traveler_shared/map_planner_enabled','false');values.set('the_traveler_shared/onboarding_completed','true');read();const before=cp(),n=writes.length;commit('apply_shared',id);assert.equal(publications.at(-1).success,true);assert.equal(values.get('the_traveler_shared/map_planner_enabled'),'true');assert.equal(values.get('the_traveler_shared/onboarding_completed'),'true');assert.deepEqual(cp(),before);assert.ok(writes.slice(n).every(x=>x[0]==='the_traveler_shared'&&x[1]!=='onboarding_completed'));});
test('stale shared scope preflight prevents every setter',()=>{const id=make();values.set('the_traveler_shared/spoiler_protection_enabled','false');const n=writes.length;commit('apply_shared',id);assert.equal(publications.at(-1).reason,'stale_shared_preferences');assert.equal(writes.length,n);});
test('partial shared write is uncertain, consumes authority and never rolls back or retries',()=>{const id=make();writeHook=(g,k)=>{if(g==='the_traveler_shared'&&k==='map_planner_enabled')values.set('the_traveler_shared/minimap_guidance_enabled','false');};commit('apply_shared',id);assert.equal(publications.at(-1).success,false);assert.equal(publications.at(-1).reason,'shared_write_uncertain');const n=writes.length;commit('apply_shared',id);assert.equal(writes.length,n);});
test('interrupted inactive bank never publishes a partial preset set',()=>{make();const head=values.get('the_traveler_presets/head');writeHook=(g,k)=>{if(k.startsWith('bank'))OnPlannerPresetCancel(travelerPresetRequest);};commit('save','','New');assert.equal(values.get('the_traveler_presets/head'),head);writeHook=null;read();assert.equal(publications.at(-1).rows.length,1);});
test('corrupt stored row fails closed without defaults or repairs',()=>{make();const b=travelerPresetSnapshot.bank;values.set('the_traveler_presets/bank'+b+'_0','v1:broken');const n=writes.length;read();assert.equal(publications.at(-1).success,false);assert.equal(writes.length,n);});
test('template survives independent older checkpoint field restoration in source fixture',()=>{const before=cp(),id=make();travelerPlannerCheckpointPreferences=before.preferences;travelerPlannerCheckpointRevision=before.revision;travelerPlannerCheckpointLoadSerial++;read();assert.equal(publications.at(-1).rows[0].id,id);});
test('controller text changes a draft only and late cancel rejects it',()=>{read();OnPlannerPresetEdit(2,1,travelerPresetSnapshot.head,'');assert.equal(keyboards.length,1);NativeKeyboardEdit(keyboards[0]);assert.equal(publications.at(-1).text,'Native name');assert.deepEqual(writes,[]);OnPlannerPresetEdit(3,1,travelerPresetSnapshot.head,'');OnPlannerPresetCancel(3);const n=publications.length;NativeKeyboardEdit(keyboards[1]);assert.equal(publications.length,n);});
test('serialization callback cancellation cannot publish read authority',()=>{storageHook=()=>OnPlannerPresetCancel(travelerPresetRequest);read();assert.equal(publications.length,0);assert.equal(travelerPresetRead,0);});
test('successful shared Apply consumes its read even when all values were already equal',()=>{for(let i=0;i<12;i++){const k=TravelerSharedPreferenceKeyAt(i);values.set('the_traveler_shared/'+k,TravelerSharedPreferenceDefault(k));}const id=make();commit('apply_shared',id);assert.equal(publications.at(-1).success,true);assert.equal(travelerPresetRead,0);const n=flushes;commit('apply_shared',id);assert.equal(flushes,n);});
test('shared snapshot read detects a mixed native revision',()=>{let once=true;readHook=(g,k)=>{if(once&&g==='the_traveler_shared'&&k==='minimap_guidance_enabled'){once=false;values.set('the_traveler_shared/map_planner_enabled','false');}};read();assert.equal(publications.at(-1).reason,'shared_preferences_changed');assert.equal(travelerPresetRead,0);assert.deepEqual(writes,[]);});
test('checkpoint load after pure commit cannot be reported as matching target readback',()=>{const id=make();const revision=travelerPlannerCheckpointRevision;let changed=false;readHook=()=>{if(!changed&&travelerPlannerCheckpointRevision>revision){changed=true;travelerPlannerCheckpointLoadSerial++;}};commit('apply_run',id);assert.equal(publications.at(-1).applied,true);assert.equal(publications.at(-1).success,false);assert.equal(publications.at(-1).reason,'applied_readback_uncertain');});
test('menu loss in final head getter cannot publish inactive bank',()=>{make();const head=values.get('the_traveler_presets/head'),n=publications.length;let heads=0;readHook=(g,k)=>{if(g==='the_traveler_presets'&&k==='head'&&++heads===3)currentMenu=null;};commit('save','','Second');assert.equal(heads,3,'exercise final head getter');assert.equal(values.get('the_traveler_presets/head'),head);assert.equal(publications.length,n);assert.equal(travelerPresetRead,0);});
test('config replacement in final head getter cannot publish through old wrapper',()=>{make();const head=values.get('the_traveler_presets/head'),n=writes.length;let heads=0;readHook=(g,k)=>{if(g==='the_traveler_presets'&&k==='head'&&++heads===3)theGame.GetInGameConfigWrapper=()=>({});};commit('save','','Second');assert.equal(heads,3,'exercise final head getter');assert.equal(values.get('the_traveler_presets/head'),head);assert.ok(!writes.slice(n).some(x=>x[1]==='head'));});
console.log(passed+' actual preset WS cases passed; native compile/durability not simulated');
'''

def run(source):return subprocess.run(['node','-e',PRE+sources(source)+CASES],capture_output=True,text=True,timeout=30)
def main():
    p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');a=p.parse_args();source=SOURCE.read_text()
    check_native_array_receivers(source)
    try:check_native_array_receivers('if (TravelerPresetSharedValues(stored).Size() != 12) return;')
    except ValueError:pass
    else:raise AssertionError('WCC-rejected temporary array receiver accepted')
    print('PASS observed native array receiver restriction; rejected original WCC failure')
    r=run(source);print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
    if a.mutations:
        edits=[('run revision fence','if (!TravelerPlannerCheckpointCurrent(load, revision))','if (false)'),('read consumption','snapshot = travelerPresetSnapshot; travelerPresetRead = 0;','snapshot = travelerPresetSnapshot;'),('shared preflight','if (actual != snapshot.storedShared[i]) return "stale_shared_preferences";',''),('new-run scope','return traveler_planner_preferences_parse(record.run);','return traveler_planner_preferences_parse(record.shared);'),('duplicate name',' || records[j].label == records[i].label',''),('save mutates checkpoint','applied = reason == "";','travelerPlannerCheckpointRunKey = "implicit"; applied = reason == "";')]
        edits.append(('final publish owner/config fence','if (!TravelerPresetCurrent(requestId, game, config) || actual != snapshot.head) return "stale_presets_uncertain";','if (!TravelerPresetIntent(requestId, game) || actual != snapshot.head) return "stale_presets_uncertain";'))
        for label,before,after in edits:
            assert before in source,label;r=run(source.replace(before,after));assert r.returncode and 'FAIL ' in r.stderr and 'SyntaxError' not in r.stderr,label;print('PASS mutation '+label)
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Execute native library code with explicit config/save/menu boundaries."""
from pathlib import Path
import re,subprocess,tempfile,argparse
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'source/planner_checkpoint_library.ws'

def lower(source):
    # Execute the actual latent entry body through a mocked native keyboard.
    entry=re.search(r'entry function Edit\(\) : void\s*\{',source)
    if entry:
        start=entry.end();end=start;depth=1
        while depth:
            depth+=(source[end]=='{')-(source[end]=='}');end+=1
        body=source[start:end-1].replace("GotoState('Idle');",'')
        for match in reversed(list(re.finditer(r'(?:statemachine class TravelerLibraryTextInput extends CR4MenuBase|state (?:Idle|Editing) in TravelerLibraryTextInput)\s*\{',source))):
            begin=match.start();finish=match.end();depth=1
            while depth:
                depth+=(source[finish]=='{')-(source[finish]=='}');finish+=1
            source=source[:begin]+source[finish:]
        source=source.replace('keyboard = new TravelerLibraryTextInput in this;', 'keyboard = NativeKeyboardState();')
        source=source.replace('var keyboardConfig : SVirtualKeyboardConfig;', 'var keyboardConfig = NativeKeyboardConfig();')
        source+='\nfunction NativeKeyboardEdit(parent) {'+body+'}\n'
    # Explicit out-string lowering preserves the actual native parser algorithm.
    source=source.replace('TravelerLibraryTake(text,','TravelerLibraryTakeField(textRef,')
    source=source.replace('function TravelerLibraryRecordParse(text : string, out record : TravelerLibraryRecord) : bool\n{','function TravelerLibraryRecordParse(text : string, out record : TravelerLibraryRecord) : bool\n{\nvar textRef=refOf(text);')
    source=source.replace('|| text != "") return false;','|| textRef.value != "") return false;')
    source=re.sub(r'TravelerLibraryTakeField\(textRef, (\d+), record\.(\w+)\)',r'TravelerLibraryTakeField(textRef, \1, record, "\2")',source)
    source=source.replace('TravelerLibraryParseHead(result.head, result.bank, result.revision, count)','TravelerLibraryHeadInto(result.head,result,countRef)')
    source=source.replace('var i, j, count, groupIndex, groupCount, bytes : int;', 'var i, j, count, groupIndex, groupCount, bytes : int; var countRef={value:0};')
    source=source.replace('for (i = 0; i < count; i += 1)','for (i = 0; i < countRef.value; i += 1)')
    source=source.replace('TravelerLibraryStorageDecode(stored, decoded)','TravelerLibraryDecodeInto(stored,decodedRef)')
    source=source.replace('var stored, decoded, currentHead : string;','var stored, decoded, currentHead : string; var decodedRef={value:""};')
    source=source.replace('TravelerLibraryRecordParse(decoded, row)','TravelerLibraryRecordParse(decodedRef.value, row)')
    # Convert only these imported out arguments into references within their body.
    for name,args in [('TravelerLibraryTake',['remaining','value']),('TravelerLibraryParseHead',['bank','revision','count']),('TravelerLibraryStorageDecode',['decoded'])]:
        match=re.search(r'function '+name+r'\([^\n]+\)\s*:\s*\w+\s*\{',source);start=match.end();end=start;depth=1
        while depth:
            depth+=(source[end]=='{')-(source[end]=='}');end+=1
        body=source[start:end-1]
        for arg in args:body=re.sub(r'(?<!\.)\b'+arg+r'\b',arg+'.value',body)
        source=source[:start]+body+source[end-1:]
    source=re.sub(r'struct \w+\s*\{[^}]+\}','',source)
    source=re.sub(r'//[^\n]*','',source)
    source=re.sub(r'@\w+\([^\n]+\)\s*','',source).replace('private var','var').replace('event ','function ')
    source=source.replace('(CInGameConfigWrapper)','').replace('(CR4Menu)','').replace('this','menuFixture')
    source=re.sub(r'var ([\w, ]+)\s*:\s*array<\w+>;',lambda m:'var '+','.join(v.strip()+'=[]'for v in m[1].split(','))+';',source)
    source=re.sub(r'var ([\w, ]+)\s*:\s*(int|bool|string);',lambda m:'var '+','.join(v.strip()+'='+dict(int='0',bool='false',string='""')[m[2]]for v in m[1].split(','))+';',source)
    source=re.sub(r'var ([\w, ]+)\s*:\s*(TravelerLibrarySnapshot|TravelerLibraryRecord|SSavegameInfo);',lambda m:'var '+','.join(v.strip()+'='+dict(TravelerLibrarySnapshot='newSnapshot()',TravelerLibraryRecord='newRecord()',SSavegameInfo='{}')[m[2]]for v in m[1].split(','))+';',source)
    source=re.sub(r'var ([\w, ]+)\s*:\s*\w+;',r'var \1;',source)
    source=re.sub(r'\b(?:out|optional)\s+','',source)
    source=re.sub(r':\s*\w+(?:<\w+>)?(?=[\s,)\{])','',source)
    source=source.replace('.Size()','.length').replace('.PushBack(','.pushValue(')
    source=source.replace('records = snapshot.records;','records = structuredClone(snapshot.records);')
    return source

PRE=r'''
const assert=require('node:assert/strict');
Object.defineProperty(Array.prototype,'pushValue',{value:function(v){this.push(structuredClone(v));}});
const StrLen=s=>s.length,StrMid=(s,a,n)=>n===undefined?s.slice(a):s.slice(a,a+n),StrFindFirst=(s,q)=>s.indexOf(q),StrReplaceAll=(s,a,b)=>s.split(a).join(b),StrChar=n=>String.fromCharCode(n),IntToString=n=>String(n),StringToInt=(s,d)=>/^-?\d+$/.test(s)&&Number(s)>=-2147483648&&Number(s)<=2147483647?Number(s):d;
const SGT_Manual=1,SGT_AutoSave=2,SGT_QuickSave=3,SGT_CheckPoint=4,SGT_ForcedCheckPoint=5;
const refOf=value=>({value});
const newRecord=()=>Object.fromEntries(['filename','saveType','slot','displayName','runName','branchName','title','note'].map(k=>[k,'']));
const newSnapshot=()=>({success:false,reason:'',head:'',bank:0,revision:0,records:[],saves:[],displays:[]});
function TravelerLibraryTakeField(ref,max,row,key){const value={value:''};const ok=TravelerLibraryTake(ref,max,value);if(ok)row[key]=value.value;return ok;}
function TravelerLibraryHeadInto(s,row,count){const b={value:0},r={value:0};const ok=TravelerLibraryParseHead(s,b,r,count);row.bank=b.value;row.revision=r.value;return ok;}
function TravelerLibraryDecodeInto(s,decoded){return TravelerLibraryStorageDecode(s,decoded);}
let theGame,cfg,gui,menuFixture={},currentMenu,values,saves,displays,writes,flushes,publications,readHook,writeHook,flushHook,listHook,displayHook,storageHook,passed=0;
let m_flashValueStorage,theInput,keyboards,keyboardText,keyboardHook;
const libraryDiagnostics=[];function LogChannel(channel,line){libraryDiagnostics.push(line);}
function NativeKeyboardState(){return {finished:false,Finish(){this.finished=true;},Start(){keyboards.push(this);}};}
function NativeKeyboardConfig(){return {titleStr:'',defaultStr:''};}
function GetLocStringByKeyExt(s){return s;}
function completeKeyboard(){NativeKeyboardEdit(keyboards.at(-1));}
function GetMenuFlashValueStorage(){return m_flashValueStorage;}
function reset(){values=new Map([['head','1:0:0:0'],['ready0','1:0:0:0']]);saves=[{filename:'Manual.1.sav',slotType:1,slotIndex:-1,comboStatus:0},{filename:'Manual.2.sav',slotType:1,slotIndex:-1,comboStatus:0}];displays=new Map(saves.map((s,i)=>[s.filename,'Level '+(i+1)]));writes=[];flushes=0;publications=[];readHook=writeHook=flushHook=listHook=displayHook=storageHook=null;
 travelerLibraryRequest=travelerLibraryReadRequest=0;travelerLibraryActive=travelerLibraryExecuting=travelerLibraryReadReady=false;travelerLibraryReadHead='';travelerLibraryReadSnapshot=newSnapshot();
 keyboards=[];keyboardText='日本語 multiline\n';keyboardHook=null;theInput={OpenVirtualKeyboard(){if(keyboardHook)keyboardHook();return keyboardText;}};Object.assign(menuFixture,{TravelerLibraryTextCurrent,TravelerLibraryTextReceived});
 currentMenu=menuFixture;gui={GetRootMenu(){return currentMenu;}};
 cfg={GetGroupIdx(){return 0;},GetGroupsNum(){return 1;},GetRawConfigValueByStr(g,k){const v=values.get(k)||'';if(readHook)readHook(k);return v;},SetRawConfigValueByStr(g,k,v){writes.push([g,k,v]);values.set(k,v);if(writeHook)writeHook(k);}};
 theGame={GetGuiManager(){return gui;},GetInGameConfigWrapper(){return cfg;},ListSavedGames(out){out.splice(0,out.length,...structuredClone(saves));if(listHook)listHook();return true;},GetDisplayNameForSavedGame(info){const v=displays.get(info.filename)||'';if(displayHook)displayHook();return v;},SaveUserSettings(){flushes++;if(flushHook)flushHook();}};
 m_flashValueStorage={CreateTempFlashObject(){if(storageHook)storageHook();return {data:{},SetMemberFlashInt(k,v){this.data[k]=v;},SetMemberFlashString(k,v){this.data[k]=v;},SetMemberFlashBool(k,v){this.data[k]=v;},SetMemberFlashArray(k,v){this.data[k]=v.data;}};},CreateTempFlashArray(){return {data:[],PushBackFlashObject(v){this.data.push(v.data);}};},SetFlashObject(k,v){publications.push(v.data);}};
}
function record(index=0,runName='My run',branchName='Chosen branch',title='Before choice',note='日本語\nNotes %c10%|:;=\\"'){return {filename:saves[index].filename,saveType:'manual',slot:'-1',displayName:displays.get(saves[index].filename),runName,branchName,title,note};}
function read(token=1){OnPlannerLibraryRead(token);return publications.at(-1);}
function apply(row=record(),token=2,readToken=1,head=travelerLibraryReadHead,index=0,unassign=false,replace=false){OnPlannerLibraryApply(token,readToken,head,index,TravelerLibraryRecordPack(row),unassign,replace);return publications.at(-1);}
function test(name,fn){reset();try{fn();passed++;}catch(e){console.error('FAIL',name);throw e;}}
'''
CASES=r'''
test('late config getter menu loss rejects ownership before any effect',()=>{travelerLibraryActive=true;travelerLibraryRequest=1;const game=theGame;let n=0;game.GetInGameConfigWrapper=()=>{if(++n===2)currentMenu={GetSubMenu(){return null;}};return cfg;};assert.equal(TravelerLibraryCurrent(1,game,cfg),false);assert.equal(writes.length,0);assert.equal(publications.length,0);});
test('bounded native diagnostics never include save names or user text',()=>{libraryDiagnostics.length=0;read();apply(record(0,'Secret run','Secret branch','Secret title','Secret note'));assert.equal(libraryDiagnostics.length,2);for(const line of libraryDiagnostics){assert.ok(line.startsWith('TRAVELER_LIBRARY|stage=published|request='));assert.ok(!/Manual\.|Secret|Level/.test(line));assert.ok(line.includes('|revision='));}});
test('native main-menu enumeration needs no player and leaves save bytes/progress alone',()=>{const d=read();assert.equal(d.success,true);assert.equal(d.rows.length,2);assert.equal(d.rows[0].associationAssigned,false);assert.equal(d.historyAvailable,false);assert.equal(d.byteIdentityVerified,false);assert.equal(d.durabilityVerified,false);assert.deepEqual(writes,[]);assert.equal(flushes,0);});
test('unregistered/missing/corrupt config is unavailable, never fake empty',()=>{for(const mode of ['group','head','ready']){reset();if(mode==='group')cfg.GetGroupIdx=()=>-1;else values.delete(mode==='head'?'head':'ready0');const d=read();assert.equal(d.success,false);assert.equal(d.rows.length,0);assert.equal(writes.length,0);}});
test('explicit associate persists Unicode notes in separate config with exact readback',()=>{const native=structuredClone(saves);read();const expected=record();const d=apply(expected);assert.equal(d.success,true);assert.equal(d.applied,true);assert.equal(d.rows[0].note,expected.note);assert.equal(d.rows[0].runName,'My run');assert.equal(d.rows[1].associationAssigned,false);assert.equal(values.get('head'),'1:1:1:1');assert.equal(flushes,2);assert.deepEqual(saves,native);assert.ok(writes.every(w=>w[0]==='the_traveler_library'));assert.ok(!values.get('bank1_0').includes('\n'));assert.equal(d.durabilityVerified,false);});
test('load/open never silently attaches saved labels to unrelated save',()=>{read();apply();read(3);assert.equal(publications.at(-1).rows[1].runName,'');assert.equal(writes.filter(w=>w[1]==='head').length,1);});
test('changed observed metadata remains Unassigned and old note stays detached',()=>{read();apply();displays.set(saves[0].filename,'Overwritten Level');const d=read(3);assert.equal(d.rows[0].associationAssigned,false);assert.equal(d.rows[0].note,'');assert.equal(d.rows[0].metadataMismatch,true);assert.equal(d.detached[0].note,record().note);assert.equal(d.detached[0].runName,'My run');});
test('replacement explicit consent, and clear association separate consent',()=>{read();apply();displays.set(saves[0].filename,'New save');read(3);apply(record(),4,3);assert.equal(publications.at(-1).reason,'replacement_confirmation_required');read(5);apply(record(),6,5,travelerLibraryReadHead,0,false,true);assert.equal(publications.at(-1).success,true);read(7);apply(record(0,'',''),8,7);assert.equal(publications.at(-1).reason,'unassign_confirmation_required');read(9);apply(record(0,'',''),10,9,travelerLibraryReadHead,0,true);assert.equal(publications.at(-1).rows[0].associationAssigned,false);});
test('stale/cancelled/duplicate Apply has zero extra writes',()=>{read();OnPlannerLibraryCancel(1);apply();assert.equal(writes.length,0);reset();read();apply();const count=writes.length;apply(record(),2);apply(record(),3);assert.equal(writes.length,count);});
test('registry native getter newer-read cannot be overwritten',()=>{read();readHook=k=>{if(k==='head'){readHook=null;read(3);}};apply();assert.equal(writes.length,0);assert.equal(travelerLibraryReadRequest,3);assert.equal(publications.at(-1).requestId,3);});
test('same-token setter reentry cannot replay write',()=>{read();writeHook=()=>{writeHook=null;apply();};apply();assert.equal(writes.filter(w=>w[1]==='head').length,1);assert.equal(flushes,2);});
test('interrupt staging leaves published bank untouched, consumed authority no replay',()=>{read();writeHook=()=>{currentMenu=null;};apply();assert.equal(values.get('head'),'1:0:0:0');assert.equal(flushes,0);const count=writes.length;currentMenu=menuFixture;apply(record(),3);assert.equal(writes.length,count);});
test('inactive bank readback/flush failure cannot publish head',()=>{for(const mode of ['row','flush']){reset();read();if(mode==='row')writeHook=k=>{if(k==='bank1_0')values.set(k,'corrupt');};else flushHook=()=>values.set('bank1_0','corrupt');apply();assert.equal(values.get('head'),'1:0:0:0');assert.equal(publications.at(-1).success,false);}});
test('changed save while staging prevents association head commit',()=>{read();flushHook=()=>displays.set(saves[0].filename,'Changed during flush');apply();assert.equal(values.get('head'),'1:0:0:0');assert.equal(publications.at(-1).success,false);});
test('reordered/duplicated/missing save identities fail closed',()=>{read();saves.reverse();apply();assert.equal(writes.length,0);reset();saves.push({...saves[0]});assert.equal(read().success,false);reset();const prior=record();saves=[];read();apply(prior);assert.equal(writes.length,0);});
test('read bound native metadata and registry count enforced',()=>{saves=Array.from({length:513},(_,i)=>({filename:'f'+i,slotType:1,slotIndex:i,comboStatus:0}));assert.equal(read().reason,'native_saves_over_limit');reset();values.set('head','1:0:1:65');values.set('ready0','1:0:1:65');assert.equal(read().success,false);});
test('all eight length-prefixed fields require exact bounds and canonical prefix',()=>{const r=record();const packed=TravelerLibraryRecordPack(r);const out=newRecord();assert.equal(TravelerLibraryRecordParse(packed,out),true);assert.deepEqual(out,r);for(const bad of ['0'+packed,packed+'tail',packed.replace('12:','012:'),'x:bad'])assert.equal(TravelerLibraryRecordParse(bad,newRecord()),false);r.runName='x'.repeat(97);read();apply(r);assert.equal(writes.length,0);});
test('literal percent tokens/control units/quotes roundtrip without INI control injection',()=>{const input=Array.from({length:32},(_,i)=>String.fromCharCode(i)).join('')+'%p%%c0%\\";=[]😀';const encoded=TravelerLibraryStorageEncode(input),out={value:''};assert.equal(TravelerLibraryStorageDecode(encoded,out),true);assert.equal(out.value,input);assert.equal(/[\x00-\x1f]/.test(encoded),false);assert.equal(TravelerLibraryStorageDecode('v1:%unknown%',{value:''}),false);});
test('serialization reentry rejects old result/read authority',()=>{storageHook=()=>{storageHook=null;read(2);};read();assert.equal(publications.length,1);assert.equal(publications[0].requestId,2);assert.equal(travelerLibraryReadRequest,2);});
test('foreign Game/menu/config can neither read nor write',()=>{currentMenu={GetSubMenu(){return null;}};read();assert.equal(publications.length,0);reset();read();const old=theGame;readHook=()=>{theGame={};};apply();assert.equal(writes.length,0);assert.equal(publications.length,1);theGame=old;});
test('single row readback mismatch must reject even when later flush matches',()=>{read();const raw=cfg.GetRawConfigValueByStr;let reads=0;cfg.GetRawConfigValueByStr=function(g,k){const v=raw(g,k);return k==='bank1_0'&&++reads===1?'wrong':v;};apply();assert.equal(values.get('head'),'1:0:0:0');assert.equal(publications.at(-1).success,false);});
test('external head change after staging blocks old commit',()=>{read();flushHook=()=>{flushHook=null;values.set('head','1:0:9:0');values.set('ready0','1:0:9:0');};apply();assert.equal(values.get('head'),'1:0:9:0');assert.equal(publications.at(-1).success,false);});
test('native Unicode keyboard draft is explicit and never writes until Apply',()=>{read();OnPlannerLibraryEdit(2,1,travelerLibraryReadHead,'note','Draft');assert.equal(keyboards.length,1);completeKeyboard();assert.equal(publications.at(-1).kind,'text');assert.equal(publications.at(-1).text,'日本語 multiline\n');assert.equal(writes.length,0);assert.equal(travelerLibraryReadReady,true);});
test('keyboard cancelled/newer-read/replaced-input discards stale delivery',()=>{for(const mode of ['cancel','newer','input']){reset();read();OnPlannerLibraryEdit(2,1,travelerLibraryReadHead,'note','');keyboardHook=()=>{if(mode==='cancel')OnPlannerLibraryCancel(2);if(mode==='newer')read(3);if(mode==='input')theInput={};};const count=publications.length;completeKeyboard();assert.equal(publications.length,count+(mode==='newer'?1:0));assert.equal(writes.length,0);}});
test('forget explicit metadata leaves manual disk save and all other rows untouched',()=>{read();apply();const before=structuredClone(saves);read(3);OnPlannerLibraryForget(4,3,travelerLibraryReadHead,saves[0].filename,false);assert.equal(values.get('head'),'1:1:1:1');OnPlannerLibraryForget(4,3,travelerLibraryReadHead,saves[0].filename,true);assert.equal(publications.at(-1).success,true);assert.equal(publications.at(-1).rows[0].associationAssigned,false);assert.deepEqual(saves,before);assert.equal(values.get('head'),'1:0:2:0');});
test('unknown native save kind and noncanonical stored slot cannot gain association',()=>{saves[0].slotType=99;read();const r=record();r.saveType='native_unknown';apply(r);assert.equal(writes.length,0);const bad=record();bad.slot='01';assert.equal(TravelerLibraryRecordParse(TravelerLibraryRecordPack(bad),newRecord()),false);});
test('capacity64 and aggregate encoded text budget block writes before staging',()=>{read();const snapshot=travelerLibraryReadSnapshot;const records=Array.from({length:65},(_,i)=>({...record(),filename:'f'+i}));assert.equal(TravelerLibraryWrite(1,theGame,cfg,snapshot,records),'registry_full');assert.equal(writes.length,0);const heavy=records.slice(0,64).map(r=>({...r,note:'\n'.repeat(2048)}));assert.equal(TravelerLibraryWrite(1,theGame,cfg,snapshot,heavy),'registry_text_over_limit');assert.equal(writes.length,0);});
test('last CAS observation cannot be invalidated by a later native GUI getter',()=>{read();let heads=0,armed=false;const raw=cfg.GetRawConfigValueByStr,guiRead=theGame.GetGuiManager;cfg.GetRawConfigValueByStr=function(g,k){const value=raw(g,k);if(k==='head'&&++heads===5)armed=true;return value;};theGame.GetGuiManager=function(){if(armed){armed=false;values.set('head','1:0:99:0');values.set('ready0','1:0:99:0');}return guiRead();};apply();assert.ok(!writes.some(w=>w[1]==='head'&&w[2]==='1:1:1:1') || values.get('head')==='1:0:99:0');assert.notEqual(publications.at(-1).applied,true);});
console.log(passed+' actual native library cases passed');
'''
def run(source):
    with tempfile.TemporaryDirectory(prefix='traveler-library-')as d:
        path=Path(d)/'test.cjs';path.write_text(PRE+lower(source)+CASES);return subprocess.run(['node',str(path)],capture_output=True,text=True,timeout=30)
def main():
    p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');a=p.parse_args();s=SOURCE.read_text();r=run(s);print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
    if a.mutations:
        mutations={'native saves unbounded':('result.saves.Size() > 512','false'),'unassign ignored':('&& !unassignConfirmed','&& false'),'metadata mismatch accepted':('&& !replaceConfirmed','&& false'),'save final check removed':('if (!TravelerLibrarySavesCurrent(requestId, game, config, snapshot)) return "save_metadata_changed_uncertain";',''),'false durability':('SetMemberFlashBool("durabilityVerified", false)','SetMemberFlashBool("durabilityVerified", true)'),'readback bypass':('actual != value','false'),'head CAS bypass':('actual != snapshot.head','false'),'native getter after final CAS':('if (!TravelerLibraryIntent(requestId, game) || actual != snapshot.head) return \"stale_registry_uncertain\";', 'if (!TravelerLibraryCurrent(requestId, game, config) || actual != snapshot.head) return \"stale_registry_uncertain\";')}
        mutations['late menu chain observation missing']=('    // Re-observe the menu chain after config/GUI native reads.\n    if (menu != this || depth >= 8) return false;\n    menu = gui.GetRootMenu();\n    for (depth = 0; depth < 8 && menu; depth += 1) { if (menu == this) break; menu = (CR4Menu)menu.GetSubMenu(); }\n', '')
        for name,(before,after)in mutations.items():
            assert before in s,name;r=run(s.replace(before,after));assert r.returncode and 'FAIL' in r.stderr and 'SyntaxError'not in r.stderr,(name,r.stderr);print('PASS mutant',name)
if __name__=='__main__':main()

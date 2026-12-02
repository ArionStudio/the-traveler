#!/usr/bin/env python3
"""Execute private native identity/plan integration through actual checkpoint,
Library bank/CAS, serialization and manual store code. Native linkage/disk UI
remain separate. Lowering emulates WS value/out boundaries only.
"""
from pathlib import Path
import importlib.util,re,subprocess,tempfile,sys
ROOT=Path(__file__).resolve().parent;HERE=ROOT/'candidates/branch-working-plans-v1';BASE=Path('/tmp/witcher-audit/route-library-identities-20261009-v2/source')
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
C=load('branch_checkpoint',ROOT/'test-checkpoint-state.py');D=load('branch_deferred',ROOT/'test-deferred-checkpoint.py');L=load('branch_library',ROOT/'test-library-identities.py');G=load('branch_generator',HERE/'generate-integration.py')
def transform_body(source,name,fn):
 m=re.search(r'function '+name+r'\(',source);a=source.index('{',m.end());b=a+1;depth=1
 while depth:depth+=(source[b]=='{')-(source[b]=='}');b+=1
 return source[:a]+fn(source[a:b])+source[b:]
def lower(source):
 # Out parameters in the length-prefix codec are references to exact UTF16
 # strings/integers/arrays. Execute the actual parser bodies without shortcuts.
 for name in ['TravelerBranchPlanParse','TravelerBranchPlansParse']:
  def parse_body(body,name=name):
   body=body.replace("var field : string;", "").replace("var i, count, number : int;", "var i : int;").replace("var i, j, count : int;", "var i, j : int;")
   body=body.replace('{','{\nvar textRef=refOf(text),fieldRef=refOf(""),countRef=refOf(0),numberRef=refOf(0);',1)
   body=re.sub(r'TravelerLibraryTake\(text, (\d+), (\w+)\.(\w+)\)',r'TravelerLibraryTakeField(textRef, \1, \2, "\3")',body)
   body=re.sub(r'TravelerLibraryTake\(text, (\d+), field\)',r'TravelerLibraryTake(textRef, \1, fieldRef)',body)
   body=re.sub(r'TravelerBranchPlanTakeInt\(text, (\d+), (\w+)\.(\w+)\)',r'BranchIntInto(textRef, \1, \2, "\3")',body)
   body=re.sub(r'TravelerBranchPlanTakeInt\(text, (\d+), (count|number)\)',r'TravelerBranchPlanTakeInt(textRef, \1, \2Ref)',body)
   body=re.sub(r'(?<![\w.])field\b','fieldRef.value',body)
   body=re.sub(r'(?<![\w.])count\b','countRef.value',body);body=re.sub(r'(?<![\w.])number\b','numberRef.value',body)
   body=body.replace('text == ""','textRef.value == ""').replace('text != ""','textRef.value != ""')
   if name=='TravelerBranchPlansParse':body=body.replace('plans = candidate','plans.value = candidate')
   return body
  source=transform_body(source,name,parse_body)
 source=transform_body(source,'TravelerBranchPlanTakeInt',lambda b:b.replace('var field : string;','var fieldRef=refOf("");').replace('TravelerLibraryTake(text, 10, field)','TravelerLibraryTake(text, 10, fieldRef)').replace('value = TravelerLibraryUnsigned(field, maximum)','value.value = TravelerLibraryUnsigned(fieldRef.value, maximum)').replace('return value >= 0','return value.value >= 0'))
 source=source.replace('TravelerLibraryParseHead(result.head, result.bank, result.revision, count)','TravelerLibraryHeadInto(result.head,result,countRef)').replace('var group, count, i, bytes : int;','var group, count, i, bytes : int; var countRef=refOf(0),decodedRef=refOf("");')
 source=source.replace('for (i = 0; i < count; i += 1)\n    {\n        raw =','for (i = 0; i < countRef.value; i += 1)\n    {\n        raw =').replace('count == 0 && result.revision == 0','countRef.value == 0 && result.revision == 0')
 source=source.replace('TravelerLibraryStorageDecode(raw, decoded)','TravelerLibraryStorageDecode(raw,decodedRef)').replace('payload += decoded;','payload += decodedRef.value;').replace('TravelerBranchPlansParse(payload, result.plans)','BranchPlansInto(payload,result,"plans")').replace('TravelerBranchPlansParse(payload, check)','TravelerBranchPlansParse(payload,refOf(check))')
 # Preserve correct `this` owner for each actual annotated body.
 for match in reversed(list(re.finditer(r'@(add|wrap)Method\((CR4IngameMenu)\)\s*(?:event|function)\s+\w+\s*\(',source))):
  a=source.index('{',match.end());b=a+1;depth=1
  while depth:depth+=(source[b]=='{')-(source[b]=='}');b+=1
  source=source[:a]+re.sub(r'\bthis\b','menuFixture',source[a:b])+source[b:]
 source=source.replace('@addMethod(CR4IngameMenu)','@addMethod(CR4Game)').replace('@addField(CR4IngameMenu)','@addField(CR4Game)').replace('event ','function ').replace('(CInGameConfigWrapper)','')
 for kind in ['TravelerLibrarySnapshot','TravelerLibraryRecord']:
  factory={'TravelerLibrarySnapshot':'newSnapshot','TravelerLibraryRecord':'newRecord'}[kind]
  source=re.sub(r'var (\w+) : '+kind+r';',lambda m:'var '+m[1]+' = '+factory+'();',source)
 source=re.sub(r':\s*(?:CInGameConfigWrapper|CR4IngameMenu|TravelerLibrary\w+)(?=[\s,)\{])','',source)
 source=re.sub(r"\bout\s+","",source)
 source=source.replace("count = (StrLen(payload) + 4095) / 4096;", "count = FloorF((StrLen(payload) + 4095) / 4096);")
 result=C.transpile(source).replace("gui:CR4GuiManager(),world:CWorld(),journal:CWitcherJournalManager()", "gui:null,world:null,journal:null")
 for field in ['result.stops','result.deferrals','result.preferences','travelerPlannerDeferredRecords','candidate']:
  result=re.sub(r'(?<![\w.])'+re.escape(field)+r'\s*=\s*([^;]+);',lambda m:field+' = wsValue('+m[1]+');',result)
 return result

FIXTURE=r'''
var travelerPlannerCheckpointLabelSchema,travelerPlannerCheckpointTitle,travelerPlannerCheckpointNote;
var menuFixture={},cfg,currentMenu,values,saves,displays,writes,flushes,libraryPublications,readHook,writeHook,flushHook,listHook,storageHook;
function newRecord(){return Object.fromEntries(['filename','saveType','slot','displayName','runName','branchName','title','note','runId','branchId'].map(k=>[k,'']));}
function newSnapshot(){return {success:false,reason:'',head:'',bank:0,revision:0,records:new WSArray(),saves:new WSArray(),displays:new WSArray()};}
const refOf=value=>({value});
function StringToInt(s,d){return /^-?\d+$/.test(s)&&Number(s)>=-2147483648&&Number(s)<=2147483647?Number(s):d;}
function FloorF(n){return Math.floor(n);}function StrChar(n){return String.fromCharCode(n);}
function TravelerLibraryTakeField(ref,max,row,key){const value={value:''},ok=TravelerLibraryTake(ref,max,value);if(ok)row[key]=value.value;return ok;}
function TravelerLibraryHeadInto(s,row,count){const bank={value:0},revision={value:0},ok=TravelerLibraryParseHead(s,bank,revision,count);row.bank=bank.value;row.revision=revision.value;return ok;}
function TravelerLibraryDecodeInto(s,decoded){return TravelerLibraryStorageDecode(s,decoded);}
function BranchIntInto(ref,max,row,key){const value={value:0},ok=TravelerBranchPlanTakeInt(ref,max,value);if(ok)row[key]=value.value;return ok;}
function BranchPlansInto(text,row,key){const ref={value:new WSArray()},ok=TravelerBranchPlansParse(text,ref);if(ok)row[key]=ref.value;return ok;}
function groupPlan(){return {success:false,reason:'',records:new WSArray()};}
function GetLocStringByKeyExt(k){return k;}function NativeKeyboardState(){return {};}function NativeKeyboardConfig(){return {};}
var m_flashValueStorage;function GetMenuFlashValueStorage(){return m_flashValueStorage;}
Object.defineProperty(Array.prototype,'pushValue',{value:function(v){this.push(wsValue(v));},configurable:true});
const SGT_Manual=1,SGT_AutoSave=2,SGT_QuickSave=3,SGT_CheckPoint=4,SGT_ForcedCheckPoint=5;
const branchResetBase=reset;reset=function(){branchResetBase();values=new Map();for(const group of ['the_traveler_library','the_traveler_branch_plans']){values.set(group+'|head','1:0:0:0');values.set(group+'|ready0','1:0:0:0');}
 saves=[{filename:'One.sav',slotType:1,slotIndex:-1,comboStatus:0},{filename:'Two.sav',slotType:1,slotIndex:-1,comboStatus:0}];displays=new Map([['One.sav','Native1'],['Two.sav','Native2']]);writes=[];flushes=0;libraryPublications=[];readHook=writeHook=flushHook=listHook=storageHook=null;
 travelerBranchPlanWriteSerial=0;travelerLibraryRequest=travelerLibraryReadRequest=0;travelerLibraryReadReady=travelerLibraryExecuting=travelerLibraryActive=false;travelerLibraryReadHead=travelerLibraryPlansReadHead='';travelerLibraryReadSnapshot=newSnapshot();travelerLibraryLoadedRead=TravelerPlannerLoadedBranch();
 travelerPlannerCheckpointLabelSchema=0;travelerPlannerCheckpointTitle=travelerPlannerCheckpointNote='';Object.assign(mapFixture,{TravelerCheckpointOverviewNativeCurrent(){return true;},TravelerCheckpointOverviewIntentCurrent(){return true;}});
 travelerPlannerGroupSchema=travelerPlannerGroupRegistryRevision=0;travelerPlannerGroupRunId=travelerPlannerGroupBranchId=travelerPlannerGroupWitness='';
 cfg={GetGroupIdx(g){return g==='the_traveler_library'?0:1;},GetGroupsNum(){return 2;},GetRawConfigValueByStr(g,k){const v=values.get(g+'|'+k)||'';if(readHook)readHook(g,k);return v;},SetRawConfigValueByStr(g,k,v){writes.push([g,k,v]);values.set(g+'|'+k,v);if(writeHook)writeHook(g,k);}};
 currentMenu=menuFixture;menuFixture.GetSubMenu=()=>null;guiFixture.GetRootMenu=()=>currentMenu;
 Object.assign(gameFixture,{GetInGameConfigWrapper(){return cfg;},ListSavedGames(out){out.splice(0,out.length,...wsValue(saves));if(listHook)listHook();return true;},GetDisplayNameForSavedGame(s){return displays.get(s.filename)||'';},SaveUserSettings(){flushes++;if(flushHook)flushHook();}});
 for(const n of GAME_METHODS)gameFixture[n]=eval(n);for(const n of GUI_METHODS)guiFixture[n]=eval(n);for(const n of MENU_METHODS)menuFixture[n]=eval(n);
 m_flashValueStorage={CreateTempFlashObject(){if(storageHook){const h=storageHook;storageHook=null;h();}return {data:{},SetMemberFlashInt(k,v){this.data[k]=v;},SetMemberFlashString(k,v){this.data[k]=v;},SetMemberFlashBool(k,v){this.data[k]=v;},SetMemberFlashArray(k,v){this.data[k]=v.data;}};},CreateTempFlashArray(){return {data:[],PushBackFlashObject(v){this.data.push(v.data);}};},SetFlashObject(k,v){libraryPublications.push(v.data);}};
};
function inMap(fn){const previous=currentMenu;currentMenu=mapFixture;try{return fn();}finally{currentMenu=previous;}}
function libread(token=1){OnPlannerLibraryRead(token);return libraryPublications.at(-1);}
function record(index=0,run='Run',branch='Branch'){return {filename:saves[index].filename,saveType:'manual',slot:'-1',displayName:displays.get(saves[index].filename),runName:run,branchName:branch,title:'',note:'',runId:'',branchId:''};}
function makeGroups(){libread();OnPlannerLibraryApplyIdentity(2,1,travelerLibraryReadHead,0,TravelerLibraryRecordPack(record()),false,false,'preserve');libread(3);const r=record(1,'Run','Alternate');r.runId='planner-run:1';r.branchId='planner-branch:1';OnPlannerLibraryApplyIdentity(4,3,travelerLibraryReadHead,1,TravelerLibraryRecordPack(r),false,false,'create_branch');}
function attach(run='planner-run:1',branch='planner-branch:1',token=6){libread(token-1);const d=libraryPublications.at(-1);OnPlannerAttachLoadedBranch(token,token-1,travelerLibraryReadHead,d.loadedLoadSerial,d.loadedCheckpointRevision,run,branch,true);return libraryPublications.at(-1);}
function planAction(action,branch='planner-branch:2',token=8,confirm=true){libread(token-1);const d=libraryPublications.at(-1);OnPlannerBranchPlan(token,token-1,travelerLibraryReadHead,travelerLibraryPlansReadHead,d.loadedLoadSerial,d.loadedCheckpointRevision,'planner-run:1',branch,action,confirm);return libraryPublications.at(-1);}
function boot(){twoGoals();initialize();add();add('q','b');makeGroups();assert.equal(attach().applied,true);}
function plans(){const token=travelerLibraryRequest+1;TravelerLibraryReserve(token);return TravelerBranchPlansRead(token,gameFixture,cfg);}
function copied(){boot();assert.equal(planAction('copy_plan').applied,true);}
'''

def program(identity,plans):
 cp=G.checkpoint((BASE/'planner_checkpoint_state.ws').read_text());deferred=(BASE/'planner_deferred_checkpoint.ws').read_text();original=C.MANUAL.SOURCE.read_text()
 for name in re.findall(r'@wrapMethod\(CR4GuiManager\)\s*function\s+(TravelerManual\w+|OnGameStart)\(',cp):original=re.sub(r'function\s+'+name+r'\(', 'function '+('stock_'+name if name=='OnGameStart' else 'wrapped_'+name)+'(',original)
 cp=cp.replace('function TravelerPlannerCheckpointResetOwned(', 'function wrapped_TravelerPlannerCheckpointResetOwned(')
 lib=G.library((BASE/'planner_checkpoint_library.ws').read_text())
 overview=G.overview((BASE/'planner_checkpoint_overview.ws').read_text())
 overview='\n'.join([m.group(0) for m in re.finditer(r'(?:function traveler_planner_checkpoint_labels_valid[^}]+}|@addMethod\(CR4Game\)\s*function TravelerPlannerCheckpointOverviewApply[^}]+})',overview)])
 raw=cp+deferred+identity+plans
 fields=re.findall(r'@addField\(CR4Game\)\s*private saved var (\w+)\s*:',raw)
 game=re.findall(r'@addMethod\(CR4Game\)\s*function (\w+)',identity+plans);gui=re.findall(r'@addMethod\(CR4GuiManager\)\s*function (\w+)',plans);menu=re.findall(r'@addMethod\(CR4IngameMenu\)\s*function (\w+)',lib+identity+plans)
 pref=(ROOT/'source/planner_run_preferences_bridge.ws').read_text().split('@addField')[0]
 return C.PREAMBLE+C.MANUAL.NATIVE.transpile(C.MANUAL.NATIVE.OWNER_SOURCE.read_text())+C.MANUAL.NATIVE.transpile(C.MANUAL.NATIVE.SOURCE.read_text())+C.MANUAL.transpile(original)+C.MANUAL.transpile(C.MANUAL.PROBE.read_text())+C.transpile(cp)+C.transpile(overview)+D.transpile(deferred)+'\nconst SAVED_FIELDS='+repr(fields)+';\n'+D.FIXTURE+L.lower(lib)+lower(pref+identity+plans)+'\nconst GAME_METHODS='+repr(game)+';const GUI_METHODS='+repr(gui)+';const MENU_METHODS='+repr(menu)+';\n'+FIXTURE

def audit(identity,plans):
 # New calls are a closed subset of API names already used by the exact
 # officially compiled checkpoint/Library source lineage. Added methods are
 # defined in this bundle; no permissive fixture can introduce a guessed API.
 native={'GetGuiManager','GetWorld','GetJournalManager','GetInGameConfigWrapper','GetGroupIdx','GetGroupsNum','GetRawConfigValueByStr','SetRawConfigValueByStr','SaveUserSettings','Size','PushBack','Clear'}
 for receiver,name in re.findall(r'(\w+)\.(\w+)\(',identity+plans):
  assert name in native or name.startswith(('Traveler','traveler_')), (receiver,name)
 for declaration in re.findall(r'@addField\([^)]*\)\s*([^;]+);',identity+plans):
  assert declaration.startswith('private ') and ','not in declaration, declaration
 assert not re.search(r'@(add|wrap)Method\([^)]*\)\s*private|\bevent[^\{]+\)\s*:|\b(SaveGame|LoadGameInit|SetTrackedQuest|UnlockSaving|Unpause)\(',identity+plans)
 assert 'var gui : CR4GuiManager;'in plans and 'var game : CR4Game;'in plans and 'var config : CInGameConfigWrapper;'in plans

def run(identity=None,plans=None,cases=None):
 with tempfile.TemporaryDirectory(prefix='traveler-branch-plans-')as d:
  p=Path(d)/'test.cjs';p.write_text(program(identity or (HERE/'planner_loaded_branch.ws').read_text(),plans or (HERE/'planner_branch_plans.ws').read_text())+(cases or CASES));return subprocess.run(['node',str(p)],capture_output=True,text=True,timeout=30)
CASES=r'''
test('legacy names remain no-ID until explicit group attachment; no read writes',()=>{twoGoals();loadStart(true);associated('Legacy','Legacy branch');makeGroups();const before=savedFields(),n=writes.length,d=libread(5);assert.equal(d.loadedGroupAssigned,false);assert.equal(d.completeGoalPlanCoverage,false);assert.deepEqual(savedFields(),before);assert.equal(writes.length,n);});
test('explicit attachment changes metadata only and survives ordinary name edit/older reload',()=>{boot();const first=savedFields();assert.equal(travelerPlannerGroupRunId,'planner-run:1');assert.equal(travelerPlannerGroupBranchId,'planner-branch:1');const order=members();associated('Renamed','Renamed branch');assert.equal(travelerPlannerGroupBranchId,'planner-branch:1');assert.deepEqual(members(),order);attach('planner-run:1','planner-branch:2',10);nativeReload(first);assert.equal(travelerPlannerGroupBranchId,'planner-branch:1');assert.equal(libread(11).loadedGroupRegistryMatched,true);});
test('new game and NG+ reset/quarantine group identity without fabricated branch',()=>{boot();const first=savedFields();nativeReload(first,false);assert.equal(travelerPlannerGroupRunId,'');ngplus=true;nativeReload(first,true);assert.equal(TravelerPlannerCheckpointRead().success,false);assert.equal(begin(),'');assert.equal(travelerPlannerGroupRunId,'');});
test('fresh registry continuity witness required; reused ID under changed target metadata is unknown',()=>{boot();values.set('the_traveler_library|bank0_0',TravelerLibraryStorageEncode(TravelerLibraryRecordPack({...record(),runId:'planner-run:1',branchId:'planner-branch:1',displayName:'Different immutable witness'})));displays.set('One.sav','Different immutable witness');const d=libread(7);assert.equal(d.loadedGroupRegistryMatched,false);assert.equal(planAction('copy_plan',undefined,9).applied,false);});
test('copy captures current supported plan only; no native save/load/progress effects',()=>{boot();assert.equal(inMap(()=>defer()),'');const before=savedFields(),order=members(),status=statuses.get(entries.get('a'));assert.equal(planAction('copy_plan',undefined,8).applied,true);const p=plans().plans[0];assert.deepEqual(p.stops,before.travelerPlannerCheckpointStops);assert.equal(p.sourceBranchId,'planner-branch:1');assert.equal(p.branchId,'planner-branch:2');assert.equal(p.deferrals.length,1);assert.deepEqual(savedFields(),before);assert.deepEqual(members(),order);assert.equal(statuses.get(entries.get('a')),status);assert.ok(writes.every(x=>x[0]==='the_traveler_branch_plans'||x[0]==='the_traveler_library'));});
test('explicit apply requires matching loaded target and preserves target notes/actual progress',()=>{copied();assert.equal(planAction('apply_plan','planner-branch:2',10).applied,false);attach('planner-run:1','planner-branch:2',12);remove('q','b');const before=travelerPlannerCheckpointRevision;statuses.set(entries.get('a'),JS_Success);const d=planAction('apply_plan','planner-branch:2',14);assert.equal(d.applied,true);assert.equal(travelerPlannerCheckpointRevision,before+1);assert.deepEqual(members(),[['quest:q','journal:a'],['quest:q','journal:b']]);assert.equal(read().rows[0].completed,true);});
test('copied plan is independent after source edits and preserves exact opaque IDs',()=>{copied();remove('q','b');const p=plans().plans[0];assert.equal(p.stops.length,2);p.stops[0].objectiveId='mutated exposed';assert.equal(plans().plans[0].stops[0].objectiveId,'journal:a');});
test('cancel/newer request during native Facts or registry getters cannot attach/copy/apply',()=>{boot();libread(7);const before=savedFields();factReadHook=()=>{factReadHook=null;OnPlannerLibraryCancel(8);};OnPlannerAttachLoadedBranch(8,7,travelerLibraryReadHead,travelerLibraryLoadedRead.loadSerial,travelerLibraryLoadedRead.checkpointRevision,'planner-run:1','planner-branch:2',true);assert.deepEqual(savedFields(),before);assert.equal(travelerPlannerGroupBranchId,'planner-branch:1');});
test('plan bank partial stage/flush rejection leaves old published head intact and cannot replay',()=>{boot();let n=0;writeHook=(g,k)=>{if(g==='the_traveler_branch_plans'&&k.startsWith('bank')){writeHook=null;OnPlannerLibraryCancel(8);}};planAction('copy_plan',undefined,8);assert.equal(values.get('the_traveler_branch_plans|head'),'1:0:0:0');n=writes.length;OnPlannerBranchPlan(8,7,travelerLibraryReadHead,travelerLibraryPlansReadHead,1,travelerPlannerCheckpointRevision,'planner-run:1','planner-branch:2','copy_plan',true);assert.equal(writes.length,n);});
test('malformed/truncated/duplicate archive rejects atomically and cannot copy region progress',()=>{copied();const p=plans().plans[0],out=TravelerPlannerBranchPlan();assert.equal(TravelerBranchPlanParse(TravelerBranchPlanPack(p),out),true);const unchanged=wsValue(p);for(const bad of [TravelerBranchPlanPack(p)+'tail','01:1'+TravelerBranchPlanPack(p).slice(3)])assert.equal(TravelerBranchPlanParse(bad,TravelerPlannerBranchPlan()),false);p.deferrals.PushBack({questId:'quest:q',objectiveId:'journal:a',condition:'next_region_visit',level:10,regionId:'observed',visitSerial:2});assert.equal(TravelerBranchPlanValid(p),'unsupported_plan_deferral');assert.deepEqual(unchanged.stops,plans().plans[0].stops);});
test('full native UTF16 pairs, delimiter collisions and all run preferences survive the archive codec',()=>{const q="STORY - Chapter 1 - Ciri's footsteps 78F7725E-43AE9EE2-361B119F-28DDF476",a='目标|x:right\n😀',b='目标|x:right:right';catalogueQuest(q,[catalogueGoal(a),catalogueGoal(b)]);initialize();assert.equal(add(q,a),'');assert.equal(add(q,b),'');let p=prefs();p.levelMargin=7;p.includeRevealedLocations=true;p.fastTravelMode=2;p.fastTravelThresholdMetres=500;p.manualOrdering=false;assert.equal(setPrefs(p),'');makeGroups();assert.equal(attach().applied,true);assert.equal(planAction('copy_plan').applied,true);const row=plans().plans[0];assert.deepEqual(Array.from(row.stops,r=>[r.questId,r.objectiveId]),[['quest:'+q,'journal:'+a],['quest:'+q,'journal:'+b]]);assert.deepEqual(row.preferences,p);});
test('explicit Apply preserves TARGET history, notes and native status while copying source deferrals',()=>{boot();assert.equal(inMap(()=>defer()),'');assert.equal(planAction('copy_plan',undefined,8).applied,true);attach('planner-run:1','planner-branch:2',10);travelerPlannerDeferredVisits.PushBack({regionId:'target-confirmed',visitSerial:9});travelerPlannerDeferredRevision=travelerPlannerCheckpointRevision;const history=wsValue(travelerPlannerDeferredVisits),labels=[travelerPlannerCheckpointRunKey,travelerPlannerCheckpointBranchKey];assert.equal(planAction('apply_plan','planner-branch:2',12).applied,true);assert.deepEqual(travelerPlannerDeferredVisits,history);assert.deepEqual([travelerPlannerCheckpointRunKey,travelerPlannerCheckpointBranchKey],labels);assert.equal(statuses.get(entries.get('a')),JS_Active);assert.equal(travelerPlannerDeferredRecords[0].objectiveId,'journal:a');});
test('explicit unassign removes loaded IDs while ordinary labels alone never join registry',()=>{boot();assert.equal(TravelerPlannerCheckpointOverviewApply(mapFixture,1,travelerPlannerCheckpointLoadSerial,travelerPlannerCheckpointRevision,'','','Title','Note',true),'');assert.equal(travelerPlannerGroupRunId,'');assert.equal(libread(7).loadedGroupAssigned,false);assert.equal(planAction('copy_plan',undefined,9).applied,false);});
test('changed loaded revision or runtime membership during final native context getter vetoes attach',()=>{boot();libread(7);const before=savedFields();let hits=0;guiReadHook=()=>{if(++hits===4){guiReadHook=null;travelerManualSelectionRevision++;}};OnPlannerAttachLoadedBranch(8,7,travelerLibraryReadHead,travelerLibraryLoadedRead.loadSerial,travelerLibraryLoadedRead.checkpointRevision,'planner-run:1','planner-branch:2',true);assert.deepEqual(savedFields(),before);assert.equal(travelerPlannerGroupBranchId,'planner-branch:1');});
test('Apply cancellation in last raw plan head read cannot change checkpoint or live list',()=>{copied();attach('planner-run:1','planner-branch:2',10);libread(11);const before=savedFields(),order=members();let heads=0;readHook=(g,k)=>{if(g==='the_traveler_branch_plans'&&k==='head'&&++heads===3){readHook=null;OnPlannerLibraryCancel(12);}};OnPlannerBranchPlan(12,11,travelerLibraryReadHead,travelerLibraryPlansReadHead,travelerLibraryLoadedRead.loadSerial,travelerLibraryLoadedRead.checkpointRevision,'planner-run:1','planner-branch:2','apply_plan',true);assert.deepEqual(savedFields(),before);assert.deepEqual(members(),order);});
test('newer Read while copy stages retains newer intent and never publishes old archive head',()=>{boot();writeHook=(g,k)=>{if(g==='the_traveler_branch_plans'&&k.startsWith('bank')){writeHook=null;libread(9);}};planAction('copy_plan',undefined,8);assert.equal(travelerLibraryRequest,9);assert.equal(values.get('the_traveler_branch_plans|head'),'1:0:0:0');assert.equal(travelerLibraryReadReady,true);});
test('unregistered plan group fails closed without writes and read still exposes loaded identity',()=>{boot();cfg.GetGroupIdx=g=>g==='the_traveler_branch_plans'?-1:0;const n=writes.length,d=libread(7);assert.equal(d.loadedGroupRegistryMatched,true);assert.equal(d.planRegistryAvailable,false);assert.equal(planAction('copy_plan',undefined,9).applied,false);assert.equal(writes.length,n);});
test('stale read/head/load and unconfirmed commands do not commit or replay',()=>{boot();const before=savedFields();libread(7);const v=travelerLibraryLoadedRead;OnPlannerAttachLoadedBranch(8,7,'wrong',v.loadSerial,v.checkpointRevision,'planner-run:1','planner-branch:2',true);assert.deepEqual(savedFields(),before);assert.equal(planAction('copy_plan',undefined,8,false).applied,false);assert.deepEqual(savedFields(),before);assert.equal(plans().plans.length,0);});
test('unsupported goals/choices are explicitly incomplete and invalid archive read never mutates save state',()=>{copied();const before=savedFields();values.set('the_traveler_branch_plans|bank1_0','corrupted');const n=writes.length,d=libread(9);assert.equal(d.planRegistryAvailable,false);assert.equal(d.completeGoalPlanCoverage,false);assert.deepEqual(savedFields(),before);assert.equal(writes.length,n);});
test('bounded archive parser rejects 17 plans and duplicate branches atomically',()=>{copied();const p=plans().plans[0],out=refOf(new WSArray());out.value.PushBack({sentinel:true});const before=wsValue(out.value);const duplicate=new WSArray();duplicate.PushBack(p);duplicate.PushBack(p);assert.equal(TravelerBranchPlansParse(TravelerBranchPlansPack(duplicate),out),false);assert.deepEqual(out.value,before);assert.equal(TravelerBranchPlansParse(TravelerLibraryPack('17'),out),false);assert.deepEqual(out.value,before);});
test('pure checkpoint/runtime fence after final raw Library head cannot be omitted',()=>{boot();libread(7);const loaded={...travelerLibraryLoadedRead};const registry=travelerLibraryReadSnapshot;TravelerLibraryReserve(8);readHook=(g,k)=>{if(g==='the_traveler_library'&&k==='head'){readHook=null;travelerManualSelectionRevision++;}};assert.equal(TravelerLibraryLoadedCommitCurrent(8,gameFixture,cfg,registry,loaded),false);});
test('archive trailing corruption leaves caller output unchanged',()=>{copied();const p=plans().plans[0],rows=new WSArray();rows.PushBack(p);const out=refOf(new WSArray());out.value.PushBack({sentinel:true});const before=wsValue(out.value);assert.equal(TravelerBranchPlansParse(TravelerBranchPlansPack(rows)+'tail',out),false);assert.deepEqual(out.value,before);});
test('copy cancellation at final head read cannot publish staged bank',()=>{boot();let heads=0;libread(7);readHook=(g,k)=>{if(g==='the_traveler_branch_plans'&&k==='head'&&++heads===4){readHook=null;OnPlannerLibraryCancel(8);}};OnPlannerBranchPlan(8,7,travelerLibraryReadHead,travelerLibraryPlansReadHead,travelerLibraryLoadedRead.loadSerial,travelerLibraryLoadedRead.checkpointRevision,'planner-run:1','planner-branch:2','copy_plan',true);assert.equal(heads,4);assert.equal(values.get('the_traveler_branch_plans|head'),'1:0:0:0');});
test('final archive-head getter cannot hide changed Library authority before publication',()=>{boot();libread(7);let heads=0;readHook=(g,k)=>{if(g==='the_traveler_branch_plans'&&k==='head'&&++heads===4){readHook=null;values.set('the_traveler_library|head','1:0:99:0');}};OnPlannerBranchPlan(8,7,travelerLibraryReadHead,travelerLibraryPlansReadHead,travelerLibraryLoadedRead.loadSerial,travelerLibraryLoadedRead.checkpointRevision,'planner-run:1','planner-branch:2','copy_plan',true);assert.equal(values.get('the_traveler_branch_plans|head'),'1:0:0:0');});
test('publication final plan-head getter replacing native root cannot grant fresh read authority',()=>{boot();const n=libraryPublications.length;let heads=0;readHook=(g,k)=>{if(g==='the_traveler_branch_plans'&&k==='head'&&++heads===3){readHook=null;currentMenu={GetSubMenu(){return null;}};}};libread(7);assert.equal(libraryPublications.length,n);assert.equal(travelerLibraryReadReady,false);});
test('last loaded-context journal getter cannot replace native root after publication authority check',()=>{boot();const n=libraryPublications.length;let heads=0,armed=false;readHook=(g,k)=>{if(g==='the_traveler_branch_plans'&&k==='head'&&++heads===3){readHook=null;armed=true;}};const old=gameFixture.GetJournalManager;gameFixture.GetJournalManager=()=>{const r=old();if(armed){armed=false;currentMenu={GetSubMenu(){return null;}};}return r;};libread(7);assert.equal(libraryPublications.length,n);assert.equal(travelerLibraryReadReady,false);});
test('retained registry anchor is unavailable when fresh native save metadata is missing/replaced',()=>{for(const mutate of [()=>saves.splice(0,1),()=>displays.set('One.sav','Replaced native checkpoint')]){reset();boot();mutate();const d=libread(7);assert.equal(d.loadedGroupRegistryMatched,false);assert.equal(planAction('copy_plan',undefined,9).applied,false);}});
test('formerly rendered target replaced after Read cannot attach with unchanged registry head',()=>{boot();libread(7);const before=savedFields(),loaded=travelerLibraryLoadedRead;displays.set('Two.sav','Replaced target');OnPlannerAttachLoadedBranch(8,7,travelerLibraryReadHead,loaded.loadSerial,loaded.checkpointRevision,'planner-run:1','planner-branch:2',true);assert.deepEqual(savedFields(),before);});
test('source anchor replacement after Read blocks Copy before staging metadata',()=>{boot();libread(7);const n=writes.length;displays.set('One.sav','Replaced source');OnPlannerBranchPlan(8,7,travelerLibraryReadHead,travelerLibraryPlansReadHead,travelerLibraryLoadedRead.loadSerial,travelerLibraryLoadedRead.checkpointRevision,'planner-run:1','planner-branch:2','copy_plan',true);assert.equal(values.get('the_traveler_branch_plans|head'),'1:0:0:0');assert.equal(writes.length,n);});
if(failed)process.exit(1);console.log(passed+' actual loaded-identity/branch-plan cases passed');
'''
def main():
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');a=p.parse_args();identity=(HERE/'planner_loaded_branch.ws').read_text();plans=(HERE/'planner_branch_plans.ws').read_text()
 audit(identity,plans)
 try:audit(identity,plans.replace('config.GetGroupIdx(', 'config.GuessedGroupIndex('));raise RuntimeError('Guessed native API accepted')
 except AssertionError:print('PASS raw native API/annotation audit rejects an invented getter')
 r=run(identity,plans);print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
 if a.mutations:
  mutations=[('native anchor match omitted','i',' && TravelerBranchRecordCurrent(snapshot, i)',''),('loaded identity reset omitted','i','travelerPlannerGroupSchema = 0; travelerPlannerGroupRunId = ""; travelerPlannerGroupBranchId = "";','travelerPlannerGroupSchema = 0;'),('witness verification omitted','i',' && TravelerBranchWitness(snapshot.records[i]) == result.witness',''),('pure loaded CAS omitted','i',' && game.TravelerPlannerLoadedBranchCurrent(loaded)',''),('confirmation omitted','p','if (!confirmed) reason = "confirmation_required";',''),('loaded target fence omitted','p','plan.branchId != loaded.branchId','false'),('head commit intent omitted','p','if (serial != travelerBranchPlanWriteSerial || !TravelerLibraryIntent(token, game) || !game.TravelerPlannerLoadedBranchCurrent(loaded) || registryHead != registry.head || actual != before.head)','if (registryHead != registry.head || actual != before.head)'),('duplicate archive branch accepted','p','if (candidate[j].branchId == row.branchId) return false;','if (false) return false;'),('region copy accepted','p','if (plan.deferrals[i].condition != "manual" && plan.deferrals[i].condition != "next_level") return "unsupported_plan_deferral";',''),('archive result partial commit','p','if (text != "") return false;\n    plans = candidate;', 'plans = candidate;\n    if (text != "") return false;')]
  for name,kind,old,new in mutations:
   source=identity if kind=='i' else plans;assert old in source,name;r=run(source.replace(old,new)if kind=='i'else identity,source.replace(old,new)if kind=='p'else plans)
   assert r.returncode and 'FAIL' in r.stderr and 'SyntaxError' not in r.stderr,(name,r.stderr);print('PASS mutant',name)
if __name__=='__main__':main()

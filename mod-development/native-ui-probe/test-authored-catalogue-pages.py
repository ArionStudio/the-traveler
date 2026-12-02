#!/usr/bin/env python3
"""Exercise emitted WS metadata pages without treating fixtures as engine proof."""
from pathlib import Path
import importlib.util, json, re, subprocess, tempfile

ROOT = Path(__file__).resolve().parent
INDEX = json.loads((ROOT.parent / 'native-catalogue-identity-v2.json').read_text())
SOURCE = ROOT / 'candidates/authored-catalogue-v2/planner_authored_catalogue.ws'
spec = importlib.util.spec_from_file_location('ws_adapter', ROOT / 'test-journal-adapter.py')
adapter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(adapter)
generator_spec = importlib.util.spec_from_file_location('authored_generator', ROOT / 'generate-authored-catalogue.py')
generator = importlib.util.module_from_spec(generator_spec)
generator_spec.loader.exec_module(generator)


def transpile(source):
    source = re.sub(r'struct TravelerAuthoredCatalogueRange\s*\{[^}]+\}', '', source)
    source = re.sub(r'var (result|range) : TravelerAuthoredCatalogueRange;',
                    r'var \1 : TravelerAuthoredCatalogueRange = NewAuthoredRange();', source)
    source = adapter.transpile(source).replace('NULL', 'null')
    return re.sub(r':\s*(CScriptedFlashObject|TravelerAuthoredCatalogueRange|bool)(?=[\s,)\{])', '', source)


PREAMBLE = r'''
const assert=require('node:assert/strict');
const expected=INDEX;
let publications=[],localizations=0,lang='EN',missingTitle=null,checks=0;
function test(name,fn){publications=[];localizations=0;missingTitle=null;fn();checks++;}
class FlashObject {
 constructor(){this.value={};}
 SetMemberFlashInt(k,v){this.value[k]=v;}
 SetMemberFlashString(k,v){assert.equal(typeof v,'string');this.value[k]=v;}
 SetMemberFlashBool(k,v){assert.equal(typeof v,'boolean');this.value[k]=v;}
 SetMemberFlashArray(k,v){this.value[k]=v.value;}
}
class FlashArray {constructor(){this.value=[];}PushBackFlashObject(v){this.value.push(v.value);}}
const storage=Object.freeze({CreateTempFlashObject(){return new FlashObject();},CreateTempFlashArray(){return new FlashArray();},SetFlashObject(event,row){assert.equal(event,'map.planner.authored.catalogue');publications.push(structuredClone(row.value));}});
const GetMenuFlashValueStorage=()=>storage;
const StrLen=s=>s.length,Min=Math.min;
function NewAuthoredRange(){return {found:false,offset:0,count:0};}
function GetLocStringById(id){assert.ok(Number.isInteger(id)&&id>0);localizations++;return id===missingTitle?'':lang+':'+id;}
function page(key='',offset=0,limit=32,request=7,context='owner:epoch:1:authored'){
 OnPlannerRequestAuthoredCatalogue(request,context,key,offset,limit);return publications.at(-1);
}
function check(row,source,quest){
 const isQuest=row.kind==='quest',native=source.native;
 assert.equal(row.key,isQuest?source.key:source.id);assert.equal(row.questKey,quest.key);
 assert.equal(row.identityStatus,source.status);
 assert.equal(row.nativeGuid,native?native.guid:'');assert.equal(row.nativeFile,native?native.nativeFile:'');
 const id=native?.titleStringId??0;assert.equal(row.titleStringId,id);assert.equal(row.title,id?lang+':'+id:'');assert.equal(row.titleAvailable,id>0);
 const bind=!isQuest&&source.status==='native_objective'&&source.runtimeBindingAvailable===true;
 assert.equal(row.runtimeBindingAvailable,bind);assert.equal(row.nativeQuestId,bind?source.questId:'');assert.equal(row.nativeObjectiveId,bind?source.objectiveId:'');
 assert.equal(row.progress,'unknown');assert.equal(row.availability,'unknown');assert.equal(row.routeEligible,false);assert.equal(row.dependencyCoverage,'unknown');
 for(const key of ['saveState','completed','nativeStatus','position','x','y','z','eta','selected'])assert.ok(!Object.hasOwn(row,key));
}
'''

TESTS = r'''
test('every quest and checkpoint emitted once in bounded native pages',()=>{
 let count=0;
 for(let offset=0;offset<expected.records.length;offset+=32){
  const p=page('',offset);assert.equal(p.success,true);assert.equal(p.total,452);assert.equal(p.hasMore,offset+p.rows.length<452);assert.ok(p.rows.length<=32);
  p.rows.forEach((r,i)=>{assert.equal(r.ordinal,offset+i);check(r,expected.records[offset+i],expected.records[offset+i]);count++;});
 }
 for(const q of expected.records){
  for(let offset=0;offset<q.checkpoints.length;offset+=32){
   const p=page(q.key,offset);assert.equal(p.success,true);assert.equal(p.total,q.checkpoints.length);assert.equal(p.questKey,q.key);assert.equal(p.offset,offset);
   assert.equal(p.hasMore,offset+p.rows.length<q.checkpoints.length);assert.ok(p.rows.length<=32);
   p.rows.forEach((r,i)=>{check(r,q.checkpoints[offset+i],q);count++;});
  }
 }
 assert.equal(count,3398);
});
test('quest boundary empty page is authoritative only for metadata',()=>{const p=page('',452);assert.equal(p.success,true);assert.deepEqual(p.rows,[]);assert.equal(p.hasMore,false);assert.equal(p.scope,'authored_design_metadata');assert.equal(p.languageSource,'native_localized_title_ids');});
test('pagination guards reject malformed offsets and limits without localization',()=>{for(const [o,l] of [[-1,32],[453,1],[0,0],[0,33],[2147483647,32]]){localizations=0;const p=page('',o,l);assert.equal(p.success,false);assert.equal(p.reason,'page_bounds');assert.deepEqual(p.rows,[]);assert.equal(localizations,0);}});
test('unknown quest keys and overlong keys do not fall back to all quests',()=>{for(const key of ['missing','x'.repeat(97),'quest-2 ']){const p=page(key);assert.equal(p.success,false);assert.deepEqual(p.rows,[]);assert.equal(p.reason,key.length>96?'invalid_quest_key':'unknown_quest_key');}});
test('invalid contexts never echo hostile payload or localize rows',()=>{for(const context of ['', 'x'.repeat(129)]){const p=page('',0,32,4,context);assert.equal(p.success,false);assert.equal(p.reason,'invalid_context');assert.equal(p.context,'');assert.equal(localizations,0);}});
test('nonpositive requests never allocate or publish',()=>{page('',0,32,0);page('',0,32,-1);assert.deepEqual(publications,[]);assert.equal(localizations,0);});
test('opaque request correlation preserved and native locale resolved per request',()=>{const context='owner:日本語:😀';lang='PL';const a=page('',0,1,14,context);lang='JP';const b=page('',0,1,15,context);assert.equal(a.context,context);assert.equal(b.requestId,15);assert.notEqual(a.rows[0].title,b.rows[0].title);assert.equal(a.rows[0].titleStringId,b.rows[0].titleStringId);lang='EN';});
test('missing localized string does not expose another language or an engine tag',()=>{missingTitle=expected.records[0].native.titleStringId;const p=page('',0,1);assert.equal(p.success,true);assert.equal(p.rows[0].title,'');assert.equal(p.rows[0].titleAvailable,false);});
test('all twelve ambiguous tag identities remain displayable but cannot bind runtime state',()=>{let count=0;for(const q of expected.records){const rows=q.checkpoints.filter(c=>c.status==='ambiguous_native_script_pair');if(!rows.length)continue;for(let o=0;o<q.checkpoints.length;o+=32)for(const r of page(q.key,o).rows){if(r.identityStatus!=='ambiguous_native_script_pair')continue;assert.equal(r.runtimeBindingAvailable,false);assert.equal(r.nativeQuestId,'');assert.equal(r.nativeObjectiveId,'');assert.ok(r.titleStringId>0);count++;}}assert.equal(count,12);});
test('dispatch boundary methods cannot return foreign row ordinals',()=>{assert.equal(TravelerAuthoredCatalogueRowAt(-1),null);assert.equal(TravelerAuthoredCatalogueRowAt(3398),null);for(const n of [31,32,63,64,451,452,3397])assert.equal(TravelerAuthoredCatalogueRowAt(n).value.ordinal,n);});
console.log(JSON.stringify({checks,metadataRows:3398,engineCompilationVerified:false}));
'''


def run(source):
    js = PREAMBLE.replace('INDEX', json.dumps(INDEX, ensure_ascii=False)) + transpile(source) + TESTS
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / 'pages.cjs'
        path.write_text(js)
        return subprocess.run(['node', str(path)], capture_output=True, text=True)


if __name__ == '__main__':
    source = SOURCE.read_text(encoding='utf-8-sig')
    if source != generator.generate(INDEX):
        raise ValueError('Generated native source is stale')
    result = run(source)
    print(result.stdout, end='')
    if result.returncode:
        print(result.stderr)
        raise SystemExit(result.returncode)
    mutants = {
        'unbounded pages': ('limit > 32', 'limit > 4096'),
        'inferred route eligibility': ('SetMemberFlashBool("routeEligible", false)', 'SetMemberFlashBool("routeEligible", true)'),
        'locale title treated as progress': ('SetMemberFlashString("progress", "unknown")', 'SetMemberFlashString("progress", "active")'),
        'ordinal dispatch shifted': ('TravelerAuthoredCatalogueRows1(ordinal)', 'TravelerAuthoredCatalogueRows0(ordinal)'),
    }
    for name, (old, new) in mutants.items():
        assert old in source
        if run(source.replace(old, new)).returncode == 0:
            raise AssertionError('Mutation survived: ' + name)
    print('Rejected 4 semantic mutations.')

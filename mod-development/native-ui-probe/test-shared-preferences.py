#!/usr/bin/env python3
"""Execute shared-preference WS branches with an explicit native API boundary.
Does not prove native compilation, disk persistence, or settings UI registration.
"""
import json
from pathlib import Path
import re
import subprocess

ROOT=Path(__file__).resolve().parent
source=(ROOT/'source/planner_shared_preferences.ws').read_text()
schema=json.loads((ROOT/'source/planner-shared-settings-schema.json').read_text())
js=re.sub(r'//[^\n]*','',source)
js=re.sub(r'struct TravelerSharedPreferenceRead\s*\{[^}]+\}', '',js)
js=re.sub(r'var result\s*:\s*TravelerSharedPreferenceRead;', 'var result={available:false,storedValueValid:false,usedDefault:false,value:"",storedValue:"",reason:""};',js)
js=re.sub(r'var ([\w, ]+)\s*:\s*int;',lambda m:'var '+','.join(v.strip()+'=0'for v in m[1].split(','))+';',js)
js=re.sub(r'var ([\w, ]+)\s*:\s*\w+;',r'var \1;',js)
js=js.replace('exec function','function')
js=re.sub(r'\s*:\s*(?:int|bool|string|TravelerSharedPreferenceRead|CR4Game|CInGameConfigWrapper)\b','',js)
js=js.replace('(CInGameConfigWrapper)','')
assert not re.search(r'\bstruct\b|\bvar\s+\w+\s*:',js)
model=r'''
const assert=require('node:assert/strict');
let theGame, values, calls, checks=0, ignoreWrite=false, afterFlush=null, afterRead=null, afterWrite=null, registered=true, logs=[], afterGroup=null;
function LogChannel(channel,line){logs.push([channel,line]);}
function StrLen(s){return s.length;}
function reset(opts={}){
 values=new Map([['foreign/native_setting','unchanged']]);calls=[];ignoreWrite=false;afterFlush=null;afterRead=null;afterWrite=null;registered=true;logs=[];afterGroup=null;
 const cfg={GetGroupIdx(g){calls.push(['group',g]);if(afterGroup)afterGroup();return registered?3:-1;},GetGroupsNum(){calls.push(['group_count']);return 4;},GetRawConfigValueByStr(g,k){calls.push(['read',g,k]);const v=values.get(g+'/'+k)||'';if(afterRead)afterRead();return v;},SetRawConfigValueByStr(g,k,v){calls.push(['write',g,k,v]);if(!ignoreWrite)values.set(g+'/'+k,v);if(afterWrite)afterWrite();}};
 theGame=opts.noGame?null:{GetInGameConfigWrapper(){return opts.noWrapper?null:cfg;},SaveUserSettings(){calls.push(['flush']);if(afterFlush)afterFlush();}};
}
function test(name,fn){reset();fn();checks++;}
function noWrites(){assert.ok(calls.every(c=>!['write','flush'].includes(c[0])));}
'''
cases=r'''
test('read recommended defaults never initializes storage',()=>{let r=TravelerReadSharedPreference('world_route_mode');assert.equal(r.value,'witcher_senses');assert.equal(r.reason,'not_configured');assert.equal(r.storedValue,'');assert.equal(r.available,true);assert.equal(r.usedDefault,true);assert.equal(r.storedValueValid,false);noWrites();});
test('read corrupt value returns default with preserved CAS token',()=>{values.set('the_traveler_shared/minimap_lookahead_visits','-1');const r=TravelerReadSharedPreference('minimap_lookahead_visits');assert.equal(r.value,'5');assert.equal(r.storedValue,'-1');assert.equal(r.reason,'invalid_stored_value');noWrites();});
test('overlong corrupt profile value is bounded',()=>{values.set('the_traveler_shared/world_route_mode','x'.repeat(129));let r=TravelerReadSharedPreference('world_route_mode');assert.equal(r.reason,'invalid_stored_value');assert.equal(r.storedValue,'');noWrites();});
test('native stored choice wins over recommendation',()=>{values.set('the_traveler_shared/world_route_mode','always');const r=TravelerReadSharedPreference('world_route_mode');assert.equal(r.value,'always');assert.equal(r.usedDefault,false);assert.equal(r.storedValueValid,true);noWrites();});
test('missing wrapper or game cannot write',()=>{for(const opts of [{noGame:true},{noWrapper:true}]){reset(opts);assert.equal(TravelerReadSharedPreference('cutoff_alerts_enabled').available,false);assert.match(TravelerApplySharedPreference('cutoff_alerts_enabled','false',''),/unavailable/);noWrites();}});
test('unknown fields and run data cannot be stored as profile preferences',()=>{for(const k of ['run_id','branch_id','manual_itinerary','levelMargin','saved_choices','save_notes','spoiler_text_revealed','MinimapRotation']){assert.equal(TravelerReadSharedPreference(k).reason,'unknown_preference');assert.equal(TravelerApplySharedPreference(k,'true',''),'invalid_preference');}assert.equal(calls.length,0);});
test('strict enum boolean and integer validation rejects coercion',()=>{for(const [k,v] of [['cutoff_alerts_enabled','1'],['cutoff_alerts_enabled','TRUE'],['world_route_mode','automatic'],['minimap_lookahead_visits','0'],['minimap_lookahead_visits','21'],['minimap_lookahead_visits','05'],['minimap_lookahead_visits','5.0'],['minimap_lookahead_visits',' 5']])assert.equal(TravelerApplySharedPreference(k,v,''),'invalid_preference');assert.equal(calls.length,0);});
test('changed setting uses fixed namespace and single flush',()=>{assert.equal(TravelerApplySharedPreference('cutoff_alerts_enabled','false',''),'applied_durability_unverified');assert.deepEqual(calls.filter(c=>c[0]=='write'),[['write','the_traveler_shared','cutoff_alerts_enabled','false']]);assert.equal(calls.filter(c=>c[0]=='flush').length,1);assert.equal(values.get('foreign/native_setting'),'unchanged');});
test('stale pane cannot replace later settings',()=>{values.set('the_traveler_shared/world_route_mode','always');assert.equal(TravelerApplySharedPreference('world_route_mode','none','witcher_senses'),'stale_preference');assert.equal(values.get('the_traveler_shared/world_route_mode'),'always');noWrites();});
test('duplicate apply produces no additional write or flush',()=>{TravelerApplySharedPreference('world_route_mode','always','');calls=[];assert.equal(TravelerApplySharedPreference('world_route_mode','always','always'),'unchanged');noWrites();});
test('failed setter readback never claims success or flushes',()=>{ignoreWrite=true;assert.equal(TravelerApplySharedPreference('world_route_mode','always',''),'write_readback_failed');assert.ok(!calls.some(c=>c[0]=='flush'));});
test('postflush mismatch reported without compensating stale overwrite',()=>{afterFlush=()=>values.set('the_traveler_shared/world_route_mode','none');assert.equal(TravelerApplySharedPreference('world_route_mode','always',''),'flush_readback_failed');assert.equal(calls.filter(c=>c[0]=='write').length,1);assert.equal(values.get('the_traveler_shared/world_route_mode'),'none');});
test('disabling planner does not disable alerts or erase user metadata',()=>{values.set('the_traveler_shared/cutoff_alerts_enabled','true');values.set('the_traveler_shared/onboarding_completed','true');values.set('separate_archive/save_note','keep');TravelerApplySharedPreference('map_planner_enabled','false','');assert.equal(values.get('the_traveler_shared/cutoff_alerts_enabled'),'true');assert.equal(values.get('the_traveler_shared/onboarding_completed'),'true');assert.equal(values.get('separate_archive/save_note'),'keep');});
test('corrupt known entry can be repaired explicitly',()=>{values.set('the_traveler_shared/minimap_lookahead_visits','bad');const old=TravelerReadSharedPreference('minimap_lookahead_visits');assert.equal(TravelerApplySharedPreference('minimap_lookahead_visits','5',old.storedValue),'applied_durability_unverified');assert.equal(TravelerReadSharedPreference('minimap_lookahead_visits').value,'5');});
test('game lost during CAS read prevents mutation',()=>{afterRead=()=>{theGame=null;};assert.equal(TravelerApplySharedPreference('world_route_mode','always',''),'context_changed');noWrites();});
test('wrapper replaced during CAS read prevents mutation',()=>{afterRead=()=>{theGame.GetInGameConfigWrapper=()=>({});};assert.equal(TravelerApplySharedPreference('world_route_mode','always',''),'context_changed');noWrites();});
test('game lost in setter reports uncertain without flush retry',()=>{afterWrite=()=>{theGame=null;};assert.equal(TravelerApplySharedPreference('world_route_mode','always',''),'write_context_changed_uncertain');assert.equal(calls.filter(c=>c[0]=='write').length,1);assert.equal(calls.filter(c=>c[0]=='flush').length,0);});
test('wrapper replaced during write readback does not flush old wrapper',()=>{let n=0;afterRead=()=>{if(++n===2)theGame.GetInGameConfigWrapper=()=>({});};assert.equal(TravelerApplySharedPreference('world_route_mode','always',''),'write_context_changed_uncertain');assert.equal(calls.filter(c=>c[0]=='flush').length,0);});
test('owner replaced during flush does not claim success',()=>{afterFlush=()=>{theGame=null;};assert.equal(TravelerApplySharedPreference('world_route_mode','always',''),'flush_context_changed_uncertain');assert.equal(calls.filter(c=>c[0]=='write').length,1);assert.equal(calls.filter(c=>c[0]=='flush').length,1);});
test('effective base defaults and native user override are read without writes',()=>{for(const [k,d]of Object.entries(SCHEMA.fields))values.set('the_traveler_shared/'+k,d.default);values.set('the_traveler_shared/world_route_mode','always');traveler_shared_preferences_status(500);const line=logs[0][1];assert.match(line,/request=500\|reason=\|group_index=3\|effective_valid=13\|missing=0\|invalid=0/);assert.equal(TravelerReadSharedPreference('world_route_mode').value,'always');noWrites();});
test('registration metadata and missing values remain unknown without initialization',()=>{registered=false;traveler_shared_preferences_status(501);assert.match(logs[0][1],/reason=group_metadata_missing/);assert.match(logs[0][1],/effective_valid=0\|missing=13/);noWrites();});
test('invalid native metadata or owner replacement never reports complete registration',()=>{afterRead=()=>{theGame=null;};traveler_shared_preferences_status(502);assert.match(logs[0][1],/reason=context_changed/);noWrites();});
test('registration group getter losing owner stops before next native metadata call',()=>{afterGroup=()=>{theGame=null;};traveler_shared_preferences_status(503);assert.match(logs[0][1],/reason=context_changed/);assert.ok(!calls.some(c=>c[0]=='group_count'||c[0]=='read'));noWrites();});
test('registration rejects zero request without config reads and emits bounded structural receipt',()=>{traveler_shared_preferences_status(0);assert.equal(calls.length,0);assert.equal(logs.length,1);assert.ok(logs[0][1].length<400);assert.match(logs[0][1],/read_only=true\|durability=unverified/);});
for(const [key,definition] of Object.entries(SCHEMA.fields)){test('schema default and valid values '+key,()=>{assert.equal(TravelerSharedPreferenceDefault(key),definition.default);let vals=definition.type==='bool'?['true','false']:definition.type==='integer'?[String(definition.min),String(definition.max)]:definition.values;for(const value of vals){assert.equal(TravelerSharedPreferenceValueValid(key,value),true);}});}
console.log(JSON.stringify({behaviorChecks:checks,nativeRuntimeVerified:false,durabilityVerified:false}));
'''
run=subprocess.run(['node','-e','const SCHEMA='+json.dumps(schema)+';'+model+js+cases],capture_output=True,text=True)
if run.returncode:raise SystemExit(run.stderr)
print(run.stdout.strip())

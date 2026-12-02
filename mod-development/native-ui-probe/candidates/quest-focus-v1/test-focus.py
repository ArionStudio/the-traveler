#!/usr/bin/env python3
"""Quest focus over actual planner with explicit verified sequence fixtures."""
import argparse,importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
spec=importlib.util.spec_from_file_location('focus_journey',ROOT/'test-journey-planner.py');J=importlib.util.module_from_spec(spec);spec.loader.exec_module(J)
SOURCE=HERE/'TravelerJourneyPlanner.as'
CASES=J.FIXTURE+r'''
function sequences(p,chains=[],coverage='verified_complete_sequences'){return {...scope(p),coverage,chains};}
function chain(p,ids,kind='non_interruptible'){return {kind,sourceReference:'fixture:audited-sequence',members:ids.map(id=>{const row=p.rows.find(x=>x.id==='journal:'+id);return {questId:row.questId,id:row.id};})};}
function focusFixture(){const p=projection([activity('a'),activity('b',{questId:'quest:r'}),activity('c')],'automatic_candidates');const g=simple(p,[edge('start','a',1),edge('start','b',50),edge('start','c',50),edge('a','b',1),edge('b','c',1),edge('a','c',10),edge('c','b',1),edge('b','a',50),edge('c','a',50)]);const d=deps(p,{'journal:c':['a']});return {p,g,d};}
function focusPlan(f,mode=0,s=sequences(f.p),extra={}){return new TravelerJourneyPlanner().plan(f.p,f.d,f.g,options({questFocusMode:mode,preserveDestination:false,...extra}),s);}
function ids(r){return r.rows.map(x=>x.id.substr(8));}
test('nearby default and keep-mission mode produce different real route order',()=>{const f=focusFixture();assert.deepEqual(ids(focusPlan(f)),['a','b','c']);const grouped=focusPlan(f,1);assert.deepEqual(ids(grouped),['a','c','b']);assert.equal(grouped.questFocusApplied,true);assert.equal(grouped.questFocusMode,1);assert.equal(grouped.optimalWithinProvidedGraph,true);});
test('known non-interruptible and time-critical sequences stay contiguous in both modes',()=>{for(const mode of [0,1])for(const kind of ['non_interruptible','time_critical']){const f=focusFixture(),r=focusPlan(f,mode,sequences(f.p,[chain(f.p,['a','c'],kind)]));assert.deepEqual(ids(r),['a','c','b']);assert.equal(r.sequenceConstraintsEnforced,true);assert.equal(r.waitingAndActivityDurationKnown,false);}});
test('manual order remains exact and conflicting forced chain blocks guidance without mutation',()=>{const f=focusFixture();f.p.mode='manual';const before=JSON.stringify(f.p),r=focusPlan(f,1,sequences(f.p,[chain(f.p,['a','c'])]));assert.deepEqual(ids(r),['a','b','c']);assert.equal(r.reason,'verified_sequence_conflict');assert.deepEqual(r.legs,[]);assert.equal(r.manualOrderPreserved,true);assert.equal(JSON.stringify(f.p),before);});
test('manual legal expensive order is preserved in both preference modes',()=>{const f=focusFixture();f.p.mode='manual';for(const mode of [0,1]){const r=focusPlan(f,mode);assert.deepEqual(ids(r),['a','b','c']);assert.equal(r.optimized,false);}});
test('unknown sequence evidence cannot certify safe interruption or reorder',()=>{const f=focusFixture();f.p.rows=[f.p.rows[1],f.p.rows[0],f.p.rows[2]];const r=focusPlan(f,1,null);assert.deepEqual(ids(r),['b','a','c']);assert.equal(r.sequenceCoverage,'unknown');assert.equal(r.constraintsKnown,false);assert.equal(r.optimized,false);assert.equal(r.interruptionSafetyKnown,false);});
test('partial verified evidence still blocks a known forced-sequence violation',()=>{const f=focusFixture(),r=focusPlan(f,0,sequences(f.p,[chain(f.p,['a','c'])],'verified_partial_sequences'));assert.equal(r.reason,'verified_sequence_conflict');assert.equal(r.optimized,false);assert.equal(r.interruptionSafetyKnown,false);});
test('dependency edges beat grouping and cannot be silently skipped',()=>{const f=focusFixture();f.d.rows.find(x=>x.id==='journal:b').prerequisites=[{questId:'quest:q',id:'journal:a'}];f.d.rows.find(x=>x.id==='journal:c').prerequisites=[{questId:'quest:r',id:'journal:b'}];const r=focusPlan(f,1);assert.deepEqual(ids(r),['a','b','c']);const conflict=focusPlan(f,1,sequences(f.p,[chain(f.p,['a','c'])]));assert.equal(conflict.reason,'verified_sequence_conflict');assert.deepEqual(conflict.legs,[]);});
test('completed prefix satisfies sequence without reopening completed activity',()=>{const f=focusFixture();Object.assign(f.p.rows[0],{completed:true,automaticSelectable:false,reason:'completed'});const r=focusPlan(f,0,sequences(f.p,[chain(f.p,['a','c'])]));assert.ok(r.legs.every(x=>x.id!=='journal:a'));assert.equal(r.reason,'');assert.equal(r.rows.find(x=>x.id==='journal:a').completed,true);});
test('locked destination never jumps into the middle of a verified forced chain',()=>{const f=focusFixture(),r=focusPlan(f,0,sequences(f.p,[chain(f.p,['a','c'])]),{preserveDestination:true,destination:{questId:'quest:q',id:'journal:c'}});assert.notEqual(r.reason,'');assert.deepEqual(r.legs,[]);});
test('deferred sequence member blocks instead of silently dropping forced continuation',()=>{const f=focusFixture();Object.assign(f.p.rows[2],{postponed:true,automaticSelectable:false,reason:'postponed_level'});const r=focusPlan(f,0,sequences(f.p,[chain(f.p,['a','c'])]));assert.equal(r.reason,'sequence_member_not_eligible');assert.deepEqual(r.legs,[]);});
test('malformed foreign cyclic and missing sequence evidence is rejected',()=>{for(const mode of ['scope','kind','reference','missing','cycle','overlap']){const f=focusFixture(),s=sequences(f.p,[chain(f.p,['a','c'])]);if(mode==='scope')s.loadSerial++;if(mode==='kind')s.chains[0].kind='guessed';if(mode==='reference')s.chains[0].sourceReference='';if(mode==='missing')s.chains[0].members[1].id='journal:missing';if(mode==='cycle')s.chains.push(chain(f.p,['c','a']));if(mode==='overlap')s.chains.push(chain(f.p,['a','b']));assert.equal(focusPlan(f,1,s).applied,false,mode);}});
test('sequence array growth is bounded and never reads appended rows',()=>{const f=focusFixture(),s=sequences(f.p,[chain(f.p,['a','c'])]);let extra=0;Object.defineProperty(s.chains[0],'sourceReference',{get(){const x={};Object.defineProperty(x,'kind',{get(){extra++;return 'time_critical';}});s.chains.push(x);return 'fixture:current';}});assert.equal(focusPlan(f,0,s).reason,'sequences_changed');assert.equal(extra,0);});
test('sequence scope and focus mode changed during later graph reads reject publication',()=>{const f=focusFixture(),s=sequences(f.p),o=options({questFocusMode:1});Object.defineProperty(f.g,'sourceReference',{get(){s.checkpointRevision++;return 'fixture:changed';}});assert.equal(new TravelerJourneyPlanner().plan(f.p,f.d,f.g,o,s).reason,'sequences_changed');const x=focusFixture(),opt=options({questFocusMode:1});Object.defineProperty(x.g,'sourceReference',{get(){opt.questFocusMode=0;return 'fixture:changed';}});assert.equal(new TravelerJourneyPlanner().plan(x.p,x.d,x.g,opt,sequences(x.p)).reason,'focus_options_changed');});
test('invalid mode rejected and absent legacy mode means nearby',()=>{const f=focusFixture();for(const value of [-1,2,1.5,'1',NaN])assert.equal(focusPlan(f,value).reason,'invalid_options');assert.equal(new TravelerJourneyPlanner().plan(f.p,f.d,f.g,options(),sequences(f.p)).questFocusMode,0);});
test('larger bounded input never claims exhaustive optimization or violates a known chain',()=>{const f=focusFixture();for(let i=0;i<6;i++)f.p.rows.push(activity('z'+i));f.d=deps(f.p);f.g=null;const r=focusPlan(f,1,sequences(f.p,[chain(f.p,['a','c'])]));assert.equal(r.reason,'verified_sequence_conflict');assert.equal(r.optimized,false);assert.deepEqual(r.legs,[]);});
test('final focus getter cannot change projection after last scope check',()=>{const f=focusFixture(),o=options();let reads=0;Object.defineProperty(o,'questFocusMode',{get(){if(++reads===6)f.p.checkpointRevision++;return 1;}});const r=new TravelerJourneyPlanner().plan(f.p,f.d,f.g,o,sequences(f.p));assert.equal(r.applied,false);assert.equal(r.reason,'projection_changed');});
test('manual prerequisite correction violating forced chain is never offered',()=>{const f=focusFixture();f.p.mode='manual';f.p.rows=[f.p.rows[2],f.p.rows[0],f.p.rows[1]];f.d=deps(f.p);f.d.rows.find(x=>x.id==='journal:c').prerequisites=[{questId:'quest:r',id:'journal:b'}];const r=focusPlan(f,1,sequences(f.p,[chain(f.p,['a','c'])]));assert.deepEqual(ids(r),['c','a','b']);assert.equal(r.reason,'verified_sequence_conflict');assert.deepEqual(r.correction,[]);assert.equal(r.correctionRequiresAcceptance,false);assert.deepEqual(r.legs,[]);});
test('late sequence scope getter cannot publish into a changed projection',()=>{const f=focusFixture(),s=sequences(f.p);let reads=0;const revision=s.checkpointRevision;Object.defineProperty(s,'checkpointRevision',{get(){if(++reads===3)f.p.checkpointRevision++;return revision;}});const r=focusPlan(f,1,s);assert.equal(r.applied,false);assert.equal(r.reason,'projection_changed');});
if(failed)process.exit(1);console.log(passed+' actual quest focus cases');
'''
def run(source=None):return J.C.execute(J.support(source or SOURCE.read_text())+CASES)
def mutations():
 source=SOURCE.read_text()
 changes=[
  ('invalid_correction_offer','if(!sequenceOrder(proposedActive,sequence))','if(false)'),
  ('ignore_focus','legs,locked,best,sequence,focus);','legs,locked,best,sequence,0);'),
  ('ignore_sequence_ready',' || !sequenceReady(at,order,sequence)',''),
  ('assume_unknown_safe','deps.known && sequence.known','deps.known'),
  ('stale_focus_publication','if((options.questFocusMode==null?0:options.questFocusMode)!==opt.questFocusMode)','if(false)')]
 for name,before,after in changes:
  assert before in source,name
  r=run(source.replace(before,after))
  assert r.returncode!=0,'Surviving mutant '+name
  assert 'FAIL' in r.stdout+r.stderr,'Non-behavior failure '+name
  print('REJECTED '+name)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path);p.add_argument('--mutations',action='store_true');a=p.parse_args();r=run(a.source.read_text() if a.source else None);print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
 if a.mutations:mutations()

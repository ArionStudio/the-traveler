#!/usr/bin/env python3
"""Actual protected trial+entity service, mocked engine and protected-session boundary."""
import argparse,importlib.util,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('trail',ROOT/'test-world-route-trail.py');T=importlib.util.module_from_spec(spec);spec.loader.exec_module(T)
SOURCE=ROOT.parent/'verification/probes/traveler_world_trail_trial.ws'
def lower(source):
 source=re.sub(r'//[^\n]*','',source);source=re.sub(r'@(?:addField|addMethod|wrapMethod)\([^)]*\)','',source)
 source=source.replace('private var ','var ').replace('exec function ','function ')
 source=re.sub(r':\s*(?:CR4Game|CWorld|int|bool|TravelerGroundGuidance)(?=[\s,);{])','',source)
 for name in ['TravelerWorldTrailTrialCurrent','TravelerWorldTrailTick','TravelerWorldTrailClear','TravelerCheckpointProbeSafety','GetLocalTimeAsMilliseconds','GetWorld','TravelerGroundGuidanceRead','TravelerGroundGuidanceIntent']:
  source=re.sub(r'(?<!function )(?<![\w.])'+name+r'\(',name+'.call(game,',source)
 source=source.replace('.call(game,)','.call(game)');return source
FIXTURE=r'''
let travelerCheckpointProbeSessionToken,travelerTestClosePrepared,travelerTestLockOwned,travelerTestPauseOwned,travelerTestLockWorld,travelerTestPauseWorld,protection;
const oldSetup=setup;setup=function(){oldSetup();protection=true;travelerWorldTrailTrialRequest=travelerWorldTrailTrialSession=travelerWorldTrailTrialSerial=travelerWorldTrailTrialUntil=travelerWorldTrailTrialIssued=0;travelerWorldTrailTrialWorld=null;travelerCheckpointProbeSessionToken=101;travelerTestClosePrepared=false;travelerTestLockOwned=travelerTestPauseOwned=true;travelerTestLockWorld=travelerTestPauseWorld=world;Object.assign(game,{TravelerWorldTrailTrial,TravelerWorldTrailTrialCurrent});};
function TravelerCheckpointProbeSafety(token){boundary('safety');return protection&&token===travelerCheckpointProbeSessionToken?'':'unsafe';}function LogChannel(channel,text){assert.equal(channel,'TheTravelerProbe');assert.ok(text.includes('next_content_verified=false'));}
function trial(token=1,session=101){return TravelerWorldTrailTrial.call(game,token,session);}
'''
TESTS=r'''
test('one protected explicit trial binds original native serial without automatic product claims',()=>{assert.equal(trial(),true);assert.equal(created.length,0);OnTick.call(game);assert.equal(stockCalls,1);assert.equal(created.length,4);clock+=250;OnTick.call(game);assert.equal(created.length,8);});
test('bad session zero and consumed request cannot arm or replay a trial',()=>{assert.equal(trial(0),false);assert.equal(trial(1,999),false);assert.equal(trial(1),false);assert.equal(trial(2),true);assert.equal(trial(2),false);});
test('30sec expiry or backward clock clears only own trial art',()=>{for(const time of [31000,999]){setup();trial();OnTick.call(game);clock=time;OnTick.call(game);assert.equal(travelerWorldTrailTrialUntil,0);assert.ok(created.every(e=>e.destroyed));}});
test('protected pause loss after contact cannot leave displayed trial art',()=>{trial();hook=n=>{if(n==='trace')protection=false;};OnTick.call(game);assert.equal(travelerWorldTrailTrialUntil,0);assert.ok(created.every(e=>e.destroyed));});
test('newer trial during safety read remains intact under old tick cleanup',()=>{trial();const old=travelerWorldTrailTrialRequest;let once=false;hook=n=>{if(n==='safety'&&!once){once=true;hook=null;assert.equal(trial(old+1),true);}};OnTick.call(game);assert.equal(travelerWorldTrailTrialRequest,old+1);assert.equal(travelerWorldTrailTrialUntil,31000);assert.equal(travelerWorldTrailTrialSession,101);assert.equal(created.length,0);});
test('new route, End/closing, wrong protected world or sessiontoken ends trial',()=>{for(const change of [()=>snapshot.serial++,()=>travelerTestClosePrepared=true,()=>travelerTestLockWorld={},()=>travelerCheckpointProbeSessionToken++]){setup();trial();OnTick.call(game);change();clock+=250;OnTick.call(game);assert.equal(travelerWorldTrailTrialUntil,0);assert.ok(created.every(e=>e.destroyed));}});
test('last world getter swaps protected session and pure fence rejects immediately',()=>{trial();hook=n=>{if(n==='world')travelerCheckpointProbeSessionToken++;};assert.equal(TravelerWorldTrailTrialCurrent.call(game),false);});
test('last clock getter revokes protection before trial authority publication',()=>{hook=n=>{if(n==='clock')travelerTestPauseOwned=false;};assert.equal(trial(),false);assert.equal(travelerWorldTrailTrialUntil,0);assert.equal(created.length,0);});
if(failed)process.exit(1);console.log(passed+' actual protected real-entity trial cases passed');
'''
def run(source):return subprocess.run(['node','-e',T.FIXTURE+T.transpile(T.SOURCE.read_text())+lower(source)+FIXTURE+TESTS],capture_output=True,text=True,timeout=30)
def main():
 p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');a=p.parse_args();source=SOURCE.read_text()
 assert re.search(r'@wrapMethod\(CR4Game\)\s*function OnTick\(\)\s*\{',source)
 assert source.count('wrappedMethod();')==1 and 'SaveGame(' not in source and 'Unlock' not in source
 r=run(source);print(r.stdout,end='');print(r.stderr,end='');assert not r.returncode
 if a.mutations:
  for name,old,new in [('expiry','now >= travelerWorldTrailTrialUntil','false'),('backward clock','now < travelerWorldTrailTrialIssued','false'),('session pure fence','travelerCheckpointProbeSessionToken == session','true'),('newer trial cleanup','&& request == travelerWorldTrailTrialRequest && session == travelerWorldTrailTrialSession','')]:
   r=run(source.replace(old,new));assert r.returncode and 'FAIL' in r.stderr and 'SyntaxError' not in r.stderr,name;print('PASS mutant',name)
if __name__=='__main__':main()

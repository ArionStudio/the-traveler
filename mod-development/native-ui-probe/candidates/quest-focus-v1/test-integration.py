#!/usr/bin/env python3
"""Regression travel policies plus actual correlated Map journey acceptance."""
import importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
F=load('focus_cases',HERE/'test-focus.py');G=load('focus_glue',ROOT/'test-journey-glue.py');C=load('focus_integration_compose',HERE/'compose.py')
source=F.SOURCE.read_text()
def regression():
 # Existing fixture dependencies are authored test evidence. Declare the new
 # sequence absence evidence explicitly so these transport tests still exercise
 # their original fully-known optimization scenarios.
 p=F.J.program(source).replace('new TravelerJourneyPlanner().plan(p,d,g,o);','new TravelerJourneyPlanner().plan(p,d,g,o,d==null?null:{...scope(p),coverage:"verified_complete_sequences",chains:[]});')
 return F.J.C.execute(p)
def glue():
 G.J.SOURCE=F.SOURCE
 fragment=G.FRAGMENT.read_text();before=C.J.methods(fragment,r'\w+',None);after=C.J.methods((HERE/'MapMenu.as').read_text(),r'\w+',None)
 for n in ['jpConsumeProjection','GetTravelerJourneyPlan']:fragment=fragment.replace(before[n],after[n])
 G.TESTS=G.TESTS.replace('if(failed)process.exit(1);',r'''
 test('correlated policy carries native quest focus while absent producer remains unknown',()=>{const d=makeDriver(ready());request(d);d.rpReceive(payload(d,{questFocusMode:1}));const r=d.GetTravelerJourneyPlan();assert.equal(r.applied,true);assert.equal(r.questFocusMode,1);assert.equal(r.sequenceCoverage,'unknown');assert.equal(r.optimized,false);assert.equal(r.nativeSequenceProducerAvailable,false);});
 test('quest-focus getter replacing request cannot publish old journey settings',()=>{const d=makeDriver(ready());request(d);const p=payload(d);Object.defineProperty(p,'questFocusMode',{get(){d.RequestTravelerRouteCandidatePolicy(2,false);return 1;}});d.rpReceive(p);assert.equal(d.GetTravelerJourneyPlan().applied,false);});
 if(failed)process.exit(1);
 ''')
 return G.execute(fragment)
if __name__=='__main__':
 for r in [regression(),F.J.pipeline(source),glue()]:print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0

#!/usr/bin/env python3
"""Run the real composed journal frame while an actual adapter read is pending."""
from pathlib import Path
import argparse,importlib.util
ROOT=Path(__file__).resolve().parent
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
D=load('async_destination',ROOT/'test-destination-glue.py')
J=load('async_journal',ROOT/'compose-journal-browser.py')
def run(map_source):
    method=J.methods(map_source,r'wjFrame',None)['wjFrame']
    fields="let wjClockFailed=false,wjLastTick=-1,wjRequestStarted=-1,wjOwnerWanted=false,wjPendingSeed='',wjSeedCounter=0,wpRequestFailed=false,wpHasSnapshot=true;function wmFrame(){return false;}function wjNextNonce(){return ++wjNonce;}function wmCatalogueStart(n){return wmAdapter.beginCatalogue(n).applied===true;}"
    driver=D.driver(D.SOURCE.read_text()).replace(' publishRows();ndInit();',fields+D.lower(method)+'\n publishRows();ndInit();').replace(' destinationFrame(){',' journalFrame(){wjRenderWanted=false;wjFrame({});},destinationFrame(){')
    tests=D.C.FIXTURES+D.C.M.FIXTURE+r'''
const a=ready();addOne(a);addOne(a,'b',5,[stop('a'),stop('b')]);const d=destinationDriver(a,true);
assert.equal(d.RequestTravelerNextDestination(),true);
const command=d.pendingRead();assert.equal(command.event,'OnPlannerReadManualSelection');
d.journalFrame();assert.equal(d.state().refreshWanted,true,'pending native read must preserve the queued catalogue refresh');
d.destinationFrame();assert.ok(d.state().flow,'the owned read must not cancel Next');
d.finishRead();for(let i=0;i<8;i++)d.pump();
assert.equal(d.state().flow,null);assert.equal(d.state().message,'');
assert.equal(d.events.filter(e=>e.name==='OnPlannerBeginRoutePolicy').length,1);
assert.equal(d.events.filter(e=>e.name==='OnPlannerBeginObjectiveFollow').length,0);
console.log('PASS real journal frame preserves refresh across an asynchronous actual adapter read');
'''
    return D.C.execute(D.C.program(D.C.POLICY.read_text(),D.C.ADAPTER.read_text())+D.C.transpile(D.N.SOURCE.read_text(),'TravelerNextDestination')+driver+tests)
def main():
    p=argparse.ArgumentParser();p.add_argument('--map-source',type=Path,required=True);a=p.parse_args();source=a.map_source.read_text();r=run(source);print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
    changed=source.replace('if(wmFrame(now) || wmPendingCommand!=null) return;','if(wmFrame(now)) return;');assert changed!=source;r=run(changed);assert r.returncode!=0 and 'pending native read must preserve' in r.stderr;print('PASS mutation rejects clearing refresh during pending native read')
if __name__=='__main__':main()

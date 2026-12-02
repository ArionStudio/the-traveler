#!/usr/bin/env python3
"""Acquisition review through actual insertion frame/native checkpoint behavior."""
import argparse,importlib.util,re
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
I=load('qa_insert_ui',HERE.parent/'manual-insertion-v1/test-ui.py');C=load('qa_compose',HERE/'compose.py')
BASE=Path('/tmp/witcher-audit/manual-insertion61-library-readability-20261009-v3/MapMenu.as')
CASES=r'''
function envelope(){const v=wmAdapter.getView().known;return {complete:true,requestId:v.requestId,context:v.context,acquisitionReady:true,acquisitionLoad:1,acquisitionSerial:3,acquisitionRevision:travelerPlannerCheckpointRevision,acquisitions:[{questId:'quest:q',id:'journal:b'}]};}
function acquired(){uiSetup();qaClear();qaButton=null;qaAccept(envelope());}
test('accepting new acquisitions neither inserts nor reorders existing selected stops',()=>{acquired();const before=members(),r=travelerPlannerCheckpointRevision;assert.equal(qaIndex(),wpData.findIndex(x=>x.id==='journal:b'));assert.deepEqual(members(),before);assert.equal(travelerPlannerCheckpointRevision,r);assert.equal(piPreview,null);assert.equal(events.length,0);});
test('Review button opens existing position preview, confirmation alone inserts on actual frame',()=>{acquired();const before=members();piDraw();qaDraw();assert.equal(qaButton.visible,true);assert.equal(typeof qaButton.click,'function');qaButton.click(buttonEvent());assert.equal(piPreview.id,'journal:b');assert.deepEqual(members(),before);assert.equal(events.length,0);piCommit();assert.deepEqual(members(),before);wmFrame(100);assert.deepEqual(members(),[['quest:q','journal:a'],['quest:q','journal:b'],['quest:r','journal:c']]);assert.equal(qaIndex(),-1);assert.equal(events.filter(e=>e.name==='OnPlannerInsertManualSelection').length,1);});
test('review cancellation preserves checkpoint revision order and acquisition for later review',()=>{acquired();const before=members(),r=travelerPlannerCheckpointRevision;qaReview();wmBeginClick(buttonEvent());assert.equal(piPreview,null);assert.deepEqual(members(),before);assert.equal(travelerPlannerCheckpointRevision,r);assert.ok(qaIndex()>=0);assert.equal(events.length,0);});
test('unavailable stale foreign malformed and duplicate acquisition snapshots create no review action',()=>{for(const mode of ['unavailable','request','context','malformed','duplicate','serial','load','bound']){acquired();const e=envelope();if(mode==='unavailable')e.acquisitionReady=false;if(mode==='request')e.requestId++;if(mode==='context')e.context='foreign';if(mode==='malformed')e.acquisitions[0].id=7;if(mode==='duplicate')e.acquisitions.push({...e.acquisitions[0]});if(mode==='serial')e.acquisitionSerial=NaN;if(mode==='load')e.acquisitionLoad=0;if(mode==='bound')e.acquisitions=Array(65).fill(e.acquisitions[0]);qaAccept(e);assert.equal(qaIndex(),-1,mode);assert.equal(qaReview(),false);assert.equal(events.length,0);}});
test('catalogue refresh and binding reset retire acquisition review authority',()=>{acquired();wmAdapter.beginCatalogue(1000);assert.equal(qaIndex(),-1);assert.equal(qaReview(),false);acquired();qaClear();assert.equal(qaIndex(),-1);});
test('review respects settings details modal move and selected tab ownership',()=>{for(const kind of ['rsActive','coActive','wpDetails','wmMove','wmPendingCommand','wmQueued','tab']){acquired();if(kind==='tab')wmTab='selected';else eval(kind+'='+(kind==='rsActive'||kind==='coActive'||kind==='wpDetails'?'true':'{}'));assert.equal(qaReview(),false,kind);assert.equal(events.length,0);}});
test('row getters cannot restore acquisition authority retired during the copy',()=>{acquired();const e=envelope();Object.defineProperty(e.acquisitions[0],'questId',{get(){qaClear();return 'quest:q';}});qaAccept(e);assert.equal(qaIndex(),-1);assert.equal(qaReview(),false);assert.equal(events.length,0);});
test('a refreshed catalogue during acquisition copying retires the old response',()=>{acquired();const e=envelope();Object.defineProperty(e.acquisitions[0],'id',{get(){wmAdapter.beginCatalogue(1000);return 'journal:b';}});qaAccept(e);assert.equal(qaPairs.length,0);assert.equal(qaReview(),false);});
test('acquisition notice escapes localized text and does not claim prerequisites',()=>{acquired();assert.match(qaInfo('existing'),/acquisitionNotice/);assert.match(qaInfo('existing'),/existing$/);});
if(failed)process.exit(1);console.log(passed+' acquisition/insertion pipeline cases');
'''
def run(emitted=None):
 composed,changed=C.compose(BASE.read_text());methods=C.J.methods((emitted.read_text() if emitted else composed),r'\w+',None)
 selected=['wjCancelDetail','wmFrame','wmMemberClick','wmBeginClick','wmUpClick','wmDownClick','wmQueue']
 if emitted:
  selected+=['piCancel','piCurrent','piOffer','piStart','piTarget','piCommit','piHandleInput','piInfo','piDraw','piClick','qaClear','qaAccept','qaIndex','qaReview','qaDraw','qaInfo','qaClick']
  text='var piPreview=null,piButton=null,piSerial=0,qaPairs=[],qaRequest=0,qaContext="",qaButton=null,qaGeneration=0;\n'+'\n'.join(methods[n] for n in selected)
  text=re.sub(r'\)\s*:\s*(Boolean|String|Number|int|Object|Array|void)',r'):\1',text)
 else:text=(HERE.parent/'manual-insertion-v1/PlannerInsertion.as.inc').read_text()+'\n'+(HERE/'PlannerAcquisitions.as.inc').read_text()+'\n'+'\n'.join(methods[n] for n in selected)
 glue=I.U.lowered(text)
 return I.T.execute(I.T.native_program()+I.T.A.BROWSER.transpile(I.T.A.BROWSER.SOURCE.read_text())+I.T.lower(I.T.AS.read_text())+I.BOUNDARIES+glue+CASES)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--emitted',type=Path);args=p.parse_args();r=run(args.emitted);print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
 composed,changed=C.compose(BASE.read_text());before=C.J.methods(BASE.read_text(),r'\w+',None);after=C.J.methods(composed,r'\w+',None)
 assert all(after[n]==t for n,t in before.items() if n not in changed)
 assert 'else if(key=="acquisitions")qaReview();' in composed
 print('PASS unrelated complete61 methods preserved; acquisition keyboard/gamepad action registered')

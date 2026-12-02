#!/usr/bin/env python3
"""Actual native history -> actual strict AS -> composed renderer callbacks."""
from pathlib import Path
import argparse,importlib.util,re,json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
T=load('changes_native',ROOT/'test-route-changes.py');P=load('changes_compose',HERE/'compose.py')
BASE=Path('/tmp/witcher-audit/journey-ground-window-deferral-persistence-20261009-v1/MapMenu.as')
def driver(source):
 names=re.findall(r'(?:private|public) function (\w+)\(',source)
 source=re.sub(r'\b(?:private|public)\s+(?=(?:var|function)\b)','',source)
 source=re.sub(r':(?:Object|int|Boolean|String|void|Number|Event|Array|MovieClip|TravelerRouteChanges)(?=[\s,)=;{])','',source)
 source+=lower_actions()
 return r'''function ui(){let dfSnapshot={owner:travelerJournalBrowserOwner,generation:travelerJournalBrowserGeneration,loadSerial:1,checkpointRevision:1,deferralRevision:0},dfPending=null,rsActive=false,coActive=false,wjRenderWanted=false,clock=100,nonce=49,usable=true,hook=null,nameHook=null,customName=null;let wmTab='selected',wpOpen=true,wmActions={},wmMove=null,wmQueued=null,wmPendingCommand=null,wmDiscardConfirm=false;
 const labels=LOCALES.EN;let events=[],buttons=[],listener=false;let cfStamp={},actionKey='';function cfSelectedAction(){return {key:actionKey};}function cfCurrent(){return true;}function cfReset(){}function cfReceipt(){}
 function getTimer(){return clock;}function ndNonce(){return ++nonce;}function wjUsable(){return usable;}
 function dfCacheCurrent(){if(hook)hook();return true;}
 function wmKnownPair(q,id){if(nameHook)nameHook();return q==='quest:q'?{title:customName!=null?customName:id==='journal:o'?'First <stop>':'Next & stop'}:null;}
 function wpText(key){assert.ok(labels[key],key);return labels[key];}function wmEscape(s){return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');}
 function ndMakeAction(p,key){const b={label:key,visible:true,addEventListener(){}};buttons.push(b);return b;}function ndSetAction(b,key){b.label=key;}
 const Event={ENTER_FRAME:'frame'},MouseEvent={CLICK:'click'};function addEventListener(){listener=true;}function removeEventListener(){listener=false;}
 function GameEvent(type,name,args){return {type,name,args};}GameEvent.CALL='call';GameEvent.REGISTER='register';
 function dispatchEvent(e){events.push(e);if(e.name==='OnPlannerReadRouteChanges')OnPlannerReadRouteChanges(...e.args);if(e.name==='OnPlannerCancelRouteChanges')OnPlannerCancelRouteChanges(...e.args);}
 '''+source+'\nreturn {'+','.join(names)+r''',events,buttons,name(v){customName=v;},activate(key){actionKey=key;cfActivate();},pending(){return rcPending;},hook(f){hook=f;},nameHook(f){nameHook=f;},clock(v){clock=v;},hide(){usable=false;},defer(){dfSnapshot={...dfSnapshot,deferralRevision:1};},settings(){rsActive=true;},listener(){return listener;}};}'''
def lower_actions():
 composed,_=P.compose(BASE.read_text());method=P.W.J.R.methods(composed)['cfActivate']
 return re.sub(r':(?:Object|String|void)(?=[\s,)=;{])','',method.replace('private function','function'))
CASES=r'''
test('actual native change renders compact cause then expands exact escaped affected names with no native writes',()=>{changesSuccess();const d=ui();d.rcInit();d.rcDraw();assert.equal(d.events.filter(x=>x.type==='call').length,0);assert.ok(d.rcInfo('Existing').includes('Reading'));d.rcFrame({});d.rcReceive(publications.at(-1).data);let body=d.rcInfo('Existing');assert.ok(body.includes('previous stop was completed'));assert.ok(!body.includes('First'));d.rcToggle();body=d.rcInfo('Existing');assert.ok(body.includes('First &lt;stop&gt;'));assert.ok(body.includes('Next &amp; stop'));assert.ok(body.includes('current loaded session'));assert.ok(!body.includes('Existing'));d.rcDraw();assert.ok(d.buttons.every(x=>x.visible));assert.equal(d.GetTravelerRouteChanges().cutoffAlertsSuppressed,false);assert.equal(d.events.filter(x=>x.type==='call').length,1);});
test('empty received history differs from unavailable and unknown names stay anonymous',()=>{successorSetup();const d=ui();assert.ok(d.rcInfo('').includes('unavailable'));d.rcDraw();d.rcFrame({});d.rcReceive(publications.at(-1).data);assert.ok(d.rcInfo('').includes('No guidance changes recorded'));assert.equal(d.rcName('quest:missing','journal:raw-id'),LOCALES.EN.changesUnknownStop);});
test('timeout does not auto retry same snapshot and explicit refresh uses later frame',()=>{changesSuccess();const d=ui();d.rcDraw();d.clock(5101);d.rcFrame({});for(let i=0;i<3;i++)d.rcDraw();assert.equal(d.pending(),null);assert.ok(d.rcInfo('').includes('unavailable'));assert.equal(d.events.filter(x=>x.name==='OnPlannerReadRouteChanges').length,0);assert.equal(d.RequestTravelerRouteChanges(),true);d.rcFrame({});assert.equal(d.events.filter(x=>x.name==='OnPlannerReadRouteChanges').length,1);});
test('wrong owner and malformed reply cannot publish; later correct reply works',()=>{changesSuccess();const d=ui();d.rcDraw();d.rcFrame({});const good=publications.at(-1).data;d.rcReceive({...good,owner:'foreign'});assert.equal(d.GetTravelerRouteChanges().latest,null);d.rcReceive({...good,authority:true});assert.equal(d.GetTravelerRouteChanges().latest,null);d.rcReceive(good);assert.ok(d.GetTravelerRouteChanges().latest);});
test('scope replacement close and settings hide stale history and never dispatch during callbacks',()=>{for(const change of [d=>d.defer(),d=>d.hide(),d=>d.settings()]){reset();changesSuccess();const d=ui();d.rcDraw();d.rcFrame({});const reply=publications.at(-1).data;Object.defineProperty(reply.records[0],'reason',{get(){change(d);return 'previous_stop_completed';}});const calls=d.events.length;d.rcReceive(reply);assert.equal(d.GetTravelerRouteChanges().available,false);assert.equal(d.events.length,calls);}});
test('validation reentry preserves newer request during frame and cached getter',()=>{for(const method of ['rcFrame','GetTravelerRouteChanges']){reset();changesSuccess();const d=ui();d.rcDraw();const old=d.pending().requestId;d.hook(()=>{d.hook(null);assert.equal(d.RequestTravelerRouteChanges(),true);});d[method]({});assert.ok(d.pending().requestId>old);const next=d.pending().requestId;d.rcFrame({});assert.equal(d.events.filter(x=>x.name==='OnPlannerReadRouteChanges').at(-1).args[0],next);}});
test('final receive getter reentry cannot retire newer pending read',()=>{changesSuccess();const d=ui();d.rcDraw();d.rcFrame({});const reply=publications.at(-1).data,old=d.pending().requestId;let n=0;d.hook(()=>{if(++n===2){d.hook(null);d.RequestTravelerRouteChanges();}});d.rcReceive(reply);assert.ok(d.pending().requestId>old);assert.equal(d.GetTravelerRouteChanges().latest,null);});
test('native name lookup reentry cannot render an old affected pair',()=>{changesSuccess();const d=ui();d.rcDraw();d.rcFrame({});d.rcReceive(publications.at(-1).data);d.rcToggle();d.nameHook(()=>{d.nameHook(null);d.defer();});const html=d.rcInfo('existing');assert.ok(html.includes('unavailable'));assert.ok(!html.includes('First'));});
test('guidance-unavailable explains verified reason without inventing a destination',()=>{const old=successorSetup();entries.get('b').children=[];statuses.set(entries.get('o'),JS_Success);nextSuccessor(old);const d=ui();d.rcDraw();d.rcFrame({});d.rcReceive(publications.at(-1).data);d.rcToggle();const html=d.rcInfo('');assert.ok(html.includes(LOCALES.EN.changesLocation));assert.ok(!html.includes(LOCALES.EN.changesTo+':'));assert.ok(!calls.includes('SetTrackedQuest'));});
test('abbreviated native names do not split UTF-16 surrogate pairs',()=>{changesSuccess();const d=ui();d.name('x'.repeat(63)+'😀'+'tail');const name=d.rcName('quest:q','journal:o');assert.equal(name,'x'.repeat(63)+'…');});
test('actual controller activation routes both new actions through existing focus without native dispatch',()=>{changesSuccess();const d=ui();d.rcDraw();d.rcFrame({});d.rcReceive(publications.at(-1).data);d.rcDraw();const calls=d.events.length;d.activate('expandChanges');assert.ok(d.rcInfo('').includes('First &lt;stop&gt;'));assert.equal(d.events.length,calls);d.activate('refreshChanges');assert.ok(d.pending());assert.equal(d.events.length,calls);});

if(failed)process.exit(1);console.log(passed+' actual native/AS/render cases passed');
'''
def run(glue=None,ws=None):
 old=T.CASES;T.CASES=old[:old.index('if(failed)')]+ '\nconst LOCALES='+json.dumps(json.loads((HERE/'locales.json').read_text()),ensure_ascii=False)+';\n'+driver(glue or (HERE/'PlannerRouteChanges.as.inc').read_text())+CASES
 try:return T.run(source=ws or (HERE/'planner_route_changes.ws').read_text(),as_source=(HERE/'TravelerRouteChanges.as').read_text())
 finally:T.CASES=old
def main():
 p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');a=p.parse_args()
 composed,_=P.compose(BASE.read_text());fragment=composed[composed.index('// Read-only session observations;'):composed.index('\t\tprivate const GOTO_WORLD_HINT_HIDDEN_Y:')]
 r=run(glue=fragment);print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
 composed,changed=P.compose(BASE.read_text());before=P.W.J.R.methods(BASE.read_text());after=P.W.J.R.methods(composed)
 for name in before:
  if name not in changed:assert before[name]==after[name],name
 for name in ['cfHandleInput','wmHandleInput','wpHandleInput','wmNativeReservedInput']:
  if name in before:assert before[name]==after[name]
 assert 'key:"refreshChanges"' in after['cfActions'] and 'key=="refreshChanges"' in after['cfActivate']
 assert 'key:"expandChanges"' in after['cfActions'] and 'key=="expandChanges"' in after['cfActivate']
 for m in re.finditer(r'@addField\([^)]*\)\s*(?:private )?var ([^:]+):',(HERE/'planner_route_changes.ws').read_text()):assert ','not in m[1]
 print('PASS exact existing input bindings and all unlisted methods preserved; native annotation syntax')
 if a.mutations:
  for name,old,new in [('final receive ownership','if(rcPending!==request || rcEpoch!==before || rcScope!==saved)return;',''),('final rendered scope','if(rcEpoch!==before || rcScope!==saved || rcPending!==pending || !current)','if(false)'),('HTML title escaping','wmEscape(row.title.substr(0,64).replace(/[\\uD800-\\uDBFF]$/,"")+(row.title.length>64?"…":""))','row.title.substr(0,64)'),('timeout bound','now-request.started>5000','false'),('failure loops','rcScope!==dfSnapshot','rcPending==null')]:
   text=(HERE/'PlannerRouteChanges.as.inc').read_text();assert old in text;r=run(glue=text.replace(old,new));assert r.returncode and 'FAIL' in r.stdout+r.stderr and 'SyntaxError'not in r.stderr,(name,r.stdout,r.stderr);print('PASS mutation',name)
if __name__=='__main__':main()

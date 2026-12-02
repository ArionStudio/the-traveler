from pathlib import Path
import argparse,importlib.util,re,subprocess,json
HERE=Path(__file__).parent
spec=importlib.util.spec_from_file_location('smallfix_compose',HERE/'compose.py');C=importlib.util.module_from_spec(spec);spec.loader.exec_module(C)
spec=importlib.util.spec_from_file_location('smallfix_lower',C.ROOT/'test-run-preferences-ui.py');L=importlib.util.module_from_spec(spec);spec.loader.exec_module(L)
PRE=r'''
const assert=require('node:assert/strict');let count=0;function test(n,f){setup();f();count++;console.log('PASS '+n);}
let wpPanel,wpOpen,cfZone,cfStamp,cfFrame,action,invalid,coActive,rsActive,wpDetails,wpRows,cpView,rows;
let wmKnownButton=null,wmSelectedButton=null,wmMemberButton=null,wmBeginButton=null,wmUpButton=null,wmDownButton=null;
function cfReset(){cfZone='rows';}function wmHideShortcut(){}function cfCurrent(){return true;}function cfSelectedAction(){return action;}function cfInvalidate(){invalid++;cfZone='rows';}function cfReceipt(){}function cfMouseReset(){}
function cpCurrent(v){return v===cpView;}function cpOptions(){return rows;}function cpText(k){return {title:'Planned choices',unavailable:'Verified choice options are unavailable for this view.',loading:'Loading.',failed:'Read failed.'}[k]||k;}function wmEscape(x){return String(x).replaceAll('&','&amp;').replaceAll('<','&lt;');}
function setup(){wpPanel={};wpOpen=true;cfZone='actions';cfStamp={};coActive=rsActive=wpDetails=false;wpRows=[];invalid=0;rows=[];cpView={message:'unavailable'};action=null;cfFrame={x:0,y:0,visible:false,tfObjective:{},mcBackground:{},mcPinIcon:{},mcTrackIndicator:{},mcSelection:{}};}
function bounds(fraction=0){const a=cfFrame.mcSelection;a.getBounds=p=>{assert.equal(p,wpPanel);return {x:cfFrame.x+a.x-a.width*fraction,y:cfFrame.y+a.y-a.height*fraction,width:a.width,height:a.height}};return a;}
'''
CASES=r'''
test('empty unavailable view renders message once',()=>{const text=cpInfo('previous');assert.equal(text,'Planned choices<br><br>Verified choice options are unavailable for this view.');});
test('distinct loading and failure status remain before unavailable explanation',()=>{for(const message of ['loading','failed']){cpView.message=message;const text=cpInfo('');assert.equal(text.split(cpText('unavailable')).length-1,1);assert.ok(text.indexOf(cpText(message))<text.indexOf(cpText('unavailable')));}});
test('closed or retired view retains original information',()=>{cpView=null;assert.equal(cpInfo('original'),'original');});
test('plain action uses visible background despite wider invisible native children',()=>{
 for(const fraction of [0,.5,1])for(const target of [{x:100,y:20,width:88,height:32},{x:-140,y:270,width:280,height:70},{x:17,y:-5,width:388,height:90}]){
  const art=bounds(fraction);let wholeReads=0;action={button:{visible:true,ndPlainAction:true,mcBackground:{visible:true,getBounds(p){assert.equal(p,wpPanel);return {...target}}},getBounds(){wholeReads++;return {x:target.x-90,y:target.y-12,width:target.width+90,height:target.height+12}}}};
  cfDraw();assert.equal(invalid,0);assert.equal(wholeReads,0);assert.deepEqual(art.getBounds(wpPanel),{x:target.x-4,y:target.y-4,width:target.width+8,height:target.height+8});
 }
});
test('native feedback buttons retain complete native bounds',()=>{const target={x:35,y:16,width:140,height:36};const art=bounds(.5);action={button:{visible:true,ndPlainAction:false,getBounds(){return {...target}}}};cfDraw();assert.deepEqual(art.getBounds(wpPanel),{x:31,y:12,width:148,height:44});});
test('missing or invisible plain background retires focus without borrowing native children',()=>{for(const b of [null,{visible:false}]){setup();bounds();action={button:{ndPlainAction:true,mcBackground:b,getBounds(){throw Error('must not measure hidden native children')}}};cfDraw();assert.equal(invalid,1);assert.equal(cfFrame.visible,false);}});
test('invalid visible background dimensions retain existing focus bounds guard',()=>{for(const target of [{width:0,height:32},{width:601,height:32},{width:100,height:181}]){setup();bounds();action={button:{ndPlainAction:true,mcBackground:{visible:true,getBounds(){return {x:0,y:0,...target}}}}};cfDraw();assert.equal(invalid,1);}});
console.log(count+' targeted source-body cases');
'''
def run(source):
 m=C.J.methods(source,r'\w+',None);body=m['cfDraw']+'\n'+m['cpInfo'];body=re.sub(r':\s+(\w+)',r':\1',body);body=L.lower(body).replace(':Rectangle','')
 return subprocess.run(['node','-e',PRE+body+CASES],text=True,capture_output=True,timeout=30)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--mutants',action='store_true');a=p.parse_args();s=a.source.read_text();r=run(s);print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
 if a.mutants:
  # Source reversions prove that each observed native defect is detected.
  base=(Path('/mnt/data/user/agent-state/the-traveler/combined66-choice-diagnostics-20261010-v1/choice-build/MapMenu.as')).read_text();before=C.J.methods(base,r'\w+',None);after=C.J.methods(s,r'\w+',None)
  for n in ['cfDraw','cpInfo']:
   mutant=s.replace(after[n],before[n],1);r=run(mutant);assert r.returncode!=0,n;print('REJECTED baseline '+n+' regression')

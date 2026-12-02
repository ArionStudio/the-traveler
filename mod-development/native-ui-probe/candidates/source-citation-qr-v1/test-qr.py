"""Run actual AS decisions and independently decode recorded drawing commands."""
from pathlib import Path
import argparse,importlib.util,subprocess,json,re
HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('qr_compose',HERE/'compose.py');C=importlib.util.module_from_spec(s);s.loader.exec_module(C)
s=importlib.util.spec_from_file_location('qr_lower',HERE.parents[1]/'test-run-preferences-ui.py');B=importlib.util.module_from_spec(s);s.loader.exec_module(B)
BASE=Path('/tmp/witcher-audit/source-citation64-linux-20261010-v3/MapMenu.as')
PRE=r'''
const assert=require('node:assert/strict'); const int=x=>Number(x)|0,uint=x=>Number(x)>>>0;let passed=0,hook=null;
let scView,scSources,scStamp,scSerial=1,wpDetails=true,wpOpen=true;
const CoreComponent={isArabicAligmentMode:false};
function Sprite(){this.visible=false;let color=0;this.commands=[];this.graphics={beginFill:c=>color=c,endFill(){},drawRect:(x,y,w,h)=>this.commands.push({x,y,w,h,color})};}
function row(){return {visible:true,mcBackground:{x:0.85},mcSelection:{},mcPinIcon:{},mcTrackIndicator:{},tfObjective:{defaultTextFormat:{},textHeight:50,setTextFormat(f){this.format=f;},set htmlText(t){this.content=t;this.widthWhenTextSet=this.width;}},setData(){},validateNow(){},addChild(c){this.child=c;}};}
let wpInfo=row();
function scAvailable(){if(hook){let f=hook;hook=null;f();}return wpOpen && wpDetails;}
function setup(){wpOpen=wpDetails=true;hook=null;scSources=[{claimId:'lena-boundary',canonicalHttps:'https://witcher.fandom.com/wiki/On_Death%27s_Bed',sourceKind:'community-wiki',verificationState:'source-conflict'}];scStamp={};scView={sources:scSources,stamp:scStamp};scSerial++;wpInfo.visible=true;CoreComponent.isArabicAligmentMode=false;}
function test(n,f){setup();f();passed++;console.log('PASS '+n);}
'''
CASES=r'''
test('exact visible article draws opaque quiet zone and bounded squares',()=>{qrDraw();assert.ok(qrClip.visible);assert.equal(qrClip.mouseEnabled,false);assert.equal(qrClip.mouseChildren,false);assert.deepEqual(qrClip.commands[0],{x:0,y:0,w:123,h:123,color:0xffffff});assert.ok(qrClip.commands.length>300);for(const c of qrClip.commands.slice(1)){assert.equal(c.color,0);assert.equal(c.w,3);assert.equal(c.h,3);assert.ok(c.x>=12&&c.y>=12&&c.x+c.w<=111&&c.y+c.h<=111);}});
test('wrapped body and QR fit negative-coordinate native background without overlap',()=>{wpSetText(wpInfo,'source',false,true,420,0,-1,320);qrDraw();let f=wpInfo.tfObjective;assert.equal(f.width,249);assert.equal(f.widthWhenTextSet,249);assert.equal(f.height,123);assert.ok(f.x+f.width+16<=qrClip.x+0.001);assert.ok(qrClip.x+123<=wpInfo.mcBackground.x-16+0.001);assert.ok(wpInfo.mcBackground.height>=133);});
test('Back restores full text width and hides QR',()=>{scView=null;wpSetText(wpInfo,'details',false,true,420,0,-1,320);qrDraw();assert.equal(wpInfo.tfObjective.width,388);assert.equal(qrClip.visible,false);});
test('foreign changed hidden and multi-source metadata never reuse old QR',()=>{for(const k of ['claimId','canonicalHttps','sourceKind','verificationState']){setup();scSources[0][k]='changed';qrDraw();assert.equal(qrClip.visible,false,k);}setup();scSources.push({...scSources[0]});qrDraw();assert.equal(qrClip.visible,false);setup();wpOpen=false;qrDraw();assert.equal(qrClip.visible,false);});
test('ownership callback cannot draw retired source',()=>{hook=()=>{scSerial++;scView=null;};qrDraw();assert.equal(qrClip.visible,false);});
test('retired final draw does not hide a newer visible source',()=>{const original=scAvailable;let calls=0;scAvailable=()=>{if(++calls===2){setup();qrDraw();}return original();};qrDraw();scAvailable=original;assert.equal(qrClip.visible,true);});
test('retired layout callback cannot replace a newly drawn detail',()=>{hook=()=>{scSerial++;scView=null;wpSetText(wpInfo,'NEW DETAILS',false,true,420,0,-1,320);};wpSetText(wpInfo,'OLD SOURCE',false,true,420,0,-1,320);assert.equal(wpInfo.tfObjective.content,'NEW DETAILS');assert.equal(wpInfo.tfObjective.width,388);});
test('redraw reuses geometry without adding children or drawing commands',()=>{qrDraw();const clip=qrClip,count=clip.commands.length;qrDraw();assert.equal(qrClip,clip);assert.equal(qrClip.commands.length,count);});
test('Arabic layout retains right alignment in separate non-overlapping column',()=>{CoreComponent.isArabicAligmentMode=true;wpSetText(wpInfo,'article',false,true,420,0,-1,320);qrDraw();assert.equal(wpInfo.tfObjective.format.align,'right');assert.ok(wpInfo.tfObjective.x+wpInfo.tfObjective.width<qrClip.x);});
console.log('DRAW_JSON '+JSON.stringify(qrClip.commands));console.log(passed+' QR behavior cases; native rendering pending');
'''
def main():
 p=argparse.ArgumentParser();p.add_argument('--emitted',type=Path);p.add_argument('--commands-output',type=Path);args=p.parse_args()
 source=args.emitted.read_text() if args.emitted else C.compose(BASE.read_text())[0]
 methods=C.J.methods(source,r'\w+',None)
 fragment='private var qrClip:Sprite;\n'+'\n'.join(methods[n] for n in ['qrHide','qrCurrent','qrDraw','wpSetText'])
 fragment=re.sub(r':\s+(Sprite|MovieClip|InputFeedbackButton|InputEvent|InputDetails|Object|int|Boolean|String|void|Number|MouseEvent|Event|Array|Function|TextFormat|TextField|uint)',r':\1',fragment)
 program=PRE+B.lower(fragment).replace(':uint','')+CASES
 result=subprocess.run(['node','-e',program],text=True,capture_output=True,timeout=30)
 if result.returncode:raise RuntimeError(result.stdout+result.stderr)
 commands=None
 for line in result.stdout.splitlines():
  if line.startswith('DRAW_JSON '):commands=json.loads(line[10:])
  else:print(line)
 if args.commands_output:args.commands_output.write_text(json.dumps(commands)+'\n')
 if not args.emitted:
  for name,old,new in [('scope','row.claimId=="lena-boundary"','true'),('bounds','width - 32 - (citationQR ? 139 : 0)','width - 32'),('opacity','beginFill(0xFFFFFF,1)','beginFill(0x000000,1)')]:
   assert old in program
   r=subprocess.run(['node','-e',program.replace(old,new)],text=True,capture_output=True,timeout=30)
   assert r.returncode and 'SyntaxError' not in r.stderr,name
   print('PASS mutant '+name)
if __name__=='__main__':main()

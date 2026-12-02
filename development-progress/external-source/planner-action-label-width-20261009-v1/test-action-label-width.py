#!/usr/bin/env python3
"""Run actual private ndSetAction and unchanged wpSetText against field metrics.

The TextField fitting boundary is modeled, not a native font/render proof.
The real observed Checkpoint break is linked in the private package report.
"""
from pathlib import Path
import importlib.util, subprocess, re, argparse

ROOT = Path(__file__).resolve().parent
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

R = load('repair_label_width', ROOT / 'repair-action-label-width.py')
D = load('repair_label_lower', ROOT / 'test-destination-glue.py')
BASE = Path('/mnt/data/user/agent-state/the-traveler/checkpoint-routing-20261009-v1/MapMenu.as')
PRE = r'''
const assert=require('node:assert/strict');
let wpDetails=false;const uint=Number;const CoreComponent={isArabicAligmentMode:false};
const labels={plannerMetadataTitle:'Checkpoint',runSettingsApply:'Apply',plannerMetadataClear:'Clear',destinationNext:'Next destination',long:'Long label'};
const metrics={'Checkpoint':95.4,'Apply':48.2,'Clear':47.1,'Next destination':142.9,'Long label':500};
function wpText(key){return labels[key];}function wmEscape(text){return text.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');}
function row(){
 const field={defaultTextFormat:{},width:356,lines:1,natural:0,textWidth:0,textHeight:22,setTextFormat(){this.fit();},fit(){const available=Math.max(1,this.width-4);this.lines=Math.ceil(this.natural/available);this.textWidth=Math.min(this.natural,available);this.textHeight=this.lines*22;}};
 Object.defineProperty(field,'htmlText',{set(text){this.natural=metrics[text];this.fit();}});
 return {tfObjective:field,mcBackground:{x:420},mcSelection:{},mcPinIcon:{},mcTrackIndicator:{},setData(){},validateNow(){}};
}
'''
CASES = r'''
for(const key of ['plannerMetadataTitle','runSettingsApply','plannerMetadataClear','destinationNext']){
 const button=row();ndSetAction(button,key);assert.equal(button.tfObjective.lines,1,key);
 assert.ok(button.tfObjective.width>=metrics[labels[key]]+4,key);assert.ok(button.ndActionWidth<=388);
 ndSetAction(button,key);assert.equal(button.tfObjective.lines,1,'redraw '+key);
}
CoreComponent.isArabicAligmentMode=true;const rtl=row();ndSetAction(rtl,'plannerMetadataTitle');assert.equal(rtl.tfObjective.lines,1);assert.equal(rtl.tfObjective.defaultTextFormat.align,'right');
const large=row();ndSetAction(large,'long');assert.equal(large.ndActionWidth,388);assert.ok(large.tfObjective.lines>1);assert.ok(large.mcBackground.height<=100);
console.log('6 actual composed action-width cases passed');
'''

def run(source):
    methods = R.R.methods(source)
    body = '\n'.join(methods[name] for name in ['wpSetText', 'ndSetAction'])
    body = re.sub(r':\s+', ':', body)
    body = D.lower(body)
    body = re.sub(r':\s*(?:TextField|TextFormat|uint)(?=[\s,)=;{])', '', body)
    body = re.sub(r'\s+as\s+TextField\b', '', body)
    return subprocess.run(['node', '-e', PRE + body + CASES], text=True, capture_output=True, timeout=30)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--emitted',type=Path);args=parser.parse_args()
    original = BASE.read_text()
    fixed, changed = R.repair(original)
    assert changed == ['ndSetAction']
    before, after = R.R.methods(original), R.R.methods(fixed)
    assert before['wpSetText'] == after['wpSetText']
    assert all(body == after[name] for name, body in before.items() if name != 'ndSetAction')
    result = run(fixed)
    print(result.stdout, end='')
    print(result.stderr, end='')
    assert result.returncode == 0
    result = run(original)
    assert result.returncode != 0 and 'plannerMetadataTitle' in result.stderr and 'SyntaxError' not in result.stderr
    print('PASS original tight field fit reproduces Checkpoint break')
    result = run(fixed.replace('Math.ceil(Number(row["tfObjective"].textWidth))+36', 'Number(row["tfObjective"].textWidth)+32'))
    assert result.returncode != 0 and 'SyntaxError' not in result.stderr
    print('PASS missing fitting allowance mutant rejected')
    if args.emitted:
        result=run(args.emitted.read_text());print(result.stdout,end='');print(result.stderr,end='');assert result.returncode==0
        print('PASS actual emitted formatter/action methods')

if __name__ == '__main__':
    main()

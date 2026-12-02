#!/usr/bin/env python3
"""Run the actual tab and scope wrappers in both annotation orders."""
from pathlib import Path
import re
import subprocess

root = Path(__file__).parent / 'source'

def body(source, name):
    match = re.search(r'function\s+' + name + r'\s*\(', source)
    start = source.index('{', match.end())
    end, depth = start + 1, 1
    while depth:
        depth += (source[end] == '{') - (source[end] == '}')
        end += 1
    result = source[start + 1:end - 1]
    result = re.sub(r'//[^\n]*', '', result)
    result = re.sub(r'var (\w+)\s*:\s*\w+\s*;', r'var \1;', result)
    result = result.replace('(CR4MapMenu)', '')
    return result

tab = body((root / 'planner_native_tab.ws').read_text(), 'OnRequestMenu')
scope = body((root / 'planner_text_scope.ws').read_text(), 'OnRequestMenu')

def program(tab_body):
    return '''const assert=require('node:assert/strict');
let active, travelerPlannerTabSerial, travelerPlannerTabActive, stock, published;
let initFromRadialMenu=false,m_lastMenuName='',m_had_meditation=false,theGame={};
function TravelerHasChildTextScope(){return active;}
function TravelerHasPlannerDestination(){return true;}
function TravelerPlannerDestinationCurrent(){return true;}
function GetSubMenu(){return {TravelerPublishPlannerDestination(){published++;}};}
function original(){stock++;}
const tab=(wrappedMethod)=>(MenuName,MenuState)=>{''' + tab_body + '''};
const scope=(wrappedMethod)=>(MenuName,MenuState)=>{''' + scope + '''};
for(const handler of [tab(scope(original)),scope(tab(original))]){
  for(const name of ['MeditationClockMenu','JournalQuestMenu','MapMenu']){
    active=true;travelerPlannerTabSerial=7;travelerPlannerTabActive=true;stock=published=0;
    handler(name,'');
    assert.equal(travelerPlannerTabSerial,7,'rejected navigation must retain intent serial');
    assert.equal(travelerPlannerTabActive,true,'rejected navigation must retain Planner');
    assert.equal(stock,0);assert.equal(published,0,'no rejected destination may close editor');
    active=false;handler(name,'');assert.equal(stock,1);assert.equal(published,1);
    assert.equal(travelerPlannerTabSerial,8);assert.equal(travelerPlannerTabActive,false);
  }
}
console.log('PASS both wrapper orders, three destinations, modal and released scope');
'''

result = subprocess.run(['node', '-e', program(tab)], capture_output=True, text=True)
print(result.stdout, end=''); print(result.stderr, end='')
if result.returncode:
    raise SystemExit(result.returncode)
mutant = tab.replace('if (TravelerHasChildTextScope()) return false;', '')
assert mutant != tab
result = subprocess.run(['node', '-e', program(mutant)], capture_output=True, text=True)
assert result.returncode != 0, 'Regression test must reject the native-observed old wrapper'
print('PASS original failing wrapper rejected')

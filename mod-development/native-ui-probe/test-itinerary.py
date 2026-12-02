"""Execute the owned AS3 itinerary source under Node after syntax-only translation.
This tests pure decisions, not AVM2 execution, native journal identity or rendering.
"""
from pathlib import Path
import re
import subprocess
import tempfile
import sys

SOURCE = Path(__file__).resolve().parent / 'source/TravelerItinerary.as'

def transpile(source, seed_revision=False):
    start = source.index('{', source.index('public final class TravelerItinerary'))
    body = source[start + 1:source.rfind('}')].rstrip()
    assert body.endswith('}')
    body = body[:-1]
    public = re.findall(r'public function (\w+)\(', body)
    body = re.sub(r'/\*.*?\*/', '', body, flags=re.S)
    body = re.sub(r'\b(public|private)\s+(?=(?:function|var)\b)', '', body)
    body = re.sub(r':(?:void|Boolean|String|Number|Object|Array|int|uint)(?=[\s,)=;\{])', '', body)
    body = re.sub(r'(\w+(?:\.\w+)*) is Array', r'Array.isArray(\1)', body)
    assert not re.search(r'\b(?:public|private|package|is)\b', re.sub(r'//[^\n]*', '', body))
    if seed_revision:
        body += '\nfunction seedRevisionForFixture(value){revision=value;}\n'
        public.append('seedRevisionForFixture')
    return 'function makeItinerary(){\n' + body + '\nreturn {' + ','.join(public) + '};\n}\n'

TESTS = r'''
const assert=require('node:assert/strict');
let count=0;const failures=[];
function test(name,fn){count++;try{fn();console.log('PASS',name);}catch(e){failures.push(name);console.log('FAIL',name,e.message);}}
const catalogue=[{id:'a',prerequisites:[]},{id:'b',prerequisites:['a']},{id:'c',prerequisites:['b']},{id:'d',prerequisites:[]}];
function setup(){const model=makeItinerary();assert.equal(model.setCatalogue('save:one',catalogue).applied,true);snapshot(model);return model;}
function snapshot(model,completed=[],eligible=['a','b','c','d'],context='save:one'){
 return model.applySnapshot(context,catalogue.map(x=>({id:x.id,completed:completed.includes(x.id),eligible:eligible.includes(x.id)})));
}
function ids(model){return model.getRows().map(x=>x.id);}
function accept(model,p){return model.acceptProposal(p.id,p.revision,p.context);}
function sequence(model){model.add('a');model.add('b');model.add('c');model.add('d');}

test('add/remove membership never completes an objective',()=>{const m=setup();m.add('a');m.remove('a');m.add('a');assert.equal(m.getRows()[0].completed,false);});
test('completed rows remain visible and guidance skips them',()=>{const m=setup();sequence(m);snapshot(m,['a','b']);assert.deepEqual(ids(m),['a','b','c','d']);assert.equal(m.getNext(),'c');});
test('fresh older load reopens completion without changing membership',()=>{const m=setup();sequence(m);snapshot(m,['a','b']);snapshot(m,[],undefined,'save:older');assert.equal(m.getNext(),'a');assert.deepEqual(ids(m),['a','b','c','d']);assert.equal(m.getRows()[1].completed,false);});
test('eligibility suggests new stops but never inserts them',()=>{const m=setup();snapshot(m,[],['a']);m.add('a');snapshot(m,[],['a','b','d']);assert.deepEqual(m.getSuggestions(),['b','d']);assert.deepEqual(ids(m),['a']);});
test('completed stops are excluded from suggestions',()=>{const m=setup();snapshot(m,['d']);assert.ok(!m.getSuggestions().includes('d'));});
test('stable IDs survive removal and insertion',()=>{const m=setup();m.add('a');m.add('d');m.remove('a');m.add('a');assert.deepEqual(ids(m),['d','a']);});
test('valid move changes route but not native completion',()=>{const m=setup();sequence(m);assert.equal(m.move('d',0).applied,true);assert.deepEqual(ids(m),['d','a','b','c']);assert.ok(m.getRows().every(x=>!x.completed));});
test('prerequisite breaking move is rejected without mutation',()=>{const m=setup();sequence(m);const before=ids(m);const r=m.move('c',0);assert.equal(r.applied,false);assert.equal(r.reason,'prerequisites');assert.deepEqual(ids(m),before);assert.deepEqual(r.proposal.order,['a','b','c','d']);});
test('correction includes recursively missing prerequisites only after acceptance',()=>{const m=setup();const r=m.add('c');assert.deepEqual(ids(m),[]);assert.deepEqual(r.proposal.order,['a','b','c']);assert.equal(accept(m,r.proposal).applied,true);assert.deepEqual(ids(m),['a','b','c']);assert.equal(m.getNext(),'a');});
test('correction preserves unrelated candidate priority',()=>{const m=setup();m.add('d');const r=m.add('c');assert.deepEqual(r.proposal.order,['d','a','b','c']);});
test('completed absent prerequisites are already satisfied',()=>{const m=setup();snapshot(m,['a','b']);assert.equal(m.add('c').applied,true);assert.deepEqual(ids(m),['c']);assert.equal(m.getNext(),'c');});
test('completed prerequisite can be removed without reopening it',()=>{const m=setup();sequence(m);snapshot(m,['a']);assert.equal(m.remove('a').applied,true);assert.equal(m.getNext(),'b');});
test('unfinished prerequisite removal rejects and preserves route',()=>{const m=setup();sequence(m);assert.equal(m.remove('a').reason,'dependent_stop');assert.deepEqual(ids(m),['a','b','c','d']);});
test('old load offers repair but never silently inserts/reorders',()=>{const m=setup();snapshot(m,['a','b']);m.add('c');const r=snapshot(m,[],undefined,'save:old');assert.deepEqual(ids(m),['c']);assert.equal(r.routeConflict,'prerequisites');assert.deepEqual(r.proposal.order,['a','b','c']);assert.equal(m.getNext(),'');});
test('newly missing unrevealed prerequisite produces truthful conflict',()=>{const m=setup();snapshot(m,['a','b']);m.add('c');const r=snapshot(m,[],['c'],'save:old');assert.equal(r.routeConflict,'unavailable_prerequisite');assert.equal(r.proposal,undefined);assert.deepEqual(ids(m),['c']);});
test('ineligible missing dependency cannot be silently inserted',()=>{const m=setup();snapshot(m,[],['c']);const r=m.add('c');assert.equal(r.reason,'unavailable_prerequisite');assert.equal(r.proposal,undefined);assert.deepEqual(ids(m),[]);});
test('blocked first unfinished stop prevents guidance jumping ahead',()=>{const m=setup();m.add('a');m.add('d');snapshot(m,[],['d']);assert.equal(m.getNext(),'');});
test('duplicate membership is rejected',()=>{const m=setup();m.add('a');assert.equal(m.add('a').reason,'duplicate_stop');assert.deepEqual(ids(m),['a']);});
test('unknown stop cannot be added',()=>{const m=setup();assert.equal(m.add('x').reason,'unknown_stop');assert.deepEqual(ids(m),[]);});
test('invalid index preserves route',()=>{const m=setup();sequence(m);for(const n of [-1,4])assert.equal(m.move('a',n).reason,'invalid_index');assert.deepEqual(ids(m),['a','b','c','d']);});
test('proposal caller cannot change the accepted order',()=>{const m=setup();const r=m.add('c');r.proposal.order.splice(0,3,'d');assert.equal(accept(m,r.proposal).applied,true);assert.deepEqual(ids(m),['a','b','c']);});
test('snapshot input objects are defensively copied',()=>{const m=setup();const rows=[{id:'a',completed:false,eligible:true}];m.applySnapshot('one',rows);m.add('a');rows[0].completed=true;assert.equal(m.getRows()[0].completed,false);});
test('returned route rows cannot mutate core completion',()=>{const m=setup();m.add('a');m.getRows()[0].completed=true;assert.equal(m.getRows()[0].completed,false);});
test('catalogue arrays are defensively copied',()=>{const m=makeItinerary();const cat=JSON.parse(JSON.stringify(catalogue));m.setCatalogue('one',cat);cat[2].prerequisites=[];snapshot(m);assert.deepEqual(m.add('c').proposal.order,['a','b','c']);});
test('route mutation invalidates old proposal',()=>{const m=setup();const p=m.add('c').proposal;m.add('d');assert.equal(accept(m,p).reason,'stale_proposal');assert.deepEqual(ids(m),['d']);});
test('same-context new snapshot invalidates old proposal',()=>{const m=setup();const p=m.add('c').proposal;snapshot(m);assert.equal(accept(m,p).reason,'stale_proposal');});
test('different-context snapshot invalidates old proposal',()=>{const m=setup();const p=m.add('c').proposal;snapshot(m,[],undefined,'other');assert.equal(accept(m,p).reason,'stale_proposal');});
test('superseded proposal cannot be accepted',()=>{const m=setup();const p=m.add('b').proposal;const q=m.add('c').proposal;assert.equal(accept(m,p).reason,'stale_proposal');assert.equal(accept(m,q).applied,true);});
test('acceptance cannot be repeated or forged',()=>{const m=setup();const p=m.add('c').proposal;assert.equal(m.acceptProposal(p.id+1,p.revision,p.context).reason,'stale_proposal');assert.equal(accept(m,p).applied,true);assert.equal(accept(m,p).reason,'stale_proposal');});
test('wrong expected revision/context rejects current proposal',()=>{const m=setup();const p=m.add('c').proposal;assert.equal(m.acceptProposal(p.id,p.revision+1,p.context).reason,'stale_proposal');assert.equal(m.acceptProposal(p.id,p.revision,'other').reason,'stale_proposal');});
test('invalid catalogue replacement is atomic',()=>{const m=setup();m.add('a');const bad=[{id:'x',prerequisites:['missing']}];assert.equal(m.setCatalogue('new',bad).reason,'unknown_prerequisite');assert.deepEqual(ids(m),['a']);});
test('duplicate catalogue IDs and prerequisite IDs reject',()=>{const m=setup();assert.equal(m.setCatalogue('x',[catalogue[0],catalogue[0]]).reason,'invalid_catalogue');assert.equal(m.setCatalogue('x',[catalogue[0],{id:'b',prerequisites:['a','a']}]).reason,'invalid_prerequisite');});
test('cycles and self cycles reject before state mutation',()=>{const m=setup();assert.equal(m.setCatalogue('x',[{id:'a',prerequisites:['b']},{id:'b',prerequisites:['a']}]).reason,'cycle');assert.equal(m.setCatalogue('x',[{id:'a',prerequisites:['a']}]).reason,'cycle');});
test('opaque stop IDs preserve Unicode controls delimiters and full1032 bound',()=>{const m=makeItinerary(),a='journal:'+"Ciri's step | : / \\ \u0000 東京 😀",b='journal:'+'x'.repeat(1024);assert.equal(m.setCatalogue('load:1',[{id:a,prerequisites:[]},{id:b,prerequisites:[a]}]).applied,true);assert.equal(m.applySnapshot('load:2',[{id:a,completed:false,eligible:true},{id:b,completed:false,eligible:true}]).applied,true);const p=m.add(b).proposal;assert.deepEqual(p.order,[a,b]);assert.equal(m.acceptProposal(p.id,p.revision,p.context).applied,true);assert.deepEqual(m.getRows().map(r=>r.id),[a,b]);});
test('opaque IDs do not expand caller correlation token grammar',()=>{const m=makeItinerary();for(const context of ['white space','x'.repeat(97),'東京'])assert.equal(m.setCatalogue(context,[{id:'white space',prerequisites:[]}]).applied,false);assert.equal(m.setCatalogue('context:1',[{id:'white space',prerequisites:[]}]).applied,true);assert.equal(m.applySnapshot('invalid context',[]).applied,false);});
test('invalid IDs and catalogue bounds reject',()=>{const m=setup();for(const id of ['', 'x'.repeat(1033),42])assert.equal(m.setCatalogue('x',[{id,prerequisites:[]}]).reason,'invalid_catalogue');assert.equal(m.setCatalogue('x',Array.from({length:65},(_,i)=>({id:'s'+i,prerequisites:[]}))).reason,'invalid_catalogue');});
test('snapshot rejects duplicate unknown or invalid rows atomically',()=>{const m=setup();m.add('a');for(const rows of [[{id:'x',completed:true,eligible:true}],[{id:'a',completed:true,eligible:true},{id:'a',completed:false,eligible:true}],[{id:'a',completed:1,eligible:true}]])assert.equal(m.applySnapshot('new',rows).reason,'invalid_snapshot');assert.equal(m.getRows()[0].completed,false);});
test('absent snapshot rows reopen as unrevealed without route loss',()=>{const m=setup();m.add('a');snapshot(m,['a']);m.applySnapshot('older',[]);assert.equal(m.getRows()[0].completed,false);assert.equal(m.getRows()[0].eligible,false);assert.equal(m.getNext(),'');});
test('maximum sized dependency chain has bounded unique correction',()=>{const m=makeItinerary();const cat=Array.from({length:64},(_,i)=>({id:'s'+i,prerequisites:i?['s'+(i-1)]:[]}));m.setCatalogue('full',cat);m.applySnapshot('full',cat.map(x=>({id:x.id,completed:false,eligible:true})));const p=m.add('s63').proposal;assert.equal(p.order.length,64);assert.equal(new Set(p.order).size,64);accept(m,p);assert.equal(m.getNext(),'s0');});
test('diamond dependencies appear once in stable correction',()=>{const m=makeItinerary();m.setCatalogue('diamond',[{id:'a',prerequisites:[]},{id:'b',prerequisites:['a']},{id:'c',prerequisites:['a']},{id:'d',prerequisites:['b','c']}]);snapshot(m);assert.deepEqual(m.add('d').proposal.order,['a','b','c','d']);});

test('OR prerequisite schema is rejected rather than flattened',()=>{const m=setup();m.add('a');for(const requiresAny of [[],['a','b'],null])assert.equal(m.setCatalogue('other',[{id:'x',prerequisites:[],requiresAny}]).reason,'unsupported_alternatives');assert.deepEqual(ids(m),['a']);});
test('catalogue reset owns a new run and clears previous membership',()=>{const m=setup();m.add('a');m.setCatalogue('run:two',catalogue);assert.deepEqual(ids(m),[]);assert.deepEqual(m.getSuggestions(),[]);});
test('revision exhaustion rejects every mutation atomically',()=>{const m=makeFixtureItinerary();m.setCatalogue('save:one',catalogue);snapshot(m);sequence(m);const p=m.move('c',0).proposal;m.seedRevisionForFixture(2147483647);const before=m.getRows();const calls=[()=>m.add('x'),()=>m.remove('d'),()=>m.move('d',0),()=>m.applySnapshot('new',[]),()=>m.setCatalogue('new',[]),()=>accept(m,p)];for(const call of calls){assert.equal(call().reason,'revision_exhausted');assert.deepEqual(m.getRows(),before);}assert.equal(m.getNext(),'a');});
test('last permitted revision commits once without overflow',()=>{const m=makeFixtureItinerary();m.setCatalogue('one',catalogue);snapshot(m);m.seedRevisionForFixture(2147483646);const r=m.add('a');assert.equal(r.revision,2147483647);assert.equal(m.add('d').reason,'revision_exhausted');assert.deepEqual(ids(m),['a']);});
console.log(`${count-failures.length}/${count} itinerary tests passed`);
if(failures.length)process.exit(1);
'''

def main():
    source = SOURCE.read_text()
    with tempfile.TemporaryDirectory(prefix='traveler-itinerary-') as directory:
        script=Path(directory)/'test.js'
        fixture = transpile(source, seed_revision=True).replace('function makeItinerary()', 'function makeFixtureItinerary()', 1)
        script.write_text(transpile(source)+fixture+TESTS)
        result=subprocess.run(['node',str(script)],text=True)
        if result.returncode:
            raise SystemExit(result.returncode)
        if '--mutations' in sys.argv:
            mutations = {
                'remove prerequisite protection': ('if (orderingError(candidate) != "") return fail("dependent_stop");', ''),
                'accept foreign proposal ID': ('id != pending.id || ', ''),
                'drop missing prerequisite correction': ('if (!done(id))\n                for', 'if (false)\n                for'),
                'mark unfinished rows completed': ('state(id).completed === true', 'state(id).completed === false'),
                'allow revision overflow': ('return revision < 2147483647;', 'return true;'),
                'ignore unsupported alternatives': ('if (item != null && item.hasOwnProperty("requiresAny")) return fail("unsupported_alternatives");', ''),
            }
            for label, (before, after) in mutations.items():
                assert source.count(before) == 1, label
                mutated = source.replace(before, after, 1)
                fixture = transpile(mutated, seed_revision=True).replace('function makeItinerary()', 'function makeFixtureItinerary()', 1)
                script.write_text(transpile(mutated)+fixture+TESTS)
                mutant = subprocess.run(['node',str(script)],text=True,capture_output=True)
                assert mutant.returncode != 0 and 'FAIL ' in mutant.stdout and 'SyntaxError' not in mutant.stderr, label
            print(f'{len(mutations)}/{len(mutations)} behavioral mutations rejected')
        raise SystemExit(0)

if __name__ == '__main__':
    main()

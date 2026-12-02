#!/usr/bin/env python3
"""Actual cross-run preference copy against the generated native codec v2.

Engine calls are fixture boundaries. This does not prove native collation,
config discovery, disk durability or save serialization.
"""
from pathlib import Path
import importlib.util
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


COPY = load('copy_with_native_codec', ROOT / 'test-run-preferences-copy.py')
CODEC = load('copy_codec_generator', ROOT / 'candidates/native-storage-codec-v2/prepare.py')
LEXICAL_FIXTURE = r'''
function StrCmp(a,b,length=0,noCase=false){
    if(length){a=a.slice(0,length);b=b.slice(0,length);}
    if(noCase){a=a.toLowerCase();b=b.toLowerCase();}
    return a===b?0:a<b?-1:1;
}
'''
EXTRA = r'''
test('new run history uses single-line v2 and old v1 archive read remains read-only',()=>{
    sourceCapture();
    const head=values.get('the_traveler_run_copies|head'),bank=Number(head.split(':')[1]);
    const key='the_traveler_run_copies|bank'+bank+'_0',raw=values.get(key),out=refOf('');
    assert.ok(raw.startsWith('v2:'));assert.ok(!/[\r\n\t]/.test(raw));
    assert.equal(TravelerLibraryStorageDecode(raw,out),true);
    values.set(key,TravelerLibraryStorageLegacyEncode(out.value));
    const n=writes.length,before=savedFields(),result=copyRead();
    assert.equal(result.success,true);assert.equal(writes.length,n);
    assert.deepEqual(savedFields(),before);
    otherRun();copyRead();assert.equal(copyAction('apply').applied,true);
    assert.equal(prefs().levelMargin,17);
});
test('unsupported captured identity control rejects before run-copy bank writes',()=>{
    sourceCapture();copyRead();
    const row=wsValue(travelerRunCopySnapshot.records[0]);row.runName+='\x01';
    const records=wsValue([row]),before=writes.length,head=values.get('the_traveler_run_copies|head');
    const reason=TravelerRunCopyWrite(travelerLibraryRequest,gameFixture,cfg,
      travelerRunCopyLoaded,travelerRunCopyRegistry,travelerRunCopySnapshot,records);
    assert.equal(reason,'unsupported_storage_control');assert.equal(writes.length,before);
    assert.equal(values.get('the_traveler_run_copies|head'),head);
});
if(failed)process.exit(1);console.log('2 actual v2 run-copy integration cases passed');
'''


def main():
    library = CODEC.build_library((CODEC.BASE / 'planner_checkpoint_library.ws').read_text(encoding='utf-8-sig'))
    plans = CODEC.build_plans((CODEC.BASE / 'planner_branch_plans.ws').read_text(encoding='utf-8-sig'))
    prior_library, prior_program = COPY.N.G.library, COPY.N.program
    COPY.N.G.library = lambda source: library
    COPY.N.program = lambda identity, source: prior_program(identity, plans)
    try:
        program = COPY.program(COPY.SOURCE.read_text())
    finally:
        COPY.N.G.library, COPY.N.program = prior_library, prior_program
    program = program.replace('function StrChar(n){return String.fromCharCode(n);}',
                              'function StrChar(n){return String.fromCharCode(Math.max(32,n));}')
    program += LEXICAL_FIXTURE + COPY.CASES + EXTRA
    with tempfile.TemporaryDirectory(prefix='run-copy-codec-pipeline-') as directory:
        script = Path(directory) / 'actual.cjs'
        script.write_text(program)
        result = subprocess.run(['node', str(script)], capture_output=True, text=True, timeout=30)
    print(result.stdout, end='')
    print(result.stderr, end='')
    assert result.returncode == 0


if __name__ == '__main__':
    main()

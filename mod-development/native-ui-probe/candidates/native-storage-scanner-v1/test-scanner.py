#!/usr/bin/env python3
"""Actual v3 WS bodies; explicit byte TString and trimming ReplaceAll boundaries."""
from pathlib import Path
import importlib.util,tempfile,subprocess,unittest,re
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def load(name,p):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
G=load('scanner_prepare',HERE/'prepare.py');C=load('scanner_controls',HERE.parent/'native-storage-controls-v1/test-controls.py')
def library():return G.library((G.BASE/'planner_checkpoint_library.ws').read_text())
def source_for_fixture(lib):
 # Existing full library fixture boxes public out args; box the retained old
 # helper too, and forward the same reference through the public dispatcher.
 a=lib.index('function TravelerLibraryStorageOldDecode(');b=lib.index('function TravelerLibraryStorageEncode(',a)
 old=lib[a:b];start=old.index('{')+1
 old=old[:start]+re.sub(r'\bdecoded\b','decoded.value',old[start:])
 return lib[:a]+old+lib[b:]
TRIM=r'''
// Native callee TrimLeft/TrimRight applies to split segments and tail even
// when the pattern is absent. This fixture intentionally makes old v2 fail.
function bytes(s){return Buffer.from(s,'utf8').toString('latin1');}
function check(s){const v=TravelerLibraryStorageEncode(s),o=refOf('');assert.equal(TravelerLibraryStorageDecode(v,o),true,v);assert.equal(o.value,s);return v;}
'''
CASES=r'''
test('native trimming counterexample and new standalone space',()=>{assert.equal(StrReplaceAll(' ','%','%P'),'');assert.equal(TravelerLibraryStorageOldEncode(' '),'v2:');assert.equal(check(' '),'v3:%C32');assert.equal(check('  '),'v3:%C32%C32');});
test('all supported bytes preserve surrounding delimiter spaces and controls',()=>{for(const ch of ['%','\\','"',';','=','[',']','\r','\n','\t'])check(' '+ch+' '+ch+' ');assert.equal(check('\r\n\t'),'v3:%C13%C10%C09');});
test('UTF8 bytes preserve Han emoji Arabic and combining text exactly',()=>{for(const s of ['漢字','😀 العربية','é',' 日本語 %C32 \\" ']){const raw=bytes(s),v=check(raw),o=refOf('');assert.equal(TravelerLibraryStorageDecode(v,o),true);assert.deepEqual(Buffer.from(o.value,'latin1'),Buffer.from(s,'utf8'));}});
test('literal escape tokens are escaped once',()=>{assert.equal(check('%C32%P%B'),'v3:%PC32%PP%PB');});
test('unknown truncated alternate raw delimiter forms reject without output commit',()=>{for(const s of ['v4:a','v3:%','v3:%C','v3:%C3','v3:%C00','v3:%X','v3: ','v3:\r','v3:;','v3:"','v3:[]','v3:\\']){const o=refOf('prior');assert.equal(TravelerLibraryStorageDecode(s,o),false,s);assert.equal(o.value,'prior');}});
test('bounds use native bytes not Unicode characters',()=>{check('x'.repeat(4096));check(bytes('漢').repeat(1365)+'x');assert.equal(TravelerLibraryStorageEncode(bytes('漢').repeat(1366)),'');assert.equal(TravelerLibraryStorageEncode('x'.repeat(4097)),'');assert.equal(TravelerLibraryStorageDecode('v3:'+'x'.repeat(4097),refOf('')),false);assert.equal(TravelerLibraryStorageDecode('v3:'+'%P'.repeat(12287),refOf('')),false);});
test('all unsupported controls reject before encoding',()=>{for(let n=0;n<32;n++){if([9,10,13].includes(n))continue;assert.equal(TravelerLibraryStorageEncode('x'+String.fromCharCode(n)+'y'),'');}});
test('old canonical read remains exact and cannot salvage trimmed data',()=>{const o=refOf('');assert.equal(TravelerLibraryStorageDecode('v2:plain',o),true);assert.equal(o.value,'plain');assert.equal(TravelerLibraryStorageDecode('v1:plain',o),true);assert.equal(TravelerLibraryStorageDecode('v2:%C32',o),false);assert.equal(TravelerLibraryStorageDecode('v1:%C00',o),false);});
'''
def program(lib,cases=CASES):
 # Preserve actual full library/branch writers; adapt only old out parameter.
 old=C.N.CASES;C.N.CASES=''
 try:p=C.full_program(source_for_fixture(lib))
 finally:C.N.CASES=old
 p=p.replace("StrReplaceAll=(value,match,replacement)=>value.split(match).join(replacement)", r"StrReplaceAll=(value,match,replacement)=>value.split(match).map(x=>x.replace(/^[\x00-\x20]+|[\x00-\x20]+$/g,'')).join(replacement)")
 p=p.replace("TravelerLibraryStorageOldDecode(text, decoded.value)","TravelerLibraryStorageOldDecode(text, decoded)")
 return p+TRIM+cases+"\nif(failed)process.exit(1);console.log(passed+' actual scanner cases passed');"
def run(lib,cases=CASES):return C.run(program(lib,cases))
class Tests(unittest.TestCase):
 def test_actual_scanner_byte_roundtrip_and_trim_counterexample(self):
  r=run(library());self.assertEqual(r.returncode,0,r.stdout+r.stderr)
 def test_actual_full_library_and_branch_writers(self):
  old=C.N.CASES
  # Retain actual write/guard cases and use v3 expectations, not old mocked
  # StrReplaceAll roundtrip expectations now disproven by native evidence.
  cases='\n'.join(line for line in old.splitlines()if line.startswith('test(') and not any(s in line for s in ['exact legacy v1 reads','legacy registry read','unknown versions'])).replace("startsWith('v2:')","startsWith('v3:')")
  C.N.CASES=old
  cases+=r'''test('new registry writes preserve native-byte spaces and controls',()=>{boot();libread(7);const row={...travelerLibraryReadSnapshot.records[0],note:bytes(' space 漢字\r\n\t %C32 ')};OnPlannerLibraryApplyIdentity(8,7,travelerLibraryReadHead,0,TravelerLibraryRecordPack(row),false,false,'preserve');assert.equal(libraryPublications.at(-1).applied,true);assert.equal(libread(9).rows[0].note,row.note);});'''
  r=run(library(),cases);self.assertEqual(r.returncode,0,r.stdout+r.stderr)
 def test_actual_preset_bank_writer(self):
  import inspect
  lib=source_for_fixture(library());start=lib.index('function TravelerLibraryStorageSupported(');end=lib.index('function TravelerLibraryHead(',start)
  N=C.N;old_here,old_lower,old_pre=N.HERE,N.T.lower,N.T.PRE
  original=inspect.getsource(N.preset_run).replace("startsWith('v2:')","startsWith('v3:')").replace('def preset_run(', 'def scanner_preset_run(')
  exec(original,N.__dict__)
  def lower(raw):
   built=old_lower(raw).replace('TravelerLibraryStorageOldDecode(text, decoded.value)','TravelerLibraryStorageOldDecode(text, decoded)')
   return built
  N.T.lower=lower
  N.T.PRE=old_pre.replace("StrChar=n=>String.fromCharCode(n)","StrChar=n=>String.fromCharCode(Math.max(32,n)&255)")
  with tempfile.TemporaryDirectory()as d:
   N.HERE=Path(d);(N.HERE/'storage-functions.ws.inc').write_text(lib[start:end])
   try:r=N.scanner_preset_run(N.G.build_presets((N.BASE/'planner_settings_presets.ws').read_text(encoding='utf-8-sig')))
   finally:N.HERE=old_here;N.T.lower=old_lower;N.T.PRE=old_pre
  self.assertEqual(r.returncode,0,r.stdout+r.stderr)
 def test_actual_protected_probe(self):
  lib=source_for_fixture(library());probe=G.probe((G.BASE/'traveler_registry_status.ws').read_text())
  probe=re.sub(r'TravelerLibraryStorageDecode\(encoded, decoded\) && decoded == (space|sample|"漢字")',r'CodecDecodeMatches(encoded, \1)',probe)
  old=C.R.CASES;C.R.CASES=''
  cases=r"""function scan(){traveler_storage_scanner_status(900,903);return diagnostics.at(-1);}test('scanner probe protected no-write',()=>{registrySetup();Object.assign(gameFixture,{TravelerStorageScannerProbeRead});const n=writes.length,r=scan();assert.ok(r.includes('|result=ok|'),r);for(const k of ['space_canonical','space_roundtrip','mixed_roundtrip','unicode_roundtrip','single_line','unsupported_rejected'])assert.ok(r.includes('|'+k+'=true'),r);assert.equal(writes.length,n);});test('replay and closed session reject',()=>{registrySetup();Object.assign(gameFixture,{TravelerStorageScannerProbeRead});scan();assert.ok(scan().includes('|result=invalid_request|'));reset();registrySetup();Object.assign(theGame,{TravelerStorageScannerProbeRead});travelerTestClosePrepared=true;assert.ok(!scan().includes('|result=ok|'));});if(failed)process.exit(1);"""
  try:raw=C.probe_program(lib,probe,cases)
  finally:C.R.CASES=old
  raw=raw.replace('TravelerLibraryStorageOldDecode(text, decoded.value)','TravelerLibraryStorageOldDecode(text, decoded)')
  r=C.run(raw);self.assertEqual(r.returncode,0,r.stdout+r.stderr)
 def test_old_algorithms_exact_except_names(self):
  before=(G.BASE/'planner_checkpoint_library.ws').read_text();after=library()
  a=before.index('function TravelerLibraryStorageEncode(');b=before.index('function TravelerLibraryHead(',a)
  old=before[a:b].replace('TravelerLibraryStorageEncode(','TravelerLibraryStorageOldEncode(').replace('TravelerLibraryStorageDecode(','TravelerLibraryStorageOldDecode(')
  self.assertIn(old,after);self.assertEqual(after[:a],before[:a]);self.assertEqual(after[after.index('function TravelerLibraryHead('):],before[b:])
 def test_public_scanner_has_no_replacement_and_fixed_input_bound(self):
  s=(HERE/'scanner.ws.inc').read_text();self.assertNotIn('StrReplaceAll(',s);self.assertIn('inputBytes = StrLen(text);',s);self.assertIn('i < inputBytes',s)
 def test_mutants(self):
  for old,new in [('encoded += "%C32"','encoded += ""'),('encoded += "%P"','encoded += "%"'),('encoded += "%C13"','encoded += ch'),('TravelerLibraryStorageEncode(result) != text','false'),('inputBytes > 4096','inputBytes > 4097'),('ch = StrChar(269)','ch = StrChar(13)'),('ch = StrChar(92)','ch = StrChar(34)')]:
   lib=library();self.assertIn(old,lib);r=run(lib.replace(old,new));self.assertNotEqual(r.returncode,0,(old,r.stdout));self.assertNotIn('SyntaxError',r.stderr)
if __name__=='__main__':unittest.main()

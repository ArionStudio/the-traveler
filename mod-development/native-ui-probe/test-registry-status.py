#!/usr/bin/env python3
"""Actual protected native registry inspector, no config/save/protection effects."""
from pathlib import Path
import importlib.util,re,subprocess,tempfile,sys
ROOT=Path(__file__).resolve().parent;s=importlib.util.spec_from_file_location('snapshot_registry_fixture',ROOT/'test-checkpoint-snapshot-export.py');E=importlib.util.module_from_spec(s);s.loader.exec_module(E)
SOURCE=ROOT/'candidates/native-storage-codec-v2/traveler_registry_status.ws'
spec=importlib.util.spec_from_file_location('registry_codec_preparer',SOURCE.parent/'prepare.py');G=importlib.util.module_from_spec(spec);spec.loader.exec_module(G)
FIXTURE=r'''
function StrCmp(a,b,length=0,noCase=false){if(length){a=a.slice(0,length);b=b.slice(0,length);}return a===b?0:a<b?-1:1;}
function CodecDecodeMatches(encoded,text){const out=refOf('');return TravelerLibraryStorageDecode(encoded,out)&&out.value===text;}
function RegistryHeadInto(text,row){const b=refOf(0),r=refOf(0),c=refOf(0);const ok=TravelerLibraryParseHead(text,b,r,c);Object.assign(row,{bank:b.value,revision:r.value,count:c.value});return ok;}
function RegistryReadyHead(text,limit){const row={};return RegistryHeadInto(text,row)&&row.count<=limit;}
function GetInGameConfigWrapper(){return gameFixture.GetInGameConfigWrapper();}
const registryBaseReset=reset;
reset=function(){registryBaseReset();travelerRegistryProbeLastRequest=travelerRegistryProbeBusyRequest=0;Object.assign(gameFixture,{TravelerRegistryProbeIntent,TravelerRegistryProbeRead,TravelerStorageCodecProbeRead});};
function registrySetup(){healthy();gameFixture.GetInGameConfigWrapper=()=>cfg;cfg.GetGroupIdx=g=>g==='the_traveler_run_copies'?-1:0;cfg.GetGroupsNum=()=>3;for(const g of ['the_traveler_library','the_traveler_presets','the_traveler_branch_plans']){values.set(g+'|head','1:0:0:0');values.set(g+'|ready0','1:0:0:0');}}
function inspectRegistry(request=902,session=900){const n=diagnostics.length;traveler_registry_status(session,request);return diagnostics.slice(n).filter(s=>s.startsWith('TRAVELER_REGISTRY_STATUS'));}
function registryRows(r){return r.filter(s=>s.startsWith('TRAVELER_REGISTRY_STATUS|'));}
function registryEnd(r){return r.find(s=>s.startsWith('TRAVELER_REGISTRY_STATUS_END')&&s.includes('|request=902|'));}
'''
CASES=r'''
test('four closed registry reads include missing future group and preserve all state',()=>{registrySetup();const before=savedFields(),effects=JSON.stringify(probeEffects),w=writes.length;const r=inspectRegistry();assert.equal(registryRows(r).length,4);assert.ok(registryEnd(r).includes('|result=ok|'));assert.ok(r[0].includes('|group=the_traveler_library|reason=|'));assert.ok(r[3].includes('|reason=group_missing|'));assert.equal(writes.length,w);assert.equal(JSON.stringify(probeEffects),effects);assert.deepEqual(savedFields(),before);});
test('malformed or missing head is observed without reset or config writes',()=>{registrySetup();values.set('the_traveler_library|head','garbage');values.delete('the_traveler_presets|head');const r=inspectRegistry();assert.ok(r[0].includes('|reason=invalid_head|'));assert.ok(r[1].includes('|reason=invalid_head|'));assert.equal(writes.length,0);});
test('selected readybank and ready0 independently reported',()=>{registrySetup();values.set('the_traveler_library|head','1:1:7:1');values.set('the_traveler_library|ready1','1:1:7:1');const r=inspectRegistry();assert.ok(r[0].includes('|ready0_matches=false|selected_ready_matches=true'));});
test('control and receipt delimiters cannot escape bounded raw header field',()=>{registrySetup();values.set('the_traveler_library|head','x\r\n|reason=forged\t%');const r=inspectRegistry();assert.ok(r[0].includes('probe1:x%C13%C10%Vreason%Eforged%C09%P'));assert.ok(!/[\r\n\t]/.test(r[0]));});
test('overlong headers are withheld with explicit structural failure',()=>{registrySetup();values.set('the_traveler_library|head','x'.repeat(129));const r=inspectRegistry();assert.ok(r[0].includes('|reason=header_over_limit|'));assert.ok(!r[0].includes('xxx'));});
test('wrong session unowned protection close and replay perform no header reads',()=>{for(const change of [()=>travelerCheckpointProbeSessionToken=899,()=>saveLocks.clear(),()=>travelerTestClosePrepared=true]){reset();registrySetup();change();let n=0;readHook=()=>n++;const r=inspectRegistry();assert.equal(registryRows(r).length,0);assert.equal(n,0);}reset();registrySetup();inspectRegistry();let n=0;readHook=()=>n++;assert.equal(registryRows(inspectRegistry()).length,0);assert.equal(n,0);});
test('newer same-stack request is consumed without overwriting active inspector',()=>{registrySetup();readHook=()=>{readHook=null;inspectRegistry(903);};const r=inspectRegistry();assert.equal(travelerRegistryProbeLastRequest,902);assert.ok(registryEnd(r).includes('|result=ok|'));assert.equal(travelerRegistryProbeBusyRequest,0);});
test('late safety GUI or protected world replacement vetoes receipt groups',()=>{for(const which of ['gui','world']){reset();registrySetup();let n=0;const old=TravelerCheckpointProbeSafety;TravelerCheckpointProbeSafety=t=>{const r=old(t);if(++n===6){if(which==='gui')guiFixture={};else worldFixture={};}return r;};const r=inspectRegistry();assert.equal(registryRows(r).length,0);assert.ok(!registryEnd(r).includes('|result=ok|'));TravelerCheckpointProbeSafety=old;}});
test('last GUI getter world replacement is rejected by subsequent world/pure fence',()=>{registrySetup();const old=gameFixture.GetGuiManager;let n=0;gameFixture.GetGuiManager=()=>{const g=old();if(++n===2)worldFixture={};return g;};const r=inspectRegistry();assert.equal(registryRows(r).length,0);});
test('loss during publication prevents successful terminal packet',()=>{registrySetup();snapshotLogHook=t=>{if(t.startsWith('TRAVELER_REGISTRY_STATUS|')){snapshotLogHook=null;travelerTestClosePrepared=true;}};const r=inspectRegistry();assert.equal(registryRows(r).length,1);assert.ok(!registryEnd(r).includes('|result=ok|'));});
test('protected codec boundary probe verifies actual v2 and legacy algorithms without writes',()=>{registrySetup();const n=writes.length;traveler_storage_codec_status(900,902);assert.ok(diagnostics.at(-1).includes('|result=ok|'));assert.ok(diagnostics.at(-1).includes('|literal_roundtrip=true|legacy_roundtrip=true|lexical_boundary=true|single_line=true'));assert.equal(writes.length,n);});
test('granular codec reads separate true literal Unicode from native ANSI StrChar truncation',()=>{registrySetup();traveler_storage_codec_status(900,902);const r=diagnostics.at(-1);for(const token of ['|cmp_tab=-1|cmp_space=0|cmp_ascii=1|cmp_han=1','|literal_tab_length=1|','|literal_tab_single_char=true|literal_tab_equals_strchar=false|strchar_unicode_truncated=true|unicode_literal_roundtrip=true','|literal_tab_encoded=probe1:v2:%PC09|literal_space_encoded=probe1:v2:%PC32|unicode_literal_encoded=probe1:v2:漢字|strchar_unicode_encoded=probe1:v2:%PQW'])assert.ok(r.includes(token),token);assert.ok(!/[\r\n\t]/.test(r));assert.equal(writes.length,0);});
test('failed lexical boundary stays unsuccessful and exposes each observed comparison',()=>{registrySetup();const old=StrCmp;StrCmp=()=>0;traveler_storage_codec_status(900,902);StrCmp=old;const r=diagnostics.at(-1);assert.ok(r.includes('|result=codec_boundary_unverified|'));assert.ok(r.includes('|cmp_tab=0|cmp_space=0|cmp_ascii=0|cmp_han=0'));assert.equal(writes.length,0);});
test('codec probe foreign or armed-close scope never succeeds',()=>{registrySetup();travelerTestClosePrepared=true;traveler_storage_codec_status(900,902);assert.ok(!diagnostics.at(-1).includes('|result=ok|'));});
if(failed)process.exit(1);console.log(passed+' actual registry-status/codec cases passed');
'''
def program(source):
 E.CASES='';source=source.replace('TravelerLibraryStorageDecode(encoded, decoded) && decoded == text','CodecDecodeMatches(encoded, text)').replace('TravelerLibraryStorageDecode(legacy, decoded) && decoded == sample','CodecDecodeMatches(legacy, sample)');source=source.replace('TravelerLibraryParseHead(row.head, row.bank, row.revision, row.count)', 'RegistryHeadInto(row.head, row)').replace('TravelerLibraryParseHead(row.ready0, b, revision, count) && count <= limit', 'RegistryReadyHead(row.ready0, limit)');prior=E.B.G.library;E.B.G.library=lambda raw:G.build_library((G.BASE/'planner_checkpoint_library.ws').read_text(encoding='utf-8-sig'))
 try:text=E.program(E.SOURCE.read_text()+source)+FIXTURE+CASES
 finally:E.B.G.library=prior
 # Native array<struct> pushes a value copy; this explicit boundary is not control-flow adaptation.
 return text.replace('rows.PushBack(row);','rows.PushBack(wsValue(row));').replace('String.fromCharCode(Math.max(32,n))','String.fromCharCode(Math.max(32,n) & 255)')
def run(source):
 with tempfile.TemporaryDirectory(prefix='registry-status-')as d:
  p=Path(d)/'run.cjs';p.write_text(program(source));return subprocess.run(['node',str(p)],capture_output=True,text=True,timeout=30)
def main():
 source=SOURCE.read_text();assert not re.search(r'\b(SetRawConfigValueByStr|SaveUserSettings|SaveGame|LoadGame|ReleaseNoSaveLock|Unpause)\s*\(',source)
 r=run(source);print(r.stdout,r.stderr);assert r.returncode==0
 if '--mutations'in sys.argv:
  for label,old,new in [('remove safety','reason = TravelerCheckpointProbeSafety(sessionToken);','reason = "";'),('remove replay','requestToken <= travelerRegistryProbeLastRequest','false'),('remove busy','travelerRegistryProbeBusyRequest > 0','false'),('remove world getter',' || GetWorld() != world',''),('remove publication fence','if (!TravelerRegistryProbeIntent(sessionToken, requestToken, world)) { reason = "request_changed"; break; }','if (false) { reason = "request_changed"; break; }')]:
   assert old in source;r=run(source.replace(old,new));assert r.returncode and 'FAIL'in r.stderr and 'SyntaxError'not in r.stderr,(label,r.stderr);print('PASS mutant '+label)
if __name__=='__main__':main()

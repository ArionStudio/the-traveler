#!/usr/bin/env python3
"""Actual native codec/storage writers with shipped StrChar clamp boundary."""
from pathlib import Path
import importlib.util,subprocess,tempfile,sys,re
ROOT=Path(__file__).resolve().parent;HERE=ROOT/'candidates/native-storage-codec-v2'
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
G=load('codec_preparer',HERE/'prepare.py');B=load('codec_branch_fixture',ROOT/'test-branch-working-plans.py')
BASE=G.BASE
T=load('codec_preset_fixture',ROOT/'test-settings-presets.py')
E=load('codec_export_fixture',ROOT/'test-checkpoint-snapshot-export.py')
FIXTURE=r'''
function StrCmp(a,b,length=0,noCase=false){if(length){a=a.slice(0,length);b=b.slice(0,length);}if(noCase){a=a.toLowerCase();b=b.toLowerCase();}return a===b?0:a<b?-1:1;}
function roundtrip(text){const encoded=TravelerLibraryStorageEncode(text),out=refOf('sentinel');assert.equal(TravelerLibraryStorageDecode(encoded,out),true);assert.equal(out.value,text);return encoded;}
'''
CASES=r'''
test('native clamped StrChar is reproduced independently of codec implementation',()=>{for(let n=0;n<32;n++)assert.equal(StrChar(n),' ');assert.equal(StrChar(92),'\\');});
test('v2 spaces delimiters percent tokens Unicode and literal CR LF tab roundtrip without INI lines',()=>{const input='space %C00 %C13 %P %B 😀 漢字\r\n\t\\";=[]|';const value=roundtrip(input);assert.ok(value.startsWith('v2:'));assert.ok(!/[\x00-\x1f]/.test(value));assert.ok(value.includes('space%C32'));assert.ok(value.includes('%C13%C10%C09'));});
test('all other ASCII controls reject instead of silent space conversion',()=>{for(let n=0;n<32;n++){if([9,10,13].includes(n))continue;const text='a'+String.fromCharCode(n)+'b';assert.equal(TravelerLibraryStorageSupported(text),false);assert.equal(TravelerLibraryStorageEncode(text),'');assert.equal(TravelerLibraryStorageDecode('v2:'+text,refOf('')),false);}});
test('exact legacy v1 reads spaces raw CR LF tabs and literal percent control tokens',()=>{const text='A B\r\n\t%C00|😀';const raw=TravelerLibraryStorageLegacyEncode(text);assert.ok(raw.includes('A%C00B\r\n\t%PC00'));const out=refOf('');assert.equal(TravelerLibraryStorageDecode(raw,out),true);assert.equal(out.value,text);for(const raw of ['v1:%C01','v1:%C13','v1:raw space'])assert.equal(TravelerLibraryStorageDecode(raw,refOf('')),false);});
test('unknown versions noncanonical escapes overlong text and raw v2 newline reject',()=>{for(const raw of ['v3:a','v2:raw space','v2:%C00','v2:%C01','v2:raw\r','v2:raw\n','v2:%UNKNOWN'])assert.equal(TravelerLibraryStorageDecode(raw,refOf('')),false);assert.equal(TravelerLibraryStorageEncode('x'.repeat(4097)),'');});
test('legacy registry read is read-only and explicit next write creates v2 bank',()=>{boot();const head=values.get('the_traveler_library|head');const bank=Number(head.split(':')[1]);for(let i=0;i<2;i++){const key='the_traveler_library|bank'+bank+'_'+i;const out=refOf('');assert.equal(TravelerLibraryStorageDecode(values.get(key),out),true);values.set(key,TravelerLibraryStorageLegacyEncode(out.value));}const n=writes.length;const d=libread(7);assert.equal(d.success,true);assert.equal(writes.length,n);const row={...travelerLibraryReadSnapshot.records[0],note:'line one\r\nline two\t😀'};OnPlannerLibraryApplyIdentity(8,7,travelerLibraryReadHead,0,TravelerLibraryRecordPack(row),false,false,'preserve');assert.equal(libraryPublications.at(-1).applied,true);assert.ok(writes.slice(n).filter(x=>/^bank/.test(x[1])).every(x=>x[2].startsWith('v2:')&&!/[\r\n\t]/.test(x[2])));assert.equal(libread(9).rows[0].note,row.note);});
test('unsupported library note control rejects before any inactive-bank write',()=>{boot();libread(7);const before=writes.length;const row={...travelerLibraryReadSnapshot.records[0],note:'bad\x01note'};OnPlannerLibraryApplyIdentity(8,7,travelerLibraryReadHead,0,TravelerLibraryRecordPack(row),false,false,'preserve');assert.equal(writes.length,before);assert.equal(libraryPublications.at(-1).reason,'unsupported_storage_control');});
test('unsupported branch payload control rejects before settings writes',()=>{copied();libread(9);const registry=travelerLibraryReadSnapshot,loaded=travelerLibraryLoadedRead,before=TravelerBranchPlansRead(9,gameFixture,cfg);const rows=wsValue(before.plans);rows[0].stops[0].questId+='\x01';TravelerLibraryReserve(10);const n=writes.length;assert.equal(TravelerBranchPlansWrite(10,gameFixture,cfg,registry,loaded,before,rows),'unsupported_storage_control');assert.equal(writes.length,n);});
test('Library publishes bounded structural failure reason without user prose',()=>{boot();cfg.GetGroupIdx=()=>-1;const d=libread(7);assert.equal(d.success,false);const line=diagnostics.findLast(s=>s.startsWith('TRAVELER_LIBRARY|'));assert.ok(line.includes('|reason=registry_unavailable|'));assert.ok(!line.includes('One.sav'));});
if(failed)process.exit(1);console.log(passed+' actual native storage-codec cases passed');
'''
def program(library,plans):
 prior=B.G.library;B.G.library=lambda source:library
 try:raw=B.program((B.HERE/'planner_loaded_branch.ws').read_text(),plans)
 finally:B.G.library=prior
 raw=raw.replace('function StrChar(n){return String.fromCharCode(n);}','function StrChar(n){return String.fromCharCode(Math.max(32,n));}')
 return raw+FIXTURE+CASES
def run(lib,plans):
 with tempfile.TemporaryDirectory(prefix='native-codec-')as d:
  p=Path(d)/'run.cjs';p.write_text(program(lib,plans));return subprocess.run(['node',str(p)],capture_output=True,text=True,timeout=30)
def preset_run(presets):
 library=(BASE/'planner_checkpoint_library.ws').read_text(encoding='utf-8-sig')
 codec='\n'.join(T.function(library,n)for n in ['TravelerLibraryUnsigned','TravelerLibraryPack','TravelerLibraryTake','TravelerLibraryHead','TravelerLibraryParseHead','TravelerLibraryKey'])+'\n'+(HERE/'storage-functions.ws.inc').read_text()
 shared=(ROOT/'source/planner_shared_preferences.ws').read_text().split('// This explicit diagnostic')[0]
 cp=(ROOT/'source/planner_checkpoint_state.ws').read_text().split('@addMethod(CR4GuiManager)')[0]
 parser=(ROOT/'source/planner_run_preferences_bridge.ws').read_text().split('@addField(CR4MapMenu)')[0]
 pre=T.PRE.replace('StrChar=n=>String.fromCharCode(n)','StrChar=n=>String.fromCharCode(Math.max(32,n))')
 cases=r"""
 test('preset unsupported control rejects before inactive bank writes',()=>{read();const n=writes.length;const d=commit('save','','Bad\x01name');assert.equal(d.reason,'unsupported_storage_control');assert.equal(writes.length,n);});
 test('preset TAB remains a single-line v2 config value and read restores it',()=>{const id=make('Tab\tname');assert.ok(id);assert.ok(writes.filter(w=>/^bank/.test(w[1])).every(w=>w[2].startsWith('v2:')&&!/[\r\n\t]/.test(w[2])));assert.equal(read().rows[0].label,'Tab\tname');});
 console.log('2 actual preset-codec cases passed');
 """
 raw=pre+T.lower(codec+'\n'+shared+'\n'+cp+'\n'+parser+'\n'+presets)+FIXTURE+cases
 with tempfile.TemporaryDirectory(prefix='preset-codec-')as d:
  p=Path(d)/'run.cjs';p.write_text(raw);return subprocess.run(['node',str(p)],capture_output=True,text=True,timeout=30)
def export_pipeline(library):
 import json
 prior=E.B.G.library;E.B.G.library=lambda source:library;E.CASES="reset();healthy();console.log('V2_PACKET='+JSON.stringify(exported()));travelerPlannerCheckpointNote='bad\\x01';const blocked=exported(902);assert.ok(blocked.at(-1).includes('|result=unsupported_storage_control|'));assert.equal(chunkCount(blocked),0);"
 try:program=E.program(G.build_snapshot(E.SOURCE.read_text()))+FIXTURE
 finally:E.B.G.library=prior
 # Function declarations are hoisted; StrCmp executes only after all declarations.
 with tempfile.TemporaryDirectory(prefix='codec-export-')as d:
  p=Path(d)/'run.cjs';p.write_text(program);r=subprocess.run(['node',str(p)],capture_output=True,text=True,timeout=30)
 assert r.returncode==0,r.stderr
 rows=json.loads(next(line.split('=',1)[1]for line in r.stdout.splitlines()if line.startswith('V2_PACKET=')))
 packet=E.M.parse(('\n'.join(rows)+'\n').encode(),900,901)
 assert packet['storageCodec']==E.M.LITERAL_CODEC and packet['savedContent']['checkpointNote']=='notes\nline|x:%C00;='
 print('PASS actual native v2 whole-field exporter→canonical parser pipeline')
def main():
 lib=G.build_library((BASE/'planner_checkpoint_library.ws').read_text(encoding='utf-8-sig'));plans=G.build_plans((BASE/'planner_branch_plans.ws').read_text(encoding='utf-8-sig'))
 declared=Path('/tmp/witcher-feasibility-current/ground-route-full-imports/scripts/core/string.ws').read_text();assert re.search(r'StrCmp\( str, with : string, optional length : int, optional noCase : bool \) : int',declared)
 r=run(lib,plans);print(r.stdout,r.stderr);assert not r.returncode
 export_pipeline(lib)
 presets=G.build_presets((BASE/'planner_settings_presets.ws').read_text(encoding='utf-8-sig'));r=preset_run(presets);print(r.stdout,r.stderr);assert not r.returncode
 if '--mutations'in sys.argv:
  for label,old,new in [('CR unescaped','text = StrReplaceAll(text, "\\r", "%C13");',''),('legacy space lost','decoded = StrReplaceAll(decoded, "%C00", " ");','decoded = StrReplaceAll(decoded, "%C00", "X");'),('percent unescaped','text = StrReplaceAll(text, "%", "%P");',''),('unsupported control accepted','&& StrCmp(ch, " ", 1, false) < 0','&& false'),('library control write allowed','if (!TravelerLibraryStorageSupported(TravelerLibraryRecordPack(records[i]))) return "unsupported_storage_control";',''),('reason omitted','"|reason=" + reason +','')]:
   assert old in lib;r=run(lib.replace(old,new),plans);assert r.returncode and 'FAIL'in r.stderr and 'SyntaxError'not in r.stderr,(label,r.stderr);print('PASS mutant '+label)
  old='if (!TravelerLibraryStorageSupported(payload)) return "unsupported_storage_control";';r=run(lib,plans.replace(old,''));assert r.returncode and 'FAIL'in r.stderr;print('PASS mutant branch control write allowed')
  old='if (!TravelerLibraryStorageSupported(TravelerPresetPack(records[i]))) return \"unsupported_storage_control\";';r=preset_run(presets.replace(old,''));assert r.returncode and 'FAIL'in r.stderr;print('PASS mutant preset control write allowed')
if __name__=='__main__':main()

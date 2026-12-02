#!/usr/bin/env python3
"""Actual codec/writer/protected-probe bodies with native clamp-plus-byte boundary."""
from pathlib import Path
import importlib.util, subprocess, tempfile, unittest, sys
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
def load(name, path):
    s=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
G=load('controls_prepare',HERE/'prepare.py');N=load('controls_native_codec',ROOT/'test-native-storage-codec.py');R=load('controls_registry',ROOT/'test-registry-status.py')
def source(): return (G.BASE/'planner_checkpoint_library.ws').read_text(encoding='utf-8-sig')
def run(raw):
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'run.cjs';path.write_text(raw);return subprocess.run(['node',str(path)],capture_output=True,text=True,timeout=40)
def full_program(lib):
    plans=N.G.build_plans((N.BASE/'planner_branch_plans.ws').read_text(encoding='utf-8-sig'))
    return N.program(lib,plans).replace('String.fromCharCode(Math.max(32,n))','String.fromCharCode(Math.max(32,n) & 255)')
PROBE_CASES=r'''
function controls(){traveler_storage_controls_status(900,902);return diagnostics.at(-1);}
test('constructed controls protected roundtrip and no write',()=>{registrySetup();Object.assign(gameFixture,{TravelerStorageControlsProbeRead});const n=writes.length;const r=controls();assert.ok(r.includes('|result=ok|'));for(const key of ['constructed','supported','roundtrip','legacy_roundtrip','single_line','other_controls_rejected','unicode_roundtrip','literal_space_match','direct_literal_space_replacement','direct_constructed_space_replacement','space_canonical','space_escape_canonical','space_roundtrip'])assert.ok(r.includes('|'+key+'=true'),r);assert.ok(r.includes('|literal_space_length=1|constructed_space_length=1|'));assert.ok(r.includes('|constructed_space_encoded_length=7|'));assert.equal(writes.length,n);});
test('control probe rejects replay foreign session and close',()=>{registrySetup();Object.assign(gameFixture,{TravelerStorageControlsProbeRead});controls();assert.ok(controls().includes('|result=invalid_request|'));reset();registrySetup();Object.assign(gameFixture,{TravelerStorageControlsProbeRead});travelerTestClosePrepared=true;assert.ok(!controls().includes('|result=ok|'));reset();registrySetup();Object.assign(gameFixture,{TravelerStorageControlsProbeRead});travelerCheckpointProbeSessionToken=899;assert.ok(!controls().includes('|result=ok|'));});
test('final native context and protection rechecks reject',()=>{for(const part of ['gui','world','protection']){reset();registrySetup();Object.assign(gameFixture,{TravelerStorageControlsProbeRead});let n=0;const old=TravelerCheckpointProbeSafety;TravelerCheckpointProbeSafety=t=>{const r=old(t);if(++n===2){if(part==='gui')guiFixture={};else if(part==='world')worldFixture={};else travelerTestClosePrepared=true;}return r;};assert.ok(!controls().includes('|result=ok|'));TravelerCheckpointProbeSafety=old;}});
if(failed)process.exit(1);console.log(passed+' actual constructed-control protected-probe cases passed');
'''
def probe_program(lib,probe,cases=PROBE_CASES):
    # Existing fixture executes native safety/session helpers. Only out-string boundary adapts.
    old_builder, old_cases=R.G.build_library,R.CASES
    R.G.build_library=lambda raw:lib;R.CASES=''
    try:raw=R.program(probe.replace('TravelerLibraryStorageDecode(encoded, decoded) && decoded == sample','CodecDecodeMatches(encoded, sample)').replace('TravelerLibraryStorageDecode(spaceEncoded, decoded) && decoded == space','CodecDecodeMatches(spaceEncoded, space)').replace('TravelerLibraryStorageDecode(TravelerLibraryStorageLegacyEncode(sample), decoded) && decoded == sample','CodecDecodeMatches(TravelerLibraryStorageLegacyEncode(sample), sample)'))
    finally:R.G.build_library=old_builder;R.CASES=old_cases
    return raw+cases
class Tests(unittest.TestCase):
    def test_actual_full_codec_and_bank_writers(self):
        r=run(full_program(G.library(source())));self.assertEqual(r.returncode,0,r.stdout+r.stderr)
    def test_actual_protected_probe(self):
        r=run(probe_program(G.library(source()),G.probe((G.BASE/'traveler_registry_status.ws').read_text(encoding='utf-8-sig'))));self.assertEqual(r.returncode,0,r.stdout+r.stderr)
    def test_actual_preset_writer_uses_constructed_shared_codec(self):
        lib=G.library(source());start=lib.index('function TravelerLibraryStorageSupported(');end=lib.index('function TravelerLibraryHead(',start)
        old_here,old_pre=N.HERE,N.T.PRE
        with tempfile.TemporaryDirectory() as d:
            N.HERE=Path(d);(N.HERE/'storage-functions.ws.inc').write_text(lib[start:end])
            N.T.PRE=old_pre.replace('StrChar=n=>String.fromCharCode(n)','StrChar=n=>String.fromCharCode(Math.max(32,n) & 255)')
            try:r=N.preset_run(N.G.build_presets((N.BASE/'planner_settings_presets.ws').read_text(encoding='utf-8-sig')))
            finally:N.HERE=old_here;N.T.PRE=old_pre
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
    def test_only_fourteen_constructed_control_and_space_substitutions(self):
        base=source();candidate=G.library(base)
        for ch,n in [('r',269),('n',266),('t',265)]:
            self.assertEqual(candidate.count('StrChar('+str(n)+')'),3)
            candidate=candidate.replace('StrChar('+str(n)+')','"\\'+ch+'"')
        self.assertEqual(candidate.count('StrChar(32)'),5)
        candidate=candidate.replace('StrChar(32)','" "')
        self.assertEqual(candidate,base)
    def test_no_native_control_literals_or_unicode_strchar_in_new_probe(self):
        raw=(HERE/'traveler_storage_controls.ws.inc').read_text()
        for ch in 'rnt':self.assertNotIn('"\\'+ch+'"',raw)
        self.assertIn('"漢字"',raw);self.assertNotIn('StrChar(28450)',raw)
        for effect in ['SaveUserSettings(', 'SaveGame(', 'LoadGame(', 'SetRawConfigValueByStr(', 'ReleaseNoSaveLock(']:self.assertNotIn(effect,raw)
    def test_clamped_control_mutants_fail_real_codec_writers(self):
        lib=G.library(source())
        for good,bad in [(269,13),(266,10),(265,9)]:
            r=run(full_program(lib.replace('StrChar('+str(good)+')','StrChar('+str(bad)+')')))
            self.assertNotEqual(r.returncode,0);self.assertIn('FAIL',r.stderr);self.assertNotIn('SyntaxError',r.stderr)
    def test_unsupported_validation_removal_fails(self):
        lib=G.library(source());old='&& StrCmp(ch, StrChar(32), 1, false) < 0';self.assertIn(old,lib)
        r=run(full_program(lib.replace(old,'&& false')));self.assertNotEqual(r.returncode,0);self.assertIn('FAIL',r.stderr)
    def test_empty_native_whitespace_literal_is_observed_but_constructed_codec_remains_safe(self):
        lib=G.library(source());probe=G.probe((G.BASE/'traveler_registry_status.ws').read_text(encoding='utf-8-sig'))
        cases=r'''function controls(){traveler_storage_controls_status(900,902);return diagnostics.at(-1);}test('empty literal space diagnostic',()=>{registrySetup();Object.assign(gameFixture,{TravelerStorageControlsProbeRead});const n=writes.length;const r=controls();assert.ok(r.includes('|result=ok|'),r);assert.ok(r.includes('|literal_space_length=0|constructed_space_length=1|literal_space_match=false|direct_literal_space_replacement=false|direct_constructed_space_replacement=true|'),r);assert.ok(r.includes('|space_canonical=true|space_escape_canonical=true|space_roundtrip=true|'),r);assert.ok(r.includes('|other_controls_rejected=true|'),r);assert.equal(writes.length,n);});if(failed)process.exit(1);'''
        # Explicit lexer boundary model, not a claim that native whitespace is
        # already proven empty. Replace exact standalone literals before lowering.
        r=run(probe_program(lib.replace('" "','""'),probe.replace('" "','""'),cases));self.assertEqual(r.returncode,0,r.stdout+r.stderr)
    def test_removed_constructed_space_regresses_codec_or_unsupported_control_gate(self):
        r=run(full_program(G.library(source()).replace('StrChar(32)','""')));self.assertNotEqual(r.returncode,0);self.assertIn('FAIL',r.stderr)
    def test_probe_context_and_pure_fence_mutants_fail(self):
        lib=G.library(source());probe=G.probe((G.BASE/'traveler_registry_status.ws').read_text(encoding='utf-8-sig'))
        for old,new in [(' || GetWorld() != world',''),('if (reason == "" && !TravelerRegistryProbeIntent(sessionToken, requestToken, world)) reason = "request_changed";','')]:
            r=run(probe_program(lib,probe.replace(old,new)));self.assertNotEqual(r.returncode,0);self.assertIn('FAIL',r.stderr)
    def test_new_package_pins_and_old_probe_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'new';report=G.prepare(p);self.assertFalse(report['nativeControlConstructionVerified'])
            prior=(G.BASE/'traveler_registry_status.ws').read_text(encoding='utf-8-sig');self.assertTrue((p/'traveler_registry_status.ws').read_text().startswith(prior+'\n'))
            with self.assertRaises(FileExistsError):G.prepare(p)
if __name__=='__main__':unittest.main()

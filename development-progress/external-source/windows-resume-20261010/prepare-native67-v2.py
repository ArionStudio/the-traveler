from pathlib import Path
import hashlib,json,shutil,uuid
R=Path(__file__).resolve().parent;B=R/'native66-v5';S=R.parent/'combined66-native-fix-20261010-v5/source';C=R.parent/'persistence-catalogue-identity67-linux-20261010-v1';O=R/'native67-v2'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,j):p.write_text(json.dumps(j,indent=2)+'\n')
assert not O.exists();oldpins=json.loads((B/'bundle-sha256.json').read_text());assert all(sha(B/n)==h for n,h in oldpins.items());oldsource=json.loads((B/'native-staged-source-hashes.json').read_text());assert len(oldsource)==66
for n,h in oldsource.items():assert sha(S/n)==sha(B/'source'/n)==h
newfile=C/'traveler_isolated_persistence.ws';assert sha(newfile)=='fa280eaea8191588d11c1b031206dd1c5fa99b51e6a5669e5330f803e0d83eeb';assert newfile.read_bytes().startswith(b'\xef\xbb\xbf')
assert sha(R/'wcc_lite.exe')=='37ac28519adc8bc234653fcf973ba76935096aea50003b0f3a03af4007788f7d'
inv=json.loads((R/'compile66-v5/invocation.json').read_text());prior=inv['preparation'];assert sha(B/'run-tool.ps1')==prior['runnerSHA256'];assert sha(B/'compile.ps1')==prior['compileScriptSHA256'];assert sha(B/'native-staged-source-hashes.json')==prior['sourceManifestSHA256']
receipt=json.loads((R/'compile66-v5/logs/compile-combined66-receipt.json').read_text(encoding='utf-8-sig'));assert receipt['Status']=='exited' and receipt['ExitCode']==0
operation='combined67-v2-'+uuid.uuid4().hex;remote='C:/WitcherMod/verification/'+operation
O.mkdir();shutil.copytree(B/'source',O/'source');shutil.copyfile(newfile,O/'source'/newfile.name)
sourcepins={p.name:sha(p)for p in sorted((O/'source').glob('*.ws'))};assert set(sourcepins)==set(oldsource)
changed=[n for n in sourcepins if sourcepins[n]!=oldsource[n]];assert changed==['traveler_isolated_persistence.ws']
assert all((O/'source'/n).read_bytes().startswith(b'\xef\xbb\xbf')==(B/'source'/n).read_bytes().startswith(b'\xef\xbb\xbf')for n in sourcepins)
write(O/'native-staged-source-hashes.json',sourcepins)
# Preserve the reviewed tool helper byte-for-byte except the isolated operation root.
runner=(B/'run-tool.ps1').read_bytes();oldroot=prior['windowsRoot'].encode();assert runner.count(oldroot)==1;runner=runner.replace(oldroot,remote.encode());(O/'run-tool.ps1').write_bytes(runner)
script=(B/'compile.ps1').read_bytes()
for a,b in [(oldroot,remote.encode()),(prior['runnerSHA256'].encode(),sha(O/'run-tool.ps1').encode()),(prior['sourceManifestSHA256'].encode(),sha(O/'native-staged-source-hashes.json').encode()),(b"-Name 'compile-combined66'",b"-Name 'compile-combined67'")]:
 assert script.count(a)==1;script=script.replace(a,b)
(O/'compile.ps1').write_bytes(script)
shutil.copyfile(R/'import66-intel-map-two-fixes/expected-protected-before.json',O/'expected-protected-before.json')
(O/'evidence').mkdir()
for source,target in [(R/'compile66-v5/invocation.json','prior-invocation.json'),(R/'compile66-v5/logs/compile-combined66-receipt.json','prior-success-receipt.json'),(C/'report.json','persistence-source-report.json'),(C/'test-results.txt','persistence-test-results.txt'),(C/'change.diff','persistence-change.diff')]:shutil.copyfile(source,O/'evidence'/target)
args='compilescripts C:/WitcherMod/verification/g0-isolated/depot/scripts -patch='+remote+'/source -out='+remote+'/outputs/v1/ -agreetoterms -noninteractivecrash -uncookDir C:/WitcherMod/verification/g0-isolated/depot/ -workspaceDir '+remote+'/workspace/'
command='powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File '+remote+'/compile.ps1'
prep={'schemaVersion':1,'operation':operation,'windowsRoot':remote,'candidateVersion':67,'sourceCount':66,'sourceManifestSHA256':sha(O/'native-staged-source-hashes.json'),'runnerSHA256':sha(O/'run-tool.ps1'),'compileScriptSHA256':sha(O/'compile.ps1'),'wccPath':'C:/WitcherMod/verification/g0-isolated/toolkit/bin/x64_RedKit/wcc_lite.exe','wccSHA256':sha(R/'wcc_lite.exe'),'protectedBaselineSHA256':sha(O/'expected-protected-before.json'),'changedSource':changed,'preservedSourceFiles':65,'addedSources':[],'removedSources':[],'changedBeforeSHA256':oldsource[changed[0]],'changedAfterSHA256':sourcepins[changed[0]],'base':str(B),'successfulBaseCompile':str(R/'compile66-v5'),'priorRunnerSHA256':prior['runnerSHA256'],'priorCompileScriptSHA256':prior['compileScriptSHA256'],'helperDelta':'Only isolated operation root in run-tool.ps1; compile.ps1 only operation root, helper/source-manifest SHA pins, and receipt operation name. All reviewed process/source guards and timeout behavior unchanged.','sourceEncoding':'Preserves exact per-file BOM presence from native66-v5; changed persistence file retains UTF-8 BOM.','compileCommand':command,'officialWccArguments':args,'protectedBaselineUse':'Preserved accurate five-file snapshot for root pre/post verification; existing compile helper guards remain unchanged.','nativeExecuted':False,'remoteFilesCreated':False,'WindowsOperationsPerformed':False,'sourcePeerReview':'pending final reviewer message; source hash frozen','executionOwner':'root after editor close; no invocation performed by preparer'}
write(O/'preparation.json',prep);write(O/'invocation.json',{'command':command,'preparation':prep,'desktopInput':False});write(O/'source-delta.json',{'version':67,'fileCount':66,'preserved':65,'added':[],'removed':[],'changed':[{'name':changed[0],'beforeSHA256':oldsource[changed[0]],'afterSHA256':sourcepins[changed[0]]}]})
shutil.copyfile(Path(__file__),O/'prepare.py')
write(O/'bundle-sha256.json',{p.relative_to(O).as_posix():sha(p)for p in sorted(O.rglob('*'))if p.is_file()})
pins=json.loads((O/'bundle-sha256.json').read_text());assert all(sha(O/n)==h for n,h in pins.items())
print(json.dumps({'output':str(O),'preparation':prep,'bundleFiles':len(pins),'bundleSHA256':sha(O/'bundle-sha256.json')},indent=2))

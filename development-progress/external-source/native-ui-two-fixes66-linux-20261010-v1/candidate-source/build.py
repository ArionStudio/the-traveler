from pathlib import Path
import hashlib,importlib.util,json,os,re,shutil,subprocess,sys
OUT=Path(__file__).resolve().parents[1];HERE=OUT/'candidate-source';BASE=Path('/mnt/data/user/agent-state/the-traveler/combined66-choice-diagnostics-20261010-v1');ROOT=Path('/home/user/projects/private/the-traveler/mod-development/native-ui-probe');JAR=Path('/tmp/witcher-audit/ffdec/ffdec-cli.jar')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
manifest=json.loads((BASE/'sha256-manifest.json').read_text());used=['choice-build/MapMenu.as','choice-build/panel_worldmap.candidate.swf','payload/panel_worldmap.candidate.swf']+['choice-build/gate/'+f+'.java'for f in ['VerifyManagement','VerifyOwnedBytecode','VerifyAllMap','MutateInsertionArtifact','VerifyChoicePlansAssets']]
for n in used:assert sha(BASE/n)==manifest[n],n
assert sha(BASE/'payload/panel_worldmap.candidate.swf')=='befd4cd3f95e0be0f61215c211e1234032f0a0ff2052f26a378a3cff6ef63d64'
sys.path.insert(0,str(HERE));from compose import compose
assert (OUT/'MapMenu.as').read_text()==compose((BASE/'choice-build/MapMenu.as').read_text())
for d in ['checks','gate','temp','scripts/red/game/witcher3/menus/worldmap']:(OUT/d).mkdir(parents=True,exist_ok=True)
env=os.environ.copy();env['TMPDIR']=str(OUT/'temp');env['PYTHONDONTWRITEBYTECODE']='1'
def run(name,cmd,reject=False):
 cmd=list(map(str,cmd));(OUT/'checks'/f'{name}.command.json').write_text(json.dumps(cmd,indent=2)+'\n')
 r=subprocess.run(cmd,capture_output=True,text=True,timeout=360,env=env);(OUT/'checks'/f'{name}.stdout').write_text(r.stdout);(OUT/'checks'/f'{name}.stderr').write_text(r.stderr);print(name,r.returncode,flush=True)
 assert (r.returncode!=0 if reject else r.returncode==0),(name,r.stderr[-1800:]);return r
for f in ['VerifyManagement','VerifyOwnedBytecode','VerifyAllMap','MutateInsertionArtifact']:shutil.copyfile(BASE/'choice-build/gate'/f'{f}.java',OUT/'gate'/f'{f}.java')
s=(BASE/'choice-build/gate/VerifyChoicePlansAssets.java').read_text().replace('VerifyChoicePlansAssets','VerifySmallUiAssets')
s=re.sub(r'Set<String> mapChanged=Set.of\([^;]+;', 'Set<String> mapChanged=Set.of("cfDraw","cpInfo");',s)
s=re.sub(r'Set<String> expected=Set.of\([^;]+;', 'Set<String> expected=Set.of();',s)
assert 'Set<String> adapterChanged=Set.of();' in s
(OUT/'gate/VerifySmallUiAssets.java').write_text(s)
shutil.copyfile(OUT/'MapMenu.as',OUT/'scripts/red/game/witcher3/menus/worldmap/MapMenu.as')
run('source-fixes',[sys.executable,HERE/'test-fixes.py',OUT/'MapMenu.as','--mutants'])
run('compile-gates',['javac','-cp',JAR,*sorted((OUT/'gate').glob('*.java'))])
original=BASE/'payload/panel_worldmap.candidate.swf';candidate=OUT/'panel_worldmap.candidate.swf'
run('compile-map',['java','-Djava.io.tmpdir='+str(OUT/'temp'),'-jar',JAR,'-onerror','abort','-importScript',original,candidate,OUT/'scripts'])
cp=str(JAR)+':'+str(OUT/'gate')
preservation=json.loads(run('preservation',['java','-cp',cp,'VerifySmallUiAssets',original,candidate]).stdout)
structure=json.loads(run('structure',['java','-cp',cp,'VerifyAllMap',candidate]).stdout)
for mode in ['opcode','maxstack']:
 mutant=OUT/(mode+'.mutant.swf');run('emit-'+mode,['java','-cp',cp,'MutateInsertionArtifact',candidate,mutant,mode]);run('reject-'+mode,['java','-cp',cp,'VerifySmallUiAssets',original,mutant],True)
run('export',['java','-Djava.io.tmpdir='+str(OUT/'temp'),'-jar',JAR,'-onerror','abort','-export','script',OUT/'readback',candidate])
readback=OUT/'readback/scripts/red/game/witcher3/menus/worldmap/MapMenu.as'
run('emitted-fixes',[sys.executable,HERE/'test-fixes.py',readback])
for n in ['ui','controls','policy']:run('emitted-planned-'+n,[sys.executable,ROOT/'candidates/planned-choice-ui-v1'/('test-'+n+'.py'),'--emitted',readback])
run('emitted-choices',[sys.executable,ROOT/'candidates/conditional-choice-v1/test-choice.py','--emitted',readback,'--planner-source',OUT/'readback/scripts/TravelerJourneyPlanner.as'])
run('emitted-qr',[sys.executable,ROOT/'candidates/source-citation-qr-v1/test-qr.py','--emitted',readback])
for n in used:assert sha(BASE/n)==manifest[n],n
report={'schemaVersion':1,'baseline':str(BASE),'baselineMapSHA256':sha(original),'candidateMapSHA256':sha(candidate),'sourceSHA256':sha(OUT/'MapMenu.as'),'changedMapMethods':['cfDraw','cpInfo'],'addedMethods':[],'nativeSourceChanges':[],'localizationChanges':[],'menuChanges':[],'baselineInputs':{n:manifest[n]for n in used},'preservation':preservation,'structure':structure,'sourceCases':7,'sourceRegressionMutantsRejected':2,'emittedCases':7,'nativeVerified':False,'WindowsOperationsPerformed':False,'installedFilesChanged':False,'behavior':['Render unavailable planned-choice sentence once while preserving distinct loading/failure status.','For plain action buttons, measure visible background bounds for the controller outline; preserve native feedback button measurement and selection-art registration compensation.'],'limits':['Visual improvement awaits native screenshot verification; emitted tests model display bounds without rendering Flash.']}
(OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n')
(OUT/'package-sha256.json').write_text(json.dumps({p.relative_to(OUT).as_posix():sha(p)for p in sorted(OUT.rglob('*'))if p.is_file()and p.name!='package-sha256.json'and '__pycache__'not in p.parts},indent=2)+'\n')
print(json.dumps(report,indent=2))

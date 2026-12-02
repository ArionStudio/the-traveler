from pathlib import Path
import json,hashlib,shutil,uuid
base=Path('/mnt/data/user/agent-state/the-traveler/combined66-choice-diagnostics-20261010-v1/native-compile');src=Path('/mnt/data/user/agent-state/the-traveler/combined66-native-fix-20261010-v4');out=Path('/mnt/data/user/agent-state/the-traveler/windows-resume-20261010/native66-v4');assert not list(out.iterdir())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for n,h in json.loads((src/'sha256-manifest.json').read_text()).items():assert sha(src/n)==h,n
shutil.copytree(src/'source',out/'source');pins={p.name:sha(p)for p in sorted((out/'source').glob('*.ws'))};assert len(pins)==66
(out/'native-staged-source-hashes.json').write_text(json.dumps(pins,indent=2)+'\n');shutil.copytree(src,out/'source-repair')
old=json.loads((base/'preparation.json').read_text());remote='C:/WitcherMod/verification/combined66-v4-'+uuid.uuid4().hex
s=(base/'run-tool.ps1').read_text(encoding='utf-8-sig').replace(old['windowsRoot'],remote);(out/'run-tool.ps1').write_text(s,encoding='utf-8-sig')
s=(base/'compile.ps1').read_text(encoding='utf-8-sig').replace(old['windowsRoot'],remote).replace(old['runnerSHA256'],sha(out/'run-tool.ps1')).replace(old['sourceManifestSHA256'],sha(out/'native-staged-source-hashes.json'));(out/'compile.ps1').write_text(s,encoding='utf-8-sig')
r={**old,'windowsRoot':remote,'operation':remote.split('/')[-1],'sourceManifestSHA256':sha(out/'native-staged-source-hashes.json'),'runnerSHA256':sha(out/'run-tool.ps1'),'compileScriptSHA256':sha(out/'compile.ps1'),'authorization':'User authorized Windows continuation','priorFailedCompile':'compile66-v2'}
(out/'preparation.json').write_text(json.dumps(r,indent=2)+'\n');(out/'bundle-sha256.json').write_text(json.dumps({p.relative_to(out).as_posix():sha(p)for p in sorted(out.rglob('*'))if p.is_file()},indent=2)+'\n')
s=Path('/tmp/witcher-audit/compile66_headless.py').read_text().replace("root=Path('/mnt/data/user/agent-state/the-traveler/combined66-choice-diagnostics-20261010-v1/native-compile')","root=Path('"+str(out)+"')").replace("/windows-resume-20261010/compile66-v1'","/windows-resume-20261010/compile66-v4'");Path('/mnt/data/user/agent-state/the-traveler/windows-resume-20261010/compile66_v4_headless.py').write_text(s)
print(str(out))

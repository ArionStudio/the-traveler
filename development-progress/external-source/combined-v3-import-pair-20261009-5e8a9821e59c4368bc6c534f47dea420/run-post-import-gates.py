"""Run LOCAL imported-GFX checks. No Windows or network actions."""
from pathlib import Path
import json,hashlib,subprocess
PAIR=Path(__file__).resolve().parent
plan=json.loads((PAIR/'import-pair-plan.json').read_text())
gates=json.loads((PAIR/'post-import-gates.json').read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
readiness=json.loads((PAIR/'readiness.json').read_text())
for row in readiness['inputs']:
 p=Path(row['path'])
 if sha(p)!=row['sha256']or p.stat().st_size!=row['bytes']:raise RuntimeError('Frozen input changed: '+str(p))
output=PAIR/'imported-gates-result.json'
if output.exists():raise RuntimeError('Gate result already recorded; inspect existing evidence')
results=[]
for item,commands in zip(plan['imports'],gates['commands']):
 build=Path(item['build']);kind=item['kind'];evidence=json.loads((build/'native-import-evidence.json').read_text())
 if evidence.get('operation')!=item['operation']or evidence.get('sourceSHA256')!=item['candidateSHA256']or evidence.get('exitCode')!=0 or evidence.get('protectedOriginalHashes')!=plan['protectedBaselines'] or evidence.get('cloneInstalled')is not False:raise RuntimeError('Exact official import evidence required')
 for suffix,key in [('redswf','redswfSHA256'),('gfx','gfxSHA256')]:
  if sha(build/('panel_'+kind+'.'+suffix))!=evidence.get(key):raise RuntimeError('Native imported readback hash changed')
 checks=[]
 for args in commands['commands']:
  completed=subprocess.run(args,check=True,capture_output=True,text=True,timeout=120)
  value=json.loads(completed.stdout);checks.append({'command':args,'result':value})
 results.append({'kind':kind,'checks':checks,'nativeUIRuntimeVerified':False})
with output.open('x')as stream:json.dump({'schemaVersion':1,'results':results,'officialImportedBytecodeVerified':True,'nativeUIRuntimeVerified':False,'cloneInstalled':False},stream,indent=2);stream.write('\n')
print(str(output))

from pathlib import Path
import shutil, subprocess, json, hashlib
p=Path('/tmp/witcher-audit/planner-details-v13')
scripts=p/'scripts/red/game/witcher3/menus/worldmap'
scripts.mkdir(parents=True,exist_ok=True)
shutil.copyfile(p/'MapMenu.as',scripts/'MapMenu.as')
command=['java','-jar','/tmp/witcher-audit/ffdec/ffdec-cli.jar','-onerror','abort','-importScript','/tmp/witcher-audit/planner-details-v10/backup/panel_worldmap.swf',str(p/'panel_worldmap.swf'),str(p/'scripts')]
with (p/'compile.log').open('w') as log:
 result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
metadata={'exitCode':result.returncode,'command':command}
if result.returncode==0:
 metadata['sha256']=hashlib.sha256((p/'panel_worldmap.swf').read_bytes()).hexdigest()
 metadata['bytes']=(p/'panel_worldmap.swf').stat().st_size
(p/'compile-result.json').write_text(json.dumps(metadata,indent=2)+'\n')
print(json.dumps(metadata),flush=True)
print((p/'compile.log').read_text()[-2000:],flush=True)
raise SystemExit(result.returncode)

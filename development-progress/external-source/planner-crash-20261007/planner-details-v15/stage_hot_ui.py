import argparse,hashlib,json,subprocess,sys
from pathlib import Path
ap=argparse.ArgumentParser();ap.add_argument('--play-stopped',action='store_true');ap.add_argument('--cold-start',action='store_true');a=ap.parse_args()
if not a.play_stopped: raise RuntimeError('Deployment requires confirmed stopped native Play session')
sys.path.insert(0,'/tmp/witcher-audit');from remote import ps
base='C:/WitcherMod/project/the_traveler/'
private='C:/WitcherMod/verification/native-map-slice-v1/'
stage=private+'source/planner-details-v15/'
local=Path('/tmp/witcher-audit/planner-details-v15')
items=[('source/ui/MapMenu.as',local/'MapMenu.as','7E27A2718EAFA4AA18FA87507BA4731E31384AADCE63DCE870B8D99C5747F4E7',stage+'MapMenu.as'),('source/ui/panel_worldmap.swf',local/'panel_worldmap.swf','3250D34EC4688C9201A8862657D04E111236EFAC01EADD00CAEA4EB5A111FCB9',stage+'panel_worldmap.swf'),('workspace/gameplay/gui_new/swf/worldmap/panel_worldmap.redswf',local/'panel_worldmap.redswf','F1D723F61C1F6E220C383BCDA87B241985873BCDE6EBA48D13698A68C10A38DC',private+'outputs/panel_worldmap-details-v15.redswf')]
protected=['C:/Users/user/Documents/The Witcher 3/dx12user.settings','C:/Users/user/Documents/The Witcher 3/user.settings',base+'the_traveler.w3edit',base+'workspace/scripts/local/witcherplanner/planner_map_focus.ws',base+'LocalEditorStringDataBaseW3_UTF8_mod.db']
def lit(s):return "'"+s.replace("'","''")+"'"
def gethashes(paths):return json.loads(ps('@('+','.join(map(lit,paths))+')|ForEach-Object{(Get-FileHash -LiteralPath $_ -Algorithm SHA256).Hash}|ConvertTo-Json -Compress'))
expected=gethashes(protected)
ps('$null=New-Item -ItemType Directory -Force -Path '+lit(stage))
for rel,path,old,remote in items[:2]:
 r=subprocess.run(['scp','-o','BatchMode=yes',str(path),'user@windows-pc:'+remote],capture_output=True,text=True,timeout=40)
 if r.returncode:raise RuntimeError(r.stderr[:800])
rows=['@('+','.join(map(lit,[rel,remote,old,hashlib.sha256(path.read_bytes()).hexdigest().upper()]))+')' for rel,path,old,remote in items]
script="$ErrorActionPreference='Stop';"+("if(Get-Process editor -ErrorAction SilentlyContinue){throw 'Cold native UI load requires editor closed'};" if a.cold_start else "")+"$base="+lit(base)+";$rows=@("+','.join(rows)+");foreach($r in $rows){if((Get-FileHash -LiteralPath ($base+$r[0])).Hash -ne $r[2]){throw ('Original changed: '+$r[0])};if((Get-FileHash -LiteralPath $r[1]).Hash -ne $r[3]){throw ('Build mismatch: '+$r[0])}};$b="+lit(private+'backups/planner-details-v15-')+"+[DateTime]::UtcNow.ToString('yyyyMMddTHHmmssZ')+'/';foreach($r in $rows){$dst=$b+$r[0];$null=New-Item -ItemType Directory -Force -Path (Split-Path $dst);Copy-Item -LiteralPath ($base+$r[0]) -Destination $dst};try{foreach($r in $rows){$dst=$base+$r[0];$tmp=$dst+'.traveler-update-'+[Guid]::NewGuid().ToString('N');try{[IO.File]::Copy($r[1],$tmp);[IO.File]::Replace($tmp,$dst,($b+$r[0]+'.atomic-previous'))}finally{if(Test-Path -LiteralPath $tmp){Remove-Item -LiteralPath $tmp -Force}};if((Get-FileHash -LiteralPath ($base+$r[0])).Hash -ne $r[3]){throw 'Write hash mismatch'}};[pscustomobject]@{Backup=$b;Files=3;Verified=$true}|ConvertTo-Json -Compress}catch{foreach($r in $rows){if((Get-FileHash -LiteralPath ($base+$r[0])).Hash -ne $r[2]){$dst=$base+$r[0];$tmp=$dst+'.traveler-rollback-'+[Guid]::NewGuid().ToString('N');try{[IO.File]::Copy(($b+$r[0]),$tmp);[IO.File]::Replace($tmp,$dst,($b+$r[0]+'.rollback-previous'))}finally{if(Test-Path -LiteralPath $tmp){Remove-Item -LiteralPath $tmp -Force}}}};throw}"
p=local/'apply-hot-ui.ps1';p.write_text(script)
r=subprocess.run(['scp','-o','BatchMode=yes',str(p),'user@windows-pc:'+stage+'apply-hot-ui.ps1'],capture_output=True,text=True,timeout=40)
if r.returncode:raise RuntimeError(r.stderr[:800])
result=json.loads(ps('& '+lit(stage+'apply-hot-ui.ps1')))
result['protectedFilesUnchanged']=expected==gethashes(protected);result['protectedFilesCount']=len(protected)
result['runtimeVerified']=False;result['editorRestartRequired']=a.cold_start;result['resourceReloadVerified']=False;result['coldStartRequired']=a.cold_start
result['method']='Atomic UI-only replacement with backup; cold startup required for shared native UI loading test; journal adapter and localization DB untouched' if a.cold_start else 'Atomic UI-only file replacement after confirmed Play stop with backups and rollback; journal adapter and localization DB untouched'
(local/'staging-receipt.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result))

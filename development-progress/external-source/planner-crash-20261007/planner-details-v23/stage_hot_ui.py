import argparse,hashlib,json,subprocess,sys
from pathlib import Path
ap=argparse.ArgumentParser();ap.add_argument('--play-stopped',action='store_true');ap.add_argument('--cold-start',action='store_true');a=ap.parse_args()
if not a.play_stopped: raise RuntimeError('Deployment requires confirmed stopped native Play session')
sys.path.insert(0,'/tmp/witcher-audit');from remote import ps
base='C:/WitcherMod/project/the_traveler/'
private='C:/WitcherMod/verification/native-map-slice-v1/'
stage=private+'source/planner-details-v23/'
local=Path('/tmp/witcher-audit/planner-details-v23')
items=[('source/ui/MapMenu.as',local/'MapMenu.as','F423A300B1A22292C8C5B3437E3985A57D817E264DDB98B918F36AC1674BC2B4',stage+'MapMenu.as'),('source/ui/panel_worldmap.swf',local/'panel_worldmap.swf','BCDD1AC641E1801F4F11138FD216AFC0EFD342B32AE8A0C38ED38D4CB622C44D',stage+'panel_worldmap.swf'),('workspace/gameplay/gui_new/swf/worldmap/panel_worldmap.redswf',local/'panel_worldmap.redswf','853D4A6FBED1601E8075F2B3C907E0611E3A115B16C3AE42F4262886FE3C3096',private+'outputs/panel_worldmap-details-v23.redswf'),('workspace/scripts/local/witcherplanner/planner_map_focus.ws',local/'planner_map_focus.ws','7DCF36D193A09271832DDBA8B652D2538A8D7536ABB1CC1A0DAA2620B24E40B5',stage+'planner_map_focus.ws')]
protected=['C:/Users/user/Documents/The Witcher 3/dx12user.settings','C:/Users/user/Documents/The Witcher 3/user.settings',base+'the_traveler.w3edit',base+'LocalEditorStringDataBaseW3_UTF8_mod.db']
def lit(s):return "'"+s.replace("'","''")+"'"
def gethashes(paths):return json.loads(ps('@('+','.join(map(lit,paths))+')|ForEach-Object{(Get-FileHash -LiteralPath $_ -Algorithm SHA256).Hash}|ConvertTo-Json -Compress'))
expected=gethashes(protected)
ps('$null=New-Item -ItemType Directory -Force -Path '+lit(stage))
for rel,path,old,remote in items:
 if rel.endswith(".redswf"): continue
 r=subprocess.run(['scp','-o','BatchMode=yes',str(path),'user@windows-pc:'+remote],capture_output=True,text=True,timeout=40)
 if r.returncode:raise RuntimeError(r.stderr[:800])
rows=['@('+','.join(map(lit,[rel,remote,old,hashlib.sha256(path.read_bytes()).hexdigest().upper()]))+')' for rel,path,old,remote in items]
script="$ErrorActionPreference='Stop';"+("if(Get-Process editor -ErrorAction SilentlyContinue){throw 'Cold native UI load requires editor closed'};" if a.cold_start else "")+"$base="+lit(base)+";$rows=@("+','.join(rows)+");foreach($r in $rows){if((Get-FileHash -LiteralPath ($base+$r[0])).Hash -ne $r[2]){throw ('Original changed: '+$r[0])};if((Get-FileHash -LiteralPath $r[1]).Hash -ne $r[3]){throw ('Build mismatch: '+$r[0])}};$b="+lit(private+'backups/planner-details-v23-')+"+[DateTime]::UtcNow.ToString('yyyyMMddTHHmmssZ')+'/';foreach($r in $rows){$dst=$b+$r[0];$null=New-Item -ItemType Directory -Force -Path (Split-Path $dst);Copy-Item -LiteralPath ($base+$r[0]) -Destination $dst};try{foreach($r in $rows){$dst=$base+$r[0];$tmp=$dst+'.traveler-update-'+[Guid]::NewGuid().ToString('N');try{[IO.File]::Copy($r[1],$tmp);[IO.File]::Replace($tmp,$dst,($b+$r[0]+'.atomic-previous'))}finally{if(Test-Path -LiteralPath $tmp){Remove-Item -LiteralPath $tmp -Force}};if((Get-FileHash -LiteralPath ($base+$r[0])).Hash -ne $r[3]){throw 'Write hash mismatch'}};[pscustomobject]@{Backup=$b;Files=4;Verified=$true}|ConvertTo-Json -Compress}catch{foreach($r in $rows){if((Get-FileHash -LiteralPath ($base+$r[0])).Hash -ne $r[2]){$dst=$base+$r[0];$tmp=$dst+'.traveler-rollback-'+[Guid]::NewGuid().ToString('N');try{[IO.File]::Copy(($b+$r[0]),$tmp);[IO.File]::Replace($tmp,$dst,($b+$r[0]+'.rollback-previous'))}finally{if(Test-Path -LiteralPath $tmp){Remove-Item -LiteralPath $tmp -Force}}}};throw}"
p=local/'apply-hot-ui.ps1';p.write_text(script)
r=subprocess.run(['scp','-o','BatchMode=yes',str(p),'user@windows-pc:'+stage+'apply-hot-ui.ps1'],capture_output=True,text=True,timeout=40)
if r.returncode:raise RuntimeError(r.stderr[:800])
result=json.loads(ps('& '+lit(stage+'apply-hot-ui.ps1')))
result['protectedFilesUnchanged']=expected==gethashes(protected);result['protectedFilesCount']=len(protected)
result['runtimeVerified']=False;result['editorRestartRequired']=a.cold_start;result['resourceReloadVerified']=False;result['coldStartRequired']=a.cold_start
result['method']='Atomic replacement of matching UI and journal bridge with backup; cold startup required; localization DB and native settings unchanged' if a.cold_start else 'Atomic replacement of matching UI and journal bridge with backups and rollback; localization DB and native settings unchanged'
(local/'staging-receipt.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result))

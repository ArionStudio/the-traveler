import sys,hashlib,json,base64
from pathlib import Path
sys.path.insert(0,'/tmp/witcher-audit')
from remote import ps
base=Path('/mnt/data/user/agent-state/the-traveler/completion-20261008')
p=base/'cold-session-c8ed05a0325c43e6b00f7fe4aefdaac0/exit-evidence/owned-editoruser.settings'
b=p.read_bytes(); before=hashlib.sha256(b).hexdigest(); assert before=='949d7bb6186b9cd37e0e21d4bf5757f34ad3a1d0733147f75daa55fd5c8e5b06'
s=b.decode(); a=s.index('[Rendering/RT]\r\n'); z=s.index('\r\n[',a+1); section=s[a:z]
changes={'EnableRT':('true','false'),'Shadows':('2','0'),'EnableRtRadiance':('true','false'),'RTAOEnabled':('true','false')}
for k,(old,new) in changes.items():
 needle='\r\n'+k+'='+old; assert section.count(needle)==1; section=section.replace(needle,'\r\n'+k+'='+new)
new=(s[:a]+section+s[z:]).encode(); after=hashlib.sha256(new).hexdigest()
d=base/'owned-rt-disabled-experiment'; d.mkdir(exist_ok=False); (d/'before.settings').write_bytes(b); (d/'after.settings').write_bytes(new)
script=r'''$ErrorActionPreference='Stop'
$p='C:/Users/user/Documents/TheTraveler-Verification-568ae3db125749a98cd6387147e5eaf9/editoruser.settings'
if(@(Get-Process editor -ErrorAction SilentlyContinue).Count){throw 'editor present'}
$cursor=$p;while($cursor){if(([IO.File]::GetAttributes($cursor) -band [IO.FileAttributes]::ReparsePoint)){throw 'reparse'};$cursor=[IO.Path]::GetDirectoryName($cursor)}
if((Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant() -ne 'BEFORE'){throw 'before hash mismatch'}
$backup=$p+'.before-rt-experiment-20261008';if(Test-Path -LiteralPath $backup){throw 'backup exists'}
[IO.File]::Copy($p,$backup,$false)
if(@(Get-Process editor -ErrorAction SilentlyContinue).Count){throw 'editor appeared'}
[IO.File]::WriteAllBytes($p,[Convert]::FromBase64String('DATA'))
$actual=(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()
if($actual -ne 'AFTER'){throw 'readback mismatch'}
@{path=$p;beforeSHA256='BEFORE';afterSHA256=$actual;backup=$backup;editorAbsent=(@(Get-Process editor -ErrorAction SilentlyContinue).Count -eq 0);changedKeys=@('EnableRT','Shadows','EnableRtRadiance','RTAOEnabled');section='Rendering/RT';originalProfileModified=$false}|ConvertTo-Json -Compress
'''.replace('BEFORE',before).replace('AFTER',after).replace('DATA',base64.b64encode(new).decode())
(d/'apply.ps1').write_text(script);result=ps(script);(d/'receipt.json').write_text(result+'\n');print(result)

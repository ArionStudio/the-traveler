from pathlib import Path
import hashlib,json,uuid,argparse
HERE=Path(__file__).resolve().parent
TOOL='C:/WitcherMod/verification/g0-isolated/toolkit/bin/x64_RedKit/wcc_lite.exe'
TOOL_SHA='37ac28519adc8bc234653fcf973ba76935096aea50003b0f3a03af4007788f7d'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def prepare(output):
 out=Path(output);op=uuid.uuid4().hex;root='C:/WitcherMod/verification/footprint-tool-usage-'+op
 code=(HERE/'ToolUsageReader.cs').read_bytes();code_sha=sha(code)
 script=r'''param([Parameter(Mandatory=$true)][string]$NotAfterUtc)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$root='@ROOT@';$tool='@TOOL@'
if($NotAfterUtc -cnotmatch '^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,7})?Z$'){throw 'Explicit UTC cutoff required'}
$deadline=[DateTimeOffset]::Parse($NotAfterUtc).UtcDateTime
$deadline=[DateTime]::new([Math]::Min($deadline.Ticks,[DateTime]::UtcNow.AddSeconds(180).Ticks),[DateTimeKind]::Utc)
function Deadline {if([DateTime]::UtcNow -ge $deadline){throw 'Tool usage cutoff expired'}}
function NoReparse([string]$path){$current=[IO.Path]::GetFullPath($path);while($current){if(Test-Path -LiteralPath $current){$v=Get-Item -LiteralPath $current;if($v.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Reparse ancestor rejected'}};$parent=[IO.Path]::GetDirectoryName($current);if($parent -eq $current){break};$current=$parent}}
function NewJSON([string]$path,$value){Deadline;NoReparse $path;$bytes=[Text.Encoding]::UTF8.GetBytes(($value|ConvertTo-Json -Depth 12));if($bytes.Length -gt 2097152){throw 'Bounded own receipt required'};$f=[IO.File]::Open($path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None);try{$f.Write($bytes,0,$bytes.Length);$f.Flush()}finally{$f.Dispose()};Deadline}
Deadline;NoReparse $root;NoReparse $tool
$source=$root+'/ToolUsageReader.cs';NoReparse $source;$v=Get-Item -LiteralPath $source
if($v.PSIsContainer -or $v.Length -ne @CODE_SIZE@ -or (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -cne '@CODE_SHA@'){throw 'Pinned bounded reader source required'}
Deadline
NewJSON ($root+'/tool-usage.started.json') ([pscustomobject]@{schemaVersion=1;operationId='@OP@';sourceToken='footprint_tool_usage_v1';nativeToolExecuted=$false;replayAllowed=$false;createdUtc=[DateTime]::UtcNow.ToString('o')})
Add-Type -LiteralPath $source
Deadline
$result=[TravelerToolUsageReader]::Scan($tool,'@TOOL_SHA@',$deadline.Ticks)
Deadline;NoReparse $tool;NoReparse $source
if((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -cne '@CODE_SHA@'){throw 'Reader source changed'}
Deadline
$result['schemaVersion']=1;$result['operationId']='@OP@';$result['sourceToken']='footprint_tool_usage_v1';$result['toolPath']=$tool;$result['readerSHA256']='@CODE_SHA@';$result['nativeToolExecuted']=$false;$result['nativeResourceParserVerified']=$false;$result['uncookFlagsApproved']=$false;$result['nativeCookVerified']=$false;$result['nativeRenderVerified']=$false;$result['replayAllowed']=$false;$result['createdUtc']=[DateTime]::UtcNow.ToString('o')
NewJSON ($root+'/tool-usage.receipt.json') $result
$result|ConvertTo-Json -Depth 12
'''
 for k,v in {'ROOT':root,'TOOL':TOOL,'OP':op,'TOOL_SHA':TOOL_SHA,'CODE_SHA':code_sha,'CODE_SIZE':str(len(code))}.items():script=script.replace('@'+k+'@',v)
 assert '@ROOT@'not in script
 out.mkdir(parents=True,exist_ok=False);(out/'ToolUsageReader.cs').write_bytes(code);(out/'read-tool-usage.ps1').write_text(script)
 plan=dict(schemaVersion=1,operationId=op,root=root,toolPath=TOOL,toolSHA256=TOOL_SHA,command='powershell.exe -NoProfile -ExecutionPolicy Bypass -File '+root+'/read-tool-usage.ps1 -NotAfterUtc <fresh UTC cutoff>',sourceOnlyRead=True,nativeToolExecuted=False,maxBinaryBytes=536870912,maxMilliseconds=180000,maxBlockBytes=32768,maxOverlapBytes=2048,maxHits=256,maxHitsPerTerm=16,maxContextCharacters=512,maxReceiptBytes=2097152,uncookFlagsApproved=False,nativeResourceParserVerified=False,nativeCookVerified=False,nativeRenderVerified=False,unpreemptibleIOAndCompilerLimitation=True)
 (out/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
 manifest={p.name:dict(bytes=p.stat().st_size,sha256=sha(p.read_bytes()))for p in sorted(out.iterdir())if p.is_file()}
 (out/'sha256-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');return out
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('output',type=Path);print(prepare(p.parse_args().output))

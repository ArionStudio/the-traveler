#!/usr/bin/env python3
"""Prepare isolated per-side official parser/cook trial, no install or game calls."""
import argparse,hashlib,importlib.util,json,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent
NATIVE=Path('/mnt/data/user/agent-state/the-traveler/footprint-cache-v7-payload-native-20261009-v1')
TOOL=Path('/tmp/witcher-audit/branch-plans57-listready-native-20261009-v1/run-tool.ps1')
TOOL_PIN='7b6aa6da4efffe7b760fe9a959bbcc2469993083b1d804da6a20fd833cbb4ac8'
EXE_PIN='37ac28519adc8bc234653fcf973ba76935096aea50003b0f3a03af4007788f7d'
def sha(b):return hashlib.sha256(b).hexdigest()
def module(p,n):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
OLD=module(HERE.parent/'footprint-texture-cache-v2-exact-path/prepare.py','cook_private_helpers')
R=module(HERE/'reconstruct.py','cook_reconstruct')
SUFFIX=r'''
Deadline;NoReparse $root
$g0='C:/WitcherMod/verification/g0-isolated'
$tool=$g0+'/toolkit/bin/x64_RedKit/wcc_lite.exe'
if((Hash $tool 536870912) -cne '@EXE_SHA@'){throw 'Pinned isolated native tool required'}
if((Hash ($root+'/run-tool.ps1') 65536) -cne '@RUNNER_SHA@'){throw 'Pinned tool runner required'}
if((Hash ($root+'/resource-hashes.json') 65536) -cne '@ROWS_SHA@'){throw 'Pinned resource rows required'}
$rows=@((Get-Content -LiteralPath ($root+'/resource-hashes.json') -Raw|ConvertFrom-Json))
if($rows.Count -ne 2){throw 'Exactly two resources required'}
foreach($r in $rows){if($r.path -cnotmatch '^environment/textures_tileable/decals/human/human_footprint_shoe_(left|right)_mud\.xbm$' -or $r.bytes -ne 45094 -or (Hash ($root+'/workspace/'+$r.path) 45094) -cne $r.sha256){throw 'Exact uncooked footprint source required'}}
$active=@(Get-Process wcc_lite -ErrorAction SilentlyContinue);Deadline;if($active.Count -ne 0){throw 'Existing WCC must be absent'}
$file='environment/textures_tileable/decals/human/human_footprint_shoe_'+$Stage+'_mud.xbm'
$output=$root+'/outputs/'+$Stage
NoReparse $output;if(Test-Path -LiteralPath $output){throw 'Fresh stage output required'}
foreach($p in @(($root+'/logs'),($root+'/outputs'),($root+'/tool-temp'))){NoReparse $p;[void][IO.Directory]::CreateDirectory($p)}
NewJSON ($root+'/started-'+$Stage+'.json') ([pscustomobject]@{schemaVersion=1;operationId='@OP@';stage=$Stage;kind='uncooked_footprint_native_parser_cook_trial';createdUtc=[DateTime]::UtcNow.ToString('o');originalWritten=$false;installedResourceWritten=$false;replayAllowed=$false})
[void][IO.Directory]::CreateDirectory($output);Deadline
$remaining=[Math]::Min(180000,[Math]::Floor(($deadline-[DateTime]::UtcNow).TotalMilliseconds));if($remaining -lt 1){throw 'No remaining tool budget'}
$toolArguments='cook -platform=pc -file='+$file+' -outdir='+$output+'/ -agreetoterms -noninteractivecrash -uncookDir '+$g0+'/depot/ -workspaceDir '+$root+'/workspace/'
& ($root+'/run-tool.ps1') -Name ('cook-resident-footprint-'+$Stage) -TimeoutMs ([int]$remaining) -Arguments $toolArguments
Deadline
foreach($r in $rows){if((Hash ($root+'/workspace/'+$r.path) 45094) -cne $r.sha256){throw 'Tool changed pinned source'}}
if((Hash $tool 536870912) -cne '@EXE_SHA@' -or (Hash ($root+'/run-tool.ps1') 65536) -cne '@RUNNER_SHA@'){throw 'Tool provenance changed'}
function Inventory([string]$base){
 $queue=[Collections.Generic.Queue[string]]::new();$queue.Enqueue($base);$result=[Collections.Generic.List[object]]::new();$visited=0;$entries=0;$total=[long]0
 while($queue.Count -gt 0){Deadline;$dir=$queue.Dequeue();NoReparse $dir;if(++$visited -gt 64){throw 'Output directory bound'}
  $it=[IO.Directory]::EnumerateFileSystemEntries($dir).GetEnumerator()
  try{while($true){Deadline;$more=$it.MoveNext();Deadline;if(!$more){break};if(++$entries -gt 128){throw 'Output entry bound'};$p=[string]$it.Current;NoReparse $p;$v=Get-Item -LiteralPath $p -Force;Deadline
   if($v.PSIsContainer){if($visited+$queue.Count -ge 64){throw 'Queued output directory bound'};$queue.Enqueue($p)}else{if($v.Length -gt 8388608 -or $v.Length -lt 1 -or $total -gt 33554432-$v.Length){throw 'Output readback byte bound'};$total+=$v.Length;$digest=Hash $p 8388608;$v=Get-Item -LiteralPath $p -Force;Deadline;$relative=$p.Substring($base.Length).TrimStart([char[]]'\/').Replace('\','/');$result.Add([pscustomobject]@{path=$relative;bytes=$v.Length;sha256=$digest;modifiedUtc=$v.LastWriteTimeUtc.ToString('o')})}
  }}finally{$it.Dispose()}
 }
 return ,@($result.ToArray()|Sort-Object path)
}
$first=Inventory $output;$second=Inventory $output
if(($first|ConvertTo-Json -Depth 8 -Compress) -cne ($second|ConvertTo-Json -Depth 8 -Compress)){throw 'Cook output changed during readback'}
if($first.Count -eq 0){throw 'No native cook output; inspect tool logs'}
foreach($r in $rows){if((Hash ($root+'/workspace/'+$r.path) 45094) -cne $r.sha256){throw 'Source changed before publication'}}
$result=[pscustomobject]@{schemaVersion=1;operationId='@OP@';stage=$Stage;kind='footprint_native_cook_output_observation';rows=$first;sourcePath=$file;createdUtc=[DateTime]::UtcNow.ToString('o');toolExitZeroObserved=$true;outputReadbackVerified=$true;originalWritten=$false;installedResourceWritten=$false;nativeParserAcceptanceVerified=$false;nativeCookAcceptanceVerified=$false;nativeRenderVerified=$false;logsAndResourceValidationRequired=$true;replayAllowed=$false}
NewJSON ($root+'/output-'+$Stage+'.json') $result;$result|ConvertTo-Json -Depth 8
'''
def prepare(output):
 output=Path(output)
 if output.exists():raise ValueError('Fresh private cook package required')
 if sha(TOOL.read_bytes())!=TOOL_PIN:raise ValueError('Audited runner pin changed')
 op=uuid.uuid4().hex;root='C:/WitcherMod/verification/footprint-resident-cook-'+op
 runner=TOOL.read_text().replace('C:/WitcherMod/verification/branch-plans57-listready-native-20261009-v1',root)
 if runner==TOOL.read_text()or runner.count(root)!=1:raise ValueError('Runner root seam changed')
 # Reconstruction writes only the new package workspace and validates actual
 # observed-cache provenance. No caller-selected installed/native file paths.
 output.mkdir(parents=True);result=R.prepare(NATIVE,output/'workspace')
 rows=[{'path':n,**v}for n,v in result['resources'].items()];files={}
 rowsraw=(json.dumps(rows,indent=2)+'\n').encode();files['resource-hashes.json']=rowsraw;files['run-tool.ps1']=runner.encode()
 prefix=OLD.SCRIPT[:OLD.SCRIPT.index('function CachePaths')]
 prefix=prefix.replace('param([Parameter(Mandatory=$true)][string]$NotAfterUtc)','param([Parameter(Mandatory=$true)][ValidateSet(\'left\',\'right\')][string]$Stage,[Parameter(Mandatory=$true)][string]$NotAfterUtc)')
 script=prefix+SUFFIX
 for k,v in {'@ROOT@':root,'@CONTENT@':OLD.CONTENT,'@OP@':op,'@EXE_SHA@':EXE_PIN,'@RUNNER_SHA@':sha(files['run-tool.ps1']),'@ROWS_SHA@':sha(rowsraw)}.items():script=script.replace(k,v)
 if any(x in script for x in ['@ROOT@','@OP@','@EXE_SHA@','@RUNNER_SHA@','@ROWS_SHA@']):raise ValueError('Unresolved cook pin')
 files['cook.ps1']=script.encode()
 for n in ['reconstruct.py','test-resources.py','prepare-cook.py','README.md','test-owned.ps1']:files[n]=(HERE/n).read_bytes()
 files['texture_validation.py']=R.T.__file__ and Path(R.T.__file__).read_bytes()
 primary=Path('/tmp/witcher-audit/footprint-uncooked-primary-v1')
 for row in json.loads((primary/'provenance.json').read_text()):
  raw=(primary/row['file']).read_bytes()
  if sha(raw)!=row['sha256']:raise ValueError('Serializer primary source changed')
  files['primary/'+row['file']]=raw
 files['primary/provenance.json']=(primary/'provenance.json').read_bytes()
 plan={'schemaVersion':1,'operationId':op,'root':root,'resources':rows,'sourceNativeReceiptSHA256':result['nativeReceiptSHA256'],'sourceDecodeReceiptSHA256':result['decodeReceiptSHA256'],'runnerOriginalSHA256':TOOL_PIN,'runnerSHA256':sha(files['run-tool.ps1']),'toolSHA256':EXE_PIN,'cookScriptSHA256':sha(files['cook.ps1']),'command':'powershell.exe -NoProfile -ExecutionPolicy Bypass -File '+root+'/cook.ps1 -Stage <left|right> -NotAfterUtc <freshUTCcutoff>','oneShotPerStage':True,'limits':{'secondsPerStage':180,'outputEntriesRead':128,'outputDirectoriesRead':64,'outputReadBytes':33554432},'inheritedOutputMemoryLimitation':'run-tool uses ReadToEndAsync before log inspection; readback caps do not bound native tool memory/output creation or unpreemptible IO','originalPropertiesAndResidentFooterPreserved':True,'nativeCacheResidentAssociationVerified':True,'originalUpperMipAuthorshipVerified':False,'nativeTextureParserVerified':False,'nativeCookVerified':False,'nativeRenderVerified':False,'installedWritesPerformed':False}
 files['plan.json']=(json.dumps(plan,indent=2)+'\n').encode()
 for n,b in files.items():(output/n).parent.mkdir(parents=True,exist_ok=True);(output/n).write_bytes(b)
 allpins={str(p.relative_to(output)):sha(p.read_bytes())for p in output.rglob('*')if p.is_file()}
 (output/'sha256-manifest.json').write_text(json.dumps(allpins,indent=2)+'\n');return plan
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);print(json.dumps(prepare(p.parse_args().output),indent=2))

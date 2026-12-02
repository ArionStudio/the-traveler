from pathlib import Path
import hashlib,json,shutil,uuid
HERE=Path(__file__).resolve().parent
source=HERE.parent/'import66-v2/worldmap'
if (HERE/'worldmap/import-candidate.py').exists(): raise RuntimeError('Prepared operation exists; do not overwrite or replay')
name='import-traveler-combined66-affinity-worldmap-20261010-'+uuid.uuid4().hex
remote='C:/WitcherMod/verification/native-map-slice-v1/manual-candidates/'+name
arguments='import -depot=local -file='+remote+'/source/panel_worldmap.swf -out='+remote+'/outputs/panel_worldmap.redswf -agreetoterms -noninteractivecrash -uncookDir C:/WitcherMod/verification/g0-isolated/depot/ -workspaceDir '+remote+'/workspace/'
helper=r'''param([Parameter(Mandatory=$true)][string]$Name,[Parameter(Mandatory=$true)][string]$Arguments,[int]$TimeoutMs=90000)
$ErrorActionPreference='Stop'
$expectedName='@@NAME@@'
$expectedArguments='@@ARGUMENTS@@'
if($Name -cne $expectedName -or $Arguments -cne $expectedArguments -or $TimeoutMs -ne 90000){throw 'Foreign operation or timeout'}
$run='C:\WitcherMod\verification\g0-isolated'
$tool=Join-Path $run 'toolkit\bin\x64_RedKit\wcc_lite.exe'
$operation='@@REMOTE@@'
$source=Join-Path $operation 'source\panel_worldmap.swf'
if((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLower() -ne 'befd4cd3f95e0be0f61215c211e1234032f0a0ff2052f26a378a3cff6ef63d64'){throw 'Pinned source changed'}
$receipt=Join-Path $run "logs\$Name-receipt.json"
if(Test-Path -LiteralPath $receipt){throw 'Already recorded. Inspect instead of restarting.'}
$env:TEMP=Join-Path $run 'tool-temp';$env:TMP=$env:TEMP
$null=New-Item -ItemType Directory -Force $env:TEMP
$preexisting=@(Get-Process -Name wcc_lite -ErrorAction SilentlyContinue)
if($preexisting.Count -ne 0){throw 'Another WCC process is active'}
$si=[Diagnostics.ProcessStartInfo]::new();$si.FileName=$tool;$si.Arguments=$Arguments;$si.WorkingDirectory=Split-Path $tool;$si.UseShellExecute=$false;$si.CreateNoWindow=$true;$si.RedirectStandardOutput=$true;$si.RedirectStandardError=$true
$p=[Diagnostics.Process]::new();$p.StartInfo=$si
$timer=[Diagnostics.Stopwatch]::StartNew();[void]$p.Start()
$ownedId=$p.Id;$ownedStart=$p.StartTime.ToUniversalTime().ToString('o')
$stdout=$p.StandardOutput.ReadToEndAsync();$stderr=$p.StandardError.ReadToEndAsync()
$r=[pscustomobject]@{Name=$Name;ProcessId=$ownedId;Executable=$tool;Arguments=$Arguments;StartedUtc=$ownedStart;EndedUtc=$null;Status='running';ExitCode=$null;GameLaunchRequested=$false;NoWccActiveBeforeStart=$true;LogicalProcessors=[Environment]::ProcessorCount;AffinityRequested=1;AffinityApplied=$false;AffinityBefore=$null;AffinityAfter=$null;AffinityAppliedAtMilliseconds=$null;AffinityError=$null;TimeoutMs=$TimeoutMs;Samples=@();OutputCaptureComplete=$false;HelperPath=$PSCommandPath;HelperSHA256=(Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash.ToLower()}
function Save-Receipt{[IO.File]::WriteAllText($receipt,($r|ConvertTo-Json -Depth 8),[Text.UTF8Encoding]::new($false))}
function Assert-Owner{
 if($p.Id -ne $ownedId){throw 'Owned process identity changed'}
 if(!$p.HasExited -and $p.StartTime.ToUniversalTime().ToString('o') -cne $ownedStart){throw 'Owned process start identity changed'}
}
function Add-Sample([string]$Label){
 $sample=[ordered]@{Label=$Label;ElapsedMilliseconds=$timer.ElapsedMilliseconds;Utc=[DateTime]::UtcNow.ToString('o');Exited=$p.HasExited;TotalCpuMilliseconds=$null;UserCpuMilliseconds=$null;PrivilegedCpuMilliseconds=$null;Affinity=$null;Threads=@();Modules=@();Error=$null}
 if(!$p.HasExited){
  try{
   Assert-Owner;$p.Refresh();$sample.TotalCpuMilliseconds=$p.TotalProcessorTime.TotalMilliseconds;$sample.UserCpuMilliseconds=$p.UserProcessorTime.TotalMilliseconds;$sample.PrivilegedCpuMilliseconds=$p.PrivilegedProcessorTime.TotalMilliseconds;$sample.Affinity=$p.ProcessorAffinity.ToInt64()
   $threads=@();foreach($thread in $p.Threads){
    try{$threads += [pscustomobject]@{Id=$thread.Id;TotalCpuMilliseconds=$thread.TotalProcessorTime.TotalMilliseconds;UserCpuMilliseconds=$thread.UserProcessorTime.TotalMilliseconds;PrivilegedCpuMilliseconds=$thread.PrivilegedProcessorTime.TotalMilliseconds;State=[string]$thread.ThreadState}}catch{$threads += [pscustomobject]@{Error=$_.Exception.Message}}
   };$sample.Threads=$threads
   $modules=@();foreach($module in $p.Modules){$modules += [pscustomobject]@{Name=$module.ModuleName;Path=$module.FileName;BaseAddress=$module.BaseAddress.ToInt64();Bytes=$module.ModuleMemorySize}};$sample.Modules=$modules
  }catch{$sample.Error=$_.Exception.Message}
 }
 $r.Samples += [pscustomobject]$sample;Save-Receipt
}
function Wait-Until([int]$TargetMs){
 while(!$p.HasExited -and $timer.ElapsedMilliseconds -lt $TargetMs){$remaining=$TargetMs-$timer.ElapsedMilliseconds;[void]$p.WaitForExit([int][Math]::Min(250,[Math]::Max(1,$remaining)))}
}
Save-Receipt
try{
 Wait-Until 20000;if(!$p.HasExited){Add-Sample 'before-affinity-20s'}
 Wait-Until 30000
 if(!$p.HasExited){
  Add-Sample 'before-affinity-30s'
  if(!$p.HasExited){
   try{Assert-Owner;$r.AffinityBefore=$p.ProcessorAffinity.ToInt64();$p.ProcessorAffinity=[IntPtr]1;$p.Refresh();$r.AffinityAfter=$p.ProcessorAffinity.ToInt64();$r.AffinityApplied=($r.AffinityAfter -eq 1);$r.AffinityAppliedAtMilliseconds=$timer.ElapsedMilliseconds}catch{$r.AffinityError=$_.Exception.Message}
   Save-Receipt
  }
 }
 Wait-Until 40000;if(!$p.HasExited){Add-Sample 'after-affinity-40s'}
 Wait-Until 60000;if(!$p.HasExited){Add-Sample 'after-affinity-60s'}
 Wait-Until $TimeoutMs
 if($p.HasExited){$r.Status='exited'}else{Add-Sample 'before-owned-timeout-stop';Assert-Owner;if(!$p.HasExited){$p.Kill();[void]$p.WaitForExit(5000);$r.Status='timeout-owned-process-stopped'}else{$r.Status='exited'}}
}catch{
 $r.Status='diagnostic-error';$r.AffinityError=$_.Exception.Message
 if(!$p.HasExited){Assert-Owner;$p.Kill();[void]$p.WaitForExit(5000)}
}finally{
 $r.EndedUtc=[DateTime]::UtcNow.ToString('o');if($p.HasExited){$r.ExitCode=$p.ExitCode};Save-Receipt
 $captured=[Threading.Tasks.Task]::WaitAll([Threading.Tasks.Task[]]@($stdout,$stderr),10000)
 $r.OutputCaptureComplete=$captured
 if($stdout.IsCompleted -and !$stdout.IsFaulted){[IO.File]::WriteAllText((Join-Path $run "logs\$Name-stdout.txt"),$stdout.Result,[Text.UTF8Encoding]::new($false))}
 if($stderr.IsCompleted -and !$stderr.IsFaulted){[IO.File]::WriteAllText((Join-Path $run "logs\$Name-stderr.txt"),$stderr.Result,[Text.UTF8Encoding]::new($false))}
 Save-Receipt;$r|ConvertTo-Json -Depth 8 -Compress;$p.Dispose();$timer.Stop()
}
'''.replace('@@NAME@@',name).replace('@@ARGUMENTS@@',arguments).replace('@@REMOTE@@',remote)
helper_path=HERE/'worldmap/run-owned-affinity-import.ps1';helper_path.write_text(helper);helper_sha=hashlib.sha256(helper_path.read_bytes()).hexdigest()
s=(source/'import-candidate.py').read_text();oldname=next(l.split("'",2)[1]for l in s.splitlines()if l.startswith('NAME = '));s=s.replace(oldname,name).replace('datetime.timedelta(seconds=180)','datetime.timedelta(seconds=110)').replace('-TimeoutMs 180000','-TimeoutMs 90000')
s=s.replace("HELPER = 'C:/WitcherMod/verification/native-map-slice-v1/source/planner-bridge-v23/run-owned-tool.ps1'","HELPER = REMOTE + '/run-owned-affinity-import.ps1'\nHELPER_SHA256 = '"+helper_sha+"'")
s=s.replace("if sha(BUILD / 'panel_worldmap.candidate.swf') != EXPECTED_SOURCE_SHA256:","if sha(BUILD / 'run-owned-affinity-import.ps1') != HELPER_SHA256:\n        raise RuntimeError('Pinned process-local diagnostic helper changed')\n    if sha(BUILD / 'panel_worldmap.candidate.swf') != EXPECTED_SOURCE_SHA256:")
s=s.replace("'workspace': WORKSPACE, 'helper': HELPER, 'arguments': args,","'workspace': WORKSPACE, 'helper': HELPER, 'helperSHA256': HELPER_SHA256, 'affinityExperiment': True, 'timeoutMs': 90000, 'arguments': args,")
needle="    subprocess.run(['scp', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=10',\n                    str(BUILD / 'panel_worldmap.candidate.swf'), TARGET + ':' + SOURCE],"
replacement="    subprocess.run(['scp','-o','BatchMode=yes','-o','ConnectTimeout=10',str(BUILD/'run-owned-affinity-import.ps1'),TARGET+':'+HELPER],check=True,capture_output=True,timeout=30)\n    if ps('(Get-FileHash -LiteralPath '+quote(HELPER)+' -Algorithm SHA256).Hash.ToLower()') != HELPER_SHA256:\n        raise RuntimeError('Uploaded helper SHA mismatch')\n"+needle
assert needle in s;s=s.replace(needle,replacement)
s=s.replace("if receipt['Status'] != 'exited' or receipt['ExitCode'] != 0:","if receipt.get('HelperSHA256') != HELPER_SHA256 or receipt.get('NoWccActiveBeforeStart') is not True or receipt.get('OutputCaptureComplete') is not True:\n        raise RuntimeError('Owned affinity diagnostic receipt is incomplete or foreign')\n    if receipt['Status'] != 'exited' or receipt['ExitCode'] != 0:")
s=s.replace("'exitCode': receipt['ExitCode'], 'protectedOriginalHashes': after,","'exitCode': receipt['ExitCode'], 'affinityApplied': receipt.get('AffinityApplied'), 'affinityBefore': receipt.get('AffinityBefore'), 'affinityAfter': receipt.get('AffinityAfter'), 'diagnosticSamples': receipt.get('Samples'), 'protectedOriginalHashes': after,")
(HERE/'worldmap/import-candidate.py').write_text(s);shutil.copy2(source/'panel_worldmap.candidate.swf',HERE/'worldmap/panel_worldmap.candidate.swf')
report={'schemaVersion':1,'operation':name,'sourceSHA256':hashlib.sha256((HERE/'worldmap/panel_worldmap.candidate.swf').read_bytes()).hexdigest(),'helperSHA256':helper_sha,'scriptSHA256':hashlib.sha256(s.encode()).hexdigest(),'timeoutMs':90000,'deadlineReserveSeconds':110,'WindowsOperationsPerformedByPreparer':False,'processLocalAffinityAtSeconds':30,'samplesAtSeconds':[20,30,40,60,90],'command':['python3',str(HERE/'worldmap/import-candidate.py'),'--protected-baseline',str(HERE.parent/'protected-five-before.json'),'--not-after','2026-10-10T21:30:00Z']}
(HERE/'preparation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))

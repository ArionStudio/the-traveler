from pathlib import Path
import hashlib,json,shutil,uuid
HERE=Path(__file__).resolve().parent
if (HERE/'worldmap/import-candidate.py').exists():raise RuntimeError('Operation already prepared')
prior=HERE.parent/'import66-affinity/worldmap';name='import-traveler-combined66-context-worldmap-20261010-'+uuid.uuid4().hex
h=(prior/'run-owned-affinity-import.ps1').read_text();old=next(line.split("'")[1]for line in h.splitlines()if line.startswith('$expectedName='));h=h.replace(old,name)
cs=(HERE/'worldmap/OwnedThreadContext.cs').read_text();needle="$preexisting=@(Get-Process -Name wcc_lite -ErrorAction SilentlyContinue)";h=h.replace(needle,"if([IntPtr]::Size -ne 8){throw '64-bit PowerShell required'}\nAdd-Type -TypeDefinition @'\n"+cs+"'@\n"+needle)
h=h.replace('AffinityRequested=1;AffinityApplied=$false;AffinityBefore=$null;AffinityAfter=$null;AffinityAppliedAtMilliseconds=$null;AffinityError=$null;','ContextSampling=$true;ReadOnlyProcessAccess=1040;ThreadsPerSample=3;StackBytesPerThread=256;')
h=h.replace("$sample=[ordered]@{", "$resumeFailure=$false\n $sample=[ordered]@{")
h=h.replace('Threads=@();Modules=@();Error=$null','Threads=@();Modules=@();Contexts=@();Error=$null')
needle=';$sample.Modules=$modules'
replacement=''';$sample.Modules=$modules
   $contexts=@()
   foreach($selected in @($threads | Where-Object {$null -ne $_.Id} | Sort-Object TotalCpuMilliseconds -Descending | Select-Object -First 3)){
    Assert-Owner
    $context=[TravelerOwnedThreadContext]::Capture([uint32]$ownedId,[uint32]$selected.Id,$p.StartTime.ToUniversalTime().ToFileTimeUtc(),$tool)
    $context | Add-Member -NotePropertyName SelectedThreadCpuMilliseconds -NotePropertyValue $selected.TotalCpuMilliseconds
    $context | Add-Member -NotePropertyName RipModule -NotePropertyValue $null
    $context | Add-Member -NotePropertyName RipModuleOffsetHex -NotePropertyValue $null
    if($null -ne $context.Rip){$address=[Convert]::ToUInt64($context.Rip,16);foreach($module in $modules){if($address -ge [uint64]$module.BaseAddress -and $address -lt ([uint64]$module.BaseAddress+[uint64]$module.Bytes)){$context.RipModule=$module.Name;$context.RipModuleOffsetHex=($address-[uint64]$module.BaseAddress).ToString('X');break}}}
    $contexts += $context;$sample.Contexts=$contexts
    if($context.ResumeAttempted -and !$context.ResumeSucceeded){$resumeFailure=$true;break}
   }'''
assert needle in h;h=h.replace(needle,replacement)
h=h.replace('$r.Samples += [pscustomobject]$sample;Save-Receipt','$r.Samples += [pscustomobject]$sample;Save-Receipt\n if($resumeFailure){throw \'Owned thread resume failed; stop diagnostic process\'}')
start=h.index(" Wait-Until 20000;");end=h.index(' Wait-Until $TimeoutMs',start)
h=h[:start]+" Wait-Until 20000;if(!$p.HasExited){Add-Sample 'thread-context-20s'}\n Wait-Until 30000;if(!$p.HasExited){Add-Sample 'thread-context-30s'}\n"+h[end:]
h=h.replace("Add-Sample 'before-owned-timeout-stop';Assert-Owner;","Assert-Owner;")
helper=HERE/'worldmap/run-owned-context-import.ps1';helper.write_text(h);hsha=hashlib.sha256(helper.read_bytes()).hexdigest()
s=(prior/'import-candidate.py').read_text().replace(old,name).replace('run-owned-affinity-import.ps1','run-owned-context-import.ps1').replace('affinity diagnostic','thread-context diagnostic').replace('process-local diagnostic','thread-context diagnostic').replace("'affinityExperiment': True","'threadContextDiagnostic': True").replace('d30d1bcb70fbbbd2fdd7b6dbc849e467ae3698c234c64dd0ad259b17797d5b4a',hsha)
s=s.replace("'affinityApplied': receipt.get('AffinityApplied'), 'affinityBefore': receipt.get('AffinityBefore'), 'affinityAfter': receipt.get('AffinityAfter'), ","'threadContextSamples': receipt.get('Samples'), ")
(HERE/'worldmap/import-candidate.py').write_text(s);shutil.copy2(prior/'panel_worldmap.candidate.swf',HERE/'worldmap/panel_worldmap.candidate.swf')
report={'schemaVersion':1,'operation':name,'sourceSHA256':hashlib.sha256((HERE/'worldmap/panel_worldmap.candidate.swf').read_bytes()).hexdigest(),'helperSHA256':hsha,'scriptSHA256':hashlib.sha256(s.encode()).hexdigest(),'csharpSHA256':hashlib.sha256(cs.encode()).hexdigest(),'timeoutMs':90000,'deadlineReserveSeconds':110,'contextSamplesAtSeconds':[20,30],'threadsPerSample':3,'stackBytesPerThread':256,'processAccess':1040,'threadAccess':74,'affinityChanges':False,'WindowsOperationsPerformedByPreparer':False,'command':['python3',str(HERE/'worldmap/import-candidate.py'),'--protected-baseline',str(HERE.parent/'protected-five-before.json'),'--not-after','2026-10-10T21:30:00Z']}
(HERE/'preparation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))

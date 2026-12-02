from pathlib import Path
import hashlib,json
p=Path(__file__).parent
f=p/'isolated_cold_prepare.py';s=f.read_text();s=s.replace("inventory = life.request('inspectIsolatedRelaunch', operationId=m['operationId'],", "inventory = life.request('inspectIsolatedRelaunch', operationId=m['operationId'], attemptId=attempt_id,");f.write_text(s)
f=p/'isolated_relaunch.py';s=f.read_text();needle="    if len(raw_bytes(spec))>MAX_SPEC_BYTES:raise ValueError('Relaunch spec byte bound exceeded; no truncated inventories')"
addition="""    if observed_absent and client_observation is not None:
        # This is a paired observation, not a clock conversion. The worker
        # verifies its original immutable outbox response before using its UTC.
        request_id=profile_inventory.get('id');validate_id(request_id)
        if profile_inventory.get('ok') is not True or profile_inventory.get('attemptId')!=attempt_id:
            raise ValueError('Attempt-bound successful native inventory required for clock bridge')
        received=p.utc(client_observation.received_at_utc)
        client_age=(received-p.utc(close_receipt['observedAtUtc'])).total_seconds()
        elapsed=client_observation.received_monotonic-client_observation.request_started_monotonic
        if not 0<=client_age<=120 or client_age+elapsed>120:
            raise ValueError('Client absence-to-inventory observation stale/future')
        spec['absenceClockObservation']=dict(schemaVersion=1,requestId=request_id,
            attemptId=attempt_id,operationId=m['operationId'],
            nativeObservedAtUtc=profile_inventory['observedAtUtc'],
            clientReceivedAtUtc=client_observation.received_at_utc,
            clientRequestElapsedSeconds=elapsed,responseSHA256=client_observation.response_sha256)
"""
assert s.count(needle)==1;s=s.replace(needle,addition+needle);f.write_text(s)
f=p/'worker.ps1';s=f.read_text();anchor='function RelaunchObservedAbsent($spec,$session,$previous,$currentOwner=$null){'
helper=r'''function RelaunchClockObservation($spec,$currentOwner=$null){
 $bridge=$spec.absenceClockObservation
 if($null -eq $bridge){return $null}
 $keys=@($bridge.PSObject.Properties.Name|Sort-Object)
 if(($keys -join ',') -cne 'attemptId,clientReceivedAtUtc,clientRequestElapsedSeconds,nativeObservedAtUtc,operationId,requestId,responseSHA256,schemaVersion' -or
    $bridge.schemaVersion -ne 1 -or $bridge.attemptId -cne $spec.attemptId -or $bridge.operationId -cne $spec.operationId -or
    $bridge.requestId -isnot [string] -or $bridge.requestId -cnotmatch '^[0-9a-f]{32}$' -or
    $bridge.responseSHA256 -isnot [string] -or $bridge.responseSHA256 -cnotmatch '^[0-9a-f]{64}$' -or
    ($bridge.clientRequestElapsedSeconds -isnot [double] -and $bridge.clientRequestElapsedSeconds -isnot [int] -and $bridge.clientRequestElapsedSeconds -isnot [long]) -or
    [double]::IsNaN([double]$bridge.clientRequestElapsedSeconds) -or [double]::IsInfinity([double]$bridge.clientRequestElapsedSeconds) -or
    $bridge.clientRequestElapsedSeconds -lt 0 -or $bridge.clientRequestElapsedSeconds -gt 120){throw 'Exact bounded dual-clock observation required'}
 # Read native originals by a validated request UUID. The client digest remains
 # a client binding; it is not mislabeled as a raw native JSON hash.
 $records=@()
 foreach($area in @('outbox','started')){
  $path=Join-Path (Join-Path $Root $area) ($bridge.requestId+'.json')
  AssertDeadline;IsolatedNoReparse $path
  $stream=[IO.File]::Open($path,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
  try{
   if($stream.Length -lt 2 -or $stream.Length -gt 4194304){throw 'Bounded native clock record required'}
   $reader=New-Object IO.StreamReader($stream,[Text.Encoding]::UTF8)
   try{$records+=($reader.ReadToEnd()|ConvertFrom-Json)}finally{$reader.Dispose()}
  }finally{$stream.Dispose()}
 }
 $native=$records[0];$started=$records[1]
 if($started.id -cne $bridge.requestId -or $started.action -cne 'inspectIsolatedRelaunch' -or
    $native.id -cne $bridge.requestId -or $native.ok -isnot [bool] -or !$native.ok -or
    $native.operationId -cne $spec.operationId -or $native.attemptId -cne $spec.attemptId -or $native.profileRoot -cne $spec.profileRoot -or
    $native.complete -isnot [bool] -or !$native.complete -or $native.editorAbsent -isnot [bool] -or !$native.editorAbsent -or
    $native.ancestorsVerified -isnot [bool] -or !$native.ancestorsVerified -or
    $native.observedAtUtc -cne $bridge.nativeObservedAtUtc -or $native.observedAtUtc -cne $spec.profileObservedAtUtc){throw 'Original native inventory clock binding changed'}
 RelaunchSameFiles $native.files $spec.profileFiles
 if((@($native.directories|Sort-Object)-join "`n") -cne (@($spec.profileDirectories|Sort-Object)-join "`n")){throw 'Native clock inventory directories changed'}
 $observed=[DateTimeOffset]::Parse($native.observedAtUtc).UtcDateTime
 $received=[DateTimeOffset]::Parse($bridge.clientReceivedAtUtc).UtcDateTime
 $absence=[DateTimeOffset]::Parse($spec.observedAbsent.observedAtUtc).UtcDateTime
 $clientAge=($received-$absence).TotalSeconds
 $nativeAge=([DateTime]::UtcNow-$observed).TotalSeconds
 if($clientAge -lt 0 -or $clientAge+$bridge.clientRequestElapsedSeconds -gt 120 -or $nativeAge -lt 0){throw 'Dual-clock absence observation stale/future'}
 if($null -eq $currentOwner){
  if($nativeAge -gt 120 -or $clientAge+$bridge.clientRequestElapsedSeconds+$nativeAge -gt 120){throw 'Prelaunch dual-clock absence observation stale'}
 }elseif($observed -gt [DateTimeOffset]::Parse($currentOwner.startedUtc).UtcDateTime){throw 'Native absence observation must precede current process'}
 if([DateTimeOffset]::Parse($started.atUtc).UtcDateTime -gt $observed -or $observed -lt [DateTimeOffset]::Parse($spec.previousProcess.startedUtc).UtcDateTime){throw 'Native observation/process order invalid'}
 return @{nativeObserved=$observed;clientReceived=$received}
}
'''
assert s.count(anchor)==1;s=s.replace(anchor,helper+anchor)
s=s.replace(" $receipt=$spec.observedAbsent;$attachment=$receipt.priorAttachment;$owner=$attachment.owner", " $receipt=$spec.observedAbsent;$attachment=$receipt.priorAttachment;$owner=$attachment.owner\n $clock=RelaunchClockObservation $spec $currentOwner")
s=s.replace("$forcedAt -gt [DateTimeOffset]::Parse($receipt.observedAtUtc).UtcDateTime", "$forcedAt -gt $(if($null -ne $clock){$clock.nativeObserved}else{[DateTimeOffset]::Parse($receipt.observedAtUtc).UtcDateTime})")
old=" if($attached -lt [DateTimeOffset]::Parse($previous.startedUtc).UtcDateTime -or $attached -gt $observed -or $observed -gt [DateTime]::UtcNow){throw 'Observed absence/attachment time invalid'}"
new=""" if($null -ne $clock){
  # Attachment and absence are original client UTC; process identities and
  # native observation remain native UTC. Never compare the two clocks.
  if($attached -gt $observed -or $observed -gt $clock.clientReceived){throw 'Client absence/attachment time invalid'}
 }elseif($attached -lt [DateTimeOffset]::Parse($previous.startedUtc).UtcDateTime -or $attached -gt $observed -or $observed -gt [DateTime]::UtcNow){throw 'Observed absence/attachment time invalid'}"""
assert old in s;s=s.replace(old,new)
s=s.replace("  if(([DateTime]::UtcNow-$observed).TotalSeconds -gt 120){throw 'Prelaunch absence observation stale'}", "  if($null -eq $clock -and ([DateTime]::UtcNow-$observed).TotalSeconds -gt 120){throw 'Prelaunch absence observation stale'}")
s=s.replace("function InspectIsolatedRelaunch($job,$result){\n", "function InspectIsolatedRelaunch($job,$result){\n if($job.attemptId -isnot [string] -or $job.attemptId -cnotmatch '^[0-9a-f]{32}$'){throw 'Exact inventory relaunch attempt required'}\n")
s=s.replace(" $result.operationId=$job.operationId;$result.profileRoot=$profile;", " $result.operationId=$job.operationId;$result.attemptId=$job.attemptId;$result.profileRoot=$profile;")
f.write_text(s)
# Update the read-only extraction pin; extracted guard bodies are unchanged.
newhash=hashlib.sha256(f.read_bytes()).hexdigest();size=f.stat().st_size
f=p/'isolated_persistence.py';s=f.read_text().replace('99273',str(size)).replace('9639e72d70c03b1a06898b0543f6b5e99dc5739453a47c330a1d400f3e2ddb13',newhash);f.write_text(s)
m=json.loads((p/'manifest.json').read_text());parent=p.with_name('created-save-list-client-clock-v9')
m['nativeAbsenceClockRepair']={'parent':str(parent),'parentManifestSHA256':hashlib.sha256((parent/'manifest.json').read_bytes()).hexdigest(),'maximumSeconds':120,'originalTimestampsPreserved':True,'nativeOutboxVerified':True,'sharedDeadlineClockRepair':False,'nativeExecuted':False}
for name in m['files']:m['files'][name]=hashlib.sha256((p/name).read_bytes()).hexdigest()
(p/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
print(newhash,size)

$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$root='C:/WitcherMod/verification/desktop-runner-v1/isolation-operations/568ae3db125749a98cd6387147e5eaf9/fixture-attempts/8753ed0d4fcf4c568b12f88c0395bfe3';$attempt='8753ed0d4fcf4c568b12f88c0395bfe3';$deadline=[DateTimeOffset]::Parse('2026-10-08T14:27:08.180550+00:00').UtcDateTime
function NewJson([string]$path,$value){$bytes=[Text.Encoding]::UTF8.GetBytes(($value|ConvertTo-Json -Depth 8 -Compress));$f=New-Object IO.FileStream($path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::Read);try{$f.Write($bytes,0,$bytes.Length);$f.Flush($true)}finally{$f.Dispose()}}
$receipt=@{schemaVersion=1;attemptId=$attempt;task='TravelerFixtureStage-8753ed0d4fcf4c568b12f88c0395bfe3';ok=$false;scriptSHA256='309dad9455c7cdb107260f5d26711294556ab9917cfb18cfa9c4d70166074597';specSHA256='7b99a97eff81af608fc6c96e8cc7f525533080cf9948f36ea6de9bc6729550c1'}
try{
 if([DateTime]::UtcNow -ge $deadline){throw 'interactive_fixture_cutoff_expired'}
 if([Diagnostics.Process]::GetCurrentProcess().SessionId -le 0){throw 'interactive_fixture_session_required'}
 NewJson ($root+'/interactive.started.json') @{attemptId=$attempt;task='TravelerFixtureStage-8753ed0d4fcf4c568b12f88c0395bfe3';startedUtc=[DateTime]::UtcNow.ToString('o');sessionId=[Diagnostics.Process]::GetCurrentProcess().SessionId}
 if((Get-FileHash -LiteralPath ($root+'/stage-fixture.ps1')).Hash.ToLowerInvariant() -cne '309dad9455c7cdb107260f5d26711294556ab9917cfb18cfa9c4d70166074597' -or (Get-FileHash -LiteralPath ($root+'/fixture-spec.json')).Hash.ToLowerInvariant() -cne '7b99a97eff81af608fc6c96e8cc7f525533080cf9948f36ea6de9bc6729550c1'){throw 'interactive_fixture_hash_mismatch'}
 if([DateTime]::UtcNow -ge $deadline){throw 'interactive_fixture_cutoff_expired'}
 $null=& ($root+'/stage-fixture.ps1') -OperationId '568ae3db125749a98cd6387147e5eaf9' -AttemptId $attempt -ExpectedSpecSHA256 '7b99a97eff81af608fc6c96e8cc7f525533080cf9948f36ea6de9bc6729550c1'
 if(!(Test-Path -LiteralPath ($root+'/fixture.receipt.json'))){throw 'native_fixture_receipt_missing'}
 $receipt.ok=$true
}catch{$receipt.error=$_.Exception.Message}
$receipt.finishedUtc=[DateTime]::UtcNow.ToString('o');NewJson ($root+'/interactive.receipt.json') $receipt

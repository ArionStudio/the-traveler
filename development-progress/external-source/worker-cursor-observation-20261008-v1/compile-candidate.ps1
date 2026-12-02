param([Parameter(Mandatory=$true)][string]$CandidateWorker,[Parameter(Mandatory=$true)][string]$ExpectedSHA256)
$ErrorActionPreference='Stop'
$actual=(Get-FileHash -LiteralPath $CandidateWorker -Algorithm SHA256).Hash.ToLowerInvariant()
if($actual -ne $ExpectedSHA256.ToLowerInvariant()){throw 'Candidate source hash mismatch'}
$text=[IO.File]::ReadAllText($CandidateWorker)
$match=[regex]::Match($text,"(?s)Add-Type -TypeDefinition @'\r?\n(.*?)\r?\n'@")
if(!$match.Success){throw 'Candidate C# declaration block absent'}
# Compile declarations only. Never run the worker PowerShell loop or any Win32 API.
Add-Type -TypeDefinition $match.Groups[1].Value -ErrorAction Stop
$p=[TravelerInputProgress]::new()
$o=[TravelerCursorObservation]::new()
$o.Phase='after_wait';$o.Increment=1;$o.ElapsedMs=23;$o.Available=$true;$o.PhysicalAvailable=$true
$o.RequestedScreenX=100;$o.RequestedScreenY=200;$o.ActualScreenX=105;$o.ActualScreenY=198
$o.ActualPhysicalX=105;$o.ActualPhysicalY=198;$o.DriftX=5;$o.DriftY=-2
$p.CursorObservations.Add($o)
$json=(@{cursorObservationSchema=1;cursorObservations=@($p.CursorObservations.ToArray());cursorObservationTruncated=$p.CursorObservationTruncated}|ConvertTo-Json -Depth 12 -Compress)
$roundtrip=$json|ConvertFrom-Json
if($roundtrip.cursorObservations.Count -ne 1 -or $roundtrip.cursorObservations[0].ActualPhysicalX -ne 105 -or !$roundtrip.cursorObservations[0].Available -or $roundtrip.cursorObservations[0].DriftY -ne -2){throw 'Cursor DTO receipt serialization failed'}
@{sourceSHA256=$actual;nativeCSharpCompiled=$true;cursorDtoSerialized=$true;win32CallsPerformed=$false;workerLoopExecuted=$false;inputInjected=$false}|ConvertTo-Json -Compress

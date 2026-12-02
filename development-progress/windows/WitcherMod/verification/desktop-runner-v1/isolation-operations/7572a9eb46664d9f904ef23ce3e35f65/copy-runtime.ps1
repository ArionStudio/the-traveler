param([Parameter(Mandatory=$true)][string]$OperationId,[Parameter(Mandatory=$true)][string]$ExpectedSpecSHA256)
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
Set-StrictMode -Version Latest
$ownedBase='C:/WitcherMod/verification/desktop-runner-v1'
$official='C:/Program Files (x86)/Steam/steamapps/common/The Witcher 3 REDkit'
if ($OperationId -cnotmatch '^[0-9a-f]{32}$') { throw 'Invalid operation ID' }
if ($ExpectedSpecSHA256 -cnotmatch '^[0-9a-f]{64}$') { throw 'Pinned spec SHA256 required' }
$operationRoot=$ownedBase+'/isolation-operations/'+$OperationId
$runtime=$ownedBase+'/runtime/'+$OperationId
$specPath=$operationRoot+'/spec.json'
$startedPath=$operationRoot+'/copy.started.json'
$receiptPath=$operationRoot+'/copy.receipt.json'
$phase='validation';$copied=0;$totalBytes=[long]0;$sourceFiles=$null;$reservedByThis=$false
function NoReparse([string]$path) {
 $full=[IO.Path]::GetFullPath($path);$cursor=$full
 while ($cursor) {
  if ([IO.File]::Exists($cursor) -or [IO.Directory]::Exists($cursor)) {
   if (([IO.File]::GetAttributes($cursor) -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Reparse ancestry forbidden' }
  }
  $parent=[IO.Path]::GetDirectoryName($cursor);if ($parent -eq $cursor) { break };$cursor=$parent
 }
}
function HashStream($stream) {
 $hash=[Security.Cryptography.SHA256]::Create();$buffer=New-Object byte[] 1048576
 try {
  while ($true) {
   Deadline;$n=$stream.Read($buffer,0,$buffer.Length);Deadline
   if ($n -eq 0) {break}
   $hash.TransformBlock($buffer,0,$n,$buffer,0)|Out-Null
  }
  Deadline;$hash.TransformFinalBlock([byte[]]@(),0,0)|Out-Null
  return ([BitConverter]::ToString($hash.Hash)).Replace('-','').ToLowerInvariant()
 } finally {$hash.Dispose()}
}
function HashFile([string]$path) {
 Deadline;NoReparse $path
 $stream=[IO.File]::Open($path,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
 try { return HashStream $stream } finally {$stream.Dispose()}
}
function HashBytes([byte[]]$bytes) {
 $hash=[Security.Cryptography.SHA256]::Create()
 try { return ([BitConverter]::ToString($hash.ComputeHash($bytes))).Replace('-','').ToLowerInvariant() }
 finally { $hash.Dispose() }
}
function AtomicJson([string]$path,$object,[bool]$authorized=$false) {
 if ($authorized) {Deadline}
 $json=$object|ConvertTo-Json -Depth 12 -Compress
 $utf8=New-Object Text.UTF8Encoding($false)
 $bytes=$utf8.GetBytes($json)
 if ($bytes.Length -gt 268435456) { throw 'JSON evidence exceeds bound' }
 if ($authorized) {Deadline}
 $temporary=$path+'.'+[Guid]::NewGuid().ToString('N')+'.tmp'
 $stream=[IO.File]::Open($temporary,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
 try {
  for($offset=0;$offset -lt $bytes.Length;$offset+=1048576) {
   if ($authorized) {Deadline}
   $stream.Write($bytes,$offset,[Math]::Min(1048576,$bytes.Length-$offset))
  }
  $stream.Flush($true)
 } finally {$stream.Dispose()}
 if ($authorized) {Deadline}
 if ([IO.File]::Exists($path)) { [IO.File]::Replace($temporary,$path,$null) }
 else { [IO.File]::Move($temporary,$path) }
}
function Deadline {
 if ([DateTime]::UtcNow -ge $deadline) { throw 'Copy authorization expired' }
}
function Inventory([string]$root) {
 NoReparse $root
 $items=@(Get-ChildItem -LiteralPath $root -Recurse -Force -ErrorAction Stop)
 if ($items.Count -gt 600000) { throw 'Tree entry bound exceeded' }
 Deadline
 foreach($item in $items) {
  Deadline
  if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Reparse tree entry forbidden' }
 }
 $files=@($items|Where-Object{-not $_.PSIsContainer}|Sort-Object FullName)
 if ($files.Count -lt 1 -or $files.Count -gt 300000) { throw 'Runtime file count bound exceeded' }
 return $files
}
NoReparse $operationRoot
if (-not [IO.Directory]::Exists($operationRoot)) {throw 'Prepared operation directory required'}
if ([IO.File]::Exists($startedPath) -or [IO.File]::Exists($receiptPath)) {throw 'Operation already attempted; no replay'}
try {
 NoReparse $PSCommandPath
 if ((Get-Item -LiteralPath $PSCommandPath).Length -gt 65536) {throw 'Bounded executor source required'}
 $executorBytes=[IO.File]::ReadAllBytes($PSCommandPath)
 if ($executorBytes.Length -gt 65536) {throw 'Executor changed beyond bound'}
 $executorHash=HashBytes $executorBytes
 $started=[DateTime]::UtcNow.ToString('o')
 $reserved=[IO.File]::Open($startedPath,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
 $reservedByThis=$true
 try {
  $data=[Text.Encoding]::UTF8.GetBytes((@{schemaVersion=1;operationId=$OperationId;pid=$PID;startedUtc=$started;executorSHA256=$executorHash;phase='copy_started';runtimeRoot=$runtime}|ConvertTo-Json -Compress))
  $reserved.Write($data,0,$data.Length);$reserved.Flush($true)
 } finally {$reserved.Dispose()}
 NoReparse $official;NoReparse $runtime
 NoReparse $specPath
 if ((Get-Item -LiteralPath $specPath).Length -gt 65536) {throw 'Bounded prepared spec required'}
 $specBytes=[IO.File]::ReadAllBytes($specPath)
 if ($specBytes.Length -gt 65536) {throw 'Prepared spec changed beyond bound'}
 $specHash=HashBytes $specBytes
 if ($specHash -cne $ExpectedSpecSHA256) {throw 'Prepared spec SHA256 mismatch'}
 $spec=[Text.Encoding]::UTF8.GetString($specBytes)|ConvertFrom-Json
 if ($spec.schemaVersion -ne 1 -or $spec.operationId -cne $OperationId -or $spec.sourceRoot -cne $official -or $spec.runtimeRoot -cne $runtime) {throw 'Spec ownership mismatch'}
 if ($executorHash -cne $spec.executorSHA256) {throw 'Executor source changed'}
 $deadline=[DateTime]::Parse($spec.notAfterUtc).ToUniversalTime();Deadline
 if (@(Get-Process -Name editor -ErrorAction SilentlyContinue).Count -ne 0) {throw 'Editor must be absent before source capture'}
 if ([IO.File]::Exists($runtime) -or [IO.Directory]::Exists($runtime)) {throw 'Runtime destination must be new'}
 $documents=[Environment]::GetFolderPath([Environment+SpecialFolder]::MyDocuments).Replace('\','/').TrimEnd('/')
 if ([IO.Path]::GetFileName($documents) -ine 'Documents') {throw 'Observed Documents known folder required'}
 NoReparse $documents
 $title='TheTraveler-Verification-'+$OperationId;$ownedProfile=$documents+'/'+$title
 NoReparse $ownedProfile
 if ([IO.File]::Exists($ownedProfile) -or [IO.Directory]::Exists($ownedProfile)) {throw 'Owned unique profile must be absent'}
 $fixture=[IO.Path]::GetFullPath([string]$spec.fixturePath).Replace('\','/')
 if (-not $fixture.StartsWith($ownedBase+'/baseline/',[StringComparison]::OrdinalIgnoreCase) -or -not $fixture.EndsWith('.sav',[StringComparison]::OrdinalIgnoreCase)) {throw 'Only owned baseline fixture permitted'}
 if ($spec.fixtureBytes -le 0 -or $spec.fixtureBytes -gt 134217728 -or $spec.fixtureSHA256 -cnotmatch '^[0-9a-f]{64}$') {throw 'Invalid fixture observation'}
 NoReparse $fixture
 if ((Get-Item -LiteralPath $fixture).Length -ne $spec.fixtureBytes -or (HashFile $fixture) -cne $spec.fixtureSHA256) {throw 'Fixture source changed'}
 $phase='source_inventory';$sourceFiles=@(Inventory $official)
 foreach($file in $sourceFiles) {
  Deadline
  if ($file.Length -lt 0 -or $file.Length -gt 137438953472) {throw 'Source file byte bound exceeded'}
  $totalBytes+=$file.Length;if ($totalBytes -gt 171798691840) {throw 'Total runtime byte bound exceeded'}
 }
 $drive=New-Object -TypeName IO.DriveInfo -ArgumentList ([IO.Path]::GetPathRoot($runtime))
 if ($drive.AvailableFreeSpace -lt ($totalBytes+1073741824)) {throw 'Insufficient owned-runtime free space'}
 Deadline;[IO.Directory]::CreateDirectory($runtime)|Out-Null
 $sourceRows=New-Object 'System.Collections.Generic.List[object]'
 $destRows=New-Object 'System.Collections.Generic.List[object]'
 $sourcePrefix=[IO.Path]::GetFullPath($official).TrimEnd('\')+'\'
 $utf8=New-Object Text.UTF8Encoding($false,$true)
 $gameconf=$null;$phase='copying'
 foreach($file in $sourceFiles) {
  Deadline;NoReparse $file.FullName
  $relative=$file.FullName.Substring($sourcePrefix.Length).Replace('\','/')
  if ($relative.Length -gt 512 -or $relative -match '(^|/)\.\.?(/|$)' -or $relative.Contains(':')) {throw 'Invalid relative path'}
  $destination=$runtime+'/'+$relative;NoReparse $destination
  $input=[IO.File]::Open($file.FullName,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
  $output=$null
  try {
   if ($input.Length -ne $file.Length) {throw 'Source metadata changed'}
   $before=HashStream $input;$input.Position=0
   Deadline;[IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($destination))|Out-Null
   $output=[IO.File]::Open($destination,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
   if ($relative -ieq 'bin/gameconf.cfg') {
    if ($input.Length -gt 65536) {throw 'Bounded gameconf required'}
    $buffer=New-Object byte[] ([int]$input.Length);$read=0
    while($read -lt $buffer.Length) {$n=$input.Read($buffer,$read,$buffer.Length-$read);if($n -eq 0){throw 'Short gameconf read'};$read+=$n}
    $gameconf=[Convert]::ToBase64String($buffer);$text=$utf8.GetString($buffer)
    $matches=[regex]::Matches($text,'(?m)^([ \t]*title[ \t]+)"([^"\r\n]+)"([ \t]*\r?$)')
    if ($matches.Count -ne 1 -or $matches[0].Groups[2].Value -cne 'The Witcher 3') {throw 'Exactly one original gameconf title required'}
    $m=$matches[0];$value=$m.Groups[2];$text=$text.Substring(0,$value.Index)+$title+$text.Substring($value.Index+$value.Length)
    $changed=$utf8.GetBytes($text);Deadline;$output.Write($changed,0,$changed.Length)
   } else {
    $buffer=New-Object byte[] 1048576
    while(($n=$input.Read($buffer,0,$buffer.Length)) -gt 0) {Deadline;$output.Write($buffer,0,$n)}
   }
   $output.Flush($true)
  } finally {if($output){$output.Dispose()};$input.Dispose()}
  $destinationHash=HashFile $destination;$destinationBytes=(Get-Item -LiteralPath $destination).Length
  if ($relative -ine 'bin/gameconf.cfg' -and ($destinationHash -cne $before -or $destinationBytes -ne $file.Length)) {throw 'Destination hash/size mismatch'}
  $sourceRows.Add(@{path=$relative;sha256=$before;bytes=[long]$file.Length;regular=$true;reparsePoint=$false})
  $destRows.Add(@{path=$relative;sha256=$destinationHash;bytes=[long]$destinationBytes;regular=$true;reparsePoint=$false})
  $copied++
  if (($copied % 4096) -eq 0) {AtomicJson ($operationRoot+'/copy.progress.json') @{operationId=$OperationId;pid=$PID;phase=$phase;filesCopied=$copied;filesTotal=$sourceFiles.Count;observedUtc=[DateTime]::UtcNow.ToString('o')}}
 }
 $phase='source_after';$after=@(Inventory $official)
 if ($after.Count -ne $sourceRows.Count) {throw 'Source membership changed'}
 for($i=0;$i -lt $after.Count;$i++) {
  Deadline;$relative=$after[$i].FullName.Substring($sourcePrefix.Length).Replace('\','/')
  if ($relative -cne $sourceRows[$i].path -or $after[$i].Length -ne $sourceRows[$i].bytes -or (HashFile $after[$i].FullName) -cne $sourceRows[$i].sha256) {throw 'Source bytes/membership changed'}
 }
 $phase='destination_membership';$destinationFiles=@(Inventory $runtime)
 if ($destinationFiles.Count -ne $destRows.Count) {throw 'Destination membership changed'}
 $destPrefix=[IO.Path]::GetFullPath($runtime).TrimEnd('\')+'\'
 for($i=0;$i -lt $destinationFiles.Count;$i++) {
  Deadline;$relative=$destinationFiles[$i].FullName.Substring($destPrefix.Length).Replace('\','/')
  if ($relative -cne $destRows[$i].path -or $destinationFiles[$i].Length -ne $destRows[$i].bytes -or (HashFile $destinationFiles[$i].FullName) -cne $destRows[$i].sha256) {throw 'Destination bytes/membership changed'}
 }
 Deadline;NoReparse $runtime;NoReparse $official;NoReparse $documents
 if ([IO.Directory]::Exists($ownedProfile) -or [IO.File]::Exists($ownedProfile)) {throw 'Owned profile appeared before bootstrap'}
 if ((HashFile $fixture) -cne $spec.fixtureSHA256 -or (Get-Item -LiteralPath $fixture).Length -ne $spec.fixtureBytes) {throw 'Fixture source changed after copy'}
 if (-not $gameconf) {throw 'Missing copied gameconf'}
 Deadline;$phase='evidence'
 $inventoryPath=$operationRoot+'/runtime-inventory.json';$readbackPath=$operationRoot+'/runtime-readback.json'
 AtomicJson $inventoryPath @{schemaVersion=1;operationId=$OperationId;sourceRoot=$official;documentsRoot=$documents;inventoryComplete=$true;sourceAfterVerified=$true;gameconfBase64=$gameconf;files=$sourceRows.ToArray()} $true
 AtomicJson $readbackPath @{schemaVersion=1;operationId=$OperationId;runtimeRoot=$runtime;complete=$true;files=$destRows.ToArray();sourceAncestorsVerified=$true;runtimeAncestorsVerified=$true;profileAncestorsVerified=$true;destinationCreatedNew=$true;personalProfileCopied=$false;fixtureCopied=$false} $true
 $inventoryHash=HashFile $inventoryPath;$readbackHash=HashFile $readbackPath
 Deadline;$phase='completed';$completed=[DateTime]::UtcNow.ToString('o')
 AtomicJson $receiptPath @{schemaVersion=1;operationId=$OperationId;pid=$PID;startedUtc=$started;completedUtc=$completed;phase=$phase;complete=$true;executorSHA256=$spec.executorSHA256;specSHA256=$specHash;runtimeRoot=$runtime;filesCopied=$copied;sourceBytes=$totalBytes;inventorySHA256=$inventoryHash;readbackSHA256=$readbackHash;sourceAtomicityVerified=$false;editorLaunched=$false;fixtureCopied=$false;personalProfileCopied=$false} $true
} catch {
 # A failed/expired/partial tree is retained. No deletion, resume or second copy.
 if ($reservedByThis -and -not [IO.File]::Exists($receiptPath)) {
  AtomicJson $receiptPath @{schemaVersion=1;operationId=$OperationId;pid=$PID;phase='failed';failedStage=$phase;complete=$false;filesCopied=$copied;observedUtc=[DateTime]::UtcNow.ToString('o');error=$_.Exception.Message;editorLaunched=$false;fixtureCopied=$false;personalProfileCopied=$false}
 }
 throw
}

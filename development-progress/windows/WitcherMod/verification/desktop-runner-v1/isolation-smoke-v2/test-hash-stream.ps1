$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
Set-StrictMode -Version Latest
$script:deadlineCalls=0;$script:failAt=0
function Deadline {
 $script:deadlineCalls++
 if ($script:failAt -gt 0 -and $script:deadlineCalls -ge $script:failAt) {throw 'test_expired'}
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

$bytes=New-Object byte[] (2097152+17)
for($i=0;$i -lt $bytes.Length;$i++) {$bytes[$i]=[byte]($i % 251)}
$reference=[Security.Cryptography.SHA256]::Create()
try {$expected=([BitConverter]::ToString($reference.ComputeHash($bytes))).Replace('-','').ToLowerInvariant()} finally {$reference.Dispose()}
$stream=New-Object -TypeName IO.MemoryStream -ArgumentList (,$bytes)
try {
 $actual=HashStream $stream
 if ($actual -cne $expected -or $script:deadlineCalls -ne 9) {throw 'Chunked hash/boundary fence failed'}
} finally {$stream.Dispose()}
$script:deadlineCalls=0;$script:failAt=3
$stream=New-Object -TypeName IO.MemoryStream -ArgumentList (,$bytes)
$expired=$false
try {HashStream $stream|Out-Null} catch {
 if ($_.Exception.Message -cne 'test_expired') {throw}
 $expired=$true
} finally {
 if ($stream.Position -ne 1048576) {throw 'Expired stream consumed another chunk'}
 $stream.Dispose()
}
if (-not $expired -or $script:deadlineCalls -ne 3) {throw 'Expiry did not fail closed'}
@{schemaVersion=1;scope='exact-native-hash-function-memory-only';casesPassed=2;copyExecuted=$false;windowsProfileTouched=$false}|ConvertTo-Json -Compress

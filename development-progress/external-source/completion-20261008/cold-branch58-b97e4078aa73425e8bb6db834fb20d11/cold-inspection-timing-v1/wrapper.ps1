$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
[Console]::OutputEncoding=New-Object Text.UTF8Encoding($false)
$end=[DateTimeOffset]::Parse('2026-10-09T15:59:38.040100Z')
$inputStream=$null;$memory=$null;$hash=$null
try{
 if([DateTimeOffset]::UtcNow -ge $end){throw 'Read-only inspection cutoff expired'}
 [Console]::Error.WriteLine('COLD_DIAGNOSTIC|stage=stdin_begin');[Console]::Error.Flush()
 $inputStream=[Console]::OpenStandardInput();$memory=New-Object IO.MemoryStream;$buffer=New-Object byte[] 32768
 while($true){
  if([DateTimeOffset]::UtcNow -ge $end){throw 'Read-only payload deadline expired'}
  $count=$inputStream.Read($buffer,0,$buffer.Length)
  if(!$count){break}
  if($memory.Length+$count -gt 1048576){throw 'Read-only script payload exceeds bound'}
  $memory.Write($buffer,0,$count)
 }
 [Console]::Error.WriteLine('COLD_DIAGNOSTIC|stage=stdin_complete');[Console]::Error.Flush()
 $payload=$memory.ToArray();$hash=[Security.Cryptography.SHA256]::Create()
 if(([BitConverter]::ToString($hash.ComputeHash($payload))).Replace('-','').ToLowerInvariant() -cne '52edcd8ffbec7f6c190121a3445a1d70632a9781828f9b1472151c879d35dc57'){throw 'Read-only script payload hash mismatch'}
 $encoding=New-Object Text.UTF8Encoding($false,$true);$text=$encoding.GetString($payload)
 $code=[ScriptBlock]::Create($text)
 if([DateTimeOffset]::UtcNow -ge $end){throw 'Read-only execution deadline expired'}
 [Console]::Error.WriteLine('COLD_DIAGNOSTIC|stage=payload_verified');[Console]::Error.Flush()
 & $code
 exit 0
}catch{[Console]::Error.WriteLine($_.Exception.Message);exit 1}
finally{if($inputStream){$inputStream.Dispose()};if($memory){$memory.Dispose()};if($hash){$hash.Dispose()}}

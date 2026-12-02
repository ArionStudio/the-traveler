$ErrorActionPreference='Stop'
$r='C:\Users\user\Documents\WitcherPlanner-Verification\20261006-g0-isolated'
$orig="$r\tool-temp\gfximport{FA384F39-43D15F32-3B3857A8-97A061C4}"
$edit="$r\tool-temp\gfximport{4E699309-4BAED7CF-99819782-3183C205}"
$a=@(Get-ChildItem $orig -Recurse -Filter '*.dds' | ForEach-Object {[pscustomobject]@{Length=$_.Length;SHA256=(Get-FileHash $_.FullName).Hash.ToLower()}} | Sort-Object SHA256)
$b=@(Get-ChildItem $edit -Recurse -Filter '*.dds' | ForEach-Object {[pscustomobject]@{Length=$_.Length;SHA256=(Get-FileHash $_.FullName).Hash.ToLower()}} | Sort-Object SHA256)
if($a.Count -ne 5 -or ($a | ConvertTo-Json -Compress) -ne ($b | ConvertTo-Json -Compress)){throw 'Native atlas mismatch'}
$first=(Get-FileHash "$r\outputs\ui-generic-corrected\panel_worldmap.redswf").Hash.ToLower()
$again=(Get-FileHash "$r\outputs\ui-generic-corrected-repeat\panel_worldmap.redswf").Hash.ToLower()
$asserts=@(Get-Content "$r\logs\ui-generic-full-mapmenu-strict-corrected-stdout.txt","$r\logs\ui-generic-full-mapmenu-strict-repeat-stdout.txt" | Select-String '\[Assert\]')
if($asserts.Count){throw 'Strict generic importer asserted'}
[pscustomobject]@{NativePackedDDSCount=5;AllOriginalAndEditedDDSHashesIdentical=$true;PackedDDS=$a;StrictImportAssertionCount=$asserts.Count;FirstSHA256=$first;RepeatSHA256=$again;RepeatByteIdentical=($first -eq $again)} | ConvertTo-Json -Depth 4 | Set-Content "$r\logs\final-success-review.json"
& "$r\final-inventory.ps1" | Out-Null
Get-Content "$r\logs\final-success-review.json" | Out-String

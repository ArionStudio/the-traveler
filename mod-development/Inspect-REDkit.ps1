# This script reads installation/depot metadata and writes one report outside them.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$GamePath,
    [Parameter(Mandatory=$true)][string]$RedkitPath,
    [Parameter(Mandatory=$true)][string]$DepotPath,
    [string]$OutputDirectory = (Join-Path $PSScriptRoot 'inspection')
)
$ErrorActionPreference = 'Stop'
function Resolve-Directory([string]$Path) {
    $Resolved = (Resolve-Path -LiteralPath $Path).ProviderPath
    if (-not (Test-Path -LiteralPath $Resolved -PathType Container)) { throw "Not a directory: $Path" }
    return [IO.Path]::GetFullPath($Resolved)
}
$GameRoot = Resolve-Directory $GamePath
$EditorRoot = Resolve-Directory $RedkitPath
$DepotRoot = Resolve-Directory $DepotPath
$ReportRoot = [IO.Path]::GetFullPath($OutputDirectory)
foreach ($ProtectedRoot in @($GameRoot,$EditorRoot,$DepotRoot)) {
    if ($ReportRoot.TrimEnd('\') -ieq $ProtectedRoot.TrimEnd('\') -or $ReportRoot.StartsWith($ProtectedRoot.TrimEnd('\') + '\',[StringComparison]::OrdinalIgnoreCase)) {
        throw 'Reports must be outside the game, REDkit and depot directories.'
    }
}
function Executable-Record($File) {
    [ordered]@{path=$File.FullName;version=$File.VersionInfo.FileVersion;sha256=(Get-FileHash -LiteralPath $File.FullName -Algorithm SHA256).Hash.ToLowerInvariant()}
}
$GameExecutables = @(Get-ChildItem -LiteralPath $GameRoot -Filter witcher3.exe -File -Recurse | ForEach-Object { Executable-Record $_ })
$ToolExecutables = @(Get-ChildItem -LiteralPath $EditorRoot -Filter *.exe -File -Recurse | Where-Object {$_.Name -match '^(redkit|editor|wcc|wcc_lite)(.*)?\.exe$'} | ForEach-Object { Executable-Record $_ })
$UiSources = @(Get-ChildItem -LiteralPath $DepotRoot -File -Recurse | Where-Object {$_.Extension -in @('.fla','.as','.swf','.redswf')})
$ScriptSources = @(Get-ChildItem -LiteralPath $EditorRoot -Filter *.ws -File -Recurse)
$DepotScripts = @(Get-ChildItem -LiteralPath $DepotRoot -Filter *.ws -File -Recurse)
$Candidates = @($UiSources | Where-Object {$_.Extension -eq '.as'}) + $ScriptSources
$Matches = @()
# Hints only: they are not API signatures or proof that a hook is usable.
foreach ($Candidate in $Candidates) {
    $Hits = @(Select-String -LiteralPath $Candidate.FullName -Pattern 'MapPin|MapMenu|JournalManager|FactsDB|OnGameLoad|OnSave|wrappedMethod' | Select-Object -First 4)
    foreach ($Hit in $Hits) { $Matches += [ordered]@{path=$Candidate.FullName;line=$Hit.LineNumber;hint=$Hit.Line.Trim()} }
}
$Report = [ordered]@{
    format='witcher-redkit-inspection-v1';atUtc=[DateTime]::UtcNow.ToString('o');expectedGameVersion='5.00c'
    game=$GameExecutables;tools=$ToolExecutables;depot=$DepotRoot
    uiFileCount=$UiSources.Count;scriptFileCount=$ScriptSources.Count;depotScriptCount=$DepotScripts.Count
    uiFiles=@($UiSources | ForEach-Object {$_.FullName});sourceHints=$Matches
    runtimeVerified=$false
    nextChecks=@('Compare editor version to REDkit 5.0 hotfix documentation.','Inspect exact map/load/save API signatures in source.','Identify any vanilla scripts in depot: 5.0 supplies them with REDkit. Do not delete custom mod scripts.','Compile a minimal script blob in REDkit.','Publish SWF, import REDSWF, cook and test UI on a copied save through Steam.','Prove map transforms and persistence after quickload before full integration.')
    safety='No executable invoked; no game, settings, save, Steam or depot files written. Only this JSON report is created.'
}
New-Item -ItemType Directory -Path $ReportRoot -Force | Out-Null
$ReportFile = Join-Path $ReportRoot 'redkit-inspection.json'
$Report | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $ReportFile -Encoding UTF8
Write-Host "Inspection report: $ReportFile"
Write-Host 'This is research tooling, not an installable mod.'

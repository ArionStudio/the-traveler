$ErrorActionPreference='Stop'
$r='C:\Users\user\Documents\WitcherPlanner-Verification\20261006-g0-isolated'
$i='C:\Program Files (x86)\Steam\steamapps\common\The Witcher 3 REDkit'
$operations=@(foreach($part in @('engine','game','items')) {
 $src="$i\r4data\$part";$dst="$r\toolkit\r4data\$part"
 & robocopy.exe $src $dst /E /R:0 /W:0 /MT:4 /NFL /NDL /NP "/LOG:$r\logs\copy-bootstrap-$part.log" | Out-Null
 $code=$LASTEXITCODE;if($code -ge 8){throw "Copy failed $part : $code"}
 [pscustomobject]@{Source=$src;Target=$dst;ExitCode=$code;Files=@(Get-ChildItem $dst -Recurse -File).Count}
})
$operations|ConvertTo-Json | Set-Content "$r\logs\complete-bootstrap-copy.json"
& "$r\run-owned-tool.ps1" -Name 'ui-original-complete-engine-import' -Arguments "swfimport -fromAbsPath=$r/ui-source/original-control/ -toDepotPath=verification/full_engine_control/ -agreetoterms -noasserts -noerrors -noninteractivecrash -uncookDir $r/depot/ -workspaceDir $r/workspace/"

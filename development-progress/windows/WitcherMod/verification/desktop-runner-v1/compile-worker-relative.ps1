param([Parameter(Mandatory=$true)][string]$CandidateWorker,[Parameter(Mandatory=$true)][string]$ExpectedSHA256)
$ErrorActionPreference='Stop'
$actual=(Get-FileHash -LiteralPath $CandidateWorker -Algorithm SHA256).Hash.ToLowerInvariant()
if($actual -ne $ExpectedSHA256.ToLowerInvariant()){throw 'Candidate source hash mismatch'}
$text=[IO.File]::ReadAllText($CandidateWorker)
$match=[regex]::Match($text,"(?s)Add-Type -TypeDefinition @'\r?\n(.*?)\r?\n'@")
if(!$match.Success){throw 'Candidate C# declaration block absent'}
# Parse the complete worker, then execute only its pure integer validator.
$tokens=$null;$parseErrors=$null
$ast=[System.Management.Automation.Language.Parser]::ParseInput($text,[ref]$tokens,[ref]$parseErrors)
if($parseErrors.Count -gt 0){throw 'Candidate PowerShell syntax errors'}
$integerDefinition=$ast.Find({param($node) $node -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -eq 'InputInteger'},$true)
if(!$integerDefinition){throw 'InputInteger boundary missing'}
. ([scriptblock]::Create($integerDefinition.Extent.Text))
foreach($invalid in @([double]::NaN,[double]::PositiveInfinity,1.5,'120',$null,257,-257)){
 $accepted=$false;try{InputInteger $invalid -256 256 'dx'|Out-Null;$accepted=$true}catch{}
 if($accepted){throw 'Invalid relative integer accepted'}
}
if((InputInteger 120 -256 256 'dx') -ne 120){throw 'Valid relative integer rejected'}
# Compile declarations and execute portable mock only. No worker loop or Win32 API.
$relativeMockSource=@'
public class TravelerRelativeCompilePort:ITravelerInputPort {
 public int X=500,Y=500,Elapsed=0,Moves=0,Down=0,Up=0;public bool Release;
 public void Guard(){}
 public TravelerCursorPosition CurrentPoint(){return new TravelerCursorPosition(){X=X,Y=Y};}
 public void Move(int x,int y){throw new Exception("Absolute warp forbidden");}
 public void MoveRelative(int dx,int dy){if(Math.Abs(dx)+Math.Abs(dy)>32)throw new Exception("Unbounded fixture packet");X+=dx;Y+=dy;Moves++;}
 public void Wheel(int delta){throw new Exception("Unexpected wheel");}
 public void Left(bool up){if(up){Up++;Release=true;}else{Down++;Release=false;}}
 public void Key(int code,bool up){throw new Exception("Unexpected key");}
 public void Wait(int milliseconds){Elapsed+=milliseconds;}
 public TravelerCursorObservation ObserveCursor(string phase,int increment,int x,int y){return new TravelerCursorObservation(){Phase=phase,Increment=increment,ElapsedMs=Elapsed,Available=true,PhysicalAvailable=true,RequestedScreenX=x,RequestedScreenY=y,ActualScreenX=X,ActualScreenY=Y,ActualPhysicalX=X,ActualPhysicalY=Y,DriftX=(long)X-x,DriftY=(long)Y-y};}
}
'@
Add-Type -TypeDefinition ($match.Groups[1].Value+"`n"+$relativeMockSource) -ErrorAction Stop
$p=[TravelerInputProgress]::new()
$o=[TravelerCursorObservation]::new()
$o.Phase='after_wait';$o.Increment=1;$o.ElapsedMs=23;$o.Available=$true;$o.PhysicalAvailable=$true
$o.RequestedScreenX=100;$o.RequestedScreenY=200;$o.ActualScreenX=105;$o.ActualScreenY=198
$o.ActualPhysicalX=105;$o.ActualPhysicalY=198;$o.DriftX=5;$o.DriftY=-2
$p.CursorObservations.Add($o)
$json=(@{cursorObservationSchema=1;cursorObservations=@($p.CursorObservations.ToArray());cursorObservationTruncated=$p.CursorObservationTruncated}|ConvertTo-Json -Depth 12 -Compress)
$roundtrip=$json|ConvertFrom-Json
if($roundtrip.cursorObservations.Count -ne 1 -or $roundtrip.cursorObservations[0].ActualPhysicalX -ne 105 -or !$roundtrip.cursorObservations[0].Available -or $roundtrip.cursorObservations[0].DriftY -ne -2){throw 'Cursor DTO receipt serialization failed'}
# Execute actual portable C# executor through a mock port. No Win32 API/input.

$mock=[TravelerRelativeCompilePort]::new();$progress=[TravelerInputProgress]::new()
[TravelerInputExecutor]::DragRelative($mock,$progress,120,80,400,8)
if($mock.X -ne 620 -or $mock.Y -ne 580 -or $mock.Moves -ne 8 -or $mock.Elapsed -ne 400 -or !$mock.Release -or $mock.Down -ne 1 -or $mock.Up -ne 1 -or $progress.Completed -ne 8 -or $progress.CursorObservations.Count -ne 18){throw 'Actual relative executor C# mock mismatch'}
$negative=[TravelerRelativeCompilePort]::new();$negativeProgress=[TravelerInputProgress]::new()
[TravelerInputExecutor]::DragRelative($negative,$negativeProgress,-7,3,320,32)
if($negative.X -ne 493 -or $negative.Y -ne 503 -or !$negative.Release -or $negativeProgress.CursorObservations.Count -ne 66){throw 'Negative relative C# rounding mismatch'}
@{sourceSHA256=$actual;nativeCSharpCompiled=$true;relativeExecutorMockVerified=$true;powerShellParsed=$true;finiteIntegerBoundaryVerified=$true;cursorDtoSerialized=$true;win32CallsPerformed=$false;workerLoopExecuted=$false;inputInjected=$false;originalDragChanged=$false}|ConvertTo-Json -Compress

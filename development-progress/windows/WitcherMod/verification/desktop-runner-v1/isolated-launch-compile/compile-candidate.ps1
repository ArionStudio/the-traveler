param([Parameter(Mandatory=$true)][string]$CandidateWorker,[Parameter(Mandatory=$true)][string]$ExpectedSHA256)
$ErrorActionPreference='Stop'
$actual=(Get-FileHash -LiteralPath $CandidateWorker -Algorithm SHA256).Hash.ToLowerInvariant()
if($actual -ne $ExpectedSHA256.ToLowerInvariant()){throw 'Candidate source hash mismatch'}
$text=[IO.File]::ReadAllText($CandidateWorker)
$tokens=$null;$errors=$null
$null=[Management.Automation.Language.Parser]::ParseInput($text,[ref]$tokens,[ref]$errors)
if($errors.Count -ne 0){throw ('Worker PowerShell syntax errors: '+($errors|Out-String))}
$match=[regex]::Match($text,"(?s)Add-Type -TypeDefinition @'\r?\n(.*?)\r?\n'@")
if(!$match.Success){throw 'Candidate C# declaration block absent'}
# Compile the worker declarations plus a transport-free executor fixture.
# Do not execute the worker loop or call a Windows API from this probe.
$fixture=@'
public class TravelerMoveRelativeCompilationProbe:ITravelerInputPort {
 public int X=500,Y=500,Packets,ButtonChecks,Waited,SumX,SumY;
 public void Guard(){}
 public void ButtonsUp(){ButtonChecks++;}
 public TravelerCursorPosition CurrentPoint(){TravelerCursorPosition p=new TravelerCursorPosition();p.X=X;p.Y=Y;return p;}
 public void MoveRelative(int dx,int dy){if(System.Math.Abs(dx)+System.Math.Abs(dy)>32)throw new System.Exception("packet bound");Packets++;X+=dx;Y+=dy;SumX+=dx;SumY+=dy;}
 public void Move(int x,int y){throw new System.Exception("absolute input forbidden");}
 public void Wheel(int delta){throw new System.Exception("wheel forbidden");}
 public void Left(bool up){throw new System.Exception("button forbidden");}
 public void Key(int code,bool up){throw new System.Exception("key forbidden");}
 public void Wait(int milliseconds){Waited+=milliseconds;}
 public TravelerCursorObservation ObserveCursor(string phase,int increment,int requestedX,int requestedY){TravelerCursorObservation r=new TravelerCursorObservation();r.Phase=phase;r.Increment=increment;r.Available=true;return r;}
}
'@
Add-Type -TypeDefinition ($match.Groups[1].Value+[Environment]::NewLine+$fixture) -ErrorAction Stop
$port=[TravelerMoveRelativeCompilationProbe]::new();$progress=[TravelerInputProgress]::new()
[TravelerInputExecutor]::MoveRelative($port,$progress,120,80,400,8)
if($progress.Completed -ne 8 -or $port.Packets -ne 8 -or $port.SumX -ne 120 -or $port.SumY -ne 80 -or $port.Waited -ne 400 -or $port.ButtonChecks -ne 17 -or !$progress.InputDispatched -or $progress.ReleaseAttempted){throw 'C# move executor fixture failed'}
@{sourceSHA256=$actual;powerShellParsed=$true;nativeCSharpCompiled=$true;compiledExecutorFixturePassed=$true;win32CallsPerformed=$false;workerLoopExecuted=$false;inputInjected=$false}|ConvertTo-Json -Compress

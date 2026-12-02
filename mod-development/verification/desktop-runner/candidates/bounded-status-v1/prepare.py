#!/usr/bin/env python3
"""Write a new private worker candidate; never install it."""
from pathlib import Path
import argparse,difflib,hashlib,json
HERE=Path(__file__).resolve().parent;WORKER=HERE.parents[1]/'worker.ps1'
def compose(source):
 anchor='function ConsoleKeyPlan($text){'
 call="'status' {$snapshot=StatusRows;$result.windows=@($snapshot.windows);$result.editorProcesses=@($snapshot.editorProcesses);$result.foreground=[TravelerDesktop]::GetForegroundWindow().ToInt64();$result.session=[Diagnostics.Process]::GetCurrentProcess().SessionId}"
 assert source.count(anchor)==1 and source.count(call)==1
 return source.replace(anchor,(HERE/'ReadStatusRowsBounded.ps1.inc').read_text()+'\n'+anchor).replace(call,"'status' {$snapshot=ReadStatusRowsBounded;$result.windows=@($snapshot.windows);$result.editorProcesses=@($snapshot.editorProcesses);$result.foreground=$snapshot.foreground;$result.session=$snapshot.session}")
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve()
 if not out.is_relative_to(Path('/tmp')) or out.exists():raise ValueError('New /tmp directory required')
 before=WORKER.read_text();after=compose(before);out.mkdir(parents=True);(out/'worker.ps1').write_text(after);(out/'worker.diff').write_text(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='current/worker.ps1',tofile='candidate/worker.ps1')))
 report={'baseline':str(WORKER),'baselineSHA256':hashlib.sha256(WORKER.read_bytes()).hexdigest(),'candidateSHA256':hashlib.sha256((out/'worker.ps1').read_bytes()).hexdigest(),'changedExistingFunctions':[],'addedFunction':'ReadStatusRowsBounded','changedAction':'status','clientChanged':False,'inputGuardsChanged':False,'installedWorkerChanged':False,'nativeVerified':False}
 (out/'composition.json').write_text(json.dumps(report,indent=2)+'\n');print(out)
if __name__=='__main__':main()

#!/usr/bin/env python3
import json,re,sys,hashlib
from pathlib import Path
folder=Path(sys.argv[1]);operation="compile-checkpoint-integration-v25-tab-focus-deferrals-2912ab4c"
receipt=json.loads((folder/(operation+"-receipt.json")).read_text(encoding="utf-8-sig"))
stdout=(folder/(operation+"-stdout.txt")).read_text(encoding="utf-8-sig")
lines=stdout.splitlines()
compilerErrors=[line for line in lines if "[Error][WCC]" in line or re.search(r"\[Error\]\[Core\]\s*\[Script\]",line)]
summary={"exitCode":receipt.get("ExitCode"),"scriptCompiledCodeAssertions":sum("scriptCompiledCode.cpp:56" in line for line in lines),"errorTaggedLines":sum("[Error]" in line for line in lines),"warningTaggedLines":sum("[Warning]" in line for line in lines),"compilerErrorLines":compilerErrors,"compileAccepted":receipt.get("ExitCode")==0 and not compilerErrors,"nativeRuntimeVerified":False,"errorFreeCompileClaim":False}
print(json.dumps(summary,indent=2))
if not summary["compileAccepted"]:sys.exit(1)

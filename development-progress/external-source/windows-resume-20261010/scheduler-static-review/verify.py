from pathlib import Path
import hashlib,json,re,struct,subprocess
root=Path(__file__).resolve().parent
exe=root.parent/'wcc_lite.exe'
b=exe.read_bytes()
expected='37ac28519adc8bc234653fcf973ba76935096aea50003b0f3a03af4007788f7d'
assert hashlib.sha256(b).hexdigest()==expected
pe=struct.unpack_from('<I',b,0x3c)[0]
assert b[pe:pe+4]==b'PE\0\0'
sections=[]
n=struct.unpack_from('<H',b,pe+6)[0];optsize=struct.unpack_from('<H',b,pe+20)[0]
for i in range(n):
 o=pe+24+optsize+i*40
 name=b[o:o+8].rstrip(b'\0').decode();virtualsize,rva,size,offset=struct.unpack_from('<IIII',b,o+8)
 sections.append(dict(name=name,rva=rva,offset=offset,size=size,virtualSize=virtualsize))
def off(rva):
 for s in sections:
  if s['rva']<=rva<s['rva']+s['size']:return s['offset']+rva-s['rva']
 raise ValueError(hex(rva))
def rva(offset):
 for s in sections:
  if s['offset']<=offset<s['offset']+s['size']:return s['rva']+offset-s['offset']
 raise ValueError(hex(offset))
for address in [0x5258070,0x52b4678]:assert b[off(address):off(address)+18]==b'-forcedeterminism\0'
textsection=next(s for s in sections if s['name']=='.text')
refs=[]
for m in re.finditer(rb'[\x48\x4c]\x8d[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]',b[textsection['offset']:textsection['offset']+textsection['size']]):
 i=textsection['offset']+m.start();at=rva(i);target=at+7+struct.unpack_from('<i',b,i+3)[0]
 if target in [0x5258070,0x52b4678]:refs.append(dict(instructionRVA=hex(at),targetRVA=hex(target)))
assert refs==[{'instructionRVA':'0x17556e6','targetRVA':'0x5258070'},{'instructionRVA':'0x1757713','targetRVA':'0x5258070'},{'instructionRVA':'0x189b648','targetRVA':'0x52b4678'}]
regions={'flush':(0x2ad5880,0x2ad5a2e),'fence-worker':(0x2ad6270,0x2ad6293),'scheduler-create-workers':(0x2ad5d20,0x2ad6013),'engine-init-switch-a':(0x1755677,0x1755718),'engine-init-switch-b':(0x1757690,0x1757749),'default-worker-count':(0x7081e0,0x7082ed),'test-framework-switch':(0x189b648,0x189b667),'scheduler-init-wrapper':(0x2a62910,0x2a62977)}
artifacts={}
for name,(start,end) in regions.items():
 p=root/(name+'.asm');p.write_bytes(subprocess.check_output(['objdump','-d',f'--start-address={0x140000000+start:#x}',f'--stop-address={0x140000000+end:#x}',str(exe)]));artifacts[p.name]=hashlib.sha256(p.read_bytes()).hexdigest()
report={'executable':str(exe),'executableSHA256':expected,'readOnlyStaticAnalysis':True,'windowsCalls':False,'sections':sections,'switch':{'exactArgument':'-forcedeterminism','literalRVAs':['0x5258070','0x52b4678'],'references':refs,'engineEffect':'Both engine task-manager initializer branches override task-thread count to 1 before scheduler initialization. Lowercase literal is searched as a substring of stored command line.','otherConsumer':'Test-framework argument parser exact-match branch sets byte at object+0x1c to 1 and continues. Downstream uses of that field are not exhaustively classified.','nativeWorkaroundVerified':False},'defaultCount':{'functionRVA':'0x7081e0','expression':'min(16,max(2,hardwareTopologyFieldAtRVA0x8a32a7c - 3))','note':'Hardware topology field populated during CPU information setup; no environment/config override found in this bounded initializer trace.'},'flush':{'functionRVA':'0x2ad5880','workerFunctionRVA':'0x2ad6270','expected':'scheduler+0xbb8b0, task-thread array count','enqueuedFences':'N, each with shared started-counter pointer at +0x28, completed-counter pointer +0x30, N at +0x38','worker':'Atomic increment started; spin until started >= N; atomic increment completed; return.','main':'Spin with pause until completed >= N.','mainFrameCounters':{'started':'rbp+0x78','completed':'rbp+0x70'},'diagnosticInterpretation':'Busy worker count alone does not prove all workers share one barrier. Compare fence counter pointers and expected values across threads.'},'recommendedExperiment':{'change':'Append exact -forcedeterminism argument to a fresh isolated official import with pinned source/executable and otherwise unchanged helper arguments.','success':'Require owned receipt exited with ExitCode0 and complete output capture, unchanged protected hashes, then structural validation and embedded source/GFX/assets comparison.','failure':'Preserve timeout/error receipt; no output promotion.','scope':'Process-local asset import only. No binary patch, global configuration, gameplay or saves.'},'limits':['Disassembly proves switch code and barrier mechanism, not that the switch will cure this runtime hang.','Three direct RIP-relative LEA string references found; this is not an exhaustive indirect-reference or downstream-state analysis.','No broad safety claim for using test-framework determinism in gameplay.','No startup assertion diagnosis inferred; assertions also occur in previously successful imports.'],'artifactsSHA256':artifacts}
(root/'report.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'report':str(root/'report.json'),'sha256':hashlib.sha256((root/'report.json').read_bytes()).hexdigest(),'verifiedRegions':len(regions),'switchReferences':refs},indent=2))

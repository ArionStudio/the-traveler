from editor_pe import *
import base64
RESUME=ROOT.parent/'windows-resume-20261010'
def pin(p):return {'path':str(p),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def exact(a,h):assert B[off(a):off(a)+len(bytes.fromhex(h))]==bytes.fromhex(h),(hex(a),h)
exact(0x3b76224,'f3908b45703bc672f7')
exact(0x3b76a80,'488b4128f0ff00660f1f840000000000488b41288b103b513872f5488b4130f0ff00c3')
exact(0x2c17bb1,'bf01000000');exact(0x2c17c3c,'897c2420')
assert cstr(0x6bd4b20)=='-forcedeterminism'
assert 'taskScheduler.cpp' in cstr(0x6ef40d8)
assert cstr(0x6ef4098)=='Only flush from the main thread!!! FIX THIS NOW.'
assert cstr(0x6ef3d80)=='CTaskScheduler initializing with %u task threads'
p=RESUME/'editor-load-hang-sample-v2/result.json';j=json.loads(p.read_text(encoding='utf-8-sig'));assert j['pid']==2448 and j['status']=='complete' and len(j['samples'])==2
rows=[]
for s in j['samples']:
 c=next(c for c in s['contexts'] if c['ThreadId']==5748)
 assert c['Rip']=='00007FF69A3E6226' and c['ResumeSucceeded']
 b=base64.b64decode(c['StackBase64']);assert len(b)==512
 n,completed,started=[struct.unpack_from('<I',b,o)[0]for o in [0xb0,0x120,0x128]]
 assert (n,started,completed)==(16,15,0)
 rows.append({'sample':s['index'],'nativeUtc':s['nativeUtc'],'threadId':5748,'rip':c['Rip'],'rsp':c['Rsp'],'expected':n,'started':started,'completed':completed,'stackOffsets':{'expected':'0xb0','completed':'0x120','started':'0x128'}})
report={'scope':'Read-only Linux static binary analysis correlated with root-owned native captures; no binary/config/affinity/process changes.',
'inputs':[pin(EXE),pin(RESUME/'editor.download.json'),pin(p),pin(RESUME/'editor-gpu-lines.txt')],
'mainThread':{'classification':'CTaskScheduler::Flush waiting for all fence tasks to complete','functionRVA':'0x3b76090','sampledRVA':'0x3b76226','workerFenceRVA':'0x3b76a80','samples':rows,'interpretation':'15 of 16 fence tasks have entered the first counter barrier; the worker code increments completed only after started reaches 16. Which worker has not arrived and why remains unproved.'},
'stackDerivation':{'method':'From Flush prologue and dynamic allocation for N=16, RBP=sampled RSP+0xb0. Expected at RBP, completed at RBP+0x70, started at RBP+0x78. Integer registers were not captured; this is static stack-layout inference corroborated by both stack captures.','notAnUnwoundBacktrace':True},
'workerIdentityReadRecipe':{'taskManagerGlobalRVA':'0xbf3d090','schedulerPointerOffset':'0x8','workerArrayPointerOffset':'0xbb8a8','countOffset':'0xbb8b0','countBound':16,'workerObjectBytes':88,'expectedWorkerVtableRVA':'0x6ef3ca8','nameOffset':'0x20','nameMaxBytes':32,'nativeHandleOffset':'0x18','schedulerOwnerOffset':'0x40','zeroBasedIndexOffset':'0x50','handleCaution':'Handle is in target process handle table, not usable directly by reader; identity capture must remain read-only and exactly process-bound.'},
'startupCount':{'defaultFunctionRVA':'0x17bf420','formula':'min(16,max(2,logicalProcessorCount-3))','supportedSwitch':'-forcedeterminism','initializerRVA':'0x2c17b50','switchWriteRVA':'0x2c17c3c','forcedValue':1,'taskmanagerInitRVA':'0x3b0c860','schedulerCreateRVA':'0x3b75b10','workerConstructionRVA':'0x3b76530','currentLiveN':16,'runtimeCureVerified':False,'limit':'WCC previously still hung with this flag; a scoped editor restart using it would be diagnostic only. No extra arbitrary worker-count option found in bounded trace.'},
'gpuEvidence':{'softwareRendererSelected':True,'mainRIPisGPUFence':False,'causalRelationshipToMissingWorker':'unresolved; actual WARP use does not by itself identify the missing scheduler worker'},
'nextDiscriminatingObservation':'Read exact scheduler worker identities then bounded thread contexts, or all current contexts with names to locate fence tasks and the outsider; retain suspend/resume and process identity safeguards.',
'artifacts':[pin(p) for p in sorted(ROOT.glob('editor-*.asm'))]}
(ROOT/'editor-findings.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'result':'PASS','samples':rows,'report':pin(ROOT/'editor-findings.json')},indent=2))

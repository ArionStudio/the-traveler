from editor_pe import *
print('image',hex(BASE),'region',[hex(x)for x in region(0x3b76226)])
disasm('editor-main-live-spin',0x3b76226)
# Resolve stack qword candidates only within actual captured module map.
sample=json.loads((ROOT.parent/'windows-resume-20261010/editor-load-hang-sample-v1/result.json').read_text())
import base64
frames=[]
for s in sample['samples']:
 for c in s['contexts']:
  raw=base64.b64decode(c['StackBase64'])
  row={'sample':s['index'],'thread':c['ThreadId'],'rip':c['Rip'],'stackCodeCandidates':[]}
  for i in range(0,len(raw)-7,8):
   a=struct.unpack_from('<Q',raw,i)[0]
   for m in s['modules']:
    if m['baseAddress']<=a<m['baseAddress']+m['bytes']:
     row['stackCodeCandidates'].append({'offset':hex(i),'module':m['name'],'rva':hex(a-m['baseAddress'])})
  frames.append(row)
(ROOT/'editor-stack-candidates.json').write_text(json.dumps(frames,indent=2)+'\n')
print(json.dumps(frames,indent=2))

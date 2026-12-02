#!/usr/bin/env python3
"""Reparse pinned primary resource bytes. No connection to game or remote host."""
import base64,copy,hashlib,importlib.util,json,struct,zlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
CACHE=Path('/tmp/witcher-expanded-cutoff-audit')
PHASE='quests/part_3/q310_pregeels_new.w2phase'
SCENE='quests/part_3/quest_files/q310_pregeels/scenes/q310_43_ciri_to_sorceress_talk.w2scene'
JOURNAL='gameplay\\journal\\quests\\q310preparationsnovigrad.journal'
PINS={PHASE:'335eec3f8ad9bff0bbc5768fe5ee9ea2859523ed114c35965df413b4bd190a2a',SCENE:'5be1df6b52fac44306b5a61e144a16d6201b87cd12ad9aa39f7e832a5ae204b7'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def module(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
R=module('phase_reader','/tmp/witcher-read-phase.py')
G=module('crc_reader',HERE.parents[1]/'prepare-world-trail-assets.py')
def journal_crc(raw):
 # Version164 journal uses same header/table/chunk framing; inspect rather than
 # modifying its version or silently passing it to the version<=163 graph reader.
 assert raw[:4]==b'CR2W' and struct.unpack_from('<I',raw,4)[0]==164
 assert struct.unpack_from('<II',raw,24)==(len(raw),len(raw))
 h=bytearray(raw[:160]);struct.pack_into('<I',h,32,0xdeadbeef)
 assert G.crc(h)==struct.unpack_from('<I',raw,32)[0]
 tabs=[struct.unpack_from('<III',raw,40+i*12)for i in range(10)]
 widths=[1,8,8,16,24]
 for i,(off,count,digest)in enumerate(tabs):
  if i>=5:assert count==0;continue
  if count:assert off>=160 and off+count*widths[i]<=len(raw) and G.crc(raw[off:off+count*widths[i]])==digest
 end=tabs[4][0]+24*tabs[4][1]
 for i in range(tabs[4][1]):
  cl,flags,parent,size,off,template,digest=struct.unpack_from('<HHIIIII',raw,tabs[4][0]+24*i)
  assert off==end and off+size<=len(raw) and parent<=tabs[4][1] and G.crc(raw[off:off+size])==digest;end=off+size
 assert end==len(raw)
def nodes(path):
 d=R.parse(path);assert not d['errors'];return {n['index']:n for n in d['exports']}
def edges(ns):
 result={}
 for n in ns.values():
  if n['class']!='CGraphConnection':continue
  a,b=[ns[n['props'][k]]for k in ('source','destination')]
  ao=a['props'].get('direction')=='LSD_Output';bo=b['props'].get('direction')=='LSD_Output';assert ao!=bo
  if bo:a,b=b,a
  assert a['class'].endswith('GraphSocket')and b['class'].endswith('GraphSocket')
  key=(a['index'],b['index']);result[key]=(a['props']['block'],a['props'].get('name'),b['props']['block'],b['props'].get('name'))
 return list(result.values())
def verify(p,s,j,imports):
 def prop(ns,i,key):return ns[i]['props'][key]
 assert s[28]['class']=='CStorySceneChoice' and s[28]['parent']==27
 assert prop(s,28,'choiceLines')==[29,39] and prop(s,28,'elementID')=='Choice_14'
 for line,loc,section,out,socket in [(29,546249,30,38,'out help'),(39,546250,40,53,'out no help')]:
  assert s[line]['parent']==28 and prop(s,line,'choiceLine')==loc
  assert prop(s,line,'nextLinkElement')==section and prop(s,section,'nextLinkElement')==out
  assert s[out]['class']=='CStorySceneOutput' and prop(s,out,'name')==socket
 assert p[5874]['parent']==5810 and prop(p,5874,'scene')=={'type':'soft:CStoryScene','hex':'6e00'}
 assert imports[109][0]==SCENE.replace('/','\\') and imports[109][1]=='CStoryScene'
 es=edges(p);graph={i for i,n in p.items()if n['parent']==5810}
 es=[e for e in es if e[0]in graph and e[2]in graph]
 for path,socket in [([5874,5879,5884,5889,5893,5898],'out help'),([5874,5907,5903,5898],'out no help')]:
  for a,b in zip(path,path[1:]):assert any(e[0]==a and e[2]==b and (a!=5874 or e[1]==socket)for e in es)
 for i,fact in [(5889,'q310_geralt_helped_ciri_talk'),(5903,'q310_ciri_faced_lodge'),(5940,'q310_lodge_talk_done')]:
  assert p[i]['class']=='CQuestFactsDBChangingBlock' and prop(p,i,'factID')==fact and prop(p,i,'value')==1
  assert 'validFor'not in p[i]['props']and'setExactValue'not in p[i]['props']
 def reach(start):
  seen={start};todo=[start]
  while todo:
   a=todo.pop()
   for e in es:
    if e[0]==a and e[2]not in seen:seen.add(e[2]);todo.append(e[2])
  return seen
 helpreach,alonereach=reach(5879),reach(5907)
 assert 5889 in helpreach and 5903 not in helpreach and 5903 in alonereach and 5889 not in alonereach
 assert 5940 in helpreach&alonereach
 # Exact CJournalPath imports and GUID chain, not display title matching.
 assert prop(p,5838,'questEntry')==6095
 assert prop(p,6095,'child')==6096 and prop(p,6096,'child')==6097 and prop(p,6097,'child')==6098
 assert prop(p,6096,'resource')=={'type':'soft:CResource','hex':'4e00'}and imports[77][0]==JOURNAL
 for pi,ji in [(6096,2),(6097,16),(6098,17)]:assert prop(p,pi,'guid')==prop(j,ji,'guid')
 assert j[2]['class']=='CJournalQuest'and j[16]['parent']==2 and j[17]['parent']==16 and j[17]['class']=='CJournalQuestObjective'
 native=(HERE/'planner_decision_diagnostic.ws').read_text()
 assert prop(j,2,'uniqueScriptIdentifier')in native and prop(j,17,'uniqueScriptIdentifier')in native
 return {'graph':5810,'sceneBlock':5874,'softSceneImport':110,'choiceExport':28,'completeChoiceLines':[29,39],'paths':{'together':[5874,5879,5884,5889,5893,5898],'alone':[5874,5907,5903,5898]},'oppositeWriterUnreachableWithinGraph':True,'commonCompletionReachableFromBoth':True,'subject':{'journal':JOURNAL,'phasePath':[6095,6096,6097,6098],'journalNodes':[2,16,17],'questGuid':prop(j,2,'guid'),'objectiveGuid':prop(j,17,'guid'),'questTag':prop(j,2,'uniqueScriptIdentifier'),'objectiveTag':prop(j,17,'uniqueScriptIdentifier')},'edges':es}
def prepare(out):
 out.mkdir(parents=True,exist_ok=True);src=out/'source';src.mkdir(exist_ok=True)
 for rel,pin in PINS.items():assert sha(CACHE/rel)==pin
 raw=next(x for x in json.loads(Path('/tmp/witcher-world/journal-raw.json').read_text())if x['name']==JOURNAL)
 data=base64.b64decode(raw['data']);data=zlib.decompress(data)if data[:4]!=b'CR2W'else data;journal_crc(data)
 jp=src/'q310preparationsnovigrad.journal';jp.write_bytes(data)
 graphs={rel:G.Graph.read((CACHE/rel).read_bytes())for rel in PINS}
 p,s,j=nodes(CACHE/PHASE),nodes(CACHE/SCENE),nodes(jp)
 verified=verify(p,s,j,graphs[PHASE].imports)
 mutations=[('third_option',lambda a,b,c,d:b[28]['props']['choiceLines'].append(29)),('wrong_import',lambda a,b,c,d:d.__setitem__(109,('wrong','CStoryScene',0))),('opposite_writer',lambda a,b,c,d:a[5903]['props'].__setitem__('factID','q310_geralt_helped_ciri_talk')),('wrong_journal_guid',lambda a,b,c,d:c[17]['props'].__setitem__('guid','wrong')),('wrong_output',lambda a,b,c,d:b[53]['props'].__setitem__('name','out help'))]
 rejected=[]
 for name,mutate in mutations:
  args=copy.deepcopy((p,s,j,graphs[PHASE].imports));mutate(*args)
  try:verify(*args)
  except AssertionError:rejected.append(name)
  else:raise AssertionError(name)
 corrupt=bytearray(data);corrupt[-5]^=1
 try:journal_crc(corrupt)
 except AssertionError:rejected.append('journal_chunk_crc')
 else:raise AssertionError('CRC mutant accepted')
 pins={str(CACHE/rel):pin for rel,pin in PINS.items()}
 for path in [CACHE/'source-manifest.json',CACHE/'version-identity-private.json',Path('/tmp/witcher-world/journal-raw.json'),Path('/tmp/witcher-world/fetch-journals.py'),Path('/tmp/witcher-world/journal-index.json'),Path('/tmp/witcher-read-phase.py'),HERE.parents[1]/'prepare-world-trail-assets.py',Path('/tmp/witcher-feasibility-current/scripts/game/facts.ws'),Path('/tmp/witcher-feasibility-current/scripts/game/journal.ws'),jp]:pins[str(path)]=sha(path)
 result={'schemaVersion':1,'ruleId':'ciri-lodge:scene28:phase5810:v1','decisionId':'ciri-lodge','evidenceKind':'static_graph_candidate','runtimeVerified':False,'productionMappingValidated':False,'productionRows':[],'sourcePins':pins,'proof':verified,'mutationGuards':rejected,'optionCandidates':[{'optionId':'together','choiceLine':29,'positiveFact':'q310_geralt_helped_ciri_talk','oppositePositiveIsConflict':'q310_ciri_faced_lodge'},{'optionId':'alone','choiceLine':39,'positiveFact':'q310_ciri_faced_lodge','oppositePositiveIsConflict':'q310_geralt_helped_ciri_talk'}],'limitations':['No opposite real-save observations or native compilation/runtime validation.','REDkit phase/scene build identity recorded; exact cooked current game graph equivalence not established.','Cooked journal comes from cached installed-game bundle extraction; extraction timestamp/current build equivalence not established.','Fact writes omit validFor and setExactValue; engine defaults and save persistence unknown.','Together writer follows external lodge scene Output; alone writer precedes wait scene. Observations can lag choice.','Common completion and absence cannot select an option; both positive is conflict.','Repeated reads detect visible drift only, not atomicity or ABA.','Current loaded save only, no historical save filename lookup.','No verified outcome, ending score, branch-objective stop mapping or route permission.','Cache writer scan is not complete global game/mod writer coverage.','Lena failure includes cutoff/abandonment; cannot map it to explicit refusal.']}
 (out/'mapping-candidate.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps({'proof':'passed','mutants':rejected,'journalSha256':sha(jp),'output':str(out)},indent=2));return result
if __name__=='__main__':
 import sys
 prepare(Path(sys.argv[1]if len(sys.argv)>1 else'/tmp/witcher-audit/decision-lodge-source-20261010-v1'))

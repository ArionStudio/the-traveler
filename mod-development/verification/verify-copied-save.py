"""Read-only feasibility experiment on already copied saves, not a production importer."""
from pathlib import Path
import struct,ctypes,json,hashlib,datetime,collections,sys
ROOT=Path(__file__).resolve().parents[2]
PINS=None
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
class Save:
 def __init__(self,path):
  self.path=Path(path);raw=self.path.read_bytes();self.digest=hashlib.sha256(raw).hexdigest()
  assert raw[:8]==b'SNFHFZLC'
  count,start=struct.unpack_from('<II',raw,8);assert 0<count<=4096 and start>=16+12*count
  decode=ctypes.CDLL('liblz4.so.1').LZ4_decompress_safe
  decode.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_int,ctypes.c_int];decode.restype=ctypes.c_int
  data=bytearray(start);pos=start
  for i in range(count):
   zsize,size,end=struct.unpack_from('<III',raw,16+i*12);assert 0<size<=16*1024*1024 and 0<zsize<=len(raw)-pos
   dest=ctypes.create_string_buffer(size);assert decode(raw[pos:pos+zsize],dest,zsize,size)==size
   data.extend(dest.raw);pos+=zsize;assert end==0 or end==pos
  assert pos==len(raw)
  self.b=bytes(data);assert self.b[start:start+4]==b'SAV3' and self.u32(start+4)==66 and self.b[-2:]==b'SE'
  vto=self.u32(len(self.b)-6);nm=self.u32(vto-10);assert self.b[nm:nm+6]==b'NMMANU'
  n=self.u32(nm+6);pos=nm+14;self.names=['']
  for _ in range(n):
   size=self.b[pos];pos+=1;self.names.append(self.b[pos:pos+size].decode('utf-8'));pos+=size
  assert self.b[pos+4:pos+8]==b'ENOD'
  self.entries=[]
  for i in range(self.u32(vto)):
   off,size=struct.unpack_from('<II',self.b,vto+4+i*8);assert size>0 and 0<=off<=len(self.b)-size
   tag=self.b[off:off+2].decode('ascii',errors='replace');name=typ=''
   if tag in ['BS','VL','OP']:name=self.name(self.u16(off+2))
   if tag in ['VL','OP']:typ=self.name(self.u16(off+4))
   self.entries.append(dict(offset=off,size=size,tag=tag,name=name,type=typ))
  self.entries.sort(key=lambda x:x['offset'])
 def u16(self,p):return struct.unpack_from('<H',self.b,p)[0]
 def u32(self,p):return struct.unpack_from('<I',self.b,p)[0]
 def name(self,i):assert 0<i<len(self.names);return self.names[i]
 def block(self,name):
  hits=[e for e in self.entries if e['tag']=='BS' and e['name']==name];assert len(hits)==1,(name,len(hits));return hits[0]
 def inside(self,root):return [e for e in self.entries if root['offset']<e['offset']<root['offset']+root['size']]
 def packed(self,pos,end):
  first=self.b[pos];pos+=1;assert first&128
  size=first&63
  if first&64:size+=64*self.b[pos];pos+=1
  assert pos+size<=end
  return self.b[pos:pos+size].decode('utf-8'),pos+size
 def journal(self):
  root=self.block('JActiveEntries');result={};total=0
  for e in self.inside(root):
   if e['tag']!='BS' or e['name']!='SJournalEntryStatus':continue
   fields={x['name']:x for x in self.inside(e) if x['tag']=='VL'}
   g=fields['guid'];st=fields['status'];assert g['type']=='CGUID' and g['size']==22 and st['type']=='EJournalStatus'
   raw=self.b[g['offset']+6:g['offset']+22];guid=''.join(raw[i:i+4][::-1].hex() for i in range(0,16,4))
   state=self.name(self.u16(st['offset']+6));assert state in ['JS_Active','JS_Inactive','JS_Success','JS_Failed'];assert guid not in result
   result[guid]=state;total+=1
  sizes=[x for x in self.inside(root) if x['tag']=='VL' and x['name']=='Size'];assert len(sizes)==1 and self.u32(sizes[0]['offset']+6)==total
  return result
 def facts(self):
  root=self.block('facts');pos=root['offset']+4;end=root['offset']+root['size'];b=self.b
  assert b[pos:pos+2]==b'SS' and self.u32(pos+2)==root['size']-10 and b[pos+6:pos+10]==b'SXAP' and b[pos+22:pos+26]==b'SBDF' and b[end-4:end]==b'EBDF'
  count=self.u32(pos+26);pos+=30;result={}
  for _ in range(count):
   name,pos=self.packed(pos,end);head=self.u16(pos);entries=self.u16(pos+2);pos+=4;events=[]
   for _ in range(entries):
    assert pos+10<=end-4
    value,time,expiry=struct.unpack_from('<hff',b,pos);events.append({'value':value,'timeRaw':time,'expiryRaw':expiry});pos+=10
   assert name not in result;result[name]={'headerRaw':head,'events':events,'permanentSum':sum(e['value'] for e in events if e['expiryRaw']==-1)}
  assert pos==end-4;return result
 def tags(self):
  manager=self.block('CCommonMapManager');result={}
  for name in ['KnownMapPinTags','DiscoveredMapPinTags','DisabledMapPinTags']:
   root=self.block(name);assert manager['offset']<root['offset'] and root['offset']+root['size']<=manager['offset']+manager['size']
   values=[]
   for e in self.inside(root):
    if e['tag']=='VL' and e['name']=='MapPinTag':assert e['type']=='CName' and e['size']==8;values.append(self.name(self.u16(e['offset']+6)))
   result[name]=values
  return result
 def playthrough(self):
  root=self.block('saveInfo');e=[e for e in self.inside(root) if e['name']=='playthroughId' and e['type']=='String'];assert len(e)==1
  text,end=self.packed(e[0]['offset']+6,e[0]['offset']+e[0]['size']);assert end==e[0]['offset']+e[0]['size'];return text
 def level_candidate(self):
  if 'levelManager' not in self.names or 'handle:W3LevelManager' not in self.names:return {'status':'not found'}
  pattern=b'PORP'+struct.pack('<HH',self.names.index('levelManager'),self.names.index('handle:W3LevelManager'))
  assert self.b.count(pattern)==1
  off=self.b.index(pattern);size=self.u32(off+8);pos=off+12;end=pos+size
  assert self.b[pos]==0 and self.b[pos+1]==1 and self.u16(pos+4)==0 and self.name(self.u16(pos+6))=='W3LevelManager' and self.b[pos+8]==0
  pos+=9;fields={}
  while pos<end:
   ni=self.u16(pos)
   if ni==0:pos+=2;break
   ti=self.u16(pos+2);sz=self.u32(pos+4);stop=pos+4+sz;assert sz>=4 and stop<=end
   fields[self.name(ni)]={'type':self.name(ti),'offset':pos+8,'end':stop};pos=stop
  assert pos==end
  level=fields['level'];assert level['type']=='Int32' and level['end']-level['offset']==4
  owner=fields['owner'];assert owner['type']=='handle:W3PlayerWitcher'
  return {'status':'unique structurally parsed player-level-manager candidate','level':struct.unpack_from('<i',self.b,level['offset'])[0],'offset':off,'ownerType':owner['type'],'nativeJournalOrScreenshotCompared':False}
 def gwent(self):
  root=self.block('CR4GwintManager');result={};sizes=[]
  for e in self.inside(root):
   if e['tag']!='BS' or e['name'] not in ['SBCollectionCardSize','SBLeaderCollectionCardSize']:continue
   children=self.inside(e);count=[x for x in children if x['tag']=='VL' and x['name']=='Size'];assert len(count)==1
   cardType='SBCollectionCard' if e['name']=='SBCollectionCardSize' else 'SBLeaderCollectionCard'
   cards=[x for x in children if x['tag']=='BS' and x['name']==cardType];assert len(cards)==self.u32(count[0]['offset']+6)
   for card in cards:
    vals={x['name']:x for x in self.inside(card) if x['tag']=='VL'};assert set(vals)=={'cardIndex','numCopies'}
    idx=self.u32(vals['cardIndex']['offset']+6);copies=self.u32(vals['numCopies']['offset']+6);assert idx not in result;result[idx]=copies
   sizes.append({'collection':e['name'],'entries':len(cards)})
  return {'collections':sizes,'uniqueCardIndices':len(result),'totalCopies':sum(result.values()),'cards':result,'cardIdentityAndAcquisitionNotYetAudited':True}

def check(path):
 s=Save(path);j=s.journal();facts=s.facts();tags=s.tags();rules=json.loads((ROOT/'app/src/save-choice-rules.json').read_text());world=json.loads((ROOT/'app/src/world.json').read_text())
 candidates=collections.defaultdict(set);positiveRules=[]
 for rule in rules:
  confirmed=lambda g:j.get(g) in ['JS_Active','JS_Success']
  match=any(confirmed(g) for g in rule.get('journalAny',[])) or bool(rule.get('journalAll')) and all(confirmed(g) for g in rule['journalAll']) or any(j.get(g)=='JS_Success' for g in rule.get('successAny',[]))
  if match:candidates[rule['decisionId']].add(rule['optionId']);positiveRules.append({'decisionId':rule['decisionId'],'optionId':rule['optionId'],'sourceGUIDs':rule.get('journalAny',[])+rule.get('journalAll',[])+rule.get('successAny',[])})
 decisions={d['id']:d for q in world['quests'] for d in q.get('decisions',[])}
 fields={k:sum(k in r for r in rules) for k in ['journalAny','journalAll','successAny','factsAll']}
 rawEvents=[e for f in facts.values() for e in f['events']]
 sourceComparisons=[]
 pinStates=[]
 import importlib.util
 spec=importlib.util.spec_from_file_location('pin_parser',ROOT/'app/scripts/parse-installed-pins.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 for pin in module.parse(PINS):
  if pin['entityType'] in ['RoadSign','NoticeBoard','NoticeBoardFull','GrindStone','ArmorerTable','PlayerStash','Whetstone','ArmorRepairTable']:
   name=pin['entityName'];pinStates.append({'nativeName':name,'type':pin['entityType'],'known':name in tags['KnownMapPinTags'],'discovered':name in tags['DiscoveredMapPinTags'],'disabled':name in tags['DisabledMapPinTags']})
 assert sha(s.path)==s.digest
 result={'fixture':str(s.path),'saveSha256':s.digest,'saveVersion':66,'copiedSaveUnchanged':True,'playthroughId':s.playthrough(),'activeGameOrNewestSaveProven':False,'journal':{'entries':len(j),'states':dict(collections.Counter(j.values()))},'facts':{'names':len(facts),'events':len(rawEvents),'permanentEvents':sum(e['expiryRaw']==-1 for e in rawEvents),'otherExpiryEvents':sum(e['expiryRaw']!=-1 for e in rawEvents),'nonPermanentOnlyNames':sum(bool(v['events']) and not any(e['expiryRaw']==-1 for e in v['events']) for v in facts.values()),'expiryInterpretation':'Raw values preserved. Non-permanent events are not automatically evidence of historical choices.'},'mapTags':{k:len(v) for k,v in tags.items()},'whiteOrchardServices':pinStates,'existingChoiceRules':{'total':len(rules),'fields':fields,'catalogueDecisions':len(decisions),'catalogueOptions':sum(len(d['options']) for d in decisions.values()),'ruleCoveredDecisions':len({r['decisionId'] for r in rules}),'ruleCoveredOptions':len({(r['decisionId'],r['optionId']) for r in rules}),'positiveCandidateRulesInFixture':positiveRules,'singleCandidateDecisions':{k:list(v)[0] for k,v in candidates.items() if len(v)==1},'ambiguousCandidates':{k:sorted(v) for k,v in candidates.items() if len(v)>1},'oppositeOptionFixturesValidated':False},'playerLevelCandidate':s.level_candidate(),'gwent':s.gwent(),'matchingExistingExportComparisons':sourceComparisons,'safety':'Only read copied input saves/resources; outputs outside game. No native runtime, save creation, installation or current-state modification.'}
 return result
if __name__=='__main__':
 import argparse
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('saves',type=Path,nargs='+',help='Local copies of SAV3 v66 saves; never supply writable game-state outputs')
 ap.add_argument('--white-orchard-pins',type=Path,required=True,help='Private copied native White Orchard pin resource')
 ap.add_argument('--project',type=Path,default=ROOT,help='Project containing catalogue, rules and pin parser')
 ap.add_argument('--output',type=Path,help='Optional new JSON report path outside game directories; otherwise stdout')
 args=ap.parse_args();ROOT=args.project.resolve();PINS=args.white_orchard_pins.resolve()
 if args.output and args.output.exists():ap.error('Output already exists; choose a new report filename')
 if args.output and (args.output.suffix.lower()!='.json' or args.output.resolve() in [p.resolve() for p in args.saves]+[PINS]):ap.error('Output must be a separate new JSON file')
 results=[check(p) for p in args.saves]
 sources=[Path(__file__),ROOT/'windows-sync/WitcherSaveReader.cs',ROOT/'app/src/save-choice-rules.json',PINS]
 report={'format':'witcher-mod-local-feasibility-evidence-v1','atUtc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'copied-fixture checks passed; native feasibility partial','sources':[{'path':str(p),'sha256':sha(p)} for p in sources],'fixtures':results,'lineage':'Matching playthrough IDs do not prove checkpoint ancestry; this does not validate choice semantics.'}
 text=json.dumps(report,ensure_ascii=False,indent=2)+'\n'
 if args.output:
  with args.output.open('x',encoding='utf-8') as f:f.write(text)
  print(json.dumps({'report':str(args.output),'fixtures':len(results)}))
 else:print(text)

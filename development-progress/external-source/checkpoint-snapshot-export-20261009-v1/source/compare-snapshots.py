#!/usr/bin/env python3
"""Parse whole-field native receipts and compare saved content, offline only."""
import argparse,hashlib,json,re
from pathlib import Path
MAX_LOG=32*1024**2;MAX_FIELDS=1100;MAX_UNITS=1048576
TOKEN='checkpoint-snapshot-v1'
def units(s):return len(s.encode('utf-16-le','surrogatepass'))//2
def unsigned(s,maxi=2147483647):
 if not isinstance(s,str)or not re.fullmatch(r'0|[1-9][0-9]{0,9}',s)or int(s)>maxi:raise ValueError('Canonical bounded integer required')
 return int(s)
def boolean(s):return bool(unsigned(s,1))
def encode(s):
 s=s.replace('%','%P')
 for i in range(32):s=s.replace(chr(i),'%C'+str(i).zfill(2))
 for raw,code in [('\\','B'),('"','Q'),(';','S'),('=','E'),('[','L'),(']','R')]:s=s.replace(raw,'%'+code)
 return 'v1:'+s

def field(encoded):
 if not encoded.startswith('v1:')or len(encoded.encode('utf-8'))>65536:raise ValueError('Bounded canonical storage chunk required')
 s=encoded[3:]
 for i in range(32):s=s.replace('%C'+str(i).zfill(2),chr(i))
 for raw,code in [('\\','B'),('"','Q'),(';','S'),('=','E'),('[','L'),(']','R'),('%','P')]:s=s.replace('%'+code,raw)
 if encode(s)!=encoded:raise ValueError('Noncanonical storage encoding')
 n,sep,value=s.partition(':')
 if not sep or unsigned(n,4096)!=units(value):raise ValueError('Whole UTF16 field length mismatch')
 return value

def content(fields):
 if not isinstance(fields,list)or len(fields)>MAX_FIELDS or any(not isinstance(s,str)or units(s)>4096 for s in fields)or sum(map(units,fields))>MAX_UNITS:raise ValueError('Field bounds')
 it=iter(fields)
 def take(maxi=4096):
  try:s=next(it)
  except StopIteration:raise ValueError('Truncated snapshot')
  if units(s)>maxi:raise ValueError('Field bound')
  return s
 def number(maxi=2147483647):return unsigned(take(10),maxi)
 def flag():return boolean(take(1))
 if number(1)!=1:raise ValueError('Unsupported snapshot schema')
 saved=dict(checkpointSchema=number(1));load=number();
 if load<=0:raise ValueError('Positive current load serial required')
 saved['checkpointRevision']=number();saved['manualInitialized']=flag()
 saved.update(runName=take(96),branchName=take(96),checkpointTitle=take(160),checkpointNote=take(2048))
 if bool(saved['runName'])!=bool(saved['branchName']):raise ValueError('Association pair')
 prefs=take(96).split('|')
 if len(prefs)!=11:raise ValueError('Eleven exact preferences required')
 names=['respectLevels','levelMargin','fastTravelMode','fastTravelThresholdMetres','ordinaryTravelMode','allowBoatShortcuts','preserveDestination','allowMeditation','includeRevealedLocations','informationScope','manualOrdering']
 maxima=[1,100,2,1000000,3,1,1,1,1,1,1];bools={0,5,6,7,8,10}
 saved['preferences']={k:(boolean(v)if i in bools else unsigned(v,maxima[i]))for i,(k,v)in enumerate(zip(names,prefs))}
 if saved['preferences']['fastTravelMode']==1 and saved['preferences']['fastTravelThresholdMetres']==0:raise ValueError('Unset threshold')
 saved['labelSchema']=number(1);saved['newGamePlus']=flag();assigned=flag()
 if saved['labelSchema']==0 and(saved['checkpointTitle']or saved['checkpointNote']):raise ValueError('Uninitialized label state')
 identity=dict(assigned=assigned,runId=take(64),branchId=take(64),witness=take(2048),registryRevision=number());saved['loadedIdentity']=identity
 if assigned:
  for k,prefix in [('runId','planner-run:'),('branchId','planner-branch:')]:
   if not identity[k].startswith(prefix)or not 0<unsigned(identity[k][len(prefix):])<=identity['registryRevision']:raise ValueError('Invalid scoped ID')
  if not identity['witness']or not saved['runName']:raise ValueError('Missing assigned metadata')
 elif any(identity[k]for k in ['runId','branchId','witness','registryRevision']):raise ValueError('Unassigned ID fields')
 def pair():
  q,o=take(1030),take(1032)
  if not q.startswith('quest:')or not 0<units(q[6:])<=1024 or not o.startswith('journal:')or not 0<units(o[8:])<=1024:raise ValueError('Exact opaque pair bounds')
  return dict(questId=q,objectiveId=o)
 saved['stops']=[pair()for _ in range(number(64))]
 if len({s['objectiveId']for s in saved['stops']})!=len(saved['stops'])or not saved['manualInitialized']and saved['stops']:raise ValueError('Invalid membership')
 saved['deferralRevision']=number();saved['deferrals']=[]
 for _ in range(number(64)):
  row=pair();row.update(condition=take(32),level=number(1000),regionId=take(1024),visitSerial=number())
  if row['condition']not in ('manual','next_level','next_region_visit')or row['condition']=='next_level'and row['level']==0:raise ValueError('Invalid deferral condition')
  if row['condition']=='next_region_visit':
   if not row['regionId']or row['visitSerial']<=0:raise ValueError('Invalid region condition')
  elif row['regionId']or row['visitSerial']:raise ValueError('Unexpected region state')
  saved['deferrals'].append(row)
 if len({s['objectiveId']for s in saved['deferrals']})!=len(saved['deferrals']):raise ValueError('Duplicate deferral')
 saved['visitHistory']=[dict(regionId=take(1024),visitSerial=number())for _ in range(number(256))]
 visits=saved['visitHistory']
 if any(not v['regionId']or v['visitSerial']<=0 for v in visits)or len({v['regionId']for v in visits})!=len(visits):raise ValueError('Invalid visit history')
 for row in saved['deferrals']:
  if row['condition']=='next_region_visit'and not any(v['regionId']==row['regionId']and v['visitSerial']>=row['visitSerial']for v in visits):raise ValueError('Missing region history')
 if saved['checkpointSchema']==1 and saved['checkpointRevision']<=0:raise ValueError('Initialized revision required')
 if saved['deferralRevision']>saved['checkpointRevision']or saved['checkpointSchema']==0 and(saved['checkpointRevision']or saved['stops']or saved['runName']):raise ValueError('Invalid version state')
 try:next(it);raise ValueError('Trailing snapshot field')
 except StopIteration:pass
 if sum(units(s['questId'])+units(s['objectiveId'])for s in saved['stops'])>262144:raise ValueError('Membership payload')
 if sum(units(s['questId'])+units(s['objectiveId'])+units(s['regionId'])for s in saved['deferrals'])+sum(units(v['regionId'])for v in visits)>262144:raise ValueError('Deferral payload')
 return dict(schemaVersion=1,savedContent=saved,loadSerial=load,freshRegistryMatchVerified=False,diskDurabilityVerified=False)

def parse(raw,session,request):
 if type(session)is not int or type(request)is not int or not 0<session<=2147483647 or not 0<request<=2147483647 or not isinstance(raw,bytes)or len(raw)>MAX_LOG:raise ValueError('Bounded exact inputs required')
 text=raw.decode('utf-8-sig');fields={};end=None;ended=False
 for line in text.split('\n'):
  line=line.removesuffix('\r');pos=line.find('TRAVELER_CHECKPOINT_SNAPSHOT_')
  if pos<0:continue
  receipt=line[pos:];kind,_,tail=receipt.partition('|schema=1|source_token='+TOKEN+'|session=')
  if not tail:raise ValueError('Unknown snapshot source/schema')
  scope,_,rest=tail.partition('|request=');nonce,_,payload=rest.partition('|')
  if unsigned(scope)!=session or unsigned(nonce)!=request:continue
  if kind=='TRAVELER_CHECKPOINT_SNAPSHOT_CHUNK':
   if ended:raise ValueError('Chunk after end')
   index,sep,encoded=payload.removeprefix('index=').partition('|data=')
   if not payload.startswith('index=')or not sep:raise ValueError('Chunk shape')
   index=unsigned(index,MAX_FIELDS-1)
   if index in fields:raise ValueError('Duplicate chunk')
   fields[index]=field(encoded)
  elif kind=='TRAVELER_CHECKPOINT_SNAPSHOT_END':
   if ended:raise ValueError('Duplicate end')
   ended=True;pairs=[part.split('=',1)for part in payload.split('|')]
   if len(pairs)!=7 or any(len(v)!=2 for v in pairs)or len({v[0]for v in pairs})!=7:raise ValueError('Exact unique receipt fields required')
   end=dict(pairs)
   if set(end)!=set(('result','chunks','units','load','revision','fresh_registry_match','disk_durability')) or end.get('result')!='ok' or end.get('fresh_registry_match')!='false' or end.get('disk_durability')!='unverified':raise ValueError('Unsuccessful snapshot receipt')
  else:raise ValueError('Unknown receipt kind')
 if end is None:raise ValueError('Missing successful end')
 count=unsigned(end['chunks'],MAX_FIELDS);total=unsigned(end['units'],MAX_UNITS)
 if set(fields)!=set(range(count)):raise ValueError('Missing or unexpected chunk')
 ordered=[fields[i]for i in range(count)]
 if sum(map(units,ordered))!=total:raise ValueError('Native unit count mismatch')
 out=content(ordered)
 if out['loadSerial']!=unsigned(end['load'])or out['savedContent']['checkpointRevision']!=unsigned(end['revision']):raise ValueError('Native version mismatch')
 out.update(sessionToken=session,requestToken=request,rawLogSHA256=hashlib.sha256(raw).hexdigest(),fields=ordered)
 return out

def compare(before,after):
 for obj in (before,after):
  expected=content(obj['fields'])
  for k in expected:
   if obj.get(k)!=expected[k]:raise ValueError('Edited snapshot artifact')
 a,b=before['savedContent'],after['savedContent'];changed=[k for k in a if a[k]!=b[k]]
 return dict(schemaVersion=1,savedContentEqual=not changed,changedFields=changed,orderedStopsEqual=a['stops']==b['stops'],beforeLoadSerial=before['loadSerial'],afterLoadSerial=after['loadSerial'],beforeRawLogSHA256=before['rawLogSHA256'],afterRawLogSHA256=after['rawLogSHA256'],diskDurabilityVerified=False,scope='read-only memory snapshots; save provenance and disk durability are separate')
if __name__=='__main__':
 p=argparse.ArgumentParser();sub=p.add_subparsers(dest='action',required=True)
 read=sub.add_parser('parse');read.add_argument('--log',type=Path,required=True);read.add_argument('--session',type=int,required=True);read.add_argument('--request',type=int,required=True);read.add_argument('--output',type=Path,required=True)
 diff=sub.add_parser('compare');diff.add_argument('--before',type=Path,required=True);diff.add_argument('--after',type=Path,required=True);diff.add_argument('--output',type=Path,required=True)
 a=p.parse_args()
 if a.output.exists():raise ValueError('New evidence output required')
 if a.action=='parse':
  with a.log.open('rb')as f:raw=f.read(MAX_LOG+1)
  result=parse(raw,a.session,a.request)
 else:
  values=[]
  for name in (a.before,a.after):
   if name.stat().st_size>8*1024**2:raise ValueError('Bounded snapshot artifact required')
   values.append(json.loads(name.read_text()))
  result=compare(*values)
 with a.output.open('x')as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')

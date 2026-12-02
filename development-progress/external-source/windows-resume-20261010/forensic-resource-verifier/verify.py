"""Read-only inspection of failed official imports; never creates a successful receipt."""
from pathlib import Path
import argparse,hashlib,json,struct,zlib
ROOT=Path('/home/user/projects/private/the-traveler')
SPECS={
 'worldmap':dict(stem='panel_worldmap',source='befd4cd3f95e0be0f61215c211e1234032f0a0ff2052f26a378a3cff6ef63d64',prior='/tmp/witcher-audit/insertion61-library-readability-official-import-v1/worldmap',textures=5,abcs=8),
 'ingamemenu':dict(stem='panel_ingamemenu',source='84dced395b28fa30efbc279b1f780396dad8e592b6e4b40bd4d9428ec010b83e',prior='/tmp/witcher-audit/insertion61-library-readability-official-import-v2/ingamemenu',textures=24,abcs=1,priorNative='347a03f62622ffd3d4fbe242a24d527f44157f2797fe8b09eb161904bcc751ec'),
}
sha=lambda b:hashlib.sha256(b).hexdigest()
def require(value,label):
 if not value:raise ValueError(label)
def movie(b):
 require(len(b)>=9 and b[:3] in (b'CFX',b'CWS',b'GFX',b'FWS'),'movie signature')
 if b[:3] in (b'CFX',b'CWS'):
  d=zlib.decompressobj();body=d.decompress(b[8:])+d.flush();require(d.eof and not d.unused_data and not d.unconsumed_tail,'compression framing');b=b[:8]+body
 declared=struct.unpack_from('<I',b,4)[0];require(9<=declared<=len(b),'movie declared bounds');suffix=b[declared:]
 require(not suffix or b[:3] in (b'CFX',b'GFX'),'source suffix');b=b[:declared]
 at=8+(5+(b[8]>>3)*4+7)//8+4;require(at<=len(b),'frame header bounds');header=b[8:at];tags=[]
 while at<len(b):
  require(at+2<=len(b),'tag header');x=struct.unpack_from('<H',b,at)[0];at+=2;k,n=x>>6,x&63
  if n==63:require(at+4<=len(b),'extended tag header');n=struct.unpack_from('<I',b,at)[0];at+=4
  require(at+n<=len(b),'tag body');tags.append((k,b[at:at+n]));at+=n
  if k==0:require(n==0 and at==len(b),'exact terminal tag');return header,tags,suffix
 raise ValueError('missing End tag')
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--kind',choices=SPECS,required=True);ap.add_argument('--operation',type=Path,required=True);ap.add_argument('--recovered',type=Path,required=True);ap.add_argument('--report',type=Path,required=True);a=ap.parse_args()
 require(not a.report.exists(),'fresh report required');s=SPECS[a.kind];stem=s['stem'];prior=Path(s['prior'])
 graph_path=ROOT/'mod-development/native-ui-probe/prepare-world-trail-assets.py';code=graph_path.read_text();require(sha(graph_path.read_bytes())=='04b634d55ef0d60a83625aa14ef46620f243c0464ff52def30cdc655d1d8b1bc','graph reader source pin');require(code.count('range(159, 164)')==1,'bounded version adapter')
 ns={'__name__':'forensic_graph'};exec(compile(code.replace('range(159, 164)','range(159, 165)'),str(graph_path),'exec'),ns);G=ns['Graph']
 source=(a.operation/(stem+'.candidate.swf')).read_bytes();require(sha(source)==s['source'],'exact approved source pin')
 receipts=list(a.operation.glob('*-receipt.json'));require(len(receipts)==1,'one owned receipt');receipt=json.loads(receipts[0].read_text(encoding='utf-8-sig'));require(receipt['Status']!='exited' or receipt['ExitCode']!=0,'forensic failed-receipt scope')
 oldreceipts=list(prior.glob('*-receipt.json'));require(len(oldreceipts)==1,'one prior receipt');oldreceipt=json.loads(oldreceipts[0].read_text(encoding='utf-8-sig'));require(oldreceipt['Status']=='exited' and oldreceipt['ExitCode']==0,'prior official import success')
 raw=(a.recovered/(stem+'.redswf')).read_bytes();oldraw=(prior/(stem+'.redswf')).read_bytes()
 if 'priorNative'in s:require(sha(oldraw)==s['priorNative'],'prior native pin')
 g=G.read(raw);old=G.read(oldraw);count=s['textures'];require(g.header[0]==old.header[0]==164,'native version');require(len(g.chunks)==len(old.chunks)==count+1 and not g.imports and not old.imports,'native chunk/import membership');require([c[0]for c in g.chunks]==['CSwfResource']+['CSwfTexture']*count,'native types')
 fields,tail=g.fields(g.chunks[0][3]);oldfields,_=old.fields(old.chunks[0][3]);props=dict((n,v)for n,t,v in fields)
 require([(n,t,v)for n,t,v in fields if n!='linkageName']==[(n,t,v)for n,t,v in oldfields if n!='linkageName'],'native resource nonlinkage properties')
 require(props['textures']==struct.pack('<'+'I'*(count+1),count,*range(2,count+2)),'exact embedded texture handles')
 require(len(tail)>=8,'resource blobs');n=struct.unpack_from('<I',tail)[0];require(4+n+4<=len(tail),'GFX blob bounds');gfx=tail[4:4+n];require(gfx==(a.recovered/(stem+'.gfx')).read_bytes(),'separately recovered GFX exact')
 rest=tail[4+n:];nsrc=struct.unpack_from('<I',rest)[0];require(len(rest)==4+nsrc and rest[4:]==source,'embedded reviewed source exact; no resource trailing bytes')
 def linkage(v):
  require(v and v[0]&128 and (v[0]&63)==len(v)-1,'bounded short native linkage string');return v[1:].decode('ascii')
 resource_name=linkage(props['linkageName']);require(resource_name.startswith(stem.replace('_','-')+'{') and resource_name.endswith('}.gfx'),'resource kind linkage')
 textures=[]
 for i in range(1,count+1):
  nf,nt=g.fields(g.chunks[i][3]);of,ot=old.fields(old.chunks[i][3]);require(nt==ot,'texture payload exact prior '+str(i));require([(n,t,v)for n,t,v in nf if n!='linkageName']==[(n,t,v)for n,t,v in of if n!='linkageName'],'texture property exact prior '+str(i));name=linkage(dict((n,v)for n,t,v in nf)['linkageName']);require(name.startswith(resource_name[:-4]+'_i') and name.endswith('.dds'),'texture linkage family');textures.append(dict(name=name,payloadBytes=len(nt),payloadSHA256=sha(nt)))
 names=[t['name']for t in textures];require(len(set(names))==count,'unique texture names')
 listpath=a.recovered/(stem+'.lst');listed=[line.replace('\\','/').split('/')[-1]for line in listpath.read_text().splitlines()];require(len(listed)==count and set(listed)==set(names),'generated list exactly embedded textures')
 sh,st,ss=movie(source);gh,gt,gs=movie(gfx);oh,ot,os=movie((prior/(stem+'.gfx')).read_bytes());require(not ss and sh==gh,'source and GFX frame headers')
 abcs=[v for k,v in st if k==82];require(abcs and abcs==[v for k,v in gt if k==82],'all ordered ABC payloads exact source')
 if 'abcs'in s:require(len(abcs)==s['abcs'],'ABC cardinality')
 images=[v for k,v in gt if k==1009];require(len(images)==count,'GFX image cardinality')
 for name in names:require(sum(name.encode('ascii')in v for v in images)==1,'each embedded image linked exactly once')
 for at in [20,160,len(raw)-1]:
  mutant=bytearray(raw);mutant[at]^=1
  try:G.read(mutant)
  except ValueError:pass
  else:raise ValueError('CRC mutation survived '+str(at))
 report=dict(kind=a.kind,purpose='isolated_diagnostic_runtime_probe_only',redswfSHA256=sha(raw),redswfBytes=len(raw),gfxSHA256=sha(gfx),gfxBytes=len(gfx),sourceSWFSHA256=sha(source),exactReviewedSourceEmbedded=True,allOrderedABCsExact=True,abcCount=len(abcs),cr2wVersion=164,crcBoundsAndCompleteConsumptionPassed=True,embeddedTextureCount=count,texturePayloadsAndNonlinkagePropertiesExactPrior=True,resourceNonlinkagePropertiesExactPrior=True,priorNativeSHA256=sha(oldraw),priorReceipt=str(oldreceipts[0]),textureReferencesComplete=True,externalImports=0,externalBuffers=0,resourceLinkage=resource_name,textures=textures,opaqueGFXSuffix=dict(currentBytes=len(gs),priorBytes=len(os),currentSHA256=sha(gs),priorSHA256=sha(os),semanticallyVerified=False),threeCRCMutantsRejected=True,failedImportReceipt=str(receipts[0]),failedImportReceiptSHA256=sha(receipts[0].read_bytes()),failedImportStatus=receipt['Status'],failedImportExitCode=receipt['ExitCode'],successfulOfficialImport=False,productionEligible=False,nativeRuntimeVerified=False,diagnosticProbeStructurallySupported=True,windowsCalls=False,readerSHA256=sha(graph_path.read_bytes()),versionAdapter='Only existing version allowlist extends through164; all CRC/table/body rules retained.',limitations=['Failed process receipt stays failed; no promotion to successful import.','Loader and rendering behavior remain unverified.','GFx bytes beyond declared movie length remain opaque; this convention also exists in the prior successful resource.','This report authorizes no filesystem installation by itself.'])
 a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(report=str(a.report),sha256=sha(a.report.read_bytes()),kind=a.kind,textureCount=count,abcCount=len(abcs),diagnosticProbeStructurallySupported=True,productionEligible=False)))
if __name__=='__main__':main()

from pathlib import Path
import hashlib,json,struct,zlib,collections,re
ROOT=Path('/home/user/projects/private/the-traveler')
BASE=Path('/mnt/data/user/agent-state/the-traveler/windows-resume-20261010/import66-v2/worldmap')
OLD=Path('/tmp/witcher-audit/insertion61-library-readability-official-import-v1/worldmap')
OUT=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
graph_path=ROOT/'mod-development/native-ui-probe/prepare-world-trail-assets.py';code=graph_path.read_text();assert code.count('range(159, 164)')==1
ns={'__name__':'forensic_graph'};exec(compile(code.replace('range(159, 164)','range(159, 165)'),str(graph_path),'exec'),ns);G=ns['Graph']
raw=(BASE/'forensic-output/panel_worldmap.redswf').read_bytes();g=G.read(raw);old=G.read((OLD/'panel_worldmap.redswf').read_bytes());assert g.header[0]==old.header[0]==164 and len(g.chunks)==6 and not g.imports
assert [x[0]for x in g.chunks]==['CSwfResource']+['CSwfTexture']*5
fields,tail=g.fields(g.chunks[0][3]);props={n:v for n,t,v in fields};assert struct.unpack('<6I',props['textures'])==(5,2,3,4,5,6)
n=struct.unpack_from('<I',tail)[0];gfx=tail[4:4+n];assert gfx==(BASE/'forensic-output/panel_worldmap.gfx').read_bytes();rest=tail[4+n:];nsource=struct.unpack_from('<I',rest)[0];assert len(rest)==4+nsource and rest[4:]==(BASE/'panel_worldmap.candidate.swf').read_bytes()
textures=[]
for i in range(1,6):
 nf,nt=g.fields(g.chunks[i][3]);of,ot=old.fields(old.chunks[i][3]);assert nt==ot;assert [(n,t,v)for n,t,v in nf if n!='linkageName']==[(n,t,v)for n,t,v in of if n!='linkageName'];p={n:v for n,t,v in nf};name=p['linkageName'];assert name[0]&128 and (name[0]&63)==len(name)-1;name=name[1:].decode('ascii');textures.append({'name':name,'tailBytes':len(nt),'tailSHA256':sha(nt),'sameAsSuccessful61':True})
listed={line.replace('\\','/').split('/')[-1]for line in (BASE/'forensic-output/panel_worldmap.lst').read_text().splitlines()};assert listed=={x['name']for x in textures}
def parse(b):
 assert b[:3]in(b'CFX',b'CWS',b'GFX',b'FWS')
 if b[:3]in(b'CFX',b'CWS'):
  d=zlib.decompressobj();body=d.decompress(b[8:])+d.flush();assert d.eof and not d.unused_data and not d.unconsumed_tail;b=b[:8]+body
 declared=struct.unpack_from('<I',b,4)[0];assert 8<=declared<=len(b);suffix=b[declared:];assert not suffix or b[:3]in(b'CFX',b'GFX');b=b[:declared]
 at=8+(5+(b[8]>>3)*4+7)//8+4;header=b[8:at];tags=[]
 while at<len(b):
  x=struct.unpack_from('<H',b,at)[0];at+=2;k,n=x>>6,x&63
  if n==63:n=struct.unpack_from('<I',b,at)[0];at+=4
  assert at+n<=len(b);tags.append((k,b[at:at+n]));at+=n
  if k==0:assert n==0 and at==len(b);return header,tags,suffix
 raise AssertionError('Missing exact terminal tag')
sh,st,ss=parse(rest[4:]);gh,gt,gs=parse(gfx);oh,ot,os=parse((OLD/'panel_worldmap.gfx').read_bytes());assert not ss and len(gs)==624 and len(os)==1215;assert sh==gh;abc=[v for k,v in st if k==82];assert len(abc)==8 and abc==[v for k,v in gt if k==82]
image_tags=[v for k,v in gt if k==1009];assert len(image_tags)==5
for t in textures:assert sum(t['name'].encode('ascii')in v for v in image_tags)==1
for offset in [20,160,878]:
 mutant=bytearray(raw);mutant[offset]^=1
 try:G.read(mutant)
 except ValueError:pass
 else:raise AssertionError('CRC mutant survived')
report={'kind':'forensic_integrity_only_not_successful_import','redswfSHA256':sha(raw),'redswfBytes':len(raw),'gfxSHA256':sha(gfx),'gfxBytes':len(gfx),'sourceSWFExact':True,'sourceSWFSHA256':sha(rest[4:]),'cr2wVersion':164,'crcAndBoundsPassed':True,'versionAdapter':'Existing graph reader version allowlist extended in memory to164, shared by prior successful and current output. CRC/table/body checks unchanged.','readerSourceSHA256':sha(graph_path.read_bytes()),'chunks':6,'externalImports':0,'externalBuffers':0,'embeddedTextureCount':5,'textures':textures,'generatedListMatchesEmbeddedTextures':True,'gfxTextureReferencesComplete':True,'frameHeaderExact':True,'allEightABCTagsByteExact':True,'compressionAndDeclaredMovieTagBoundsPassed':True,'opaqueGFXSuffix':{'currentBytes':len(gs),'priorSuccessfulBytes':len(os),'currentSHA256':sha(gs),'priorSuccessfulSHA256':sha(os),'semanticallyValidated':False,'note':'In both current and prior successful GFX, declared length equals End-tag boundary; compressed stream contains additional opaque symbol-like bytes.'},'threeInMemoryCRCMutantsRejected':True,'timeoutReceiptStatus':json.loads(next(BASE.glob('*receipt.json')).read_text())['Status'],'deploymentEligible':False,'nativeRuntimeVerified':False,'WindowsOperationsPerformed':False,'claimLimit':'CR2W framing/CRCs and declared GFX movie structure pass and contain the intended bytecode/assets. The GFX suffix beyond its declared movie length remains opaque, also present in the prior successful output. Native process exit, successful import receipt and native runtime behavior remain unverified.'}
(OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));print('REPORT_SHA256',sha((OUT/'report.json').read_bytes()))

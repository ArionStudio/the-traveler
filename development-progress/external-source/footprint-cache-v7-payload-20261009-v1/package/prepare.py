#!/usr/bin/env python3
"""Exact native-v7 two-entry payload trial, based on captured rows and native loader."""
import argparse,hashlib,importlib.util,json,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'footprint-texture-cache-v2-exact-path'
META=HERE.parent/'footprint-cache-v7-metadata-v1'
OBS=Path('/mnt/data/user/agent-state/the-traveler/footprint-cache-v7-metadata-native-20261009-v1/stdout.json')
OBS_SHA=None
EXPECTED={'footerSHA256':'e4ceea4ac9eaf69cb2b117dbb3c547d33b859c8460dfe8d74ff369f6c15fd875','tableSHA256':'768867262da894f7aa70256f6f64729e896809258f2374aaac390ac4c02e1aaa'}
def sha(b):return hashlib.sha256(b).hexdigest()
def module(p,n):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
OLD=module(BASE/'prepare.py','v7_payload_base')
def prepare(out):
 out=Path(out)
 if out.exists():raise ValueError('New output required')
 if OBS.is_symlink() or not 1<=OBS.stat().st_size<=1048576:raise ValueError('Bounded native observation required')
 observed=OBS.read_bytes();r=json.loads(observed)['record']
 if r['bytes']!=31255704789 or r['version']!=7 or any(r[k]!=v for k,v in EXPECTED.items()):raise ValueError('Native metadata pin mismatch')
 rowpins=['0914b5dc140ed4b4fa2ab9c09ce84eae81fd86a3923aa61e42d86d7aa165e568','3f8d25327d0eaa0fbd0dc8b3a2f59820a3a698e32a9974798f47f8b503a9df6c']
 if [e['rowSHA256']for e in r['selected']]!=rowpins:raise ValueError('Exact two native rows required')
 files={n:(HERE/n).read_bytes()for n in ('TextureCachePayload.cs','test-payload.py','test-native.ps1','prepare.py','README.md')}
 files['TextureCacheMetadata.cs']=(META/'TextureCacheMetadata.cs').read_bytes()
 if sha(files['TextureCacheMetadata.cs'])!='c7a544cc0fef76bf01fe3c89b1f65a053f0b2d5c54275abfba65865d0da3867d':raise ValueError('Reviewed metadata source pin')
 for n in ('decode.py','texture_validation.py'):files[n]=(BASE/n).read_bytes()
 decode=files['decode.py'].decode().replace("record.get('state')!='version6_metadata_verified' or record.get('version')!=6","record.get('state')!='version7_native_layout_verified' or record.get('version')!=7 or e.get('compression')!=1")
 if decode==files['decode.py'].decode():raise ValueError('Decode seam mismatch')
 files['decode.py']=decode.encode()
 for side,digest in OLD.ORIGINAL.items():
  p=Path('/mnt/data/user/agent-state/the-traveler/world-route-native-fixtures-20261009-v1/observed-footprint-payloads')/('world_bob_startup.bundle-human_footprint_shoe_'+side+'_mud.xbm');raw=p.read_bytes()
  if sha(raw)!=digest or len(raw)!=1354:raise ValueError('Native resident input pin')
  files['inputs/human_footprint_shoe_'+side+'_mud.xbm']=raw
 files['native-metadata.json']=observed
 files['native-layout-evidence.json']=(HERE/'native-layout-evidence.json').read_bytes()
 for n in ('loader.txt','cook-load.txt','extract.txt'):files['native-disassembly/'+n]=Path('/tmp/witcher-audit/texture-cache-native-layout-v1',n).read_bytes()
 files['synthetic-v7.cache']=module(HERE/'test-payload.py','v7_payload_fixture').fixture()
 op=uuid.uuid4().hex;root='C:/WitcherMod/verification/footprint-v7-payload-'+op
 script=OLD.SCRIPT.replace('@ROOT@',root).replace('@CONTENT@',OLD.CONTENT).replace('@OP@',op).replace('@READER_SHA@',sha(files['TextureCachePayload.cs']))
 script=script.replace('TextureCacheReader.cs','TextureCachePayload.cs')
 script=script.replace("Add-Type -Path ($root+'/TextureCachePayload.cs');Deadline", "if((Hash ($root+'/TextureCacheMetadata.cs') 65536) -cne '"+sha(files['TextureCacheMetadata.cs'])+"'){throw 'Pinned metadata reader required'}\nAdd-Type -Path @(($root+'/TextureCacheMetadata.cs'),($root+'/TextureCachePayload.cs'));Deadline")
 call="[TravelerV7PayloadReader]::Read($paths[$index],$deadline,$remaining,31255704789,'"+EXPECTED['footerSHA256']+"','"+EXPECTED['tableSHA256']+"','"+rowpins[0]+"','"+rowpins[1]+"')"
 script=script.replace('[TravelerTextureCacheReader]::Read($paths[$index],$deadline,$remaining)',call)
 script=script.replace("$paths=@(CachePaths);", "$item=Get-Item -LiteralPath (CachePaths) -Force;Deadline;if($item.Length -ne 31255704789 -or $item.LastWriteTimeUtc -ne [DateTimeOffset]::Parse('"+r['modifiedUtc']+"').UtcDateTime){throw 'Exact native cache identity required'}\n$paths=@(CachePaths);")
 # Second source pin alongside final existing reader pin, before publication.
 marker='$outputIterator='
 script=script.replace(marker,"if((Hash ($root+'/TextureCacheMetadata.cs') 65536) -cne '"+sha(files['TextureCacheMetadata.cs'])+"'){throw 'Metadata source changed'}\n"+marker)
 files['read-cache.ps1']=script.encode()
 plan={'schemaVersion':1,'operationId':op,'root':root,'sourceCache':OLD.CONTENT+'/texture.cache','sourceObservationSHA256':sha(observed),'expectedBytes':r['bytes'],'expectedModifiedUtc':r['modifiedUtc'],**EXPECTED,'rowSHA256':rowpins,'readerSHA256':sha(files['TextureCachePayload.cs']),'metadataReaderSHA256':sha(files['TextureCacheMetadata.cs']),'limits':{'seconds':180,'nativeBytesRead':134217728,'payloadBytes':65536,'selectedEntries':2,'parts':8},'nativeCommand':'powershell.exe -NoProfile -ExecutionPolicy Bypass -File '+root+'/read-cache.ps1 -NotAfterUtc <fresh UTC cutoff>','nativeFixtureCommand':'powershell.exe -NoProfile -ExecutionPolicy Bypass -File '+root+'/test-native.ps1 -Root '+root+' -TestRoot <new owned fixture dir>','version7LayoutGrounding':'matched native editor loader: count ushort at36; compression byte38=1 zlib; first mipIndex and relative offsets; exact captured name/start/ordinal/row/table/footer pins','nativeTextureParserVerified':False,'nativeCookVerified':False,'nativeRenderVerified':False,'originalUpperMipAuthorshipVerified':False,'footerChecksumVerified':False,'cacheSnapshotAtomic':False,'WindowsOperationsPerformed':False}
 files['plan.json']=(json.dumps(plan,indent=2)+'\n').encode();out.mkdir(parents=True)
 for n,b in files.items():(out/n).parent.mkdir(parents=True,exist_ok=True);(out/n).write_bytes(b)
 (out/'sha256-manifest.json').write_text(json.dumps({n:sha(b)for n,b in files.items()},indent=2)+'\n')
 return plan
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);print(json.dumps(prepare(p.parse_args().output),indent=2))

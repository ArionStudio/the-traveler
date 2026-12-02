#!/usr/bin/env python3
"""Prepare exact-cache diagnostic metadata reads, without enabling a v7 decoder."""
import argparse,hashlib,importlib.util,json,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'footprint-texture-cache-v2-exact-path'
PRIMARY=Path('/tmp/witcher-audit/texture-cache-v7-primary-v1')
NATIVE=Path('/mnt/data/user/agent-state/the-traveler/footprint-cache-native-20261009-v2/read-stdout.json')
FOOTER='e4ceea4ac9eaf69cb2b117dbb3c547d33b859c8460dfe8d74ff369f6c15fd875'
BYTES=31255704789
CONTENT='C:/Program Files (x86)/Steam/steamapps/common/The Witcher 3/content/content0'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def module(path,name):
 sp=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m
OLD=module(BASE/'prepare.py','v6_prep_metadata_reuse')
SUFFIX=r'''
Deadline;NoReparse $root;NoReparse $content
$path=CachePaths
$item=Get-Item -LiteralPath $path -Force;Deadline
if($item.Length -ne 31255704789 -or $item.LastWriteTimeUtc -ne [DateTimeOffset]::Parse('@MTIME@').UtcDateTime){throw 'Exact previously observed cache metadata required'}
if((Hash ($root+'/TextureCacheMetadata.cs') 65536) -cne '@READER_SHA@'){throw 'Pinned metadata observer required'}
Add-Type -Path ($root+'/TextureCacheMetadata.cs');Deadline
NewJSON ($root+'/started.json') ([pscustomobject]@{schemaVersion=1;operationId='@OP@';kind='exact_footprint_v7_metadata_diagnostic';createdUtc=[DateTime]::UtcNow.ToString('o');stockWritten=$false;payloadExtracted=$false;replayAllowed=$false})
$read=[TravelerCacheMetadataReader]::Observe($path,$deadline,134217728,31255704789,'@FOOTER@')
$after=CachePaths;$item=Get-Item -LiteralPath $after -Force;Deadline
if($after -cne $path -or $item.Length -ne $read.bytes -or $item.LastWriteTimeUtc.ToString('o') -cne $read.modifiedUtc){throw 'Cache path metadata changed'}
if((Hash ($root+'/TextureCacheMetadata.cs') 65536) -cne '@READER_SHA@'){throw 'Metadata observer changed'}
$result=[pscustomobject]@{schemaVersion=1;operationId='@OP@';kind='exact_footprint_v7_metadata_diagnostic';readerSHA256='@READER_SHA@';record=$read;stockWritten=$false;gameHookInstalled=$false;payloadExtracted=$false;version7DecoderVerified=$false;originalUpperMipContentVerified=$false;nativeTextureParserVerified=$false;nativeCookVerified=$false;nativeRenderVerified=$false;replayAllowed=$false;createdUtc=[DateTime]::UtcNow.ToString('o')}
NewJSON ($root+'/receipt.json') $result;$result|ConvertTo-Json -Depth 12
'''
def prepare(output):
 output=Path(output)
 if output.exists():raise ValueError('New private output required')
 if NATIVE.is_symlink() or not NATIVE.is_file() or not 1<=NATIVE.stat().st_size<=1048576:raise ValueError('Bounded native observation required')
 observed=NATIVE.read_bytes();j=json.loads(observed);rows=j['records']
 if len(rows)!=1 or j['selectedEntries']!=0 or j['selectedPayloadBytes']!=0:raise ValueError('Exact prior unsupported cache observation required')
 record=rows[0]
 if (record['footerSHA256']!=FOOTER or record['bytes']!=BYTES or record['version']!=7 or record['bytesRead']!=64 or record['reason']!='unverified_cache_version'):raise ValueError('Native footer/size version pin mismatch')
 provenance=json.loads((PRIMARY/'provenance.json').read_text());files={}
 for item in provenance:
  path=PRIMARY/Path(item['path']).name;raw=path.read_bytes()
  if sha(raw)!=item['sha256'] or len(raw)!=item['bytes']:raise ValueError('Primary source pin changed')
  files['primary/'+path.name]=raw
 files['primary/provenance.json']=(PRIMARY/'provenance.json').read_bytes()
 files['native-cache-observation.json']=observed
 for name in ('TextureCacheMetadata.cs','test-metadata.py','test-native.ps1','test-prepare.py','prepare.py','README.md'):files[name]=(HERE/name).read_bytes()
 op=uuid.uuid4().hex;root='C:/WitcherMod/verification/footprint-cache-metadata-'+op
 prefix=OLD.SCRIPT[:OLD.SCRIPT.index('Deadline;NoReparse $root;NoReparse $content')]
 script=prefix+SUFFIX
 replacements={'@ROOT@':root,'@CONTENT@':CONTENT,'@OP@':op,'@READER_SHA@':sha(files['TextureCacheMetadata.cs']),'@FOOTER@':FOOTER,'@MTIME@':record['modifiedUtc']}
 for key,value in replacements.items():script=script.replace(key,value)
 if '@' in script.replace('@{',''):raise ValueError('Unexpected unresolved template token')
 files['observe-metadata.ps1']=script.encode()
 fixture=module(HERE/'test-metadata.py','metadata_fixture_prepare').fixture(True);files['synthetic-v7.cache']=fixture
 plan={'schemaVersion':1,'operationId':op,'root':root,'sourceCache':CONTENT+'/texture.cache','expectedBytes':BYTES,'expectedFooterSHA256':FOOTER,'expectedModifiedUtc':record['modifiedUtc'],'sourceNativeObservationSHA256':sha(observed),'readerSHA256':sha(files['TextureCacheMetadata.cs']),'kind':'diagnostic_old_layout_hypothesis','limits':{'seconds':180,'nativeBytesRead':134217728,'metadataBytes':67108864,'readBlockBytes':32768,'selectedKeys':2,'rawPageHeadersBytes':18,'compressedPayloadBytes':0},'primary':provenance,'hypothesis':'52-byte rows plus32-bit mip metadata checked against exact actual v7 footer/data boundary; raw competing start/end conventions retained, not selected','nativeCommand':'powershell.exe -NoProfile -ExecutionPolicy Bypass -File '+root+'/observe-metadata.ps1 -NotAfterUtc <fresh UTC cutoff>','nativeFixtureCommand':'powershell.exe -NoProfile -ExecutionPolicy Bypass -File '+root+'/test-native.ps1 -Reader '+root+'/TextureCacheMetadata.cs -ExpectedSHA256 '+sha(files['TextureCacheMetadata.cs'])+' -Fixture '+root+'/synthetic-v7.cache -TestRoot <new owned fixture root>','payloadExtracted':False,'version7DecoderVerified':False,'nativeTextureParserVerified':False,'nativeCookVerified':False,'nativeRenderVerified':False,'WindowsOperationsPerformed':False,'inheritedPowerShellHelpers':'exact prefix of approved v2 exact-path preparer; no tool invocation/output pipes'}
 files['plan.json']=(json.dumps(plan,indent=2)+'\n').encode()
 output.mkdir(parents=True)
 for name,raw in files.items():(output/name).parent.mkdir(parents=True,exist_ok=True);(output/name).write_bytes(raw)
 (output/'sha256-manifest.json').write_text(json.dumps({name:sha(raw)for name,raw in files.items()},indent=2)+'\n')
 return plan
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);print(json.dumps(prepare(p.parse_args().output),indent=2))

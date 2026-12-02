from pathlib import Path
import json,hashlib,sys
sys.path.insert(0,str(Path(__file__).resolve().parent));import trace as T
R=Path(__file__).resolve().parent
checks={0x2d2b96c:'488d1555619e02',0x2d2ba25:'e8f613c6ff',0x2d2ba2e:'0fb645678805d89a6306',0x2d8c686:'81e9868000007409',0x2d8c697:'b0033a05718e5d06',0x2a8da2c:'418d40d3a8fd743c',0x2a8da3f:'4180f83d7412',0x298ceaa:'41b80a000000'}
assert T.b[T.off(0x5711ac8):T.off(0x5711ac8)+17]==b'useGpuByVendorId\0'
for rva,expected in checks.items():raw=bytes.fromhex(expected);assert T.b[T.off(rva):T.off(rva)+len(raw)]==raw
T.disasm('adapter-selection',0x2d8c410,0x2d8ca2e)
report={'executable':str(T.EXE),'executableSHA256':hashlib.sha256(T.b).hexdigest(),'executableBytes':len(T.b),'exactArgument':'-useGpuByVendorId=3','supportedInExactWccBinary':True,'meaning':'Internal Intel vendor preference3, not physical adapter ordinal or rawPCI vendor ID.','keyLiteralRVA':'0x5711ac8','rendererInitRVA':'0x2d2b8d0','decimalReaderRVA':'0x298ce20','vendorPreferenceWriteRVA':'0x2d2ba32','vendorPreferenceByteRVA':'0x9365510','intelVendorMappingRVA':'0x2d8c686','intelEnum3RVA':'0x2d8c697','dashPrefixRVA':'0x2a8da2c','equalsSeparatorRVA':'0x2a8da3f','staticByteChecks':len(checks),'wccOverrideRuntimeVerified':False,'wccSuccessfulImportVerified':False,'windowsCalls':False,'limits':['The selector is present in WCC renderer initialization; an import that does not initialize this renderer path may not consume it.','Editor runtime success does not establish WCC runtime selection or successful process exit.','Require a fresh isolated receipt with normal exited0, pinned source and unchanged protected files.'],'artifactsSHA256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in R.glob('*.asm')}}
(R/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':hashlib.sha256((R/'report.json').read_bytes()).hexdigest(),'argument':report['exactArgument'],'staticByteChecks':len(checks)}))

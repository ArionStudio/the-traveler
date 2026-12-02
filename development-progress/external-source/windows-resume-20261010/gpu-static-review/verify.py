"""Read-only exact-editor proof of the process-local Intel vendor selector."""
from pathlib import Path
import hashlib,json,struct,sys
sys.path.insert(0,str(Path(__file__).resolve().parent));import trace as T
R=Path(__file__).resolve().parent
assert len(T.b)==198202320
assert T.b[T.off(0x7bc4788):T.off(0x7bc4788)+17]==b'useGpuByVendorId\0'
def byte_at(rva,expected):assert T.b[T.off(rva):T.off(rva)+len(expected)]==bytes.fromhex(expected.hex())
byte_at(0x40b86bc,bytes.fromhex('488d15c5c0b003'))
byte_at(0x40b8775,bytes.fromhex('e8d64293ff'))
byte_at(0x40b877e,bytes.fromhex('0fb64567880509a51308'))
byte_at(0x410b4b6,bytes.fromhex('81e9868000007409'))
byte_at(0x410b4c7,bytes.fromhex('b0033a05c2770e08'))
byte_at(0x3b4b09c,bytes.fromhex('418d40d3a8fd743c'))
byte_at(0x3b4b0af,bytes.fromhex('4180f83d7412'))
byte_at(0x39ecada,bytes.fromhex('41b80a000000'))
regions={'vendor-option-parser':(0x40b8620,0x40b879a),'adapter-selection':(0x410b240,0x410b80e),'command-tokenize':(0x3b4aff0,0x3b4b424),'numeric-reader':(0x39eca50,0x39ecb10),'commandline-getter':(0x3aa41e0,0x3aa4206)}
for name,(a,z) in regions.items():T.disasm(name,a,z)
report={'schemaVersion':1,'executable':str(T.EXE),'executableSHA256':hashlib.sha256(T.b).hexdigest(),'executableBytes':len(T.b),'readOnlyStaticAnalysis':True,'windowsCalls':False,'exactArgument':'-useGpuByVendorId=3','argumentScope':'Command-line argument on copied editor.exe process only; no file, registry, global GPU preference or driver change.','meaning':'Prefer the internal Intel vendor enum3. This is not adapter ordinal0 and not raw PCI vendor ID8086.','proof':{'literalRVA':'0x7bc4788','rendererInitRVA':'0x40b8620','keyLookupRVA':'0x40b86bc','numericReaderRVA':'0x39eca50','decimalBaseRVA':'0x39ecada','preferenceWriteRVA':'0x40b8782','preferenceByteRVA':'0xc1f2c91','commandDashPrefixRVA':'0x3b4b09c','commandEqualsSeparatorRVA':'0x3b4b0af','intelPciVendorMappingRVA':'0x410b4b6','intelEnum3RVA':'0x410b4c7','vendorCompareRVA':'0x410b4c9','adapterSelectionRVA':'0x410b240','hardwareReplacementGateRVA':'0x410b5ec','softwareFallbackOnlyWithoutHardwareRVA':'0x410b713'},'selection':'For D3D12-capable nonsftware candidates, retain first hardware candidate unless a later candidate matches requested vendor. Matching Intel replaces a prior nonmatching adapter; a later nonmatching adapter cannot replace selected Intel. Software fallback is used only when no hardware candidate was selected. Multiple matching Intel adapters are not individually addressed by this knob.','observedEnumeration':'Existing editor log lists Intel(R) UHD Graphics as adapter0 and two Microsoft Basic Render Driver entries, one software. This is runtime evidence of enumeration only, not proof that the new argument has been applied.','nativeOverrideVerified':False,'verificationTarget':"Fresh copied-runtime log must say GpuApi:  Using adapter 'Intel(R) UHD Graphics'. Existing graphics and UI behavior still require native checks.",'noOrdinalOverrideClaim':True,'artifactSHA256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in R.glob('*.asm')}}
report['selection']=report['selection'].replace('nonsftware','nonsoftware')
(R/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'argument':report['exactArgument'],'reportSHA256':hashlib.sha256((R/'report.json').read_bytes()).hexdigest(),'staticByteChecks':8,'nativeOverrideVerified':False}))

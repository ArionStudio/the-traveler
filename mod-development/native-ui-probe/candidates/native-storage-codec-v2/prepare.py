#!/usr/bin/env python3
"""New private copies only; replace three pinned58 files, add read-only probe."""
from pathlib import Path
import hashlib,json,argparse
HERE=Path(__file__).resolve().parent
BASE=Path('/tmp/witcher-audit/branch-plans58-snapshot-native-20261009-v1/source')
EXPECTED={'planner_checkpoint_library.ws':'be0e1fbeb83899991c14e38551943d9643233e24b6c2f0d6484e19ae7fb021a9','planner_settings_presets.ws':'66df953b9a4b53cf96f8902b90827cba4c3cca607bbcc5c843666ad36e580d2e','planner_branch_plans.ws':'c24573da49c99d9054f7a7d308ea9db6bcd257fe84ac6a66f857263ffb7657ab'}
def digest(b):return hashlib.sha256(b).hexdigest()
def functions(source,start,end):return source[source.index('function '+start+'('):source.index('function '+end+'(')]
def build_library(source):
 old=functions(source,'TravelerLibraryStorageEncode','TravelerLibraryHead')
 result=source.replace(old,(HERE/'storage-functions.ws.inc').read_text())
 old='bytes += StrLen(TravelerLibraryStorageEncode(TravelerLibraryRecordPack(records[i])));'
 assert result.count(old)==1
 result=result.replace(old,'if (!TravelerLibraryStorageSupported(TravelerLibraryRecordPack(records[i]))) return "unsupported_storage_control";\n        '+old)
 old='"|disk_durability=unverified|byte_identity=unverified"'
 assert result.count(old)==1
 result=result.replace(old,'"|reason=" + reason + "|disk_durability=unverified|byte_identity=unverified"')
 return result
def build_presets(source):
 old='if (!TravelerPresetRecordValid(records[i])) return "invalid_preset";';assert source.count(old)==1
 return source.replace(old,old+'\n        if (!TravelerLibraryStorageSupported(TravelerPresetPack(records[i]))) return "unsupported_storage_control";')
def build_plans(source):
 old='if (!TravelerBranchPlansParse(payload, check)) return "invalid_plan_payload";';assert source.count(old)==1
 return source.replace(old,old+'\n    if (!TravelerLibraryStorageSupported(payload)) return "unsupported_storage_control";')
def build_snapshot(source):
 result=source.replace('checkpoint-snapshot-v1','checkpoint-snapshot-v2')
 old='if (StrLen(fields[i]) > 4096) reason = "field_bound";'
 assert result.count(old)==1
 return result.replace(old,old+' if (!TravelerLibraryStorageSupported(fields[i])) reason = "unsupported_storage_control"; if (StrLen(TravelerLibraryPack(fields[i])) > 4096) reason = "encoded_field_bound";')
def prepare(destination):
 destination.mkdir(parents=True,exist_ok=False);pins={}
 for name,builder in [('planner_checkpoint_library.ws',build_library),('planner_settings_presets.ws',build_presets),('planner_branch_plans.ws',build_plans)]:
  path=BASE/name;raw=path.read_bytes();assert digest(raw)==EXPECTED[name],('Changed baseline',name);source=raw.decode('utf-8-sig');out=builder(source).encode();(destination/name).write_bytes(out)
  pins[name]={'beforeSHA256':digest(raw),'afterSHA256':digest(out),'encoding':'utf8_no_bom'}
 raw=(BASE/'traveler_checkpoint_snapshot.ws').read_bytes();assert digest(raw)=='644caedb152cbeb35242995dbec9369f691228cf19bc7bc6164e05ec9ca7cca9';out=build_snapshot(raw.decode('utf-8-sig')).encode();(destination/'traveler_checkpoint_snapshot.ws').write_bytes(out);pins['traveler_checkpoint_snapshot.ws']={'beforeSHA256':digest(raw),'afterSHA256':digest(out),'encoding':'utf8_no_bom'}
 for name in ['traveler_registry_status.ws']:
  raw=(HERE/name).read_bytes();(destination/name).write_bytes(raw);pins[name]={'afterSHA256':digest(raw),'encoding':'utf8_no_bom'}
 (destination/'source-deltas.json').write_text(json.dumps({'schemaVersion':1,'baseline':str(BASE),'sources':pins,'nativeCompiled':False,'runtimeVerified':False,'unsupportedOtherControlCharacters':'rejected before all three bank writes; StrCmp literal boundary requires native probe'},indent=2)+'\n')
 return pins
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();print(json.dumps(prepare(a.output),indent=2))

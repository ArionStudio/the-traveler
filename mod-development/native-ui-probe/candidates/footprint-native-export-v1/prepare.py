#!/usr/bin/env python3
"""Fresh isolated physical-depot native resource export, never cook/install."""
from pathlib import Path
import importlib.util,json,hashlib,argparse
HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'footprint-cache-resource-v1/prepare-cook.py'
def module(p):
 s=importlib.util.spec_from_file_location('owned_cook_export_prepare',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
B=module(BASE)
def sha(b):return hashlib.sha256(b).hexdigest()
def prepare(out):
 old=B.SUFFIX
 command="$toolArguments='cook -platform=pc -file='+$file+' -outdir='+$output+'/ -agreetoterms -noninteractivecrash -uncookDir '+$g0+'/depot/ -workspaceDir '+$root+'/workspace/'"
 new="$toolArguments='export -depot='+$root+'/workspace/ -file='+$file+' -out='+$output+'/'+$Stage+'.dds -agreetoterms -noninteractivecrash -uncookDir '+$g0+'/depot/ -workspaceDir '+$root+'/workspace/'"
 assert old.count(command)==1
 suffix=old.replace(command,new).replace('cook-resident-footprint-','export-resident-footprint-').replace('uncooked_footprint_native_parser_cook_trial','uncooked_footprint_physical_depot_export_trial').replace('footprint_native_cook_output_observation','footprint_native_export_output_observation').replace('No native cook output','No native export output')
 B.SUFFIX=suffix
 try:plan=B.prepare(out)
 finally:B.SUFFIX=old
 # Existing reviewed per-stage guards and output receipts remain unchanged;
 # exit/output does not itself authorize parser/cook/render acceptance.
 p=Path(out);plan.update(kind='physical_depot_resource_export_trial',toolMode='export',sourceLookup='explicit physical depot, not implicit cooker lookup',nativeCookAttempted=False,nativeParserAcceptanceVerified=False,usageGrounding={'binary':'/tmp/witcher-redkit-isolated/wcc_lite.exe','sha256':B.EXE_PIN,'usageWindowByteOffset':80338500,'usage':'export -depot=<local|absolutepath> -file=<relativepath> -out=<absoluteoutputpath>','officialVirtualDepotDocumentation':'https://cdprojektred.atlassian.net/wiki/spaces/W3REDkit/pages/39190599/Virtual+depot+and+source+control'})
 (p/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
 for n in ['prepare.py','validate-dds.py','test-export.py']:(p/n).write_bytes((HERE/n).read_bytes())
 pins={str(f.relative_to(p)):sha(f.read_bytes())for f in p.rglob('*')if f.is_file()and f.name!='sha256-manifest.json'};(p/'sha256-manifest.json').write_text(json.dumps(pins,indent=2)+'\n');return plan
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);print(json.dumps(prepare(p.parse_args().output),indent=2))

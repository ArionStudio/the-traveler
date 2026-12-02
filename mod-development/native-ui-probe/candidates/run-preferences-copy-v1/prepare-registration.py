#!/usr/bin/env python3
"""Stage complete hidden native config registration for the captured run preference snapshots.

No runtime/profile writes. Caller supplies actual observed discovery layout,
then uses a guarded new-file/expected-list deployment into its owned runtime.
"""
from pathlib import Path
import argparse,configparser,hashlib,importlib.util,json,os,xml.etree.ElementTree as ET
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
TEMPLATES=HERE/'config/bin/config'
GROUP='the_traveler_run_copies';NAME=GROUP+'.xml'
DEFAULTS={'head':'1:0:0:0','ready0':'1:0:0:0','ready1':'unused',**{f'bank{bank}_{i}':'unused'for bank in range(2)for i in range(32)}}
def validate_templates():
    ini=configparser.ConfigParser(interpolation=None);ini.optionxform=str
    ini.read(TEMPLATES/'base'/f'{GROUP}.ini',encoding='utf-8')
    if ini.sections()!=[GROUP]or dict(ini[GROUP])!={k:('"'+v+'"' if k in ('head','ready0') else v) for k,v in DEFAULTS.items()}:raise ValueError('Exact67-key two-bank defaults required')
    xml=ET.parse(TEMPLATES/'r4game/user_config_matrix/pc'/NAME).getroot();groups=xml.findall('Group')
    if xml.tag!='UserConfig'or len(groups)!=1 or groups[0].get('id')!=GROUP or len(groups[0].findall('VisibleVars'))!=1 or list(groups[0].find('VisibleVars')):raise ValueError('Hidden exact registry group required')
    return dict(group=GROUP,fields={k:dict(default=v)for k,v in DEFAULTS.items()})
def stage(out,*,dx11=None,dx12=None,directory_observation=None,directory_listing_complete=False):
    schema=validate_templates();out=Path(out)
    if out.exists()or out.is_symlink():raise ValueError('New staging directory required')
    spec=importlib.util.spec_from_file_location('library_native_registration',ROOT/'prepare-shared-preferences-registration.py');native=importlib.util.module_from_spec(spec);spec.loader.exec_module(native)
    native.NAME=NAME
    if directory_observation is not None:
        if dx11 is not None or dx12 is not None:raise ValueError('Choose one observed registration mode')
        discovery=native.directory_discovery(directory_observation,listing_complete=directory_listing_complete);lists={}
    else:
        if directory_listing_complete:raise ValueError('Actual directory observation required')
        lists={name:native.append_registration(value)for name,value in [('dx11filelist.txt',dx11),('dx12filelist.txt',dx12)]};discovery=dict(mode='observed_filelists',nativeAutomaticXMLDiscoveryVerified=False)
    files={str(p.relative_to(TEMPLATES)):p.read_bytes()for p in [TEMPLATES/'base'/f'{GROUP}.ini',TEMPLATES/'r4game/user_config_matrix/pc'/NAME]}
    files.update({'r4game/user_config_matrix/pc/'+k:v for k,v in lists.items()})
    result=dict(schemaVersion=1,sourceToken='run-copy-registration-v1',phase='staged',group=GROUP,fields=67,registryRecordsBound=32,decodedPayloadBound=131072,registryBanks=2,discovery=discovery,files=[],nativeSaveBytesWritten=False,originalSaveMembershipWritten=False,registryColdDurabilityVerified=False,nativeGroupRegistered=False,nativeEffectiveConfigRootVerified=False,profileFilesWritten=False,coldRestartRequired=True)
    out.mkdir(parents=True)
    for relative,data in files.items():
        target=out/'bin/config'/relative;target.parent.mkdir(parents=True,exist_ok=True)
        with target.open('xb')as f:f.write(data);f.flush();os.fsync(f.fileno())
        row=dict(path='bin/config/'+relative,sha256=hashlib.sha256(data).hexdigest(),bytes=len(data))
        if relative.endswith('dx11filelist.txt'):row['beforeSHA256']=hashlib.sha256(dx11).hexdigest()
        if relative.endswith('dx12filelist.txt'):row['beforeSHA256']=hashlib.sha256(dx12).hexdigest()
        result['files'].append(row)
    with(out/'registration.json').open('x')as f:json.dump(result,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--directory',type=Path,required=True);p.add_argument('--dx11-observed',type=Path);p.add_argument('--dx12-observed',type=Path);p.add_argument('--directory-observation',type=Path);p.add_argument('--directory-listing-complete',action='store_true');a=p.parse_args()
    spec=importlib.util.spec_from_file_location('library_read_observation',ROOT/'prepare-shared-preferences-registration.py');native=importlib.util.module_from_spec(spec);spec.loader.exec_module(native)
    if a.directory_observation:
        if a.dx11_observed or a.dx12_observed:p.error('Choose one observed discovery mode')
        kwargs=dict(directory_observation=native.read_list(a.directory_observation),directory_listing_complete=a.directory_listing_complete)
    else:
        if not a.dx11_observed or not a.dx12_observed:p.error('Exact observed dx11/dx12 lists or observed directory required')
        kwargs=dict(dx11=native.read_list(a.dx11_observed),dx12=native.read_list(a.dx12_observed))
    print(json.dumps(stage(a.directory,**kwargs),indent=2))
if __name__=='__main__':main()

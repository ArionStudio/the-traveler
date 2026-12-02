#!/usr/bin/env python3
"""Stage scoped native config registration from observed native loader layout.

Local files only. Caller must prove the native effective config root, then install
into its owned copied runtime while REDkit is closed. Does not change a profile,
merge user.settings, launch, or certify discovery/restart durability. Base defaults
are loaded by native configuration; no script initializer overwrites user choices.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import xml.etree.ElementTree as ET
import configparser

ROOT=Path(__file__).resolve().parent
TEMPLATES=ROOT/'config/shared-preferences/bin/config'
NAME='the_traveler_shared.xml'
LIMIT=65536


def digest(data):return hashlib.sha256(data).hexdigest()


def append_registration(data):
    if not isinstance(data,bytes) or len(data)>LIMIT:raise ValueError('Bounded observed native file list required')
    try:text=data.decode('utf-8-sig')
    except UnicodeError as error:raise ValueError('UTF8 native file list required')from error
    # Preserve original bytes: no whitespace/newline/BOM normalization, sorting,
    # deletion of another mod, or ambiguity about duplicate registrations.
    entries=[v.strip()for v in text.split(';') if v.strip()]
    for entry in entries:
        if not entry.endswith('.xml')or any(c in entry for c in '/\\:*?"<>|')or any(ord(c)<32 for c in entry):
            raise ValueError('Unambiguous XML basenames required')
    matches=[v for v in entries if v.casefold()==NAME.casefold()]
    if len(matches)>1:raise ValueError('Duplicate owned XML registration')
    if matches:
        if matches[0]!=NAME:raise ValueError('Owned XML registration spelling differs')
        return data
    # Existing lists often end with ';' or a newline; never join a filename to an
    # unterminated final filename. Typed bytes keep every earlier registration.
    suffix=(''if text.rstrip().endswith(';')or not entries else ';')+NAME+';'
    result=data+suffix.encode()
    if len(result)>LIMIT:raise ValueError('Registered file list exceeds bound')
    return result


def validate_templates():
    schema=json.loads((ROOT/'source/planner-shared-settings-schema.json').read_text())
    ini=configparser.ConfigParser(interpolation=None);ini.optionxform=str
    ini.read(TEMPLATES/'base/the_traveler_shared.ini',encoding='utf-8')
    if ini.sections()!=[schema['group']]or dict(ini[schema['group']])!={k:v['default']for k,v in schema['fields'].items()}:
        raise ValueError('Defaults do not match closed shared-preference schema')
    xml=ET.parse(TEMPLATES/'r4game/user_config_matrix/pc'/NAME).getroot()
    groups=xml.findall('Group')
    if xml.tag!='UserConfig'or len(groups)!=1 or groups[0].get('id')!=schema['group']or len(groups[0].findall('VisibleVars'))!=1 or list(groups[0].find('VisibleVars')):
        raise ValueError('Storage-only exact native group required')
    return schema


def directory_discovery(data, *, listing_complete):
    """Validate observed locations; actual wildcard/XML loader remains unproved."""
    if listing_complete is not True or not isinstance(data,bytes) or len(data)>128*1024:
        raise ValueError('Explicit bounded complete native directory observation required')
    observation=json.loads(data)
    if not isinstance(observation,dict):raise ValueError('Native discovery object required')
    official='C:/Program Files (x86)/Steam/steamapps/common/The Witcher 3 REDkit/bin/config'
    names=observation.get('names');configs=observation.get('configs')
    if not isinstance(names,list) or not 1<=len(names)<=1024 or not isinstance(configs,list) or not 1<=len(configs)<=16:
        raise ValueError('Bounded native config discovery rows required')
    paths=[];seen=set()
    for row in names:
        path=row.get('FullName','').replace('\\','/') if isinstance(row,dict) else ''
        if not path.startswith(official+'/') or '..'in path.split('/') or len(path)>1024 or path.casefold()in seen:
            raise ValueError('Exact unique official config observations required')
        paths.append(path);seen.add(path.casefold())
    pc=official+'/r4game/user_config_matrix/pc/'
    if any(path.casefold()in[(pc+'dx11filelist.txt').casefold(),(pc+'dx12filelist.txt').casefold()]for path in paths):
        raise ValueError('Observed filelists require filelist registration mode')
    for filename in ['hidden.xml','gameplay.xml','input.xml','localization.xml']:
        if pc+filename not in paths:raise ValueError('Missing observed native pc matrix XML')
    ini_path=official+'/r4game/ingameconfig.ini'
    matches=[row for row in configs if isinstance(row,dict)and row.get('path','').replace('\\','/')==ini_path]
    if ini_path not in paths or len(matches)!=1:raise ValueError('Exact native matrix path configuration required')
    content=matches[0].get('content')
    if not isinstance(content,str)or len(content)>LIMIT:raise ValueError('Bounded matrix path configuration required')
    ini=configparser.ConfigParser(interpolation=None);ini.read_string(content.lstrip('\ufeff'))
    matrix=ini.get('InGameConfig','MatrixPath',fallback='').strip('"').replace('\\','/')
    if matrix!='r4game/user_config_matrix/':raise ValueError('Observed native matrix path differs')
    return dict(mode='observed_directory_candidate',observationSHA256=digest(data),
        completeListingDeclared=True,observedFiles=len(paths),matrixPath=matrix,
        nativeAutomaticXMLDiscoveryVerified=False,filelistsCreated=False)


def stage(directory,*,dx11=None,dx12=None,directory_observation=None,directory_listing_complete=False):
    schema=validate_templates();directory=Path(directory)
    if directory.exists()or directory.is_symlink():raise ValueError('New staging directory required; no overwrite')
    if directory_observation is not None:
        if dx11 is not None or dx12 is not None:raise ValueError('Choose one observed registration mode')
        discovery=directory_discovery(directory_observation,listing_complete=directory_listing_complete)
        lists={}
    else:
        if directory_listing_complete:raise ValueError('Directory completeness needs the actual observation')
        lists={name:append_registration(value)for name,value in [('dx11filelist.txt',dx11),('dx12filelist.txt',dx12)]}
        discovery=dict(mode='observed_filelists',nativeAutomaticXMLDiscoveryVerified=False,filelistsCreated=False)
    templates={str(p.relative_to(TEMPLATES)):p.read_bytes()for p in [TEMPLATES/'base/the_traveler_shared.ini',TEMPLATES/'r4game/user_config_matrix/pc'/NAME]}
    directory.mkdir(parents=True)
    outputs={**templates,**{'r4game/user_config_matrix/pc/'+n:v for n,v in lists.items()}}
    rows=[]
    for relative,data in outputs.items():
        target=directory/'bin/config'/relative;target.parent.mkdir(parents=True,exist_ok=True)
        with target.open('xb')as f:f.write(data);f.flush();os.fsync(f.fileno())
        rows.append(dict(path='bin/config/'+relative,sha256=digest(data),bytes=len(data)))
    result=dict(schemaVersion=1,group=schema['group'],fields=len(schema['fields']),phase='staged',
        files=rows,discovery=discovery,
        fileListBeforeSHA256={}if not lists else {'dx11':digest(dx11),'dx12':digest(dx12)},
        fileListAfterSHA256={}if not lists else {'dx11':digest(lists['dx11filelist.txt']),'dx12':digest(lists['dx12filelist.txt'])},
        nativeEffectiveConfigRootVerified=False,nativeGroupRegistered=False,nativeDurabilityVerified=False,
        profileFilesWritten=False,checkpointFilesWritten=False,mainMenuImplemented=False,
        coldRestartRequired=True,installationPolicy='owned copied runtime only; new-file CAS and observed discovery hash required'if not lists else 'owned copied runtime only; preserve observed filelists with compare-and-set')
    with(directory/'registration.json').open('x')as f:json.dump(result,f,indent=2);f.flush();os.fsync(f.fileno())
    return result


def read_list(path):
    path=Path(path)
    if path.is_symlink()or path.stat().st_size>LIMIT:raise ValueError('Bounded regular observed file list required')
    data=path.read_bytes()
    if len(data)>LIMIT:raise ValueError('Observed file list grew past bound')
    return data


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--directory',type=Path,required=True)
    p.add_argument('--dx11-observed',type=Path);p.add_argument('--dx12-observed',type=Path)
    p.add_argument('--directory-observation',type=Path);p.add_argument('--directory-listing-complete',action='store_true')
    a=p.parse_args()
    if a.directory_observation:
        if a.dx11_observed or a.dx12_observed:p.error('Choose one registration mode')
        if not a.directory_listing_complete:p.error('Observed directory listing completeness must be explicit')
        if a.directory_observation.is_symlink()or a.directory_observation.stat().st_size>128*1024:p.error('Bounded regular directory observation required')
        result=stage(a.directory,directory_observation=a.directory_observation.read_bytes(),directory_listing_complete=True)
    else:
        if not a.dx11_observed or not a.dx12_observed:p.error('Both observed native filelists required')
        result=stage(a.directory,dx11=read_list(a.dx11_observed),dx12=read_list(a.dx12_observed))
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()

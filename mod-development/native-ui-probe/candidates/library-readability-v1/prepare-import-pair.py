#!/usr/bin/env python3
"""Prepare pinned official import helpers locally. Root alone executes native imports."""
import argparse,hashlib,json,re,shutil,uuid
from pathlib import Path
TEMPLATES=Path('/tmp/witcher-audit/run-preferences-copy60-20261009-v5/official-import')
ASSETS={'worldmap':(Path('/tmp/witcher-audit/manual-position-suggestions-avm2-v2/panel_worldmap.candidate.swf'),'3f6d90cbe25316ea9c666027e74bf2f178bedf24d53d0dbbef2d6a42283ba5e7','5c94c551e5d09bdac0c14c4d9cd8dcbd973f609074c24fff6902dd4bbf8cc45f'), 'ingamemenu':(Path('/tmp/witcher-audit/library-readability-avm2-v3/panel_ingamemenu.candidate.swf'),'3e12eca3df166c4adc25863592734ef4f673afef71bf9cd8ca0cb26c2199887f','2e37be017680d388514ecf2d6483cf13630f5cc057c8273743425c145fa9ec1e')}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def render(template,kind,name,expected):
    old_name=re.findall(r"^NAME = '([^']+)'$",template,re.M);old_hash=re.findall(r"^EXPECTED_SOURCE_SHA256 = '([0-9a-f]{64})'$",template,re.M)
    if len(old_name)!=1 or len(old_hash)!=1 or not re.fullmatch('import-traveler-insertion61-'+kind+'-20261009-[0-9a-f]{32}',name):raise ValueError('Exact trusted template constants required')
    result=template.replace("NAME = '"+old_name[0]+"'","NAME = '"+name+"'",1).replace("EXPECTED_SOURCE_SHA256 = '"+old_hash[0]+"'","EXPECTED_SOURCE_SHA256 = '"+expected+"'",1)
    if result.replace(name,old_name[0]).replace(expected,old_hash[0])!=template:raise ValueError('Unexpected importer behavior delta')
    compile(result,'import-candidate.py','exec');return result

def prepare(out):
    out=out.resolve()
    if out.exists() or not out.is_relative_to(Path('/tmp/witcher-audit')):raise ValueError('New private import-pair directory required')
    prepared=[]
    for kind,(source,expected,template_hash)in ASSETS.items():
        template=TEMPLATES/kind/'import-candidate.py'
        if sha(template)!=template_hash or sha(source)!=expected:raise ValueError('Pinned template or asset changed '+kind)
        name='import-traveler-insertion61-'+kind+'-20261009-'+uuid.uuid4().hex
        prepared.append((kind,source,expected,name,render(template.read_text(),kind,name,expected),template_hash))
    out.mkdir(mode=0o700);rows=[]
    for kind,source,expected,name,script,template_hash in prepared:
        build=out/kind;build.mkdir();helper=build/'import-candidate.py';helper.write_text(script);shutil.copy2(source,build/('panel_'+kind+'.candidate.swf'))
        rows.append({'kind':kind,'operation':name,'build':str(build),'candidateSHA256':expected,'helperSHA256':sha(helper),'successful60TemplateSHA256':template_hash,'templateBehaviorUnchanged':True,'command':['python3',str(helper),'--not-after','<fresh-UTC-cutoff>','--protected-baseline','<fresh-five-fixed-path-hashes.json>'],'nativeExecuted':False})
    (out/'plan.json').write_text(json.dumps(rows,indent=2)+'\n');(out/'package-sha256.json').write_text(json.dumps({str(p.relative_to(out)):sha(p)for p in sorted(out.rglob('*'))if p.is_file()},indent=2)+'\n');print(json.dumps(rows,indent=2));return rows
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',type=Path,required=True);prepare(parser.parse_args().out)

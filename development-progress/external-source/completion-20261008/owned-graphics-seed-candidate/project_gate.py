"""Read-only post-project graphics check; no game input or setting writes."""
import configparser,hashlib,json
from pathlib import Path
import isolated_persistence as persistence
import isolated_bootstrap as bootstrap
BASE=Path('/mnt/data/user/agent-state/the-traveler/completion-20261008')
ROOT='C:/Users/user/Documents/TheTraveler-Verification-568ae3db125749a98cd6387147e5eaf9'
EXPECTED=BASE/'owned-graphics-seed-candidate/user.settings.graphics-only.candidate'
def gate(life):
    wanted=configparser.ConfigParser(strict=True);wanted.read_string(EXPECTED.read_text())
    command="$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue';$result=@{};"+''.join("$p='"+ROOT+'/'+name+"';$result['"+name+"']=[Convert]::ToBase64String([IO.File]::ReadAllBytes($p));" for name in ('editoruser.settings','user.settings','dx12user.settings'))+"$result|ConvertTo-Json -Compress"
    observed=persistence.read_json(life,command)
    import base64
    evidence={'state':'post_project_graphics_values_checked','pid':life.session['pid'],'startedUtc':life.session['startedUtc'],'fixtureLoadAllowed':False,'engineConfigGetterVerified':False,'files':{},'differences':[]}
    for name,encoded in observed.items():
        raw=base64.b64decode(encoded,validate=True);actual=configparser.ConfigParser(strict=True);actual.read_string(raw.decode('utf-8-sig'))
        (life.directory/('post-project-'+name)).write_bytes(raw)
        evidence['files'][name]={'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
        if name=='editoruser.settings':
            for section in wanted:
                for key,value in wanted[section].items():
                    if actual.get(section,key,fallback=None)!=value:evidence['differences'].append({'section':section,'key':key,'expected':value,'actual':actual.get(section,key,fallback=None)})
    evidence['fixtureLoadAllowed']=not evidence['differences']
    bootstrap.atomic_new(life.directory/'post-project-graphics-gate.json',evidence)
    if not evidence['fixtureLoadAllowed']:raise ValueError('Post-project graphics reverted or differ; fixture withheld; inspect post-project-graphics-gate.json')
    return evidence

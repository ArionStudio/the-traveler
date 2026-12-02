#!/usr/bin/env python3
"""Execute actual native DB preparation, preservation and language lookups.
Checks storage/schema and scope wording; no native font/render/runtime proof.
"""
import importlib.util
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('manual_localization',ROOT/'prepare-manual-localization.py');helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
catalog=json.loads((ROOT/'source/planner-manual-locales.json').read_text())
source=ROOT.parent.parent/'LocalEditorStringDataBaseW3_UTF8_mod.db'
source_hash=helper.base.sha256(source)

def rejects(call):
    try:call()
    except ValueError:return
    raise AssertionError('Unsafe or malformed localization accepted')

with tempfile.TemporaryDirectory(prefix='traveler-manual-localization-') as directory:
    folder=Path(directory)
    browser=json.loads((ROOT/'source/planner-browser-locales.json').read_text())
    helper.base.prepare(source,folder/'browser.db',10000000,browser)
    helper.base.prepare(folder/'browser.db',folder/'scope.db',10000000,browser,keys={'incompleteMission'})
    # Recreate the existing 15-key manual baseline using the real native
    # generator, then revise it without replacing any history or registered ID.
    clarity={'manualKnownSummary','manualListRange','manualStartHelp','manualAddHelp','manualSelectedHelp','manualKnownHelp','manualMove','manualMoveTarget'}
    old_keys=helper.KEYS-clarity
    old_catalog={lang:{key:row[key] for key in old_keys} for lang,row in catalog.items()}
    old_catalog['EN']['manualSelected']='Selected stops'
    old_catalog['EN']['manualEmptySelection']='No stops selected.'
    helper.base.generator.build_database(folder/'scope.db',folder/'baseline.db',old_catalog,10000000,keys=old_keys)
    base=folder/'baseline.db';base_hash=helper.base.sha256(base);before=helper.base.read_rows(base)
    assert len(before['STRING_INFO'])==34 and len(before['STRINGS'])==595
    receipt=helper.prepare(base,folder/'manual.db',10000000,catalog)
    assert receipt['sourceUnchanged'] and helper.base.sha256(base)==base_hash
    assert receipt['newTextVersions']==391 and len(receipt['keys'])==23
    assert len(set(receipt['keys'].values()))==23 and all(i>=10000000 for i in receipt['keys'].values())
    after=helper.base.read_rows(folder/'manual.db')
    assert len(after['STRING_INFO'])==42 and len(after['STRINGS'])==986
    old_mapping={row[4]:row[0] for row in before['STRING_INFO']}
    assert all(receipt['keys'][key]==value for key,value in old_mapping.items() if key in receipt['keys'])
    for table,rows in before.items():assert set(rows).issubset(set(after[table]))
    assert before['LANGUAGES']==after['LANGUAGES']
    assert receipt['languages']==sorted(helper.base.generator.LANGUAGES)
    assert receipt['integrityCheck']=='ok' and receipt['foreignKeyErrors']==[]
    assert not receipt['nativeRenderingVerified'] and not receipt['liveFilesChanged'] and receipt['requiresColdCloneStart']
    print('PASS actual SQLite candidate adds8keys/391textversions across17languages and preserves all34IDs/595texts')
    revised={lang:dict(row) for lang,row in catalog.items()};revised['PL']['manualPending']='Odczytywanie wybranych punktów: próba wersji'
    second=helper.prepare(folder/'manual.db',folder/'revised.db',10000000,revised)
    assert second['keys']==receipt['keys'] and second['newTextVersions']==391
    assert helper.base.read_rows(folder/'manual.db')['STRING_INFO']==helper.base.read_rows(folder/'revised.db')['STRING_INFO']
    print('PASS native per-language latest version lookup retains IDs and all existing translation history')
    with sqlite3.connect((folder/'manual.db').as_uri()+'?mode=ro',uri=True) as db:
        for lang in sorted(helper.base.generator.LANGUAGES):
            for key in sorted(helper.KEYS):
                actual=db.execute('SELECT s.TEXT FROM STRINGS s JOIN STRING_INFO i ON i.STRING_ID=s.STRING_ID JOIN LANGUAGES l ON l.ID=s.LANG WHERE i.STRING_KEY=? AND l.LANG=? ORDER BY s.VERSION DESC LIMIT 1',(helper.base.generator.PREFIX+key,lang)).fetchone()
                assert actual==(catalog[lang][key],)
    assert '清單' in catalog['ZH']['manualNewList'] and '列表' in catalog['CN']['manualNewList']
    assert catalog['BR']['manualAdd']!=catalog['ESMX']['manualAdd']
    print('PASS all391 native-key lookups preserve localized Unicode and registered ZH/CN/BR/ESMX distinctions')
    assert receipt['placeholderSets']=={'manualKnownSummary':['{0}','{1}'],'manualListRange':['{0}','{1}','{2}'],'manualMoveTarget':['{0}','{1}']}
    for key,broken in [('manualKnownSummary','{0} objectives'),('manualKnownSummary','{0} + {0} + {1}'),('manualKnownSummary','{0} + {9}'),('manualListRange','{0}–{1} of {2'),('manualListRange','{0}–{1} of {2}}'),('manualKnownHelp','Objectives {0}'),('manualMoveTarget','Position {0}'),('manualMoveTarget','Position {0} of {0}'),('manualMoveTarget','Position {0} of {1')]:
        malformed={lang:dict(row) for lang,row in catalog.items()};malformed['EN'][key]=broken
        out=folder/'bad-markers.db';rejects(lambda:helper.prepare(base,out,10000000,malformed));assert not out.exists()
    reordered={lang:dict(row) for lang,row in catalog.items()};reordered['EN']['manualKnownSummary']='Quests: {1}; objectives: {0}'
    helper.prepare(base,folder/'reordered.db',10000000,reordered)
    print('PASS exact placeholder sets reject missing/duplicate/foreign/malformed markers before DB creation; reordered markers remain valid')
    for malformed in [dict(catalog,EN={}),{k:r for k,r in catalog.items() if k!='AR'},dict(catalog,EN=dict(catalog['EN'],manualPending='')),dict(catalog,EN=dict(catalog['EN'],foreign='Foreign')),dict(catalog,EN=dict(catalog['EN'],manualPending='x'*513))]:
        out=folder/'invalid.db';rejects(lambda:helper.prepare(base,out,10000000,malformed));assert not out.exists()
    print('PASS absent/foreign/empty/oversized translations reject before candidate creation')
    rejects(lambda:helper.prepare(base,folder/'manual.db',10000000,catalog))
    rejects(lambda:helper.prepare(base,base,10000000,catalog))
    rejects(lambda:helper.prepare(base,ROOT/'forbidden.db',10000000,catalog))
    rejects(lambda:helper.prepare(base,folder/'badspace.db',1,catalog))
    assert helper.base.sha256(base)==base_hash and helper.base.sha256(source)==source_hash
    print('PASS source/live paths/existing output/invalid reserved ID space cannot be overwritten')
    out=folder/'blocked.db';out.with_suffix('.receipt.json').write_text('Preserve this receipt')
    r=subprocess.run([sys.executable,str(ROOT/'prepare-manual-localization.py'),'--source',str(base),'--out',str(out),'--id-space','10000000'],capture_output=True,text=True,timeout=10)
    assert r.returncode and not out.exists() and out.with_suffix('.receipt.json').read_text()=='Preserve this receipt'
    print('PASS existing receipt prevents candidate creation/replacement')
    assert catalog['EN']['manualOrderUnverified']=='Manual order is unverified.'
    assert catalog['EN']['manualDependenciesUnknown']=='Quest prerequisites are unknown.'
    assert catalog['EN']['manualRouteUnavailable']=='Route guidance is unavailable.'
    assert 'progress is unchanged' in catalog['EN']['manualDiscardConfirm']
    assert catalog['EN']['manualSelected']=='Your list' and catalog['PL']['manualSelected']=='Twoja lista'
    assert catalog['EN']['manualKnownHelp']=='Revealed objectives across your journal.'
    assert 'quest progress is unchanged' in catalog['EN']['manualSelectedHelp']
    assert '{0}' in catalog['PL']['manualKnownSummary'] and '{2}' in catalog['PL']['manualListRange']
    assert helper.KEYS==set(catalog['EN']) and all(k.startswith('manual') for k in helper.KEYS)
    print('PASS isolated selection wording distinguishes manual membership from verified itinerary/navigation')
print('8 manual localization checks passed; native rendering remains unverified')

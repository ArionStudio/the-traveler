#!/usr/bin/env python3
"""Native SQLite preservation/lookup tests; no native fonts/render/durability."""
from pathlib import Path
import importlib.util,json,sqlite3,tempfile
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('checkpoint_locales',ROOT/'prepare-checkpoint-localization.py');H=importlib.util.module_from_spec(spec);spec.loader.exec_module(H)
CAT=json.loads((ROOT/'source/planner-checkpoint-locales.json').read_text())
BASE=Path('/tmp/witcher-audit/planner-tab-focus-deferral-localization-v1/LocalEditorStringDataBaseW3_UTF8_mod.db')
def reject(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('Invalid native catalog accepted')
def main():
    before=H.read_rows(BASE);digest=H.sha256(BASE)
    with tempfile.TemporaryDirectory(prefix='traveler-checkpoint-localization-') as d:
        out=Path(d)/'candidate.db';r=H.prepare(BASE,out,10000000,CAT);after=H.read_rows(out)
        assert r['sourceUnchanged'] and H.sha256(BASE)==digest and len(r['keys'])==13 and r['newTextVersions']==221
        assert before['LANGUAGES']==after['LANGUAGES']
        for table,rows in before.items():assert set(rows).issubset(set(after[table]))
        print('PASS existing98keys2295textversions/all18language rows byte values preserved')
        with sqlite3.connect(out) as db:
            for lang in H.generator.LANGUAGES:
                for key in H.KEYS:
                    row=db.execute('SELECT s.TEXT FROM STRINGS s JOIN STRING_INFO i ON i.STRING_ID=s.STRING_ID JOIN LANGUAGES l ON l.ID=s.LANG WHERE i.STRING_KEY=? AND l.LANG=? ORDER BY s.VERSION DESC LIMIT 1',(H.generator.PREFIX+key,lang)).fetchone()
                    assert row==(CAT[lang][key],)
            assert db.execute('PRAGMA integrity_check').fetchone()==('ok',)
        assert min(r['keys'].values())==10000098 and max(r['keys'].values())==10000110
        print('PASS all221 exact native17language lookups/freshIDs98to110')
        next_catalog={lang:dict(row) for lang,row in CAT.items()};next_catalog['PL']['plannerMetadataEdit']='Edytuj etykietę'
        revised=Path(d)/'revision.db';r2=H.prepare(out,revised,10000000,next_catalog)
        assert r2['keys']==r['keys'] and H.read_rows(out)['STRING_INFO']==H.read_rows(revised)['STRING_INFO']
        print('PASS native translation revision preserves IDs/prior history')
        for bad in [dict(CAT,EN={}),{k:v for k,v in CAT.items() if k!='AR'},dict(CAT,EN=dict(CAT['EN'],plannerMetadataTitle='')),dict(CAT,EN=dict(CAT['EN'],plannerMetadataTitle='x'*513)),dict(CAT,EN=dict(CAT['EN'],plannerMetadataTitle='{0}'))]:
            target=Path(d)/'bad.db';reject(lambda:H.prepare(BASE,target,10000000,bad));assert not target.exists()
        print('PASS incomplete/empty/oversized/placeholder data rejected before any DB creation')
        reject(lambda:H.prepare(BASE,out,10000000,CAT));reject(lambda:H.prepare(BASE,BASE,10000000,CAT));reject(lambda:H.prepare(BASE,ROOT/'forbidden.db',10000000,CAT))
        assert H.sha256(BASE)==digest
        print('PASS live/existing DB cannot be overwritten')
        assert CAT['ZH']['plannerCheckpointNote']=='筆記' and CAT['CN']['plannerCheckpointNote']=='笔记'
        assert 'Save the game' in CAT['EN']['plannerMetadataScope'] and 'labels' in CAT['EN']['plannerMetadataScope'] and 'applied' in CAT['EN']['plannerMetadataApplied']
        assert not r['nativeRenderingVerified'] and not r['liveFilesChanged']
        print('PASS scope copy distinguishes applied metadata from disk save/history; rendering unverified')
    print('6 checkpoint native SQLite cases passed')
if __name__=='__main__':main()

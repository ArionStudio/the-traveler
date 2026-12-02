#!/usr/bin/env python3
"""Actual native SQLite management-key preservation and lookup checks."""
from pathlib import Path
import copy,importlib.util,json,sqlite3,tempfile
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('management_localization',ROOT/'prepare-management-localization.py');H=importlib.util.module_from_spec(spec);spec.loader.exec_module(H)
CAT=json.loads((ROOT/'source/planner-management-locales.json').read_text())
BASE=Path('/tmp/witcher-audit/checkpoint-overview-localization-v1/LocalEditorStringDataBaseW3_UTF8_mod.db')
def reject(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('Invalid management data accepted')
def main():
    before=H.read_rows(BASE);digest=H.sha256(BASE)
    assert len(H.KEYS)==24 and H.generator.PREFIX=='the_traveler_management_'
    with tempfile.TemporaryDirectory(prefix='traveler-management-localization-') as d:
        out=Path(d)/'candidate.db';receipt=H.prepare(BASE,out,10000000,CAT);after=H.read_rows(out)
        assert receipt['sourceUnchanged'] and H.sha256(BASE)==digest
        assert before['LANGUAGES']==after['LANGUAGES']
        for table,rows in before.items():assert set(rows).issubset(set(after[table]))
        assert len(after['STRING_INFO'])-len(before['STRING_INFO'])==24
        assert len(after['STRINGS'])-len(before['STRINGS'])==408
        assert min(receipt['keys'].values())==10000111 and max(receipt['keys'].values())==10000134
        print('PASS exact111previousIDs2516versions/all18LANG preserved; freshIDs111to134')
        with sqlite3.connect(out) as db:
            for lang in H.generator.LANGUAGES:
                for key in H.KEYS:
                    value=db.execute('SELECT s.TEXT FROM STRINGS s JOIN STRING_INFO i ON i.STRING_ID=s.STRING_ID JOIN LANGUAGES l ON l.ID=s.LANG WHERE i.STRING_KEY=? AND l.LANG=? ORDER BY s.VERSION DESC LIMIT 1',(H.generator.PREFIX+key,lang)).fetchone()
                    assert value==(CAT[lang][key],)
            assert db.execute('PRAGMA integrity_check').fetchone()==('ok',)
            assert not db.execute('PRAGMA foreign_key_check').fetchall()
        print('PASS all408 exactlatest native17language lookups/integrity')
        altered=copy.deepcopy(CAT);altered['PL']['retry']='Ponów próbę'
        out2=Path(d)/'revision.db';r2=H.prepare(out,out2,10000000,altered)
        assert r2['keys']==receipt['keys'] and H.read_rows(out)['STRING_INFO']==H.read_rows(out2)['STRING_INFO']
        assert set(H.read_rows(out)['STRINGS']).issubset(set(H.read_rows(out2)['STRINGS']))
        print('PASS translation revision retains keys/IDs/all old textversions')
        for bad in [dict(CAT,EN={}),{k:v for k,v in CAT.items() if k!='AR'},dict(CAT,EN=dict(CAT['EN'],retry='')),dict(CAT,EN=dict(CAT['EN'],retry='x'*513)),dict(CAT,EN=dict(CAT['EN'],retry='{0}'))]:
            target=Path(d)/'bad.db';reject(lambda:H.prepare(BASE,target,10000000,bad));assert not target.exists()
        print('PASS missing/empty/oversize/placeholder data reject before DB creation')
        reject(lambda:H.prepare(BASE,out,10000000,CAT));reject(lambda:H.prepare(BASE,BASE,10000000,CAT));reject(lambda:H.prepare(BASE,ROOT/'forbidden.db',10000000,CAT));assert H.sha256(BASE)==digest
        print('PASS source/existing/liveoutput cannot be overwritten')
        assert CAT['EN']['archive_unavailable']=='Save library is unavailable.'
        assert CAT['PL']['value_checkpoint']=='Bieżący punkt kontrolny'
        assert CAT['ZH']['shared_settings']!=CAT['CN']['shared_settings']
        assert not receipt['nativeRenderingVerified'] and not receipt['liveFilesChanged']
        print('PASS unavailable library copy truthful; native rendering/install remain unverified')
    print('6 management nativeSQLite cases passed')
if __name__=='__main__':main()
